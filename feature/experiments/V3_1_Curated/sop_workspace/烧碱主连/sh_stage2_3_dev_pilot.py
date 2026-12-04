# -*- coding: utf-8 -*-
"""烧碱主连 (CZCE.SH) 新范式端到端试点 Stage 2~3 (Strictly Dev-Only [:dev_end])"""
import json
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


def load_dev(sym: str, tf: str):
    df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
    sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
    dev_end = int(sp["dev_end"])
    dev_df = df.iloc[:dev_end].copy().reset_index(drop=True)
    ann = re_eng.estimate_train_ann_factor(dev_df, dev_end, tf)
    return dev_df, dev_end, ann


def main():
    # 清空旧试点台账确保纯净记录
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        tpath.unlink()

    # 1. 展示行为矩阵高原（以确认粗尺度选择依据）
    for tf in ("1day", "1h"):
        mat = pd.read_csv(st.SOP_WORKSPACE_DIR / SYM / f"behavior_matrix_{tf}.csv")
        sub = mat[mat["horizon_h"].isin([5, 10, 20]) & mat["lookback_n"].isin([10, 20, 40, 60])]
        piv = sub.pivot_table(index=["primitive", "lookback_n"], columns="horizon_h", values="mean_bps")
        print(f"\n=== {SYM} {tf} L3 行为矩阵 (mean_bps) ===")
        print(piv.round(1).to_string())

    # 2. 基于 L3 发现，构造每周期 <=5 个粗尺度假设基石，严格在 Dev 运行并做 Type A~F 病理诊断
    sh_1d, sh_1de, sh_1da = load_dev(SYM, "1day")
    sa_1d, sa_1de, sa_1da = load_dev(SISTER, "1day")
    sh_1h, sh_1he, sh_1ha = load_dev(SYM, "1h")
    sa_1h, sa_1he, sa_1ha = load_dev(SISTER, "1h")

    def build_1d_cands(df):
        return {
            "ZScore_Revert(w=40)": STRATEGY_REGISTRY["ZScore_Revert"].generate_positions(df, {"w": 40, "z_entry": 2.0, "z_exit": 0.25, "max_hold": 20, "max_er": 0.40, "atr_stop": 2.5}),
            "ZScore_Revert(w=60)": STRATEGY_REGISTRY["ZScore_Revert"].generate_positions(df, {"w": 60, "z_entry": 2.0, "z_exit": 0.25, "max_hold": 20, "max_er": 0.40, "atr_stop": 2.5}),
            "BOLL_Rev(n=40)": STRATEGY_REGISTRY["BOLL_Rev"].generate_positions(df, {"n": 40, "p": 2.0}),
            "BOLL_Rev(n=60)": STRATEGY_REGISTRY["BOLL_Rev"].generate_positions(df, {"n": 60, "p": 2.0}),
            "Donchian_Rev(n=40)": STRATEGY_REGISTRY["Donchian_Filtered_Rev"].generate_positions(df, {"n": 40}),
        }

    def build_1h_cands(df):
        return {
            "MA_Cross(20,60)": STRATEGY_REGISTRY["MA_Cross"].generate_positions(df, {"n1": 20, "n2": 60}),
            "DKX(40,10)": STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 40, "m": 10}),
            "Supertrend(14,3.5)": STRATEGY_REGISTRY["Supertrend"].generate_positions(df, {"n": 14, "mult": 3.5}),
            "ZScore_Fixed3(w=10,h=3)": STRATEGY_REGISTRY["ZScore_Fixed3"].generate_positions(df, {"w": 10, "z_entry": 2.0, "hold_bars": 3}),
            "ZScore_Fixed3(w=20,h=3)": STRATEGY_REGISTRY["ZScore_Fixed3"].generate_positions(df, {"w": 20, "z_entry": 2.0, "hold_bars": 3}),
        }

    print("\n=== Stage 2 (Dev-Only) 候选评估与 strategy_diagnostics 诊断 ===")
    stage2_rows = []
    for tf, builder, df_sh, de_sh, ann_sh, df_sa, de_sa, ann_sa in (
        ("1day", build_1d_cands, sh_1d, sh_1de, sh_1da, sa_1d, sa_1de, sa_1da),
        ("1h", build_1h_cands, sh_1h, sh_1he, sh_1ha, sa_1h, sa_1he, sa_1ha),
    ):
        s0 = 80
        cands_sh = builder(df_sh)
        cands_sa = builder(df_sa)
        for cname, raw_pos in cands_sh.items():
            best_dm, best_sr, best_diag = "LS", -99.0, None
            for dm in ("LS", "LongOnly", "ShortOnly"):
                p = raw_pos if dm == "LS" else (np.where(raw_pos > 0, 1, 0).astype(np.int8) if dm == "LongOnly" else np.where(raw_pos < 0, -1, 0).astype(np.int8))
                dg = sd.diagnose_python_strategy(p, df_sh, s0, de_sh, ann_sh, timeframe=tf, cost_per_side=COST_3BPS)
                sr = dg["overall"]["sharpe"] if dg["overall"]["sharpe"] is not None else -9.9
                if sr > best_sr:
                    best_sr, best_dm, best_diag = sr, dm, dg

            p_sa_raw = cands_sa[cname]
            p_sa = p_sa_raw if best_dm == "LS" else (np.where(p_sa_raw > 0, 1, 0).astype(np.int8) if best_dm == "LongOnly" else np.where(p_sa_raw < 0, -1, 0).astype(np.int8))
            dg_sa = sd.diagnose_python_strategy(p_sa, df_sa, s0, de_sa, ann_sa, timeframe=tf, cost_per_side=COST_3BPS)

            stage2_rows.append({
                "tf": tf, "candidate": cname, "best_dir": best_dm,
                "sr3": round(best_sr, 3),
                "cal3": best_diag["overall"]["calmar"],
                "dd3_pct": best_diag["overall"]["max_dd_pct"],
                "trades": best_diag["overall"]["n_trades"],
                "wr": best_diag["overall"]["win_rate"],
                "med_mfe": best_diag["trade_path_mfe_mae"].get("median_mfe_bps"),
                "cap_ratio": best_diag["trade_path_mfe_mae"].get("median_capture_ratio"),
                "top3_share": best_diag["tail_dependence"].get("top3_share_of_total_pnl"),
                "cost_drag": best_diag["cost_drag"]["cost_drag_ratio"],
                "tags": ",".join(best_diag["failure_tags"]),
                "sis_sa_sr3": dg_sa["overall"]["sharpe"],
            })
            st.log_research_trial(
                SYM, tf, "Stage1_2_Base", cname, "none", best_dm,
                "kept_stage2" if best_sr > 0.35 else "rejected_stage2",
                dev_sharpe=round(best_sr, 3), dev_calmar=best_diag["overall"]["calmar"],
                reason=f"tags={best_diag['failure_tags']} | {best_diag['diagnosis_summary']} | sis_SA={dg_sa['overall']['sharpe']}",
            )
    s2_df = pd.DataFrame(stage2_rows)
    s2_df.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage2_dev_screening.csv", index=False, encoding="utf-8-sig")
    print(s2_df.to_string(index=False))

    # 3. Stage 3: 对症单变量滤波 + 反事实诊断 + 随机门控对照 (仍在 Dev 内)
    print("\n=== Stage 3 (Dev-Only) 对症门控 + 反事实检验 ===")
    s3_rows = []
    # 检验对 1day 候选加 HighVol/LowER 状态门控，对 1h ZScore 加 HighVol_LowER 门控，对 1h 动量加 VolRegime / ER 门控
    for tf, base_name, dmode, filter_type, gmode, df_sh, de_sh, ann_sh, df_sa, de_sa, ann_sa in (
        ("1day", "ZScore_Revert(w=60)", "LS", "LowER_Only", "state_gate", sh_1d, sh_1de, sh_1da, sa_1d, sa_1de, sa_1da),
        ("1day", "BOLL_Rev(n=60)", "LS", "LowER_Only", "state_gate", sh_1d, sh_1de, sh_1da, sa_1d, sa_1de, sa_1da),
        ("1day", "Donchian_Rev(n=40)", "LS", "HighVol_Filter", "state_gate", sh_1d, sh_1de, sh_1da, sa_1d, sa_1de, sa_1da),
        ("1h", "DKX(40,10)", "LS", "HighVol_HighER", "state_gate", sh_1h, sh_1he, sh_1ha, sa_1h, sa_1he, sa_1ha),
        ("1h", "DKX(40,10)", "LS", "OBV_60", "state_gate", sh_1h, sh_1he, sh_1ha, sa_1h, sa_1he, sa_1ha),
        ("1h", "ZScore_Fixed3(w=10,h=3)", "LongOnly", "HighVol_LowER", "hard_and", sh_1h, sh_1he, sh_1ha, sa_1h, sa_1he, sa_1ha),
        ("1h", "ZScore_Fixed3(w=20,h=3)", "LongOnly", "HighVol_LowER", "hard_and", sh_1h, sh_1he, sh_1ha, sa_1h, sa_1he, sa_1ha),
    ):
        def _get_base_and_cond(df_x):
            c_m = build_1d_cands(df_x) if tf == "1day" else build_1h_cands(df_x)
            raw = c_m[base_name]
            pa = raw if dmode == "LS" else (np.where(raw > 0, 1, 0).astype(np.int8) if dmode == "LongOnly" else np.where(raw < 0, -1, 0).astype(np.int8))
            regs = sd.build_causal_regime_labels(df_x, tf)
            if filter_type == "LowER_Only":
                m = np.isin(regs, ["HighVol_LowER", "LowVol_LowER"])
                return pa, m, m
            if filter_type == "HighVol_Filter":
                m = np.isin(regs, ["HighVol_HighER", "HighVol_LowER"])
                return pa, m, m
            if filter_type == "HighVol_HighER":
                m = regs == "HighVol_HighER"
                return pa, m, m
            if filter_type == "HighVol_LowER":
                m = regs == "HighVol_LowER"
                return pa, m, m
            if filter_type == "OBV_60":
                obv = STRATEGY_REGISTRY["OBV"].generate_positions(df_x, {"n": 60})
                return pa, obv == 1, obv == -1
            raise ValueError(filter_type)

        pa_sh, cl_sh, cs_sh = _get_base_and_cond(df_sh)
        pa_sa, cl_sa, cs_sa = _get_base_and_cond(df_sa)
        pab_sh = st.apply_gate_structure(pa_sh, cl_sh, cs_sh, mode=gmode)
        ev = st.evaluate_gate_with_exposure_control(pa_sh, cl_sh, df_sh, 80, de_sh, ann_sh, cond_short_b=cs_sh, gate_mode=gmode, cost_per_side=COST_3BPS, n_rand=20, seed=42)
        dg = sd.diagnose_python_strategy(pab_sh, df_sh, 80, de_sh, ann_sh, timeframe=tf, cost_per_side=COST_3BPS, base_pos_a=pa_sh)
        ev_sa = st.evaluate_gate_with_exposure_control(pa_sa, cl_sa, df_sa, 80, de_sa, ann_sa, cond_short_b=cs_sa, gate_mode=gmode, cost_per_side=COST_3BPS, n_rand=5, seed=42)

        cf = dg["gate_counterfactual"] or {}
        rec = {
            "tf": tf, "base": base_name, "dir": dmode, "filter": filter_type, "gate": gmode,
            "a_sr3": round(ev["base_a"]["sharpe"], 3),
            "ab_sr3": round(ev["gated_ab"]["sharpe"], 3),
            "ab_trades": ev["gated_ab"]["n_trades"],
            "beats_rand": ev["random_gate_control"]["ab_beats_rand_prob"],
            "alpha_vs_exp": round(ev["benchmarks"]["timing_alpha_pnl_vs_exp_hold"], 1),
            "blocked": cf.get("blocked_filtered"), "missed_w": cf.get("missed_winners"),
            "avoided_l": cf.get("avoided_losers"), "net_flt_val": cf.get("net_filter_value"),
            "sis_a_sr3": round(ev_sa["base_a"]["sharpe"], 3),
            "sis_ab_sr3": round(ev_sa["gated_ab"]["sharpe"], 3),
            "tags": ",".join(dg["failure_tags"]),
        }
        s3_rows.append(rec)
        kept = (rec["ab_sr3"] > rec["a_sr3"] + 0.05) and ((rec["beats_rand"] or 0) >= 0.65) and (rec["net_flt_val"] or -1) > 0
        st.log_research_trial(
            SYM, tf, f"Stage3_{base_name}", f"{base_name}+{filter_type}", gmode, dmode,
            "kept_stage3" if kept else "rejected_stage3",
            dev_sharpe=rec["ab_sr3"], alpha_vs_exp_hold=rec["alpha_vs_exp"], beats_rand_prob=rec["beats_rand"],
            reason=f"A={rec['a_sr3']}->AB={rec['ab_sr3']} | net_flt={rec['net_flt_val']} | sis={rec['sis_a_sr3']}->{rec['sis_ab_sr3']}",
        )

    s3_df = pd.DataFrame(s3_rows)
    s3_df.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage3_dev_gate_screening.csv", index=False, encoding="utf-8-sig")
    print(s3_df.to_string(index=False))


if __name__ == "__main__":
    main()
