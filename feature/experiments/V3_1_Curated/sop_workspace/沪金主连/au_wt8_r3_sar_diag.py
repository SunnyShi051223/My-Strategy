# -*- coding: utf-8 -*-
"""沪金主连 Round 3 1h SAR WT8 信号诊断 (Strictly reveal_holdout=False)."""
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


def main():
    daily_1d = pd.read_csv(st.FEATURE_DIR / SYMBOL / "1day" / "ts_features.csv", nrows=2227)
    wt8_1h_dir = st.FEATURE_DIR / SYMBOL / "1h" / "wt8_test"

    sar_base = wt8_1h_dir / "SAR(4,0.02,0.20)_R3@LS.csv"
    sar_ma = wt8_1h_dir / "SAR(4,0.02,0.20) + MA_TREND(120,480)_R3@LS.csv"

    tpath = OUT / "research_trials.csv"
    if tpath.exists():
        tdf = pd.read_csv(tpath)
        tdf = tdf[tdf["stage"] != "Stage3_WT8_R3_Diag"]
        tdf.to_csv(tpath, index=False, encoding="utf-8-sig")

    for cpath, bpath in [(sar_base, None), (sar_ma, sar_base)]:
        sig_df = st._parse_wt8_signal_rows(cpath, end_date=DEV_END)
        sig_df["trade_date"] = pd.DatetimeIndex(re_eng.map_futures_trading_day(sig_df["datetime"])).tz_localize(None)
        early_dt = pd.Timestamp(EARLY_CUTOFF)
        e_s = sig_df[sig_df["trade_date"] < early_dt]
        d_s = sig_df[sig_df["trade_date"] >= early_dt]

        era_res = st.evaluate_wt8_csv_by_eras(
            cpath, daily_1d, dev_end_date=DEV_END, early_cutoff_date=EARLY_CUTOFF,
            multiplier=MULT, init_capital=INIT_CAP, reveal_holdout=False,
        )
        dm = era_res["eras"].get("dev_window", {})
        diag = sd.diagnose_wt8_csv(cpath, daily_1d, multiplier=MULT, init_capital=INIT_CAP, end_date=DEV_END, base_wt8_csv_path=bpath)

        dev_mtm_df = era_res["mtm_df"][pd.to_datetime(era_res["mtm_df"]["trade_date"]) >= early_dt].copy()
        dev_pos = dev_mtm_df["eod_pos"].to_numpy(int)
        dev_dates = pd.to_datetime(dev_mtm_df["trade_date"]).reset_index(drop=True)
        flat = dev_pos == 0
        s = np.flatnonzero(flat & ~np.r_[False, flat[:-1]])
        e = np.flatnonzero(flat & ~np.r_[flat[1:], False])
        flat_d = max(((dev_dates.iloc[min(ee + 1, len(flat) - 1)] - dev_dates.iloc[ss]).days for ss, ee in zip(s, e)), default=0)

        e_net = float(e_s["wt8_realized_pnl"].dropna().sum() - e_s["fee"].sum())
        e_cl = int(e_s["wt8_realized_pnl"].notna().sum())
        ov = diag["overall"]
        dr = diag["direction_and_session"]
        tl = diag["tail_dependence"]
        print(
            f"[1h] {cpath.name}\n"
            f"  Early(<2016): closes={e_cl}, net={e_net:,.0f}, fee={e_s['fee'].sum():,.0f}\n"
            f"  Dev(2016~25.03): closes={d_s['wt8_realized_pnl'].notna().sum()}, MTM_net={dm.get('net_pnl')}, MTM_SR={dm.get('daily_mtm_sharpe')}, Cal={dm.get('daily_mtm_calmar')}, MaxDD={dm.get('max_dd_pct')}%, flat_d={flat_d}\n"
            f"  Overall: trades={ov.get('n_trades')}, tpy={ov.get('trades_per_year')}, max_flat={ov.get('max_flat_gap_days')}d, WR={ov.get('win_rate')}\n"
            f"  Dir: Long={dr.get('long_trades')}/{dr.get('long_pnl')}, Short={dr.get('short_trades')}/{dr.get('short_pnl')} | Top3_sh={tl.get('top3_share_of_total_pnl')}\n"
            f"  Tags: {diag['failure_tags']} | {diag['diagnosis_summary']}",
            flush=True,
        )
        if diag.get("gate_counterfactual"):
            print("  Counterfactual:", diag["gate_counterfactual"], flush=True)
        print("  First 6 signals:", sig_df[["datetime", "signal", "price", "wt8_realized_pnl"]].head(6).to_dict(orient="records"), "\n", flush=True)

        st.log_research_trial(
            SYMBOL, "1h", "Stage3_WT8_R3_Diag", cpath.stem,
            "WT8_MTM_DevOnly", "LS", "WT8_R3_INSPECTED",
            dev_sharpe=dm.get("daily_mtm_sharpe"),
            dev_calmar=dm.get("daily_mtm_calmar"),
            reason=f"Early={e_net:.0f}({e_cl}tr); Dev_MTM={dm.get('net_pnl')} DD={dm.get('max_dd_pct')}% flat={flat_d}d; {','.join(diag['failure_tags'])}",
        )


if __name__ == "__main__":
    main()
