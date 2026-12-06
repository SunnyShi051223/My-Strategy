# -*- coding: utf-8 -*-
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import sop_toolkit as st
import run_ferrous_path_a_dev as exp


def main():
    d1_dfs, _, d1_anns = exp.load_dev_aligned("1day")
    h1_dfs, _, h1_anns = exp.load_dev_aligned("1h")
    cs_panel = exp.build_daily_cross_sectional_signals(d1_dfs)

    top_checks = [
        ("1day", "TSMOM(10)+Chand(14,3)@LS", "Breadth_3of5_N20", "hard_and", 80),
        ("1day", "TSMOM(10)+Chand(14,3)@LongOnly", "Breadth_3of5_N20", "hard_and", 80),
        ("1h", "DKX(20,10)@LS", "Breadth_4of5_N10", "state_gate", 360),
        ("1h", "DKX(20,10)@LS", "Breadth_3of5_N10", "hard_and", 360),
        ("1h", "GAP_CONT(1.5s,h10)@LS", "Breadth_3of5_N10", "state_gate", 360),
    ]

    results = []
    for tf, bname, gname, mode, s0 in top_checks:
        dfs = d1_dfs if tf == "1day" else h1_dfs
        anns = d1_anns if tf == "1day" else h1_anns
        print(f"\n=== VALIDATION: [{tf}] {bname} + {gname} [{mode}] ===")
        per_sym = {}
        for sym in exp.FERROUS_5:
            df = dfs[sym]
            bp = exp.build_base_pos(df, tf, bname)
            gl, gs = exp.get_gate_masks_for_df(df, sym, cs_panel, gname)
            if "LongOnly" in bname:
                gs = np.zeros_like(gl, dtype=bool)
            ec = st.evaluate_gate_with_exposure_control(
                bp, gl, df, s0, len(df), anns[sym], cond_short_b=gs,
                gate_mode=mode, cost_per_side=0.0003, n_rand=30, seed=42,
            )
            rg = ec["random_gate_control"]
            bm = ec["benchmarks"]
            bsr = ec["base_a"]["sharpe"]
            gsr = ec["gated_ab"]["sharpe"]
            bdd = ec["base_a"]["max_dd_pct"]
            gdd = ec["gated_ab"]["max_dd_pct"]
            ub_raw = rg.get("ab_uplift_beats_rand_prob")
            ub = round(float(ub_raw), 3) if ub_raw is not None else None
            per_sym[sym] = {
                "base_sr": bsr,
                "gated_sr": gsr,
                "base_dd": bdd,
                "gated_dd": gdd,
                "rand_mean_sr": rg["rand_mean_sharpe"],
                "ab_beats_rand": rg["ab_beats_rand_prob"],
                "uplift_beats_rand": ub,
                "alpha_vs_exp": bm["timing_alpha_pnl_vs_exp_hold"],
            }
            print(
                f"  {sym}: SR {bsr:.3f}->{gsr:.3f} | DD {bdd:.3f}->{gdd:.3f} | "
                f"rand_mean={rg['rand_mean_sharpe']} | beats_rand={rg['ab_beats_rand_prob']} | "
                f"uplift_beats={ub} | alpha={bm['timing_alpha_pnl_vs_exp_hold']}"
            )
        results.append({"tf": tf, "base": bname, "gate": gname, "mode": mode, "per_sym": per_sym})

    out_path = Path(__file__).resolve().parent / "ferrous_path_a_top_validation.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nSAVED:", out_path)


if __name__ == "__main__":
    main()
