# -*- coding: utf-8 -*-
"""烧碱主连 (CZCE.SH) Stage 4 冻结后唯一一次 Holdout 盲测验收 + 双周期 WT8 麦语言导出"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from strategy import STRATEGY_REGISTRY
import research_engine as re_eng
import sop_toolkit as st
import strategy_diagnostics as sd

SYM = "烧碱主连"
SISTER = "纯碱主连"
COST_3BPS = 0.0003


def make_frozen_positions(df: pd.DataFrame, tf: str) -> dict:
    regs = sd.build_causal_regime_labels(df, tf)
    if tf == "1day":
        don_rev = STRATEGY_REGISTRY["Donchian_Filtered_Rev"].generate_positions(df, {"n": 40}).astype(np.int8)
        hv = np.isin(regs, ["HighVol_HighER", "HighVol_LowER"])
        return {
            "Donchian_Rev(40)@LS": don_rev,
            "Donchian_Rev(40)+HighVol_Gate@LS": st.apply_gate_structure(don_rev, hv, hv, mode="state_gate"),
            "Donchian_Rev(40)@LongOnly": np.where(don_rev > 0, 1, 0).astype(np.int8),
            "Donchian_Rev(40)@ShortOnly": np.where(don_rev < 0, -1, 0).astype(np.int8),
        }
    else:
        dkx = STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 40, "m": 10}).astype(np.int8)
        obv = STRATEGY_REGISTRY["OBV"].generate_positions(df, {"n": 60}).astype(np.int8)
        ma = STRATEGY_REGISTRY["MA_Cross"].generate_positions(df, {"n1": 20, "n2": 60}).astype(np.int8)
        zs = STRATEGY_REGISTRY["ZScore_Fixed3"].generate_positions(df, {"w": 10, "z_entry": 2.0, "hold_bars": 3}).astype(np.int8)
        zs_l = np.where(zs > 0, 1, 0).astype(np.int8)
        hv_le = regs == "HighVol_LowER"
        return {
            "DKX(40,10)+OBV(60)_Gate@LS": st.apply_gate_structure(dkx, obv == 1, obv == -1, mode="state_gate"),
            "DKX(40,10)@LS": dkx,
            "MA_Cross(20,60)@ShortOnly": np.where(ma < 0, -1, 0).astype(np.int8),
            "MA_Cross(20,60)@LS": ma,
            "ZScore_Fixed3(10,3)+HV_LowER@LongOnly": st.apply_gate_structure(zs_l, hv_le, None, mode="hard_and"),
        }


def main():
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        old = pd.read_csv(tpath)
        old = old[~old["stage"].astype(str).str.contains("Stage4", case=False)]
        old.to_csv(tpath, index=False, encoding="utf-8-sig")

    rows = []
    for sym in (SYM, SISTER):
        for tf in ("1day", "1h"):
            df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
            sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
            dev_end = int(sp["dev_end"])
            hold_start = int(sp["holdout_start"])
            ann = re_eng.estimate_train_ann_factor(df, dev_end, tf)
            pos_map = make_frozen_positions(df, tf)

            bh_dg = sd.diagnose_python_strategy(np.ones(len(df), dtype=np.int8), df, hold_start, len(df), ann, tf, cost_per_side=0.0)
            for name, pos in pos_map.items():
                dg_d = sd.diagnose_python_strategy(pos, df, 80, dev_end, ann, tf, cost_per_side=COST_3BPS)
                dg_h = sd.diagnose_python_strategy(pos, df, hold_start, len(df), ann, tf, cost_per_side=COST_3BPS)
                rows.append({
                    "sym": sym, "tf": tf, "strategy": name,
                    "dev_sr3": dg_d["overall"]["sharpe"], "dev_dd%": dg_d["overall"]["max_dd_pct"],
                    "dev_tr": dg_d["overall"]["n_trades"],
                    "hold_sr3": dg_h["overall"]["sharpe"], "hold_cal3": dg_h["overall"]["calmar"],
                    "hold_pnl3": dg_h["overall"]["total_pnl"], "hold_dd%": dg_h["overall"]["max_dd_pct"],
                    "hold_tr": dg_h["overall"]["n_trades"], "hold_wr": dg_h["overall"]["win_rate"],
                    "hold_bh_sr": bh_dg["overall"]["sharpe"],
                    "hold_tags": ",".join(dg_h["failure_tags"]),
                })
                if sym == SYM and name in (
                    "Donchian_Rev(40)@LS", "Donchian_Rev(40)+HighVol_Gate@LS",
                    "DKX(40,10)+OBV(60)_Gate@LS", "MA_Cross(20,60)@ShortOnly",
                    "ZScore_Fixed3(10,3)+HV_LowER@LongOnly",
                ):
                    hsr = dg_h["overall"]["sharpe"] or -9.0
                    st.log_research_trial(
                        SYM, tf, "Stage4_Holdout_Once", name,
                        "gate" if ("Gate" in name or "HV_" in name) else "none",
                        name.split("@")[-1],
                        "holdout_pass" if hsr > 0.25 else "holdout_weak_or_fail",
                        dev_sharpe=dg_d["overall"]["sharpe"], dev_calmar=dg_d["overall"]["calmar"],
                        reason=f"ONE_SHOT_HOLDOUT sr={hsr} cal={dg_h['overall']['calmar']} tr={dg_h['overall']['n_trades']} tags={dg_h['failure_tags']}",
                    )

    res_df = pd.DataFrame(rows)
    res_df.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage4_frozen_holdout_results.csv", index=False, encoding="utf-8-sig")
    print(res_df.to_string(index=False))


if __name__ == "__main__":
    main()
