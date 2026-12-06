"""Reproduce the PVC Stage 2 Dev-only screen against the saved Stage 1 split."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
sys.path.insert(0, str(ROOT))

import research_engine as re
import sop_toolkit as st
from strategy.custom_primitives import gap_signal, shock_signal, tsmom_signal
from strategy_diagnostics import diagnose_python_strategy

SYMBOL = "PVC主连"
COST = 0.0003
MULTIPLIER = 5.0
START = 60
ACTIVITY = {"1day": (10, 120), "1h": (25, 45)}
HYPOTHESES = {
    "1day": "5/10/20-bar momentum has positive but weak excess; outside bars reverse at h5; 2-sigma shocks continue at h5.",
    "1h": "10/20/40-bar momentum has positive excess; signed open gaps are asymmetric at h10; lower 20-bar log-price deviations rebound at h5.",
}


def load_dev(tf, profile):
    source = st.FEATURE_DIR / SYMBOL / tf / "ts_features.csv"
    with source.open(encoding="utf-8-sig", newline="") as stream:
        n_rows = sum(1 for _ in csv.reader(stream)) - 1
    split = re.compute_dev_holdout_split(n_rows, tf)
    if split["data_tier"] != "Standard_Holdout" or split["dev_end"] != profile["dev_bars"]:
        raise ValueError(f"{tf} split changed; rebuild the Stage 1 dossier")
    dev = pd.read_csv(source, nrows=split["dev_end"])
    if dev.datetime.iloc[-1] != profile["as_of_date"]:
        raise ValueError(f"{tf} Dev end changed; rebuild the Stage 1 dossier")
    return dev


def fixed_hold(event, bars):
    """Take the first event while flat, then hold for bars and exit for one bar."""
    pos = np.zeros(len(event), dtype=np.int8)
    next_entry = 0
    for i in np.flatnonzero(event):
        if i >= next_entry:
            pos[i : i + bars] = event[i]
            next_entry = i + bars + 1
    return pos


def base_positions(dev, tf):
    scales = (5, 10, 20) if tf == "1day" else (10, 20, 40)
    for n in scales:
        event = pd.Series(tsmom_signal(dev, n)).replace(0, np.nan)
        yield f"TSMOM{n}", event.ffill().fillna(0).to_numpy(dtype=np.int8)
    if tf == "1day":
        outside = (dev.high > dev.high.shift()) & (dev.low < dev.low.shift())
        event = np.where(outside & (dev.close < dev.open), 1,
                         np.where(outside & (dev.close > dev.open), -1, 0))
        yield "OUTSIDEBAR_REV_H5", fixed_hold(event, 5)
        yield "SHOCK_CONT_2S_H5", shock_signal(dev, k_sigma=2, hold_bars=5, mode="cont")
    else:
        yield "GAP_CONT_1P5S_H10", gap_signal(dev, hold_bars=10, mode="cont")
        log_close = np.log(dev.close)
        rolling = log_close.rolling(20)
        event = (log_close < rolling.mean() - 2 * rolling.std()).to_numpy(dtype=np.int8)
        yield "LOWER_Z20_REV_H5", fixed_hold(event, 5)


def max_flat_days(eq):
    """Include the leading and trailing flat periods, even if never invested."""
    times = pd.DatetimeIndex(pd.to_datetime(eq.datetime))
    flat = eq.pos.to_numpy() == 0
    starts = np.flatnonzero(flat & ~np.r_[False, flat[:-1]])
    ends = np.flatnonzero(flat & ~np.r_[flat[1:], False])
    durations = (
        (times[min(end + 1, len(flat) - 1)] - times[start]).total_seconds() / 86400
        for start, end in zip(starts, ends)
    )
    return max(durations, default=0.0)


def main(record_trials):
    dossier = json.loads((OUT / "dev_dossier.json").read_text(encoding="utf-8"))
    rows = []
    for tf, (min_tpy, max_gap) in ACTIVITY.items():
        profile = dossier["timeframes"][tf]["stat_profile_dev"]
        dev = load_dev(tf, profile)
        end = len(dev)
        mid = START + (end - START) // 2
        ann = re.estimate_train_ann_factor(dev, end, tf)
        dt = dev.datetime.astype(str).to_numpy()
        op = dev.open.to_numpy()
        cl = dev.close.to_numpy()
        nw_lags = 5 if tf == "1day" else 8
        years = (pd.Timestamp(dt[-1]) - pd.Timestamp(dt[START])).total_seconds() / (365.25 * 86400)
        if record_trials:
            st.log_research_trial(SYMBOL, tf, "Stage1_Dossier", "L3_behavior", "none", "",
                                 "DEV_ONLY", reason=HYPOTHESES[tf])

        for base, signed_pos in base_positions(dev, tf):
            for direction in re.DIRECTION_MODES:
                pos = re.apply_direction_mode(signed_pos, direction)
                eq, trades, _ = re.simulate_1lot_ledger(
                    pos, dt, op, cl, START, end, ann, multiplier=MULTIPLIER, cost_per_side=COST
                )
                stats = re.calc_bar_trade_stats(eq, trades, ann, nw_lags)
                diagnostic = diagnose_python_strategy(
                    pos, dev, START, end, ann, tf, multiplier=MULTIPLIER, cost_per_side=COST
                )
                halves = [
                    re.eval_fast_1lot_metrics(pos, op, cl, start, stop, ann, MULTIPLIER, COST)[1]
                    for start, stop in ((START, mid), (mid, end))
                ]
                exposure = eq.pos.mean()
                benchmark = st._eval_weighted_exposure_series(
                    np.full(end, exposure), op, cl, START, end, ann
                )["total_pnl"] * MULTIPLIER
                net = stats["total_pnl"]
                notional = (trades.entry_px + trades.exit_px).sum() * MULTIPLIER if len(trades) else 0
                gross = net + COST * notional
                be = 10000 * gross / notional if notional else None
                tpy = len(trades) / years
                gap = max_flat_days(eq)
                tags = diagnostic["failure_tags"]
                sparse = tpy < min_tpy or gap > max_gap or "Type_G_Sparse_Signals" in tags
                if sparse and "Type_G_Sparse_Signals" not in tags:
                    tags[:] = [tag for tag in tags if tag != "Healthy_Pass"]
                    tags.append("Type_G_Sparse_Signals")
                if sparse:
                    status = "REJECTED_SPARSE"
                elif (stats["sharpe"] >= 0.35 and be >= 8 and min(halves) > 0
                      and net > benchmark and "Type_F_Tail_Dependence" not in tags):
                    status = "DEV_PASS"
                elif net > 0 and net > benchmark:
                    status = "EXPLORATORY"
                else:
                    status = "REJECTED_EDGE"
                path = OUT / f"diagnostics_{tf}_{base}_{direction}.json"
                diagnostic["sop_activity"] = {
                    "trades_per_year": tpy, "max_flat_gap_days": gap,
                    "min_trades_per_year": min_tpy, "max_allowed_flat_days": max_gap,
                    "failed_gate": sparse,
                }
                path.write_text(json.dumps(diagnostic, indent=2, ensure_ascii=False, allow_nan=False),
                                encoding="utf-8")
                rows.append(dict(
                    timeframe=tf, base=base, direction=direction, status=status,
                    dev_end=dt[-1], sr_3bps=stats["sharpe"], sr_3bps_h1=halves[0],
                    sr_3bps_h2=halves[1], daily_sr_3bps=stats["daily_sharpe"],
                    calmar_3bps=stats["calmar"], net_rmb=net, max_dd_pct=100 * stats["max_dd_pct"],
                    be_bps=be, trades=len(trades), trades_per_year=tpy, max_flat_days=gap,
                    exposure=exposure, exposure_hold_rmb=benchmark, net_alpha_rmb=net - benchmark,
                    gross_alpha_rmb=gross - benchmark,
                    hac_pval=stats["hac_pval"], failure_tags=" | ".join(tags), diagnosis=path.name,
                ))
                if record_trials:
                    st.log_research_trial(
                        SYMBOL, tf, "Stage2_Base", base, "none", direction, status,
                        dev_sharpe=stats["sharpe"],
                        dev_calmar=stats["calmar"] if np.isfinite(stats["calmar"]) else None,
                        alpha_vs_exp_hold=net - benchmark,
                        reason=(f"BE={be}; H1/H2={halves[0]:.4f}/{halves[1]:.4f}; "
                                f"trades/yr={tpy:.2f}; flat={gap:.2f}d; {', '.join(tags)}"),
                    )
    screen = pd.DataFrame(rows)
    screen.to_csv(OUT / "stage2_dev_screening.csv", index=False, encoding="utf-8-sig",
                  float_format="%.6f")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-trials", action="store_true", help="Append this run to the SOP ledger")
    main(parser.parse_args().record_trials)
