# -*- coding: utf-8 -*-
"""焦炭主连 (DCE.j) Stage 2~3 新原语 + 独立退出消融实战 (Strict Dev-Only [:dev_end])"""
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


def load_dev(sym: str, tf: str):
    df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
    sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
    dev_end = int(sp["dev_end"])
    dev_df = df.iloc[:dev_end].copy().reset_index(drop=True)
    ann = re_eng.estimate_train_ann_factor(dev_df, dev_end, tf)
    return dev_df, dev_end, ann


def dir_mask(pos: np.ndarray, dm: str) -> np.ndarray:
    if dm == "LS":
        return pos.astype(np.int8)
    if dm == "LongOnly":
        return np.where(pos > 0, 1, 0).astype(np.int8)
    if dm == "ShortOnly":
        return np.where(pos < 0, -1, 0).astype(np.int8)
    raise ValueError(dm)


def eval_candidate(pos: np.ndarray, df: pd.DataFrame, de: int, ann: float, tf: str):
    s0 = 80
    mid = s0 + (de - s0) // 2
    dg = sd.diagnose_python_strategy(pos, df, s0, de, ann, timeframe=tf, cost_per_side=COST_3BPS)
    dg_h1 = sd.diagnose_python_strategy(pos, df, s0, mid, ann, timeframe=tf, cost_per_side=COST_3BPS)
    dg_h2 = sd.diagnose_python_strategy(pos, df, mid, de, ann, timeframe=tf, cost_per_side=COST_3BPS)
    o = df["open"].to_numpy(float)
    c = df["close"].to_numpy(float)
    mean_exp = float(np.mean(pos[s0 : de - 1]))
    exp_hold = st._eval_weighted_exposure_series(np.full(de, mean_exp), o, c, s0, de, ann)
    alpha_vs_exp = (dg["overall"]["total_pnl"] or 0.0) - exp_hold["total_pnl"]
    return dg, dg_h1["overall"]["sharpe"], dg_h2["overall"]["sharpe"], alpha_vs_exp


