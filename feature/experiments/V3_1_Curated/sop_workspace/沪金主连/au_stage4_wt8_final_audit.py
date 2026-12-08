# -*- coding: utf-8 -*-
"""沪金主连 Stage 4 冻结后唯一一次 Blind Holdout 终审与 Stage 5 整数手数实盘装配评估."""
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
HOLDOUT_START = "2025-03-17"


def summarize_pnl_series(pnls: np.ndarray, cap: float = INIT_CAP) -> dict:
    if len(pnls) < 2:
        return {"n_days": int(len(pnls)), "net_pnl": 0.0, "sharpe": None, "calmar": None, "max_dd_pct": 0.0}
    sd_p = float(np.std(pnls, ddof=1))
    sr = float(np.mean(pnls) / sd_p * np.sqrt(252.0)) if sd_p > 1e-12 else 0.0
    eq = cap + np.cumsum(pnls)
    pk = np.maximum.accumulate(np.concatenate(([cap], eq)))[1:]
    dd_rmb = float(np.max(pk - eq))
    dd_pct = dd_rmb / cap
    ann_ret = float((eq[-1] - cap) / cap / max(len(pnls) / 252.0, 1.0 / 252.0))
    cal = float(ann_ret / dd_pct) if dd_pct > 1e-12 else None
    return {
        "n_days": int(len(pnls)),
        "net_pnl": round(float(eq[-1] - cap), 1),
        "ann_ret_pct": round(ann_ret * 100.0, 2),
        "sharpe": round(sr, 4),
        "calmar": round(cal, 4) if cal is not None and np.isfinite(cal) else None,
        "max_dd_rmb": round(dd_rmb, 1),
        "max_dd_pct": round(dd_pct * 100.0, 2),
    }


