# -*- coding: utf-8 -*-
"""Stage 4 & 5: 冻结候选 Dev 多空归因/相关性检视 + 唯一一次封存 Holdout 验收 + 跨品种参考"""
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
SISTER = "焦炭主连"
COST_3BPS = 0.0003


def build_vol_regime(df: pd.DataFrame, tf: str) -> np.ndarray:
    natr = df["natr_14"].to_numpy(dtype=float)
    win = 60 if tf == "1day" else 120
    med = pd.Series(natr).rolling(win, min_periods=20).median().to_numpy(dtype=float)
    return np.isfinite(natr) & np.isfinite(med) & (natr >= med)


def get_frozen_positions(df: pd.DataFrame, tf: str) -> dict:
    if tf == "1day":
        ob_rev = STRATEGY_REGISTRY["OutsideBar_Rev"].generate_positions(df).astype(np.int8)
        dmi = STRATEGY_REGISTRY["DMI"].generate_positions(df).astype(np.int8)
        vr = build_vol_regime(df, "1day")
        dmi_vr = st.apply_gate_structure(dmi, vr, vr, mode="hard_and")
        return {
            "OutsideBar_Rev@LS": ob_rev,
            "OutsideBar_Rev@LongOnly": np.where(ob_rev > 0, 1, 0).astype(np.int8),
            "OutsideBar_Rev@ShortOnly": np.where(ob_rev < 0, -1, 0).astype(np.int8),
            "DMI@LS": dmi,
            "DMI@LongOnly": np.where(dmi > 0, 1, 0).astype(np.int8),
            "DMI@ShortOnly": np.where(dmi < 0, -1, 0).astype(np.int8),
            "DMI+VolRegime@LS": dmi_vr,
        }
    else:
        zs = STRATEGY_REGISTRY["ZScore_Fixed3"].generate_positions(df).astype(np.int8)
        zs_l = np.where(zs > 0, 1, 0).astype(np.int8)
        vr = build_vol_regime(df, "1h")
        return {
            "ZScore_Fixed3+VolRegime(hard)@LongOnly": st.apply_gate_structure(zs_l, vr, None, mode="hard_and"),
            "ZScore_Fixed3+VolRegime(state)@LongOnly": st.apply_gate_structure(zs_l, vr, None, mode="state_gate"),
            "ZScore_Fixed3(raw)@LongOnly": zs_l,
        }


def eval_seg(pos: np.ndarray, df: pd.DataFrame, s_idx: int, e_idx: int, ann: float, cost: float = COST_3BPS):
    dt_s = df["datetime"].astype(str).to_numpy()
    o = df["open"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)
    nw = 5 if ann < 400 else 8
    eq, tr, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s_idx, e_idx, ann, re_eng.INIT_CAPITAL, 1.0, cost, 0)
    stats = re_eng.calc_bar_trade_stats(eq, tr, ann, nw)
    eq0, _, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s_idx, e_idx, ann, re_eng.INIT_CAPITAL, 1.0, 0.0, 0)
    turn = float(np.sum(np.abs(np.diff(np.concatenate(([0], pos[s_idx : e_idx - 1])))) * o[s_idx + 1 : e_idx]))
    gross = float(eq0["bar_pnl"].sum()) if len(eq0) else 0.0
    be_bps = (gross / max(turn, 1e-9)) * 10000.0 if turn > 0 else 0.0
    return stats, eq, be_bps


