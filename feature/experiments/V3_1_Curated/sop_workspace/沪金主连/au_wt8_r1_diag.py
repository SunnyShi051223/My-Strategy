# -*- coding: utf-8 -*-
"""沪金主连 Round 1 WT8 信号明细诊断脚本 (Strictly reveal_holdout=False)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
sys.path.insert(0, str(ROOT))

import research_engine as re_eng
import sop_toolkit as st
import strategy_diagnostics as sd

SYMBOL = "沪金主连"
MULT = 1000.0
INIT_CAP = 500_000.0
EARLY_CUTOFF = "2016-01-05"
DEV_END = {"1day": "2025-03-07", "1h": "2025-03-20"}


def inspect_wt8_file(tf: str, csv_path: Path, daily_dev: pd.DataFrame, base_csv_path: Path = None):
    cutoff = DEV_END[tf]
    sig_df = st._parse_wt8_signal_rows(csv_path, end_date=cutoff)
    if sig_df.empty:
        return {"tf": tf, "file": csv_path.name, "error": "EMPTY"}

    sig_df["trade_date"] = pd.DatetimeIndex(re_eng.map_futures_trading_day(sig_df["datetime"])).tz_localize(None)
    early_cutoff_dt = pd.Timestamp(EARLY_CUTOFF)

    # Early (<2016-01-05) realized stats from WT8 rows (since daily_ohlc starts 2016-01-05)
    early_sigs = sig_df[sig_df["trade_date"] < early_cutoff_dt]
    dev_sigs = sig_df[sig_df["trade_date"] >= early_cutoff_dt]

    early_realized = float(early_sigs["wt8_realized_pnl"].dropna().sum())
    early_fee = float(early_sigs["fee"].sum())
    early_closes = int(early_sigs["wt8_realized_pnl"].notna().sum())
    early_rolls = int(early_sigs["signal"].str.contains("全清|强平", na=False).sum())

    dev_realized = float(dev_sigs["wt8_realized_pnl"].dropna().sum())
    dev_fee = float(dev_sigs["fee"].sum())
    dev_closes = int(dev_sigs["wt8_realized_pnl"].notna().sum())
    dev_rolls = int(dev_sigs["signal"].str.contains("全清|强平", na=False).sum())

    era_res = st.evaluate_wt8_csv_by_eras(
        csv_path,
        daily_dev,
        dev_end_date=cutoff,
        early_cutoff_date=EARLY_CUTOFF,
        multiplier=MULT,
        init_capital=INIT_CAP,
        reveal_holdout=False,
    )
    dev_mtm = era_res["eras"].get("dev_window", {})
    mtm_df = era_res["mtm_df"]
    dev_mtm_df = mtm_df[pd.to_datetime(mtm_df["trade_date"]) >= early_cutoff_dt].copy()

    # Check actual active days & flat gaps in Dev
    diag = sd.diagnose_wt8_csv(
        csv_path,
        daily_dev,
        multiplier=MULT,
        init_capital=INIT_CAP,
        end_date=cutoff,
        base_wt8_csv_path=base_csv_path,
    )
    ov = diag.get("overall", {})
    mm = diag.get("trade_path_mfe_mae", {})
    tail = diag.get("tail_dependence", {})
    ds = diag.get("direction_and_session", {})
    cf = diag.get("gate_counterfactual")

    # Compute Dev-only closed-trade activity & max flat days inside Dev [2016-01-05 : cutoff]
    dev_pos = dev_mtm_df["eod_pos"].to_numpy(int) if len(dev_mtm_df) else np.array([])
    dev_dates = pd.to_datetime(dev_mtm_df["trade_date"]).reset_index(drop=True) if len(dev_mtm_df) else pd.Series(dtype="datetime64[ns]")
    dev_flat_days = 0.0
    if len(dev_pos) > 1:
        flat = dev_pos == 0
        s = np.flatnonzero(flat & ~np.r_[False, flat[:-1]])
        e = np.flatnonzero(flat & ~np.r_[flat[1:], False])
        if len(s):
            dev_flat_days = max(((dev_dates.iloc[min(ee + 1, len(flat) - 1)] - dev_dates.iloc[ss]).days for ss, ee in zip(s, e)), default=0)

    # First 5 signals sample to check syntax behavior (e.g. if SAR deadlocked!)
    sample_sigs = sig_df[["datetime", "signal", "price", "wt8_realized_pnl"]].head(6).to_dict(orient="records")

    summary = {
        "tf": tf,
        "file": csv_path.name,
        "cutoff": cutoff,
        "first_sig": str(sig_df["datetime"].iloc[0]),
        "last_dev_sig": str(sig_df["datetime"].iloc[-1]),
        "total_dev_plus_early_rows": int(len(sig_df)),
        "early_closes": early_closes,
        "early_rolls": early_rolls,
        "early_realized_net_rmb": round(early_realized - early_fee, 1),
        "early_fee": round(early_fee, 1),
        "dev_closes": dev_closes,
        "dev_rolls": dev_rolls,
        "dev_realized_net_rmb": round(dev_realized - dev_fee, 1),
        "dev_fee": round(dev_fee, 1),
        "dev_mtm": dev_mtm,
        "dev_eod_max_flat_days": float(dev_flat_days),
        "diag_overall": ov,
        "diag_mfe_mae": mm,
        "diag_tail": tail,
        "diag_dir": ds,
        "diag_regime": diag.get("regime_attribution"),
        "diag_counterfactual": cf,
        "failure_tags": diag.get("failure_tags"),
        "diagnosis_summary": diag.get("diagnosis_summary"),
        "sample_first_6_signals": [{k: str(v) for k, v in r.items()} for r in sample_sigs],
    }
    return summary, dev_mtm_df


def main():
    # Read daily OHLC strictly up to 2025-03-20 (before 1h holdout 2025-03-21 13:00; and pass end_date=2025-03-07 for 1day!)
    raw_daily = pd.read_csv(st.FEATURE_DIR / SYMBOL / "1day" / "ts_features.csv", nrows=2227)
    daily_1d = raw_daily.copy()

    # For 1h Dev cutoff 2025-03-20, filter daily rows <= 2025-03-20 (Wait: 2227 ends 2025-03-07; let's check if we need up to 2025-03-20 from 1day csv - remember 1day holdout starts 2025-03-17! So use 2025-03-07 for BOTH 1day and 1h to never touch 1day holdout 2025-03-17+!)
    # Wait: let's strictly align 1h Dev cutoff to 2025-03-07 as well for daily_ohlc MTM so we don't even read 1day Holdout rows [2025-03-17..2025-03-20]!
    DEV_END["1h"] = "2025-03-07"

    wt8_1d_dir = st.FEATURE_DIR / SYMBOL / "1day" / "wt8_test"
    wt8_1h_dir = st.FEATURE_DIR / SYMBOL / "1h" / "wt8_test"

    jobs = [
        ("1day", wt8_1d_dir / "TSMOM(60)@LS.csv", None),
        ("1day", wt8_1d_dir / "DONCHIAN_REV(10)@LS.csv", None),
        ("1day", wt8_1d_dir / "DONCHIAN_REV(10) + HIGHVOL(14,120)@LS.csv", wt8_1d_dir / "DONCHIAN_REV(10)@LS.csv"),
        ("1h", wt8_1h_dir / "KDJ(21,5,5) + MA_TREND(120,480)@LS.csv", None),
        ("1h", wt8_1h_dir / "SAR(4,0.02,0.20)@LS.csv", None),
        ("1h", wt8_1h_dir / "SAR(4,0.02,0.20) + MA_TREND(120,480)@LS.csv", wt8_1h_dir / "SAR(4,0.02,0.20)@LS.csv"),
    ]

    # Remove previous Stage2_3_WT8_R1 rows if re-running to avoid duplicate log entries
    tpath = OUT / "research_trials.csv"
    if tpath.exists():
        tdf = pd.read_csv(tpath)
        tdf = tdf[tdf["stage"] != "Stage2_3_WT8_R1"]
        tdf.to_csv(tpath, index=False, encoding="utf-8-sig")

    all_summaries = []
    mtm_series = {}
    for tf, cpath, bpath in jobs:
        res = inspect_wt8_file(tf, cpath, daily_1d, bpath)
        if isinstance(res, dict):
            print(res)
            continue
        sm, dev_mtm_df = res
        all_summaries.append(sm)
        mtm_series[f"{tf}_{cpath.stem}"] = dev_mtm_df.set_index("trade_date")["daily_mtm_pnl"]

        dm = sm["dev_mtm"]
        print(
            f"[{tf}] {cpath.name}\n"
            f"  Range: {sm['first_sig']} -> {sm['last_dev_sig']} | Early(<2016): closes={sm['early_closes']}, rolls={sm['early_rolls']}, net={sm['early_realized_net_rmb']:,.0f}, fee={sm['early_fee']:,.0f}\n"
            f"  Dev(2016~25.03): closes={sm['dev_closes']}, rolls={sm['dev_rolls']}, MTM_net={dm.get('net_pnl')}, MTM_SR={dm.get('daily_mtm_sharpe')}, Cal={dm.get('daily_mtm_calmar')}, MaxDD={dm.get('max_dd_pct')}%, flat_d={sm['dev_eod_max_flat_days']}\n"
            f"  Diag Overall: trades={sm['diag_overall'].get('n_trades')}, tpy={sm['diag_overall'].get('trades_per_year')}, max_flat={sm['diag_overall'].get('max_flat_gap_days')}d, WR={sm['diag_overall'].get('win_rate')}\n"
            f"  Dir: Long={sm['diag_dir'].get('long_trades')}/{sm['diag_dir'].get('long_pnl')}, Short={sm['diag_dir'].get('short_trades')}/{sm['diag_dir'].get('short_pnl')} | Top3_sh={sm['diag_tail'].get('top3_share_of_total_pnl')}\n"
            f"  Tags: {sm['failure_tags']} | {sm['diagnosis_summary']}\n",
            flush=True,
        )
        if sm["diag_counterfactual"] is not None:
            print("  Counterfactual:", sm["diag_counterfactual"], flush=True)
        print("  First 6 signals:", sm["sample_first_6_signals"], "\n", flush=True)

        st.log_research_trial(
            SYMBOL, tf, "Stage2_3_WT8_R1", cpath.stem,
            "WT8_MTM_DevOnly", "LS", "WT8_R1_INSPECTED",
            dev_sharpe=dm.get("daily_mtm_sharpe"),
            dev_calmar=dm.get("daily_mtm_calmar"),
            reason=f"Early={sm['early_realized_net_rmb']:.0f}({sm['early_closes']}tr); Dev_MTM={dm.get('net_pnl')} DD={dm.get('max_dd_pct')}% flat={sm['dev_eod_max_flat_days']}d; {','.join(sm['failure_tags'] or [])}",
        )

    # Dev Daily MTM correlation matrix
    if mtm_series:
        corr_df = pd.DataFrame(mtm_series).fillna(0.0).corr().round(4)
        print("=== Dev Daily MTM Correlation Matrix (2016-01 ~ 2025-03-07) ===", flush=True)
        print(corr_df.to_string(), flush=True)

        # Dual-core 1day portfolio preview in Dev
        df_m = pd.DataFrame(mtm_series).fillna(0.0)
        c1 = "1day_TSMOM(60)@LS"
        c2 = "1day_DONCHIAN_REV(10) + HIGHVOL(14,120)@LS"
        c3 = "1h_KDJ(21,5,5) + MA_TREND(120,480)@LS"
        for pname, cols in [("Dual_1day_Half", [c1, c2]), ("Tri_1day2+1h1_Third", [c1, c2, c3])]:
            if all(col in df_m.columns for col in cols):
                w = 1.0 / len(cols)
                p_pnl = df_m[cols].sum(axis=1).to_numpy(float) * w
                sd_p = float(np.std(p_pnl, ddof=1))
                sr_p = float(np.mean(p_pnl) / sd_p * np.sqrt(252.0)) if sd_p > 1e-12 else 0.0
                eq_p = INIT_CAP + np.cumsum(p_pnl)
                pk_p = np.maximum.accumulate(np.concatenate(([INIT_CAP], eq_p)))[1:]
                dd_p = float(np.max(pk_p - eq_p) / INIT_CAP)
                ann_r = float((eq_p[-1] - INIT_CAP) / INIT_CAP / (len(p_pnl) / 252.0))
                cal_p = ann_r / dd_p if dd_p > 1e-12 else 0.0
                print(f"Portfolio Dev ({pname}): net={eq_p[-1]-INIT_CAP:,.0f}, SR={sr_p:.4f}, Cal={cal_p:.4f}, MaxDD={dd_p*100:.2f}%", flush=True)

    (OUT / "wt8_r1_dev_diagnostics.json").write_text(json.dumps(all_summaries, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