def main():
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        tpath.unlink()

    cache = {}
    for s in (SYM, *SISTERS):
        for tf in ("1day", "1h"):
            cache[(s, tf)] = load_dev(s, tf)

    def build_1d_experiments(df):
        don20 = STRATEGY_REGISTRY["Donchian_Filtered"].generate_positions(df, {"n": 20})
        dmi = STRATEGY_REGISTRY["DMI"].generate_positions(df)
        ts10 = cp.tsmom_signal(df, n=10)
        ts20 = cp.tsmom_signal(df, n=20)
        oib = cp.oi_vol_breakout_signal(df, n=20, k_vol=1.2, oi_lb=1)
        shk = cp.shock_signal(df, k_sigma=2.0, n_vol=20, hold_bars=10, mode="cont")
        gap = cp.gap_signal(df, k_sigma=1.5, n_vol=60, hold_bars=5, mode="cont")
        return [
            ("Base_DMI", "LS", dmi),
            ("Base_DMI+Chandelier(14,3.0)", "LS", cp.compose_custom_strategy(df, dmi, "chandelier", {"atr_n": 14, "atr_mult": 3.0})),
            ("Base_DMI+TimeExit(10)", "LS", cp.compose_custom_strategy(df, dmi, "time_decay", {"hold_bars": 10})),
            ("Base_Donchian(20)", "LongOnly", dir_mask(don20, "LongOnly")),
            ("Base_Donchian(20)+TimeExit(10)", "LongOnly", cp.compose_custom_strategy(df, dir_mask(don20, "LongOnly"), "time_decay", {"hold_bars": 10})),
            ("Base_Donchian(20)+Chandelier(14,2.5)", "LongOnly", cp.compose_custom_strategy(df, dir_mask(don20, "LongOnly"), "chandelier", {"atr_n": 14, "atr_mult": 2.5})),
            ("Prim_OIVolBO(20,1.2)", "LongOnly", dir_mask(oib, "LongOnly")),
            ("Prim_OIVolBO(20,1.2)+TimeExit(10)", "LongOnly", cp.compose_custom_strategy(df, dir_mask(oib, "LongOnly"), "time_decay", {"hold_bars": 10})),
            ("Prim_OIVolBO(20,1.2)+Chandelier(14,2.5)", "LongOnly", cp.compose_custom_strategy(df, dir_mask(oib, "LongOnly"), "chandelier", {"atr_n": 14, "atr_mult": 2.5})),
            ("Prim_ShockCont(2.0s,h10)", "LongOnly", dir_mask(shk, "LongOnly")),
            ("Prim_GapCont(1.5s,h5)", "LS", gap),
            ("Prim_TSMOM(10)+Chandelier(14,3.0)", "LS", cp.compose_custom_strategy(df, ts10, "chandelier", {"atr_n": 14, "atr_mult": 3.0})),
        ]

    def build_1h_experiments(df):
        dkx20 = STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 20, "m": 10})
        ma20_60 = STRATEGY_REGISTRY["MA_Cross"].generate_positions(df, {"n1": 20, "n2": 60})
        ts20 = cp.tsmom_signal(df, n=20)
        ts60 = cp.tsmom_signal(df, n=60)
        oib20 = cp.oi_vol_breakout_signal(df, n=20, k_vol=1.5, oi_lb=1)
        gap = cp.gap_signal(df, k_sigma=1.5, n_vol=60, hold_bars=10, mode="cont")
        return [
            ("Base_DKX(20,10)", "LS", dkx20),
            ("Base_DKX(20,10)+Chandelier(14,3.5)", "LS", cp.compose_custom_strategy(df, dkx20, "chandelier", {"atr_n": 14, "atr_mult": 3.5})),
            ("Base_DKX(20,10)+TimeExit(20)", "LS", cp.compose_custom_strategy(df, dkx20, "time_decay", {"hold_bars": 20})),
            ("Base_MA_Cross(20,60)", "LS", ma20_60),
            ("Prim_TSMOM(20)", "LS", ts20),
            ("Prim_TSMOM(20)+TimeExit(20)", "LS", cp.compose_custom_strategy(df, ts20, "time_decay", {"hold_bars": 20})),
            ("Prim_TSMOM(20)+Chandelier(14,3.5)", "LS", cp.compose_custom_strategy(df, ts20, "chandelier", {"atr_n": 14, "atr_mult": 3.5})),
            ("Prim_TSMOM(60)", "LS", ts60),
            ("Prim_TSMOM(60)+Chandelier(14,3.5)", "LS", cp.compose_custom_strategy(df, ts60, "chandelier", {"atr_n": 14, "atr_mult": 3.5})),
            ("Prim_OIVolBO(20,1.5)+Chandelier(14,3.5)", "LS", cp.compose_custom_strategy(df, oib20, "chandelier", {"atr_n": 14, "atr_mult": 3.5})),
            ("Prim_OIVolBO(20,1.5)+TimeExit(20)", "LongOnly", cp.compose_custom_strategy(df, dir_mask(oib20, "LongOnly"), "time_decay", {"hold_bars": 20})),
            ("Prim_GapCont(1.5s,h10)", "LS", gap),
        ]

    rows = []
    for tf, builder in (("1day", build_1d_experiments), ("1h", build_1h_experiments)):
        df_j, de_j, ann_j = cache[(SYM, tf)]
        df_jm, de_jm, ann_jm = cache[("焦煤主连", tf)]
        df_i, de_i, ann_i = cache[("铁矿主连", tf)]

        exps_j = builder(df_j)
        exps_jm = dict((n, p) for n, _, p in builder(df_jm))
        exps_i = dict((n, p) for n, _, p in builder(df_i))

        for name, dmode, pos in exps_j:
            dg, h1_sr, h2_sr, alpha = eval_candidate(pos, df_j, de_j, ann_j, tf)
            dg_jm, _, _, _ = eval_candidate(exps_jm[name], df_jm, de_jm, ann_jm, tf)
            dg_i, _, _, _ = eval_candidate(exps_i[name], df_i, de_i, ann_i, tf)
            rec = {
                "tf": tf, "name": name, "dir": dmode,
                "sr3": dg["overall"]["sharpe"], "cal3": dg["overall"]["calmar"],
                "dd3%": dg["overall"]["max_dd_pct"], "trades": dg["overall"]["n_trades"],
                "wr": dg["overall"]["win_rate"],
                "h1_sr": h1_sr, "h2_sr": h2_sr,
                "med_mfe": dg["trade_path_mfe_mae"].get("median_mfe_bps"),
                "cap_ratio": dg["trade_path_mfe_mae"].get("median_capture_ratio"),
                "top3_sh": dg["tail_dependence"].get("top3_share_of_total_pnl"),
                "alpha_exp": round(alpha, 1),
                "jm_sr3": dg_jm["overall"]["sharpe"], "i_sr3": dg_i["overall"]["sharpe"],
                "tags": ",".join(dg["failure_tags"]),
            }
            rows.append(rec)
            st.log_research_trial(
                SYM, tf, "Stage2_3_PrimAblation", name, "ExitOrNone", dmode,
                "candidate_kept" if (rec["sr3"] or -9) > 0.40 and alpha > 0 else "ablation_rejected",
                dev_sharpe=rec["sr3"], dev_calmar=rec["cal3"], alpha_vs_exp_hold=rec["alpha_exp"],
                reason=f"cap={rec['cap_ratio']} | H1={h1_sr} H2={h2_sr} | jm={rec['jm_sr3']} i={rec['i_sr3']} | {rec['tags']}",
            )

    df_out = pd.DataFrame(rows)
    df_out.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage2_3_primitives_ablation.csv", index=False, encoding="utf-8-sig")
    print(df_out.to_string(index=False))


if __name__ == "__main__":
    main()
