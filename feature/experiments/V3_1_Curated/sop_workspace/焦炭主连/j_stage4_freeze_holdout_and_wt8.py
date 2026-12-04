# -*- coding: utf-8 -*-
"""焦炭主连 (DCE.j) Stage 4 冻结后唯一一次 Blind Holdout 终审 + 组合相关性"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from strategy import STRATEGY_REGISTRY, custom_primitives as cp
import research_engine as re_eng
import sop_toolkit as st
import strategy_diagnostics as sd

SYM = "焦炭主连"
SISTERS = ("焦煤主连", "铁矿主连")
COST_3BPS = 0.0003


def dir_mask(pos: np.ndarray, dm: str) -> np.ndarray:
    if dm == "LS":
        return pos.astype(np.int8)
    if dm == "LongOnly":
        return np.where(pos > 0, 1, 0).astype(np.int8)
    return np.where(pos < 0, -1, 0).astype(np.int8)


def get_frozen(df: pd.DataFrame, tf: str) -> dict:
    if tf == "1day":
        oib_l = dir_mask(cp.oi_vol_breakout_signal(df, n=20, k_vol=1.2, oi_lb=1), "LongOnly")
        don_l = dir_mask(STRATEGY_REGISTRY["Donchian_Filtered"].generate_positions(df, {"n": 20}), "LongOnly")
        ts10 = cp.tsmom_signal(df, n=10)
        return {
            "Prim_OIVolBO(20,1.2)+TimeExit(10)@LongOnly": cp.compose_custom_strategy(df, oib_l, "time_decay", {"hold_bars": 10}),
            "Prim_OIVolBO(20,1.2)+Chandelier(14,2.5)@LongOnly": cp.compose_custom_strategy(df, oib_l, "chandelier", {"atr_n": 14, "atr_mult": 2.5}),
            "Base_Donchian(20)+TimeExit(10)@LongOnly": cp.compose_custom_strategy(df, don_l, "time_decay", {"hold_bars": 10}),
            "Base_Donchian(20)(raw_ref)@LongOnly": don_l,
            "Prim_TSMOM(10)+Chandelier(14,3.0)@LS": cp.compose_custom_strategy(df, ts10, "chandelier", {"atr_n": 14, "atr_mult": 3.0}),
        }
    else:
        dkx20 = STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 20, "m": 10})
        return {
            "Base_DKX(20,10)+Chandelier(14,3.5)@LS": cp.compose_custom_strategy(df, dkx20, "chandelier", {"atr_n": 14, "atr_mult": 3.5}),
            "Base_DKX(20,10)(raw_ref)@LS": dkx20,
            "Prim_GapCont(1.5s,h10)@LS": cp.gap_signal(df, k_sigma=1.5, n_vol=60, hold_bars=10, mode="cont"),
            "Prim_TSMOM(20)@LS": cp.tsmom_signal(df, n=20),
        }


def main():
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        old = pd.read_csv(tpath)
        old = old[~old["stage"].astype(str).str.contains("Stage4", case=False)]
        old.to_csv(tpath, index=False, encoding="utf-8-sig")

    rows = []
    daily_dev, daily_hold = {}, {}
    for sym in (SYM, *SISTERS):
        for tf in ("1day", "1h"):
            df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
            sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
            de = int(sp["dev_end"])
            hs = int(sp["holdout_start"])
            ann = re_eng.estimate_train_ann_factor(df, de, tf)
            dt_s = df["datetime"].astype(str).to_numpy()
            o, c = df["open"].to_numpy(float), df["close"].to_numpy(float)

            bh_h = sd.diagnose_python_strategy(np.ones(len(df), dtype=np.int8), df, hs, len(df), ann, tf, cost_per_side=0.0)
            for name, pos in get_frozen(df, tf).items():
                dg_d = sd.diagnose_python_strategy(pos, df, 80, de, ann, tf, cost_per_side=COST_3BPS)
                dg_h = sd.diagnose_python_strategy(pos, df, hs, len(df), ann, tf, cost_per_side=COST_3BPS)
                mean_exp_h = float(np.mean(pos[hs : len(df) - 1]))
                exp_h = st._eval_weighted_exposure_series(np.full(len(df), mean_exp_h), o, c, hs, len(df), ann)
                alpha_h = (dg_h["overall"]["total_pnl"] or 0.0) - exp_h["total_pnl"]

                rows.append({
                    "sym": sym, "tf": tf, "strategy": name,
                    "dev_sr3": dg_d["overall"]["sharpe"], "dev_dd%": dg_d["overall"]["max_dd_pct"],
                    "hold_sr3": dg_h["overall"]["sharpe"], "hold_cal3": dg_h["overall"]["calmar"],
                    "hold_pnl3": dg_h["overall"]["total_pnl"], "hold_dd%": dg_h["overall"]["max_dd_pct"],
                    "hold_tr": dg_h["overall"]["n_trades"], "hold_wr": dg_h["overall"]["win_rate"],
                    "hold_alpha_exp": round(alpha_h, 1), "hold_bh_sr": bh_h["overall"]["sharpe"],
                })
                if sym == SYM and "raw_ref" not in name:
                    for seg_s, seg_e, store in ((80, de, daily_dev), (hs, len(df), daily_hold)):
                        eq, _, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, seg_s, seg_e, ann, re_eng.INIT_CAPITAL, 1.0, COST_3BPS, 0)
                        eq["td"] = re_eng.map_futures_trading_day(eq["datetime"])
                        store[f"{tf}:{name}"] = eq.groupby("td")["bar_pnl"].sum()
                    hsr = dg_h["overall"]["sharpe"] or -9.0
                    st.log_research_trial(
                        SYM, tf, "Stage4_Holdout_Once", name, "Primitive_Exit", name.split("@")[-1],
                        "holdout_pass" if hsr > 0.25 else "holdout_weak_or_fail",
                        dev_sharpe=dg_d["overall"]["sharpe"], alpha_vs_exp_hold=round(alpha_h, 1),
                        reason=f"ONE_SHOT_HOLDOUT sr={hsr} cal={dg_h['overall']['calmar']} tr={dg_h['overall']['n_trades']} alpha_exp={round(alpha_h,1)}",
                    )

    out_df = pd.DataFrame(rows)
    out_df.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage4_frozen_holdout_results.csv", index=False, encoding="utf-8-sig")
    print(out_df.to_string(index=False))

    def show_port(pdict: dict, lbl: str):
        mat = pd.DataFrame(pdict).fillna(0.0)
        print(f"\n--- {lbl} Correlation ---")
        print(mat.corr().round(3).to_string())
        combos = {
            "Dual_1day(OIB_Time+TSMOM10_Ch)": ["1day:Prim_OIVolBO(20,1.2)+TimeExit(10)@LongOnly", "1day:Prim_TSMOM(10)+Chandelier(14,3.0)@LS"],
            "Tri_CrossTF(OIB_Time+DKX_Ch+GapCont)": ["1day:Prim_OIVolBO(20,1.2)+TimeExit(10)@LongOnly", "1h:Base_DKX(20,10)+Chandelier(14,3.5)@LS", "1h:Prim_GapCont(1.5s,h10)@LS"],
            "Quad_All(OIB_Time+TS10_Ch+DKX_Ch+Gap)": ["1day:Prim_OIVolBO(20,1.2)+TimeExit(10)@LongOnly", "1day:Prim_TSMOM(10)+Chandelier(14,3.0)@LS", "1h:Base_DKX(20,10)+Chandelier(14,3.5)@LS", "1h:Prim_GapCont(1.5s,h10)@LS"],
        }
        print(f"--- {lbl} Portfolio (Equal 1-Lot per Engine / 50w) ---")
        for cn, cols in combos.items():
            s = mat[cols].sum(axis=1)
            sr = float((s.mean() / s.std(ddof=1)) * np.sqrt(252.0))
            eq = re_eng.INIT_CAPITAL + s.cumsum().to_numpy()
            pk = np.maximum.accumulate(np.concatenate(([re_eng.INIT_CAPITAL], eq)))[1:]
            dd = float(np.max(pk - eq) / re_eng.INIT_CAPITAL)
            cal = float((s.sum() / re_eng.INIT_CAPITAL) / (len(s) / 252.0) / max(dd, 1e-9))
            print(f"{cn:40s} | days={len(s)} net={s.sum():7.1f} | SR={sr:.3f} | Cal={cal:.3f} | DD={dd*100:.2f}%")

    show_port(daily_dev, "DEV")
    show_port(daily_hold, "ONE-SHOT HOLDOUT")


if __name__ == "__main__":
    main()
