# -*- coding: utf-8 -*-
"""Stage 3 (Dev-Only) A+B GATE 组合筛选 + 同暴露随机对照 + 姊妹品种(焦炭主连)Dev对照"""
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


def load_dev(sym: str, tf: str):
    df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
    sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
    dev_end = int(sp["dev_end"])
    dev_df = df.iloc[:dev_end].copy().reset_index(drop=True)
    ann = re_eng.estimate_train_ann_factor(dev_df, dev_end, tf)
    return dev_df, dev_end, ann


def build_filter_conds(df: pd.DataFrame, bname: str, tf: str):
    if bname == "MA_Cross":
        p = {"n1": 10, "n2": 30} if tf == "1day" else {"n1": 20, "n2": 60}
        sig = STRATEGY_REGISTRY["MA_Cross"].generate_positions(df, p)
        return sig == 1, sig == -1
    if bname == "ADTM":
        sig = STRATEGY_REGISTRY["ADTM"].generate_positions(df)
        return sig == 1, sig == -1
    if bname == "OBV":
        sig = STRATEGY_REGISTRY["OBV"].generate_positions(df)
        return sig == 1, sig == -1
    if bname == "ER20_Low":
        er = pd.Series(df["er_20"]).rolling(5, min_periods=1).mean().to_numpy(dtype=float)
        m = np.isfinite(er) & (er < 0.30)
        return m, m
    if bname == "VolRegime":
        natr = df["natr_14"].to_numpy(dtype=float)
        win = 60 if tf == "1day" else 120
        med = pd.Series(natr).rolling(win, min_periods=20).median().to_numpy(dtype=float)
        m = np.isfinite(natr) & np.isfinite(med) & (natr >= med)
        return m, m
    raise ValueError(bname)


def half_sharpes(pos: np.ndarray, dev_df: pd.DataFrame, dev_end: int, ann: float, cost: float = 0.0003):
    dt_s = dev_df["datetime"].astype(str).to_numpy()
    o = dev_df["open"].to_numpy(dtype=float)
    c = dev_df["close"].to_numpy(dtype=float)
    s0 = 60
    mid = s0 + (dev_end - s0) // 2
    nw = 5 if ann < 400 else 8
    eq1, tr1, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s0, mid, ann, re_eng.INIT_CAPITAL, 1.0, cost, 0)
    st1 = re_eng.calc_bar_trade_stats(eq1, tr1, ann, nw)
    eq2, tr2, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, mid, dev_end, ann, re_eng.INIT_CAPITAL, 1.0, cost, 0)
    st2 = re_eng.calc_bar_trade_stats(eq2, tr2, ann, nw)
    return float(st1["sharpe"]), float(st2["sharpe"])


