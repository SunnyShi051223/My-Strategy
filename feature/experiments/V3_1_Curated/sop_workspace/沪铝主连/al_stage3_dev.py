"""沪铝 Stage 3 Dev-only A+B gate tests, with an aligned alumina Dev check."""
from __future__ import annotations

import json
import sys
import csv
import tempfile
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

import research_engine as re_eng
import sop_toolkit as st
from strategy import STRATEGY_REGISTRY
from strategy.custom_primitives import gap_signal, tsmom_signal


TARGET = "沪铝主连"
SISTER = "氧化铝主连"
DEV_END_TIMES = {
    "1day": "2024-02-08 00:00:00+0800",
    "1h": "2024-07-10 14:00:00+0800",
}
MODES = ("state_gate", "event_gate", "hard_and", "dual_latch")
COST_PER_SIDE = 0.0003
N_RANDOM = 50


def read_prefix_by_timestamp(path: Path, end_timestamp: str) -> pd.DataFrame:
    """Read only chronological CSV rows through the exact requested Dev timestamp."""
    lines = []
    cutoff = pd.Timestamp(end_timestamp)
    with path.open("rb") as stream:
        lines.append(stream.readline())
        for line in stream:
            first_field = line.split(b",", 1)[0].decode("ascii", errors="ignore").strip(' "')
            row_time = pd.Timestamp(first_field)
            if row_time > cutoff:
                break
            lines.append(line)
    return pd.read_csv(BytesIO(b"".join(lines)))


def dev_frame(symbol: str, timeframe: str, end_timestamp: str) -> tuple[pd.DataFrame, int]:
    path = ROOT / "feature" / symbol / timeframe / "ts_features.csv"
    if symbol == TARGET:
        dossier_path = ROOT / "feature" / "experiments" / "V3_1_Curated" / "sop_workspace" / TARGET / "dev_dossier.json"
        dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
        dev_end = int(dossier["timeframes"][timeframe]["stat_profile_dev"]["dev_bars"])
        frame = st._read_dev_csv_prefix(path, dev_end)
        timestamps = pd.DatetimeIndex(pd.to_datetime(frame["datetime"]))
        cutoff = pd.Timestamp(end_timestamp)
        if timestamps.tz is not None and cutoff.tz is not None:
            frame = frame[timestamps <= cutoff]
        else:
            frame = frame[timestamps.tz_localize(None) <= cutoff.tz_localize(None)]
    else:
        total_rows = sum(1 for _ in path.open("rb")) - 1
        split = re_eng.compute_dev_holdout_split(total_rows, timeframe, allow_short_history=True)
        if not split["sufficient"]:
            raise ValueError(f"{symbol} {timeframe} has insufficient Dev data")
        frame = read_prefix_by_timestamp(path, end_timestamp).iloc[: int(split["dev_end"])]
    return frame.reset_index(drop=True), len(frame)


def wt8_events_through(path: Path, end_timestamp: str) -> pd.DataFrame:
    """Physically stream only WT8 signal rows up to the exact Dev timestamp."""
    cutoff = pd.Timestamp(end_timestamp).tz_localize(None)
    rows = []
    with path.open("rb") as stream:
        header_bytes = stream.readline()
        header_text = header_bytes.decode("gb18030", errors="replace")
        header = next(csv.reader([header_text]))
        time_col = next((i for i, name in enumerate(header) if any(key in name for key in ("时间", "日期", "datetime"))), None)
        if time_col is None:
            raise ValueError(f"{path} has no WT8 timestamp column")
        rows.append(header_bytes)
        for line in stream:
            fields = line.split(b",", time_col + 1)
            if len(fields) <= time_col:
                continue
            timestamp_text = fields[time_col].strip(b' \t\r\n"').decode("ascii", errors="ignore")
            timestamp = pd.to_datetime(timestamp_text, errors="coerce")
            if pd.isna(timestamp):
                continue
            if timestamp > cutoff:
                break
            rows.append(line)
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir) / path.name
        temp_path.write_bytes(b"".join(rows))
        return st._parse_wt8_signal_rows(temp_path)


def base_position(frame: pd.DataFrame, timeframe: str, symbol: str, end_date: str) -> np.ndarray:
    if symbol == TARGET:
        filename = (
            "TSMOM(20)_LS_Stage1_Explore.csv"
            if timeframe == "1day"
            else "GAP_CONT(1.5S,5)_ShortOnly_Stage2.csv"
        )
        signal_path = ROOT / "feature" / TARGET / timeframe / "wt8_test" / filename
        events = wt8_events_through(signal_path, end_date)
        bar_times = pd.DatetimeIndex(pd.to_datetime(frame["datetime"])).tz_localize(None)
        event_times = pd.DatetimeIndex(pd.to_datetime(events["datetime"])).tz_localize(None)
        positions = np.zeros(len(frame), dtype=np.int8)
        event_rows = []
        current = 0
        for event_time, signal in zip(event_times, events["signal"]):
            index = int(np.searchsorted(bar_times.values, event_time.to_datetime64(), side="left"))
            if index >= len(frame):
                continue
            current = st._target_pos_after_wt8_signal(current, signal)
            event_rows.append((index, current))
        current = 0
        event_index = 0
        for bar_index in range(len(frame)):
            while event_index < len(event_rows) and event_rows[event_index][0] <= bar_index:
                current = event_rows[event_index][1]
                event_index += 1
            positions[bar_index] = current
        return positions
    if timeframe == "1day":
        return tsmom_signal(frame, n=20)
    gap = gap_signal(frame, k_sigma=1.5, n_vol=60, hold_bars=5, mode="cont")
    return np.where(gap < 0, -1, 0).astype(np.int8)


