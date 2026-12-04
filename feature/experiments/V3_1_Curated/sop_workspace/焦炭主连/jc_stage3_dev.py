# -*- coding: utf-8 -*-
"""Dev-only Stage 3 gate checks for 焦炭 DKX and sister 焦煤.

The chosen A is DKX(20,10)@LS, selected from target Dev H1/H2 screening and
the significant 1h momentum plateau. Every input frame is physically clipped
to [0:dev_end] before labels, positions, gates, or diagnostics are built.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import sop_toolkit as st
import strategy_diagnostics as sd
from research_engine import compute_dev_holdout_split, estimate_train_ann_factor
from strategy import STRATEGY_REGISTRY

FOCUS = "焦炭主连"
SISTER = "焦煤主连"
TF = "1h"
PARAMS = {"w_len": 20, "m": 10}
COST = 0.0003
WARM = 600
N_RAND = 40
GATE_MODES = ("state_gate", "event_gate", "hard_and", "dual_latch")


def finite_json(obj):
    if isinstance(obj, dict):
        return {str(k): finite_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [finite_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return float(obj) if np.isfinite(obj) else None
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def build_labels(df):
    labels = sd.build_causal_regime_labels(df, timeframe=TF)
    b_map = {
        "B_LowVol_HighER": labels == "LowVol_HighER",
        "B_HighVol_HighER": labels == "HighVol_HighER",
        "B_AnyHighER": np.isin(labels, ["LowVol_HighER", "HighVol_HighER"]),
    }
    return b_map


def run_one(sym, out_root):
    src = pd.read_csv(ROOT / "feature" / sym / TF / "ts_features.csv")
    split = compute_dev_holdout_split(len(src), TF, allow_short_history=True)
    if not split["sufficient"]:
        raise RuntimeError(f"Insufficient data: {sym} {TF}")
    dev_end = int(split["dev_end"])
    df = src.iloc[:dev_end].copy().reset_index(drop=True)
    ann = estimate_train_ann_factor(df, len(df), TF)
    base = STRATEGY_REGISTRY["DKX"].generate_positions(df, PARAMS)
    pos_a = base.astype(np.int8)
    labels = build_labels(df)
    rows = []
    diag_store = {}

    for b_name, b_mask in labels.items():
        for gate_mode in GATE_MODES:
            pos_ab = st.apply_gate_structure(pos_a, b_mask, b_mask, mode=gate_mode)
            gate = st.evaluate_gate_with_exposure_control(
                pos_a, b_mask, df, WARM, len(df), ann,
                cond_short_b=b_mask, gate_mode=gate_mode, cost_per_side=COST,
                n_rand=N_RAND, seed=20261203,
            )
            diag = sd.diagnose_python_strategy(
                pos_ab, df, WARM, len(df), ann, timeframe=TF,
                multiplier=1.0, cost_per_side=COST, base_pos_a=pos_a,
            )
            baseline = gate["base_a"]
            gated = gate["gated_ab"]
            rc = gate["random_gate_control"]
            cf = diag.get("gate_counterfactual") or {}
            passed = bool(
                gated.get("sharpe") is not None
                and baseline.get("sharpe") is not None
                and gated["sharpe"] > baseline["sharpe"]
                and (rc.get("ab_beats_rand_prob") or 0.0) >= 0.65
                and cf.get("net_filter_value", 0.0) > 0
                and cf.get("missed_gain_pnl", 0.0) <= abs(cf.get("avoided_loss_pnl", 0.0))
            )
            row = {
                "variety": sym,
                "timeframe": TF,
                "base_A": "DKX(20,10)@LS",
                "filter_B": b_name,
                "gate_mode": gate_mode,
                "dev_sharpe_A": baseline.get("sharpe"),
                "dev_sharpe_AB": gated.get("sharpe"),
                "dev_pnl_A": baseline.get("total_pnl"),
                "dev_pnl_AB": gated.get("total_pnl"),
                "dev_active_A": baseline.get("active_ratio"),
                "dev_active_AB": gated.get("active_ratio"),
                "exposure_matched_hold_pnl": gate["benchmarks"].get("exposure_matched_hold_pnl"),
                "timing_alpha_pnl_vs_exp_hold": gate["benchmarks"].get("timing_alpha_pnl_vs_exp_hold"),
                "ab_beats_rand_prob": rc.get("ab_beats_rand_prob"),
                "rand_mean_sharpe": rc.get("rand_mean_sharpe"),
                "target_keep_ratio": rc.get("target_keep_ratio"),
                "blocked_filtered": cf.get("blocked_filtered"),
                "missed_winners": cf.get("missed_winners"),
                "avoided_losers": cf.get("avoided_losers"),
                "missed_gain_pnl": cf.get("missed_gain_pnl"),
                "avoided_loss_pnl": cf.get("avoided_loss_pnl"),
                "net_filter_value": cf.get("net_filter_value"),
                "diagnosis_tags": ",".join(diag["failure_tags"]),
                "diagnosis_summary": diag["diagnosis_summary"],
                "stage3_pass": passed,
            }
            rows.append(row)
            diag_store[f"{b_name}|{gate_mode}"] = {"gate": gate, "diagnostics": diag}

    if sym == FOCUS:
        slug = re.sub(r"[^A-Za-z0-9_-]+", "_", f"{TF}_DKX20_10")
        (out_root / f"diagnostics_stage3_{slug}.json").write_text(
            json.dumps(finite_json(diag_store), ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return rows


def main():
    out = ROOT / "feature" / "experiments" / "V3_1_Curated" / "sop_workspace" / FOCUS
    all_rows = run_one(FOCUS, out) + run_one(SISTER, out)
    df = pd.DataFrame(all_rows)
    df[df["variety"] == FOCUS].to_csv(out / "stage3_dev_gate_screening.csv", index=False, encoding="utf-8-sig")
    df[df["variety"] == SISTER].to_csv(out / "sister_stage3_dev_gate_screening.csv", index=False, encoding="utf-8-sig")

    for _, r in df.iterrows():
        status = "PASS" if r["stage3_pass"] else "FAIL"
        st.log_research_trial(
            FOCUS, TF,
            "Stage3_Gate" if r["variety"] == FOCUS else "Stage3_SisterDev",
            f"{r['variety']}:{r['base_A']}+{r['filter_B']}:{r['gate_mode']}",
            r["gate_mode"], "LS", status,
            dev_sharpe=r["dev_sharpe_AB"],
            alpha_vs_exp_hold=r["timing_alpha_pnl_vs_exp_hold"],
            beats_rand_prob=r["ab_beats_rand_prob"],
            reason=(f"A SR={r['dev_sharpe_A']}; filter_cf net={r['net_filter_value']}; "
                    f"missed_gain={r['missed_gain_pnl']}; avoided_loss={r['avoided_loss_pnl']}; "
                    f"{r['diagnosis_tags']}; {r['diagnosis_summary']}"),
            out_root=out.parent,
        )
    cols = ["variety", "filter_B", "gate_mode", "dev_sharpe_A", "dev_sharpe_AB", "timing_alpha_pnl_vs_exp_hold", "ab_beats_rand_prob", "missed_gain_pnl", "avoided_loss_pnl", "net_filter_value", "diagnosis_tags", "stage3_pass"]
    print(df[cols].to_string(index=False))


if __name__ == "__main__":
    main()
