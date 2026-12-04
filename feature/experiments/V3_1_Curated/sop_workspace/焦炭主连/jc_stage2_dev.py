# -*- coding: utf-8 -*-
"""Dev-only, one-variety Stage 2 screen for 焦炭主连 and sister 焦煤主连.

All candidate features and position arrays are built only after slicing each
series to [0:dev_end]. No Holdout values are used by this script.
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
from research_engine import (
    INIT_CAPITAL,
    apply_direction_mode,
    calc_bar_trade_stats,
    compute_dev_holdout_split,
    estimate_train_ann_factor,
    map_futures_trading_day,
    simulate_1lot_ledger,
)
from strategy import STRATEGY_REGISTRY


FOCUS = "焦炭主连"
SISTER = "焦煤主连"
COST = 0.0003
MODES = ("LS", "LongOnly", "ShortOnly")
CANDIDATES = {
    "1day": [
        ("Donchian", {"n": 20}, "上破20期高点行为响应 h10/h20 为 +230.5/+230.6bps；L3 t 未达2，探索性基石"),
        ("OutsideBar_Rev", {}, "OutsideBar_Bear 反向持有方向 h20 为 +101.6bps；事件样本不构成显著高原，探索性基石"),
    ],
    "1h": [
        ("MA_Cross", {"n1": 20, "n2": 60}, "动量 n=10/20/60 在 h=10/20 构成显著粗尺度正向响应"),
        ("DKX", {"w_len": 20, "m": 10}, "独立的20期趋势表达，用于检验同一L3动量证据能否由另一低复杂度基石捕获"),
    ],
}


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


def metric_window(pos, df, start, end, ann, tf):
    dt = df["datetime"].astype(str).to_numpy()
    o = df["open"].to_numpy(float)
    c = df["close"].to_numpy(float)
    eq, tr, _ = simulate_1lot_ledger(
        pos, dt, o, c, start, end, ann, INIT_CAPITAL, 1.0, COST, 0
    )
    nw = 5 if tf == "1day" else 8
    stats = calc_bar_trade_stats(eq, tr, ann, nw)
    exposure = float(np.mean(pos[start : end - 1])) if end - start > 1 else 0.0
    exp_hold = st._eval_weighted_exposure_series(
        np.full(len(df), exposure, dtype=float), o, c, start, end, ann
    )
    stats["mean_signed_exposure"] = exposure
    stats["alpha_vs_exposure_hold"] = float(stats["total_pnl"] - exp_hold["total_pnl"])
    return stats


def run_one(sym, tf, candidate, params, note, dossier_root):
    feature_dir = ROOT / "feature"
    source = pd.read_csv(feature_dir / sym / tf / "ts_features.csv")
    split = compute_dev_holdout_split(len(source), tf, allow_short_history=True)
    if not split["sufficient"]:
        raise RuntimeError(f"Insufficient data: {sym} {tf} {split['data_tier']}")
    dev_end = int(split["dev_end"])
    # Physical truncation before constructing candidate positions or diagnostics.
    df = source.iloc[:dev_end].copy().reset_index(drop=True)
    ann = estimate_train_ann_factor(df, len(df), tf)
    warm = 80 if tf == "1day" else 600
    split_at = max(warm + 2, len(df) // 2)
    windows = {
        "Dev_H1": (warm, split_at),
        "Dev_H2": (split_at, len(df)),
        "Dev_All": (warm, len(df)),
    }
    strat = STRATEGY_REGISTRY[candidate]
    raw = strat.generate_positions(df, params)
    rows = []
    diag_obj = {}
    for mode in MODES:
        pos = apply_direction_mode(raw, mode)
        m = {label: metric_window(pos, df, lo, hi, ann, tf) for label, (lo, hi) in windows.items()}
        diag = sd.diagnose_python_strategy(
            pos, df, warm, len(df), ann, timeframe=tf, multiplier=1.0,
            cost_per_side=COST,
        )
        row = {
            "variety": sym, "timeframe": tf, "candidate": candidate,
            "params": json.dumps(params, ensure_ascii=False), "direction_mode": mode,
            "l3_basis": note,
        }
        for label, vals in m.items():
            for key in ("total_pnl", "sharpe", "daily_sharpe", "calmar", "max_dd_pct", "n_trades", "win_rate", "active_ratio", "breakeven_bps_per_side", "mean_signed_exposure", "alpha_vs_exposure_hold"):
                row[f"{label}_{key}"] = vals.get(key)
        row["diagnosis_tags"] = ",".join(diag["failure_tags"])
        row["diagnosis_summary"] = diag["diagnosis_summary"]
        rows.append(row)
        diag_obj[mode] = diag
        if sym == FOCUS:
            slug = re.sub(r"[^A-Za-z0-9_-]+", "_", f"{tf}_{candidate}_{mode}")
            (dossier_root / f"diagnostics_{slug}.json").write_text(
                json.dumps(finite_json(diag), ensure_ascii=False, indent=2), encoding="utf-8"
            )
    return rows


def main():
    out = ROOT / "feature" / "experiments" / "V3_1_Curated" / "sop_workspace" / FOCUS
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for tf, candidates in CANDIDATES.items():
        for sym in (FOCUS, SISTER):
            for candidate, params, note in candidates:
                rows.extend(run_one(sym, tf, candidate, params, note, out))

    result = pd.DataFrame(rows)
    target_rows = result[result["variety"] == FOCUS].copy()
    sister_rows = result[result["variety"] == SISTER].copy()
    target_rows.to_csv(out / "stage2_dev_screening.csv", index=False, encoding="utf-8-sig")
    sister_rows.to_csv(out / "sister_dev_screening.csv", index=False, encoding="utf-8-sig")
    (out / "stage2_sister_pair_summary.json").write_text(
        json.dumps(finite_json(result.to_dict(orient="records")), ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Log every tested target direction, including failures and sister checks.
    for _, r in result.iterrows():
        label = "Stage2_Base" if r["variety"] == FOCUS else "Stage2_SisterDev"
        status = "PASS" if (r["Dev_All_sharpe"] > 0 and r["Dev_H1_sharpe"] > 0 and r["Dev_H2_sharpe"] > 0) else "FAIL_OR_EXPLORATORY"
        st.log_research_trial(
            FOCUS, r["timeframe"], label,
            f"{r['variety']}:{r['candidate']}@{r['direction_mode']}:{r['params']}",
            "none", r["direction_mode"], status,
            dev_sharpe=r["Dev_All_sharpe"], dev_calmar=r["Dev_All_calmar"],
            alpha_vs_exp_hold=r["Dev_All_alpha_vs_exposure_hold"],
            reason=f"3bps one-side; {r['diagnosis_tags']}; {r['diagnosis_summary']}",
            out_root=out.parent,
        )

    cols = ["variety", "timeframe", "candidate", "direction_mode", "Dev_H1_sharpe", "Dev_H2_sharpe", "Dev_All_sharpe", "Dev_All_total_pnl", "Dev_All_n_trades", "Dev_All_breakeven_bps_per_side", "Dev_All_alpha_vs_exposure_hold", "diagnosis_tags"]
    print(target_rows[cols].to_string(index=False))
    print("\nSISTER DEV COMPARISON")
    print(sister_rows[cols].to_string(index=False))


if __name__ == "__main__":
    main()