def main():
    daily_full = pd.read_csv(st.FEATURE_DIR / SYMBOL / "1day" / "ts_features.csv")
    daily_full["trade_date"] = pd.to_datetime(daily_full["datetime"]).dt.tz_localize(None).dt.normalize()
    eval_end = daily_full["trade_date"].max().strftime("%Y-%m-%d")

    wt8_1d = st.FEATURE_DIR / SYMBOL / "1day" / "wt8_test"
    wt8_1h = st.FEATURE_DIR / SYMBOL / "1h" / "wt8_test"

    frozen = [
        ("1day", "TSMOM(60)@LS", wt8_1d / "TSMOM(60)@LS.csv"),
        ("1day", "DONCHIAN_REV(10)_L_SHV(14,120)@LS", wt8_1d / "DONCHIAN_REV(10)_L_SHV(14,120)@LS.csv"),
        ("1day", "DONCHIAN_REV(10)@LS", wt8_1d / "DONCHIAN_REV(10)@LS.csv"),
        ("1h", "SAR(4,0.02,0.20)_R3@LS", wt8_1h / "SAR(4,0.02,0.20)_R3@LS.csv"),
        ("1h", "KDJ(21,5,5)+MA_TREND(120,480)@LS", wt8_1h / "KDJ(21,5,5) + MA_TREND(120,480)@LS.csv"),
    ]

    # Buy & Hold daily MTM benchmark over Dev and Holdout
    bh_sub = daily_full[daily_full["trade_date"] >= pd.Timestamp(EARLY_CUTOFF)].copy().reset_index(drop=True)
    bh_close = bh_sub["close"].to_numpy(float)
    bh_pnl = np.concatenate(([0.0], np.diff(bh_close) * MULT))
    bh_dates = bh_sub["trade_date"]
    bh_dev = summarize_pnl_series(bh_pnl[bh_dates <= pd.Timestamp(DEV_END)])
    bh_hold = summarize_pnl_series(bh_pnl[bh_dates >= pd.Timestamp(HOLDOUT_START)])
    print(f"Benchmark Buy&Hold (1 lot=1000g): Dev={bh_dev} | Holdout={bh_hold}\n", flush=True)

    rows = []
    mtm_dev_ho = {}  # Daily MTM from 2016-01-05 to eval_end
    pos_series = {}

    for tf, cname, cpath in frozen:
        era = st.evaluate_wt8_csv_by_eras(
            cpath, daily_full, dev_end_date=DEV_END, early_cutoff_date=EARLY_CUTOFF,
            multiplier=MULT, init_capital=INIT_CAP, reveal_holdout=True,
            holdout_start_date=HOLDOUT_START, evaluation_end_date=eval_end,
        )
        eras = era["eras"]
        mtm = era["mtm_df"].copy()
        mtm["td"] = pd.to_datetime(mtm["trade_date"])

        # Raw WT8 signals across full period for leg attribution & realized early/holdout
        sig_all = st._parse_wt8_signal_rows(cpath, end_date=eval_end)
        sig_all["td"] = pd.DatetimeIndex(re_eng.map_futures_trading_day(sig_all["datetime"])).tz_localize(None)
        e_s = sig_all[sig_all["td"] < pd.Timestamp(EARLY_CUTOFF)]
        h_s = sig_all[sig_all["td"] >= pd.Timestamp(HOLDOUT_START)]
        e_net = float(e_s["wt8_realized_pnl"].dropna().sum() - e_s["fee"].sum())

        diag_full = sd.diagnose_wt8_csv(cpath, daily_full, multiplier=MULT, init_capital=INIT_CAP, end_date=eval_end)
        # Holdout-only trade leg attribution using WT8 trade rows inside Holdout
        diag_ho_slice = sd.diagnose_wt8_csv(cpath, daily_full, multiplier=MULT, init_capital=INIT_CAP, end_date=eval_end)

        # Compute Holdout realized long/short directly from Holdout signals
        # Track position sequentially over sig_all to attribute Holdout closes cleanly
        cur_p = 0
        ho_long_pnl, ho_short_pnl, ho_long_n, ho_short_n = 0.0, 0.0, 0, 0
        for _, r in sig_all.iterrows():
            new_p = st._target_pos_after_wt8_signal(cur_p, r["signal"])
            rp = r["wt8_realized_pnl"]
            if cur_p != 0 and new_p != cur_p and np.isfinite(rp) and r["td"] >= pd.Timestamp(HOLDOUT_START):
                net_tr = float(rp) - float(r["fee"])
                if cur_p > 0:
                    ho_long_pnl += net_tr
                    ho_long_n += 1
                else:
                    ho_short_pnl += net_tr
                    ho_short_n += 1
            cur_p = new_p

        dev_w = eras.get("dev_window", {})
        ho_w = eras.get("holdout_once", {})

        # Exposure-matched Hold in Holdout
        mtm_ho = mtm[mtm["td"] >= pd.Timestamp(HOLDOUT_START)]
        mean_exp_ho = float(mtm_ho["eod_pos"].mean()) if len(mtm_ho) else 0.0
        exp_ho_pnl = round(mean_exp_ho * bh_hold["net_pnl"], 1)
        alpha_ho = round((ho_w.get("net_pnl") or 0.0) - exp_ho_pnl, 1)

        # True 2016~eval_end continuous daily MTM (excluding Early where daily_ohlc is absent)
        mtm_cont = mtm[mtm["td"] >= pd.Timestamp(EARLY_CUTOFF)].set_index("trade_date")
        cont_sum = summarize_pnl_series(mtm_cont["daily_mtm_pnl"].to_numpy(float))
        mtm_dev_ho[f"{tf}_{cname}"] = mtm_cont["daily_mtm_pnl"]
        pos_series[f"{tf}_{cname}"] = mtm_cont["eod_pos"]

        ho_sr = ho_w.get("daily_mtm_sharpe")
        ho_net = ho_w.get("net_pnl")
        verdict = "FINAL_PASS" if (ho_net or 0) > 0 and (dev_w.get("daily_mtm_sharpe") or 0) >= 0.30 else ("HOLD_WEAK" if (ho_net or 0) > -20000 and alpha_ho > 0 else "NO_GO")

        rec = {
            "tf": tf,
            "strategy": cname,
            "early_realized_08_15": round(e_net, 1),
            "early_closes": int(e_s["wt8_realized_pnl"].notna().sum()),
            "dev_mtm_net": dev_w.get("net_pnl"),
            "dev_mtm_sr": dev_w.get("daily_mtm_sharpe"),
            "dev_mtm_cal": dev_w.get("daily_mtm_calmar"),
            "dev_dd_pct": dev_w.get("max_dd_pct"),
            "ho_mtm_net": ho_net,
            "ho_mtm_sr": ho_sr,
            "ho_mtm_cal": ho_w.get("daily_mtm_calmar"),
            "ho_dd_pct": ho_w.get("max_dd_pct"),
            "ho_closes": int(h_s["wt8_realized_pnl"].notna().sum()),
            "ho_long_n_pnl": f"{ho_long_n}/{ho_long_pnl:,.0f}",
            "ho_short_n_pnl": f"{ho_short_n}/{ho_short_pnl:,.0f}",
            "ho_exp_mean": round(mean_exp_ho, 3),
            "ho_alpha_vs_exphold": alpha_ho,
            "cont_11y_net": cont_sum["net_pnl"],
            "cont_11y_sr": cont_sum["sharpe"],
            "cont_11y_cal": cont_sum["calmar"],
            "cont_11y_dd_pct": cont_sum["max_dd_pct"],
            "full_tpy": diag_full["overall"].get("trades_per_year"),
            "full_tags": "|".join(diag_full["failure_tags"]),
            "verdict": verdict,
        }
        rows.append(rec)
        print(
            f"[{tf}] {cname} -> {verdict}\n"
            f"  Early(08-15): {e_net:,.0f} ({rec['early_closes']}tr) | Dev(16-25.03): net={dev_w.get('net_pnl'):,.0f}, SR={dev_w.get('daily_mtm_sharpe')}, DD={dev_w.get('max_dd_pct')}%\n"
            f"  Holdout(25.03~{eval_end}): net={ho_net:,.0f}, SR={ho_sr}, Cal={ho_w.get('daily_mtm_calmar')}, DD={ho_w.get('max_dd_pct')}% | L={rec['ho_long_n_pnl']} S={rec['ho_short_n_pnl']} | Alpha_vs_ExpHold={alpha_ho:,.0f}\n"
            f"  Cont 11Y(16~26): net={cont_sum['net_pnl']:,.0f}, SR={cont_sum['sharpe']}, Cal={cont_sum['calmar']}, DD={cont_sum['max_dd_pct']}% | tpy={rec['full_tpy']} | {rec['full_tags']}\n",
            flush=True,
        )

        st.log_research_trial(
            SYMBOL, tf, "Stage4_Holdout_Once", cname, "WT8_Frozen", "LS", verdict,
            dev_sharpe=ho_sr, dev_calmar=ho_w.get("daily_mtm_calmar"),
            alpha_vs_exp_hold=alpha_ho,
            reason=f"Dev_SR={dev_w.get('daily_mtm_sharpe')} -> Holdout_net={ho_net} Holdout_SR={ho_sr} DD={ho_w.get('max_dd_pct')}% | Cont11Y_SR={cont_sum['sharpe']} | L={rec['ho_long_n_pnl']} S={rec['ho_short_n_pnl']}",
        )

    pd.DataFrame(rows).to_csv(OUT / "stage4_frozen_holdout_results.csv", index=False, encoding="utf-8-sig")

    # Stage 5 Portfolio Assembly & Cross-Era Correlations (16~26 continuous daily MTM)
    df_p = pd.DataFrame(mtm_dev_ho).fillna(0.0)
    df_pos = pd.DataFrame(pos_series).fillna(0)
    idx_dt = pd.to_datetime(df_p.index)
    m_dev = idx_dt <= pd.Timestamp(DEV_END)
    m_ho = idx_dt >= pd.Timestamp(HOLDOUT_START)

    print("=== Correlation Matrix (Dev vs Holdout) ===", flush=True)
    print("Dev Corr:\n", df_p[m_dev].corr().round(4).to_string(), flush=True)
    print("Holdout Corr:\n", df_p[m_ho].corr().round(4).to_string(), flush=True)

    # Integer-lot real-account portfolio evaluations (50w vs 100w vs 150w)
    # Current AU price ~650-900+ RMB/g -> 1 lot notional ~700k-900k RMB, 12% margin ~85k-110k/lot!
    k_ts = "1day_TSMOM(60)@LS"
    k_dr = "1day_DONCHIAN_REV(10)_L_SHV(14,120)@LS"
    k_sar = "1h_SAR(4,0.02,0.20)_R3@LS"
    k_kdj = "1h_KDJ(21,5,5)+MA_TREND(120,480)@LS"

    port_defs = [
        ("Plan_A_Dual1h_1+1_100w", [k_sar, k_kdj], 1_000_000.0),
        ("Plan_B_TriCore_SAR+TS60+DR_100w", [k_sar, k_ts, k_dr], 1_000_000.0),
        ("Plan_C_QuadCore_All4_100w", [k_sar, k_kdj, k_ts, k_dr], 1_000_000.0),
        ("Plan_C_QuadCore_All4_150w", [k_sar, k_kdj, k_ts, k_dr], 1_500_000.0),
    ]
    print("\n=== Stage 5 Integer-Lot Portfolios (1 lot each, continuous 2016~2026) ===", flush=True)
    port_rows = []
    for pname, cols, cap in port_defs:
        tot_pnl = df_p[cols].sum(axis=1).to_numpy(float)
        net_pos = df_pos[cols].sum(axis=1).to_numpy(int)
        s_dev = summarize_pnl_series(tot_pnl[m_dev], cap)
        s_ho = summarize_pnl_series(tot_pnl[m_ho], cap)
        s_all = summarize_pnl_series(tot_pnl, cap)
        max_abs_lots = int(np.max(np.abs(net_pos)))
        avg_abs_lots = round(float(np.mean(np.abs(net_pos))), 2)
        print(
            f"{pname} (Cap={cap:,.0f}, MaxNetLots={max_abs_lots}, AvgAbsNetLots={avg_abs_lots}):\n"
            f"  Dev: net={s_dev['net_pnl']:,.0f}, SR={s_dev['sharpe']}, DD={s_dev['max_dd_pct']}%\n"
            f"  Holdout: net={s_ho['net_pnl']:,.0f}, SR={s_ho['sharpe']}, DD={s_ho['max_dd_pct']}%\n"
            f"  11Y Full: net={s_all['net_pnl']:,.0f}, SR={s_all['sharpe']}, Cal={s_all['calmar']}, DD={s_all['max_dd_pct']}%",
            flush=True,
        )
        port_rows.append({
            "portfolio": pname, "capital": cap, "max_net_lots": max_abs_lots, "avg_abs_net_lots": avg_abs_lots,
            "dev_net": s_dev["net_pnl"], "dev_sr": s_dev["sharpe"], "dev_dd_pct": s_dev["max_dd_pct"],
            "ho_net": s_ho["net_pnl"], "ho_sr": s_ho["sharpe"], "ho_dd_pct": s_ho["max_dd_pct"],
            "full_11y_net": s_all["net_pnl"], "full_11y_sr": s_all["sharpe"], "full_11y_cal": s_all["calmar"], "full_11y_dd_pct": s_all["max_dd_pct"],
        })
    pd.DataFrame(port_rows).to_csv(OUT / "stage5_portfolio_assembly.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