def main():
    plans = [
        # (tf, base_name, dir_mode, filter_list, gate_modes)
        ("1day", "OutsideBar_Rev", "LS", ["MA_Cross", "ADTM", "OBV", "ER20_Low"], ["state_gate", "hard_and"]),
        ("1day", "DMI", "LS", ["MA_Cross", "ADTM", "OBV", "VolRegime"], ["state_gate", "hard_and"]),
        ("1h", "ZScore_Fixed3", "LongOnly", ["MA_Cross", "ADTM", "VolRegime"], ["state_gate", "hard_and"]),
        ("1h", "DKX", "LS", ["MA_Cross", "ADTM", "VolRegime"], ["state_gate", "hard_and"]),
    ]

    cache = {}
    for s in (SYM, SISTER):
        for tf in ("1day", "1h"):
            cache[(s, tf)] = load_dev(s, tf)

    # 先清理 Stage 3 历史记录以便当前脚本可幂等复现
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        old = pd.read_csv(tpath)
        old = old[~old["stage"].astype(str).str.contains("Stage3", case=False)]
        old.to_csv(tpath, index=False, encoding="utf-8-sig")

    rows = []
    for tf, base_name, dmode, filters, gmodes in plans:
        jm_df, jm_end, jm_ann = cache[(SYM, tf)]
        j_df, j_end, j_ann = cache[(SISTER, tf)]
        raw_jm = STRATEGY_REGISTRY[base_name].generate_positions(jm_df, STRATEGY_REGISTRY[base_name].default_params)
        raw_j = STRATEGY_REGISTRY[base_name].generate_positions(j_df, STRATEGY_REGISTRY[base_name].default_params)
        if dmode == "LongOnly":
            pos_jm = np.where(raw_jm > 0, 1, 0).astype(np.int8)
            pos_j = np.where(raw_j > 0, 1, 0).astype(np.int8)
        else:
            pos_jm = raw_jm.astype(np.int8)
            pos_j = raw_j.astype(np.int8)

        # 基石 A 半区基准
        a_h1, a_h2 = half_sharpes(pos_jm, jm_df, jm_end, jm_ann)
        # 姊妹品种基石 A Dev 基准
        j_base = st.evaluate_gate_with_exposure_control(pos_j, np.ones(j_end, dtype=bool), j_df, 60, j_end, j_ann, np.ones(j_end, dtype=bool), "hard_and", 0.0003, n_rand=5, seed=42)["base_a"]

        for bname in filters:
            cl_jm, cs_jm = build_filter_conds(jm_df, bname, tf)
            cl_j, cs_j = build_filter_conds(j_df, bname, tf)
            best_row = None
            for gm in gmodes:
                ev = st.evaluate_gate_with_exposure_control(
                    pos_jm, cl_jm, jm_df, 60, jm_end, jm_ann,
                    cond_short_b=cs_jm, gate_mode=gm, cost_per_side=0.0003, n_rand=20, seed=42,
                )
                pos_ab = st.apply_gate_structure(pos_jm, cl_jm, cs_jm, mode=gm)
                ab_h1, ab_h2 = half_sharpes(pos_ab, jm_df, jm_end, jm_ann)

                ev_sis = st.evaluate_gate_with_exposure_control(
                    pos_j, cl_j, j_df, 60, j_end, j_ann,
                    cond_short_b=cs_j, gate_mode=gm, cost_per_side=0.0003, n_rand=5, seed=42,
                )

                rec = {
                    "tf": tf, "base": base_name, "dir": dmode, "filter": bname, "gate": gm,
                    "a_sr3": round(ev["base_a"]["sharpe"], 3),
                    "ab_sr3": round(ev["gated_ab"]["sharpe"], 3),
                    "ab_calmar3": round(ev["gated_ab"]["calmar"], 3),
                    "ab_dd3_pct": round(ev["gated_ab"]["max_dd_pct"] * 100, 2),
                    "ab_trades": ev["gated_ab"]["n_trades"],
                    "ab_h1": round(ab_h1, 3), "ab_h2": round(ab_h2, 3),
                    "a_h1": round(a_h1, 3), "a_h2": round(a_h2, 3),
                    "exp_hold_sr3": round(ev["benchmarks"]["exposure_matched_hold_sharpe"], 3),
                    "alpha_vs_exphold": round(ev["benchmarks"]["timing_alpha_pnl_vs_exp_hold"], 1),
                    "rand_sr3": ev["random_gate_control"]["rand_mean_sharpe"],
                    "beats_rand": ev["random_gate_control"]["ab_beats_rand_prob"],
                    "sis_a_sr3": round(j_base["sharpe"], 3),
                    "sis_ab_sr3": round(ev_sis["gated_ab"]["sharpe"], 3),
                }
                rows.append(rec)
                if best_row is None or rec["ab_sr3"] > best_row["ab_sr3"]:
                    best_row = rec

            # 判定是否优于原基石 A 且 beats_rand >= 0.65 且在姊妹品种上不大幅劣于 A
            passed = (
                best_row["ab_sr3"] > best_row["a_sr3"] + 0.03
                and (best_row["beats_rand"] or 0.0) >= 0.65
                and best_row["alpha_vs_exphold"] > 0
                and best_row["sis_ab_sr3"] >= best_row["sis_a_sr3"] - 0.05
            )
            st.log_research_trial(
                SYM, tf, f"Stage3_{base_name}", f"{base_name}+{bname}", best_row["gate"], dmode,
                "kept_stage3" if passed else "rejected_stage3",
                dev_sharpe=best_row["ab_sr3"], dev_calmar=best_row["ab_calmar3"],
                alpha_vs_exp_hold=best_row["alpha_vs_exphold"], beats_rand_prob=best_row["beats_rand"],
                reason=f"A_sr={best_row['a_sr3']} | sis_A={best_row['sis_a_sr3']}->AB={best_row['sis_ab_sr3']} | H1={best_row['ab_h1']} H2={best_row['ab_h2']}",
            )

    df_out = pd.DataFrame(rows)
    df_out.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage3_dev_gate_screening.csv", index=False, encoding="utf-8-sig")
    print(df_out.to_string(index=False))
    print("\nBudget 1day:", st.check_research_budget(SYM, "1day"))
    print("Budget 1h:", st.check_research_budget(SYM, "1h"))


if __name__ == "__main__":
    main()
