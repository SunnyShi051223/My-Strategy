# -*- coding: utf-8 -*-
"""Stage 2 (Dev-Only) 焦煤主连基石策略诊断与试验登记 — 严格切片 [:dev_end]"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from strategy import STRATEGY_REGISTRY
import research_engine as re_eng
import sop_toolkit as st

SYM = "焦煤主连"
CANDIDATES = {
    "1day": ["ZScore_Fixed3", "Donchian_Filtered", "OutsideBar_Rev", "BOLL_Rev", "DMI"],
    "1h": ["ZScore_Fixed3", "BOLL_Rev", "OutsideBar_Rev", "DKX", "MACD"],
}


def apply_dir(pos: np.ndarray, dmode: str) -> np.ndarray:
    if dmode == "LS":
        return pos.astype(np.int8)
    if dmode == "LongOnly":
        return np.where(pos > 0, 1, 0).astype(np.int8)
    if dmode == "ShortOnly":
        return np.where(pos < 0, -1, 0).astype(np.int8)
    raise ValueError(dmode)


def eval_window(pos, dt_s, o, c, s_i, e_i, ann, cost):
    nw = 5 if ann < 400 else 8
    eq, tr, sm = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s_i, e_i, ann, re_eng.INIT_CAPITAL, 1.0, cost, 0)
    stats = re_eng.calc_bar_trade_stats(eq, tr, ann, nw)
    # 估算盈亏平衡单边费率 (bps)
    notional_turn = float(np.sum(np.abs(np.diff(np.concatenate(([0], pos[s_i : e_i - 1])))) * o[s_i + 1 : e_i]))
    gross_eq, _, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s_i, e_i, ann, re_eng.INIT_CAPITAL, 1.0, 0.0, 0)
    gross_pnl = float(gross_eq["bar_pnl"].sum()) if len(gross_eq) else 0.0
    be_bps = (gross_pnl / max(notional_turn, 1e-9)) * 10000.0 if notional_turn > 0 else 0.0
    return stats, be_bps


def main():
    # 若已有旧 trials，先重建干净的 Stage 2 起步台账（仅当前研究起跑点）
    trials_csv = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if trials_csv.exists():
        trials_csv.unlink()

    rows = []
    for tf, names in CANDIDATES.items():
        full_df = pd.read_csv(ROOT / "feature" / SYM / tf / "ts_features.csv")
        split = re_eng.compute_dev_holdout_split(len(full_df), tf, allow_short_history=True)
        dev_end = int(split["dev_end"])
        # 严格物理截断：后续代码完全无法触及 [dev_end:] Holdout 数据
        dev_df = full_df.iloc[:dev_end].copy().reset_index(drop=True)
        ann = re_eng.estimate_train_ann_factor(dev_df, dev_end, tf)
        dt_s = dev_df["datetime"].astype(str).to_numpy()
        o = dev_df["open"].to_numpy(dtype=float)
        c = dev_df["close"].to_numpy(dtype=float)
        s0 = 60
        mid = s0 + (dev_end - s0) // 2

        bh, _ = eval_window(np.ones(dev_end, dtype=np.int8), dt_s, o, c, s0, dev_end, ann, 0.0)
        sh, _ = eval_window(-np.ones(dev_end, dtype=np.int8), dt_s, o, c, s0, dev_end, ann, 0.0)
        print(f"\n=== {SYM} {tf} Dev [{s0}:{dev_end}] end={dev_df['datetime'].iloc[-1]} ann={ann:.1f} | BH_SR={bh['sharpe']:.3f} SH_SR={sh['sharpe']:.3f} ===")

        for bname in names:
            strat = STRATEGY_REGISTRY[bname]
            raw_pos = strat.generate_positions(dev_df, strat.default_params)
            best_dm, best_sr_3 = None, -99.0
            for dm in ("LS", "LongOnly", "ShortOnly"):
                p = apply_dir(raw_pos, dm)
                st0, be_bps = eval_window(p, dt_s, o, c, s0, dev_end, ann, 0.0)
                st3, _ = eval_window(p, dt_s, o, c, s0, dev_end, ann, 0.0003)
                sth1, _ = eval_window(p, dt_s, o, c, s0, mid, ann, 0.0003)
                sth2, _ = eval_window(p, dt_s, o, c, mid, dev_end, ann, 0.0003)
                mean_exp = float(np.mean(p[s0 : dev_end - 1]))
                exp_hold = st._eval_weighted_exposure_series(np.full(dev_end, mean_exp), o, c, s0, dev_end, ann)
                alpha_pnl = float(st0["total_pnl"]) - exp_hold["total_pnl"]
                sr3 = float(st3["sharpe"]) if np.isfinite(st3["sharpe"]) else -9.9
                if sr3 > best_sr_3:
                    best_sr_3, best_dm = sr3, dm
                rows.append({
                    "tf": tf, "base": bname, "dir": dm,
                    "sr_0bps": round(float(st0["sharpe"]), 3),
                    "sr_3bps": round(float(st3["sharpe"]), 3),
                    "calmar_3bps": round(float(st3["calmar"]), 3),
                    "pnl_3bps": round(float(st3["total_pnl"]), 1),
                    "dd_3bps_pct": round(float(st3["max_dd_pct"]) * 100, 2),
                    "be_bps": round(be_bps, 2),
                    "trades": int(st3["n_trades"]),
                    "win_rate": round(float(st3["win_rate"]), 3),
                    "sr3_h1": round(float(sth1["sharpe"]), 3),
                    "sr3_h2": round(float(sth2["sharpe"]), 3),
                    "alpha0_vs_exphold": round(alpha_pnl, 1),
                })
            # 按预算每个基石记录 1 条代表试验进入 research_trials.csv
            sub = [r for r in rows if r["tf"] == tf and r["base"] == bname and r["dir"] == best_dm][0]
            status = "kept_for_stage3" if (sub["sr_3bps"] > 0.35 and sub["be_bps"] >= 8.0 and sub["alpha0_vs_exphold"] > 0) else "rejected_stage2"
            st.log_research_trial(
                SYM, tf, "Stage2_Base", bname, "none", best_dm, status,
                dev_sharpe=sub["sr_3bps"], dev_calmar=sub["calmar_3bps"],
                alpha_vs_exp_hold=sub["alpha0_vs_exphold"],
                reason=f"be={sub['be_bps']}bps, H1={sub['sr3_h1']}, H2={sub['sr3_h2']}",
            )

    res_df = pd.DataFrame(rows)
    out_csv = st.SOP_WORKSPACE_DIR / SYM / "stage2_dev_screening.csv"
    res_df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(res_df.to_string(index=False))
    print("\nBudget 1day:", st.check_research_budget(SYM, "1day"))
    print("Budget 1h:", st.check_research_budget(SYM, "1h"))


if __name__ == "__main__":
    main()