def main():
    # 先清除旧 Stage4 记录确保幂等
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        old = pd.read_csv(tpath)
        old = old[~old["stage"].astype(str).str.contains("Stage4", case=False)]
        old.to_csv(tpath, index=False, encoding="utf-8-sig")

    summary_rows = []
    daily_pnls_dev = {}
    daily_pnls_hold = {}

    for sym in (SYM, SISTER):
        for tf in ("1day", "1h"):
            df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
            sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
            dev_end = int(sp["dev_end"])
            hold_start = int(sp["holdout_start"])
            ann = re_eng.estimate_train_ann_factor(df, dev_end, tf)
            pos_map = get_frozen_positions(df, tf)

            # 基准 Buy&Hold / Sell&Hold
            bh_dev, _, _ = eval_seg(np.ones(len(df), dtype=np.int8), df, 60, dev_end, ann, 0.0)
            bh_hold, _, _ = eval_seg(np.ones(len(df), dtype=np.int8), df, hold_start, len(df), ann, 0.0)

            for name, pos in pos_map.items():
                st_dev, eq_dev, be_dev = eval_seg(pos, df, 60, dev_end, ann, COST_3BPS)
                st_hold, eq_hold, be_hold = eval_seg(pos, df, hold_start, len(df), ann, COST_3BPS)

                # Dev 暴露对照 Beta vs Alpha
                mean_exp_d = float(np.mean(pos[60 : dev_end - 1]))
                exp_hold_d = st._eval_weighted_exposure_series(
                    np.full(len(df), mean_exp_d), df["open"].to_numpy(float), df["close"].to_numpy(float), 60, dev_end, ann
                )
                mean_exp_h = float(np.mean(pos[hold_start : len(df) - 1]))
                exp_hold_h = st._eval_weighted_exposure_series(
                    np.full(len(df), mean_exp_h), df["open"].to_numpy(float), df["close"].to_numpy(float), hold_start, len(df), ann
                )

                rec = {
                    "sym": sym, "tf": tf, "strategy": name,
                    "dev_sr3": round(float(st_dev["sharpe"]), 3),
                    "dev_cal3": round(float(st_dev["calmar"]), 3),
                    "dev_pnl3": round(float(st_dev["total_pnl"]), 1),
                    "dev_dd3_pct": round(float(st_dev["max_dd_pct"]) * 100, 2),
                    "dev_be_bps": round(be_dev, 2),
                    "dev_trades": int(st_dev["n_trades"]),
                    "dev_alpha_vs_exp": round(float(st_dev["total_pnl"]) - exp_hold_d["total_pnl"], 1),
                    "hold_sr3": round(float(st_hold["sharpe"]), 3),
                    "hold_cal3": round(float(st_hold["calmar"]), 3),
                    "hold_pnl3": round(float(st_hold["total_pnl"]), 1),
                    "hold_dd3_pct": round(float(st_hold["max_dd_pct"]) * 100, 2),
                    "hold_be_bps": round(be_hold, 2),
                    "hold_trades": int(st_hold["n_trades"]),
                    "hold_wr": round(float(st_hold["win_rate"]), 3),
                    "hold_bh_sr": round(float(bh_hold["sharpe"]), 3),
                    "hold_alpha_vs_exp": round(float(st_hold["total_pnl"]) - exp_hold_h["total_pnl"], 1),
                }
                summary_rows.append(rec)

                if sym == SYM and name in (
                    "OutsideBar_Rev@LS", "DMI@LS", "DMI+VolRegime@LS",
                    "ZScore_Fixed3+VolRegime(hard)@LongOnly", "ZScore_Fixed3+VolRegime(state)@LongOnly"
                ):
                    # 记录交易日日度 PnL 以供精确日度组合相关性与装配
                    for eq_seg, store in ((eq_dev, daily_pnls_dev), (eq_hold, daily_pnls_hold)):
                        tmp = eq_seg.copy()
                        tmp["tdate"] = re_eng.map_futures_trading_day(tmp["datetime"])
                        store[f"{tf}:{name}"] = tmp.groupby("tdate")["bar_pnl"].sum()

                    st.log_research_trial(
                        SYM, tf, "Stage4_Holdout_Once", name,
                        "VolRegime" if "VolRegime" in name else "none",
                        name.split("@")[-1],
                        "frozen_passed" if rec["hold_sr3"] > 0.25 else "frozen_failed_or_weak",
                        dev_sharpe=rec["dev_sr3"], dev_calmar=rec["dev_cal3"],
                        alpha_vs_exp_hold=rec["dev_alpha_vs_exp"],
                        reason=f"ONE_SHOT_HOLDOUT sr={rec['hold_sr3']} cal={rec['hold_cal3']} trades={rec['hold_trades']} be={rec['hold_be_bps']}bps",
                    )

    res_df = pd.DataFrame(summary_rows)
    res_df.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage4_frozen_holdout_results.csv", index=False, encoding="utf-8-sig")
    print("=== STAGE 4 FROZEN CANDIDATES (DEV vs ONE-SHOT HOLDOUT) ===")
    print(res_df.to_string(index=False))

    # 组合分析（以 Dev 对齐交易日估算相关性，再给出 Holdout 一次性组合表现）
    def summarize_portfolio(pnl_dict: dict, label: str):
        mat = pd.DataFrame(pnl_dict).fillna(0.0)
        corr = mat.corr().round(3)
        print(f"\n--- {label} Daily PnL Correlation ---")
        print(corr.to_string())
        combos = {
            "Dual_1day(OutsideBar_Rev+DMI)": ["1day:OutsideBar_Rev@LS", "1day:DMI@LS"],
            "Dual_1day_Filtered(OutsideBar_Rev+DMI_VR)": ["1day:OutsideBar_Rev@LS", "1day:DMI+VolRegime@LS"],
            "Triple(OB_Rev+DMI+1h_ZS_VR_hard)": ["1day:OutsideBar_Rev@LS", "1day:DMI@LS", "1h:ZScore_Fixed3+VolRegime(hard)@LongOnly"],
            "Triple(OB_Rev+DMI_VR+1h_ZS_VR_hard)": ["1day:OutsideBar_Rev@LS", "1day:DMI+VolRegime@LS", "1h:ZScore_Fixed3+VolRegime(hard)@LongOnly"],
        }
        print(f"\n--- {label} Portfolio Metrics (Equal 1-Lot per Engine on 50w base) ---")
        for cname, cols in combos.items():
            p = mat[cols].sum(axis=1)
            sd = float(p.std(ddof=1))
            sr = float((p.mean() / sd) * np.sqrt(252.0)) if sd > 1e-12 else 0.0
            eq = re_eng.INIT_CAPITAL + p.cumsum()
            pk = np.maximum.accumulate(np.concatenate(([re_eng.INIT_CAPITAL], eq.to_numpy())))[1:]
            dd = float(np.max(pk - eq.to_numpy()) / re_eng.INIT_CAPITAL)
            ann_ret = float((p.sum() / re_eng.INIT_CAPITAL) / max(len(p) / 252.0, 1e-6))
            cal = ann_ret / max(dd, 1e-9)
            print(f"{cname:42s} | days={len(p):4d} | net={p.sum():7.1f} | SR={sr:.3f} | Cal={cal:.3f} | MaxDD={dd*100:.2f}%")

    summarize_portfolio(daily_pnls_dev, "DEV (<=2025-03)")
    summarize_portfolio(daily_pnls_hold, "ONE-SHOT HOLDOUT (2025-03~2026-10)")


if __name__ == "__main__":
    main()