def directional_conditions(frame: pd.DataFrame, name: str, timeframe: str) -> tuple[np.ndarray, np.ndarray]:
    if name == "ER20_above_120bar_median":
        values = frame["er_20"].astype(float)
        threshold = values.rolling(120, min_periods=60).median().shift(1)
        active = (values > threshold).fillna(False).to_numpy()
        return active, active
    if name == "NATR14_above_120bar_median":
        values = frame["natr_14"].astype(float)
        threshold = values.rolling(120, min_periods=60).median().shift(1)
        active = (values > threshold).fillna(False).to_numpy()
        return active, active
    if name == "DMI14_20":
        pos = STRATEGY_REGISTRY["DMI"].generate_positions(frame, {})
    elif name == "OBV30":
        pos = STRATEGY_REGISTRY["OBV"].generate_positions(frame, {})
    elif name == "MA_Cross20_60":
        pos = STRATEGY_REGISTRY["MA_Cross"].generate_positions(frame, {"n1": 20, "n2": 60})
    else:
        raise ValueError(f"Unknown B candidate: {name}")
    return pos > 0, pos < 0


def candidate_names(timeframe: str) -> tuple[str, ...]:
    if timeframe == "1day":
        return ("ER20_above_120bar_median", "DMI14_20", "OBV30")
    return ("NATR14_above_120bar_median", "ER20_above_120bar_median", "MA_Cross20_60")


def main() -> None:
    output_rows = []
    output_dir = ROOT / "feature" / "experiments" / "V3_1_Curated" / "sop_workspace" / TARGET
    output_path = output_dir / "stage3_dev_gate_screening.csv"
    for timeframe, end_timestamp in DEV_END_TIMES.items():
        for symbol in (TARGET, SISTER):
            frame, dev_end = dev_frame(symbol, timeframe, end_timestamp)
            if len(frame) < 120:
                raise ValueError(f"{symbol} {timeframe} aligned Dev window too short: {len(frame)} bars")
            ann_factor = re_eng.estimate_train_ann_factor(frame, len(frame), timeframe)
            pos_a = base_position(frame, timeframe, symbol, end_timestamp)
            date_index = pd.DatetimeIndex(pd.to_datetime(frame["datetime"])).tz_localize(None)
            calendar_years = max((date_index[-1] - date_index[0]).days / 365.25, 0.25)
            start_idx = 80 if timeframe == "1day" else 150
            if symbol == TARGET and timeframe == "1day":
                start_idx = 80
            if timeframe == "1day":
                expected_activity_floor = 10
            else:
                expected_activity_floor = 25

            for candidate_index, name in enumerate(candidate_names(timeframe)):
                cond_long, cond_short = directional_conditions(frame, name, timeframe)
                for mode_index, mode in enumerate(MODES):
                    result = st.evaluate_gate_with_exposure_control(
                        pos_a,
                        cond_long,
                        frame,
                        start_idx,
                        dev_end,
                        ann_factor,
                        cond_short_b=cond_short,
                        gate_mode=mode,
                        cost_per_side=COST_PER_SIDE,
                        n_rand=N_RANDOM,
                        seed=7100 + candidate_index * 10 + mode_index,
                        random_method="base_runs",
                    )
                    base = result["base_a"]
                    gated = result["gated_ab"]
                    control = result["random_gate_control"]
                    benchmarks = result["benchmarks"]
                    output_rows.append({
                        "timeframe": timeframe,
                        "symbol": symbol,
                        "dev_start": str(frame["datetime"].iloc[0]),
                        "dev_end": str(frame["datetime"].iloc[-1]),
                        "dev_bars": len(frame),
                        "candidate_A": "TSMOM20_LS" if timeframe == "1day" else "GAP_CONT_1P5S_H5_ShortOnly",
                        "candidate_B": name,
                        "gate_mode": mode,
                        "base_a_sharpe": base["sharpe"],
                        "base_a_pnl": base["total_pnl"],
                        "ab_sharpe": gated["sharpe"],
                        "ab_pnl": gated["total_pnl"],
                        "ab_max_dd_pct": gated["max_dd_pct"],
                        "ab_trades": gated["n_trades"],
                        "ab_trades_per_year": round(gated["n_trades"] / calendar_years, 2),
                        "ab_active_ratio": gated["active_ratio"],
                        "alpha_pnl_vs_exp_hold": benchmarks["timing_alpha_pnl_vs_exp_hold"],
                        "exp_hold_sharpe": benchmarks["exposure_matched_hold_sharpe"],
                        "rand_target_keep_ratio": control["target_keep_ratio"],
                        "rand_mean_sharpe": control["rand_mean_sharpe"],
                        "ab_beats_rand_prob": control["ab_beats_rand_prob"],
                        "n_rand": control["n_rand"],
                        "delay_bars_after_a_flip": result["gate_diagnostics"]["bars_held_after_a_flip"],
                        "delay_pnl_after_a_flip": result["gate_diagnostics"]["pnl_during_a_flip_delay"],
                        "min_trades_per_year": expected_activity_floor,
                        "dual_latch_note": "ShortOnly A has no opposite-direction resonance to unlatch; interpret dual_latch as a stress case." if timeframe == "1h" and mode == "dual_latch" else "",
                    })
                    pd.DataFrame(output_rows).to_csv(output_path, index=False, encoding="utf-8-sig")
                    print(f"{timeframe} {symbol} {name} {mode} rand={control['ab_beats_rand_prob']} abSR={gated['sharpe']} A_SR={base['sharpe']}", flush=True)

    pd.DataFrame(output_rows).to_csv(output_path, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
