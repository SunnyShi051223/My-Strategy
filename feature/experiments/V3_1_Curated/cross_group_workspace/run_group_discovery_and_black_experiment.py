# -*- coding: utf-8 -*-
"""
全市场关联品种组发现 + 黑色系跨合约择时 Dev-Only 实验脚本
固定输出目录: feature/experiments/V3_1_Curated/cross_group_workspace/
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

import cross_group_toolkit as cg
from strategy import STRATEGY_REGISTRY, custom_primitives as cp

OUT_ROOT = cg.CROSS_WORKSPACE_DIR
BLACK_DIR = OUT_ROOT / "black_sector_jm"


def make_cross_consensus_gate(lb: int = 10, min_agree_ratio: float = 0.66):
    """板块同向动量共识门控: aux 中至少 min_agree_ratio 比例成员 n 期动量与交易方向一致."""
    def _gate(bundle: dict):
        rets = bundle["clean_ret_df"]
        aux = bundle["aux_syms"]
        if not aux:
            n = len(bundle["target_df"])
            return np.ones(n, dtype=bool), np.ones(n, dtype=bool)
        signs = np.column_stack([np.sign(rets[a].rolling(lb, min_periods=lb).sum().to_numpy(float)) for a in aux])
        need = int(np.ceil(min_agree_ratio * len(aux)))
        up_ok = np.sum(signs > 0, axis=1) >= need
        dn_ok = np.sum(signs < 0, axis=1) >= need
        return up_ok, dn_ok
    return _gate


def make_pair_not_against_gate(lb: int = 10, min_agree: int = 1):
    """宽容版板块过滤: 仅当辅助品种组至少 min_agree 个未强烈反向时放行 (避免过度过滤变稀疏)."""
    def _gate(bundle: dict):
        rets = bundle["clean_ret_df"]
        aux = bundle["aux_syms"]
        signs = np.column_stack([np.sign(rets[a].rolling(lb, min_periods=lb).sum().to_numpy(float)) for a in aux])
        # 允许做多: 辅助组非全体看空 (看多或平的数量 >= min_agree)
        up_ok = np.sum(signs >= 0, axis=1) >= min_agree
        dn_ok = np.sum(signs <= 0, axis=1) >= min_agree
        return up_ok, dn_ok
    return _gate


def make_group_idio_gate(lb: int = 10, z_cap: float = 1.5):
    """特异残差保护门控: 目标相对组均值偏离不超过 ±z_cap 时允许顺势入场 (避免追高透支)."""
    def _gate(bundle: dict):
        rets = bundle["clean_ret_df"]
        tgt = bundle["target_sym"]
        aux = bundle["aux_syms"]
        tf = bundle["timeframe"]
        vw = 60 if tf == "1day" else 120
        z_map = {}
        for s in [tgt] + aux:
            rs = rets[s]
            sd1 = rs.rolling(vw, min_periods=20).std(ddof=1).shift(1).to_numpy(float)
            rr = rs.rolling(lb, min_periods=lb).sum().to_numpy(float)
            z_map[s] = np.where(np.isfinite(sd1) & (sd1 > 1e-12), rr / (sd1 * np.sqrt(lb)), np.nan)
        z_aux_m = np.nanmean(np.column_stack([z_map[a] for a in aux]), axis=1)
        idio = z_map[tgt] - z_aux_m
        ok_l = (~np.isfinite(idio)) | (idio <= z_cap)
        ok_s = (~np.isfinite(idio)) | (idio >= -z_cap)
        return ok_l, ok_s
    return _gate


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    BLACK_DIR.mkdir(parents=True, exist_ok=True)
    trial_file = BLACK_DIR / "cross_research_trials.csv"
    if trial_file.exists():
        trial_file.unlink()

    # ==================== PART A: 全市场品种组自动发现 ====================
    print("=== PART A: 全市场 Dev-Only 关联品种组发现 ===")
    clusters_summary = {}
    for tf in ("1day", "1h"):
        res = cg.discover_market_groups(timeframe=tf, corr_dist_threshold=0.58, min_group_size=2, out_dir=OUT_ROOT)
        clusters_summary[tf] = res
        print(f"[{tf}] eligible={res['eligible_varieties_count']}, global_dev_end={res['global_dev_end']}, groups_found={res['groups_found']}")
        for g in res["groups"][:8]:
            print(f"  score={g['suitability_score']:5.2f} | N={g['size']} | mean_r={g['mean_corr']:.3f} | PC1={g['pc1_var_pct']:4.1f}% | sync={g['hour_sync_ratio']:.2f} | {g['members']} -> reps: {g['recommended_reps']}")
    (OUT_ROOT / "market_clusters_summary.json").write_text(json.dumps(clusters_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # ==================== PART B: 黑色系组评估与 L3 发现 ====================
    print("\n=== PART B: 黑色系组 Stage 0 评估 + Stage 1 跨合约 L3 行为矩阵 ===")
    black_aux_full = ["焦炭主连", "铁矿主连", "螺纹主连", "热卷主连"]
    black_aux_reps = ["焦炭主连", "铁矿主连", "螺纹主连"]
    placebo_syms = ["沪铜主连", "玉米主连", "白糖主连", "PVC主连"]

    audits = {}
    for tf in ("1day", "1h"):
        aud = cg.audit_variety_group("焦煤主连", black_aux_full, timeframe=tf)
        audits[tf] = aud
        print(f"Audit [焦煤主连 + 黑色4品种 | {tf}]: dev_bars={aud['dev_bars']} ({aud['dev_as_of']}), PCA={aud['pca_var_explained_pct']}, reps={aud['recommended_orthogonal_reps']}")
        print("  redundant(>=0.80):", aud["redundant_pairs_ge_080"], "| align:", {k: v["exact_overlap_ratio"] for k, v in aud["align_stats"].items()})

        l3 = cg.compute_cross_group_l3_matrix("焦煤主连", black_aux_full, timeframe=tf)
        l3.to_csv(BLACK_DIR / f"cross_l3_matrix_{tf}.csv", index=False, encoding="utf-8-sig")
        sig = l3[l3["is_sig_2t"]].copy()
        print(f"  L3 matrix [{tf}] rows={len(l3)}, sig(|NW_t|>=2)={len(sig)}")
        if len(sig) > 0:
            top = sig.reindex(sig["nw_t_stat"].abs().sort_values(ascending=False).index).head(10)
            print(top[["scope", "primitive", "lookback_n", "horizon_h", "n_obs", "mean_bps", "excess_vs_drift_bps", "hit_rate", "nw_t_stat"]].to_string(index=False))

    (BLACK_DIR / "group_audit_dev.json").write_text(json.dumps(audits, ensure_ascii=False, indent=2), encoding="utf-8")

    # ==================== PART C: Stage 2 跨组策略 vs 单品种基准 + 留一法 + 安慰剂 ====================
    print("\n=== PART C: Stage 2 跨组门控增量检验 (真实费率 + 随机对照 + LOO + Placebo) ===")
    stage2_rows = []
    tests = [
        # (tf, group_label, aux_list, base_name, base_fn, gate_name, gate_fn, gate_mode)
        ("1day", "Pair_J", ["焦炭主连"], "DMI(14,20)@LS", lambda df: STRATEGY_REGISTRY["DMI"].generate_positions(df), "J_Mom10_State", make_cross_consensus_gate(10, 1.0), "state_gate"),
        ("1day", "Black_Reps3", black_aux_reps, "DMI(14,20)@LS", lambda df: STRATEGY_REGISTRY["DMI"].generate_positions(df), "BlackReps_Cons10(2/3)", make_cross_consensus_gate(10, 0.66), "state_gate"),
        ("1day", "Black_Full4", black_aux_full, "DMI(14,20)@LS", lambda df: STRATEGY_REGISTRY["DMI"].generate_positions(df), "BlackFull_Cons10(3/4)", make_cross_consensus_gate(10, 0.75), "state_gate"),
        ("1day", "Black_Full4", black_aux_full, "OutsideBar_Rev@LS", lambda df: STRATEGY_REGISTRY["OutsideBar_Rev"].generate_positions(df), "BlackFull_NotAllAgainst10", make_pair_not_against_gate(10, 2), "state_gate"),
        ("1day", "Black_Reps3", black_aux_reps, "TSMOM(10)@LS", lambda df: cp.tsmom_signal(df, 10), "BlackReps_IdioCap(1.5)", make_group_idio_gate(10, 1.5), "state_gate"),
        ("1day", "Black_Reps3", black_aux_reps, "TSMOM(10)@LS", lambda df: cp.tsmom_signal(df, 10), "BlackReps_Cons10(2/3)", make_cross_consensus_gate(10, 0.66), "state_gate"),
        ("1h", "Pair_J", ["焦炭主连"], "DKX(20,10)@LS", lambda df: STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w": 20, "m": 10}), "J_Mom20_State", make_cross_consensus_gate(20, 1.0), "state_gate"),
        ("1h", "Black_Reps3", black_aux_reps, "DKX(20,10)@LS", lambda df: STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w": 20, "m": 10}), "BlackReps_Cons20(2/3)", make_cross_consensus_gate(20, 0.66), "state_gate"),
        ("1h", "Black_Reps3", black_aux_reps, "TSMOM(20)@LS", lambda df: cp.tsmom_signal(df, 20), "BlackReps_Cons20(2/3)", make_cross_consensus_gate(20, 0.66), "state_gate"),
    ]

    for tf, glbl, aux_l, bname, bfn, gname, gfn, gmode in tests:
        ev = cg.evaluate_cross_strategy_dev(
            "焦煤主连", aux_l, tf, bname, bfn, gfn, gate_mode=gmode,
            placebo_aux_syms=placebo_syms[:len(aux_l)] if len(aux_l) > 1 else ["沪铜主连"],
            n_rand=25, seed=42,
        )
        b_sr = ev["base_overall"]["sharpe"]
        c_sr = ev["cross_overall"]["sharpe"]
        p_sr = ev["placebo"]["placebo_sharpe"]
        br = ev["beats_rand_prob"]
        status = "PASS_DEV" if ev["passed_dev_hurdle"] else "REJECT_DEV"
        print(f"  [{tf:4s}] {glbl:11s} | {bname:17s} + {gname:24s} | base={b_sr:6.3f} -> cross={c_sr:6.3f} (rand_beat={br:.2f}, placebo={p_sr:6.3f}) | LOO={ev['leave_one_out_sharpes']} | {status} | tags={ev['cross_tags']}")
        stage2_rows.append({
            "timeframe": tf,
            "group_label": glbl,
            "aux_syms": " | ".join(aux_l),
            "base_name": bname,
            "gate_name": gname,
            "base_sharpe": b_sr,
            "cross_sharpe": c_sr,
            "base_calmar": ev["base_overall"]["calmar"],
            "cross_calmar": ev["cross_overall"]["calmar"],
            "cross_dd_pct": ev["cross_overall"]["max_dd_pct"],
            "cross_trades_yr": ev["cross_overall"]["trades_per_year"],
            "cross_max_gap_d": ev["cross_overall"]["max_flat_gap_days"],
            "beats_rand_prob": br,
            "placebo_sharpe": p_sr,
            "alpha_vs_exp_base": ev["alpha_vs_exp_base"],
            "alpha_vs_exp_cross": ev["alpha_vs_exp_cross"],
            "loo_sharpes": json.dumps(ev["leave_one_out_sharpes"], ensure_ascii=False),
            "cross_tags": ",".join(ev["cross_tags"]),
            "passed_dev_hurdle": ev["passed_dev_hurdle"],
        })
        cg.log_cross_trial(
            glbl, "焦煤主连", tf, "Stage2_Cross_Dev", f"{bname}+{gname}", status,
            dev_sharpe=c_sr, base_sharpe=b_sr, beats_rand=br, placebo_sharpe=p_sr,
            reason=f"LOO={ev['leave_one_out_sharpes']} | tags={ev['cross_tags']}",
            out_dir=BLACK_DIR,
        )

    pd.DataFrame(stage2_rows).to_csv(BLACK_DIR / "stage2_cross_vs_single_dev.csv", index=False, encoding="utf-8-sig")
    print("\nDONE! Outputs saved cleanly under:", OUT_ROOT)


if __name__ == "__main__":
    main()
