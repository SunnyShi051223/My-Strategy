# -*- coding: utf-8 -*-
"""沪金主连 Round 2 WT8 信号明细诊断脚本 (Strictly reveal_holdout=False)."""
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
DEV_END = "2025-03-07"


def inspect_wt8_file(tf: str, csv_path: Path, daily_dev: pd.DataFrame, base_csv_path: Path = None):
    sig_df = st._parse_wt8_signal_rows(csv_path, end_date=DEV_END)
    if sig_df.empty:
        return {"tf": tf, "file": csv_path.name, "error": "EMPTY"}

    sig_df["trade_date"] = pd.DatetimeIndex(re_eng.map_futures_trading_day(sig_df["datetime"])).tz_localize(None)
    early_cutoff_dt = pd.Timestamp(EARLY_CUTOFF)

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
        dev_end_date=DEV_END,
        early_cutoff_date=EARLY_CUTOFF,
        multiplier=MULT,
        init_capital=INIT_CAP,
        reveal_holdout=False,
    )
    dev_mtm = era_res["eras"].get("dev_window", {})
    mtm_df = era_res["mtm_df"]
    dev_mtm_df = mtm_df[pd.to_datetime(mtm_df["trade_date"]) >= early_cutoff_dt].copy()

    diag = sd.diagnose_wt8_csv(
        csv_path,
        daily_dev,
        multiplier=MULT,
        init_capital=INIT_CAP,
        end_date=DEV_END,
        base_wt8_csv_path=base_csv_path,
    )

    dev_pos = dev_mtm_df["eod_pos"].to_numpy(int) if len(dev_mtm_df) else np.array([])
    dev_dates = pd.to_datetime(dev_mtm_df["trade_date"]).reset_index(drop=True) if len(dev_mtm_df) else pd.Series(dtype="datetime64[ns]")
    dev_flat_days = 0.0
    if len(dev_pos) > 1:
        flat = dev_pos == 0
        s = np.flatnonzero(flat & ~np.r_[False, flat[:-1]])
        e = np.flatnonzero(flat & ~np.r_[flat[1:], False])
        if len(s):
            dev_flat_days = max(((dev_dates.iloc[min(ee + 1, len(flat) - 1)] - dev_dates.iloc[ss]).days for ss, ee in zip(s, e)), default=0)

    sample_sigs = sig_df[["datetime", "signal", "price", "wt8_realized_pnl"]].head(6).to_dict(orient="records")
    summary = {
        "tf": tf,
        "file": csv_path.name,
        "first_sig": str(sig_df["datetime"].iloc[0]),
        "last_dev_sig": str(sig_df["datetime"].iloc[-1]),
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
        "diag_overall": diag.get("overall", {}),
        "diag_mfe_mae": diag.get("trade_path_mfe_mae", {}),
        "diag_tail": diag.get("tail_dependence", {}),
        "diag_dir": diag.get("direction_and_session", {}),
        "diag_regime": diag.get("regime_attribution"),
        "diag_counterfactual": diag.get("gate_counterfactual"),
        "failure_tags": diag.get("failure_tags"),
        "diagnosis_summary": diag.get("diagnosis_summary"),
        "sample_first_6_signals": [{k: str(v) for k, v in r.items()} for r in sample_sigs],
    }
    return summary, dev_mtm_df


def main():
    daily_1d = pd.read_csv(st.FEATURE_DIR / SYMBOL / "1day" / "ts_features.csv", nrows=2227)
    wt8_1d_dir = st.FEATURE_DIR / SYMBOL / "1day" / "wt8_test"
    wt8_1h_dir = st.FEATURE_DIR / SYMBOL / "1h" / "wt8_test"

    jobs = [
        ("1day", wt8_1d_dir / "TSMOM(60)@LS.csv", None),
        ("1day", wt8_1d_dir / "DONCHIAN_REV(10)@LS.csv", None),
        ("1day", wt8_1d_dir / "DONCHIAN_REV(10)_L_SHV(14,120)@LS.csv", wt8_1d_dir / "DONCHIAN_REV(10)@LS.csv"),
        ("1h", wt8_1h_dir / "KDJ(21,5,5) + MA_TREND(120,480)@LS.csv", None),
        ("1h", wt8_1h_dir / "SAR(4,2,20)@LS.csv", None),
        ("1h", wt8_1h_dir / "SAR(4,2,20) + MA_TREND(120,480)@LS.csv", wt8_1h_dir / "SAR(4,2,20)@LS.csv"),
    ]

    tpath = OUT / "research_trials.csv"
    if tpath.exists():
        tdf = pd.read_csv(tpath)
        tdf = tdf[tdf["stage"] != "Stage3_WT8_R2_Diag"]
        tdf.to_csv(tpath, index=False, encoding="utf-8-sig")

    all_summaries = []
    mtm_series = {}
    for tf, cpath, bpath in jobs:
        if not cpath.exists():
            print(f"MISSING: {cpath}", flush=True)
            continue
        res = inspect_wt8_file(tf, cpath, daily_1d, bpath)
        if isinstance(res, dict):
            print(res, flush=True)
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
            SYMBOL, tf, "Stage3_WT8_R2_Diag", cpath.stem,
            "WT8_MTM_DevOnly", "LS", "WT8_R2_INSPECTED",
            dev_sharpe=dm.get("daily_mtm_sharpe"),
            dev_calmar=dm.get("daily_mtm_calmar"),
            reason=f"Early={sm['early_realized_net_rmb']:.0f}({sm['early_closes']}tr); Dev_MTM={dm.get('net_pnl')} DD={dm.get('max_dd_pct')}% flat={sm['dev_eod_max_flat_days']}d max_gap={sm['diag_overall'].get('max_flat_gap_days')}d; {','.join(sm['failure_tags'] or [])}",
        )

    if mtm_series:
        df_m = pd.DataFrame(mtm_series).fillna(0.0)
        print("=== Dev Daily MTM Correlation Matrix (2016-01 ~ 2025-03-07) ===", flush=True)
        print(df_m.corr().round(4).to_string(), flush=True)
        c1 = "1day_TSMOM(60)@LS"
        c2 = "1day_DONCHIAN_REV(10)_L_SHV(14,120)@LS"
        c3 = "1h_KDJ(21,5,5) + MA_TREND(120,480)@LS"
        c4 = "1h_SAR(4,2,20) + MA_TREND(120,480)@LS"
        for pname, cols in [
            ("Dual_1day_Half", [c1, c2]),
            ("Tri_1d2+1hKDJ_Third", [c1, c2, c3]),
            ("Tri_1d2+1hSAR_Third", [c1, c2, c4]),
            ("Quad_All4_Quarter", [c1, c2, c3, c4]),
        ]:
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

    (OUT / "wt8_r2_dev_diagnostics.json").write_text(json.dumps(all_summaries, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
