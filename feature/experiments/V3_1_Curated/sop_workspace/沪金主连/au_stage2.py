# -*- coding: utf-8 -*-
"""沪金主连 (KQ.m@SHFE.au) Stage 2 Dev-only 基石初筛与活跃度/病理体检脚本 (Strictly [:dev_end])."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
sys.path.insert(0, str(ROOT))

import research_engine as re_eng
import sop_toolkit as st
from strategy import STRATEGY_REGISTRY, custom_primitives as cp
from strategy_diagnostics import diagnose_python_strategy

SYMBOL = "沪金主连"
COST_3BPS = 0.0003
COST_1BPS = 0.0001
MULTIPLIER = 1000.0  # SHFE 沪金 1000 克/手
START = 80
ACTIVITY = {"1day": (10.0, 120.0), "1h": (25.0, 45.0)}


def load_dev(tf: str, profile: dict) -> pd.DataFrame:
    source = st.FEATURE_DIR / SYMBOL / tf / "ts_features.csv"
    with source.open(encoding="utf-8-sig", newline="") as stream:
        n_rows = sum(1 for _ in csv.reader(stream)) - 1
    split = re_eng.compute_dev_holdout_split(n_rows, tf)
    if split["data_tier"] != "Standard_Holdout" or split["dev_end"] != profile["dev_bars"]:
        raise ValueError(f"{tf} split changed; rebuild Stage 1 dossier")
    dev = pd.read_csv(source, nrows=split["dev_end"])
    if str(dev["datetime"].iloc[-1]) != profile["as_of_date"]:
        raise ValueError(f"{tf} Dev end mismatch")
    return dev


def max_flat_days(eq: pd.DataFrame) -> float:
    times = pd.DatetimeIndex(pd.to_datetime(eq["datetime"]))
    flat = eq["pos"].to_numpy() == 0
    starts = np.flatnonzero(flat & ~np.r_[False, flat[:-1]])
    ends = np.flatnonzero(flat & ~np.r_[flat[1:], False])
    durations = (
        (times[min(end + 1, len(flat) - 1)] - times[start]).total_seconds() / 86400.0
        for start, end in zip(starts, ends)
    )
    return max(durations, default=0.0)


def build_1day_candidates(dev: pd.DataFrame):
    cands = []
    # 1. ZScore_Fixed / ZScore_Revert (粗尺度与门槛高原检验)
    for w in (10, 20, 40):
        for z_ent in (1.5, 2.0):
            p = STRATEGY_REGISTRY["ZScore_Fixed3"].generate_positions(dev, {"w": w, "z_entry": z_ent, "hold_bars": 10})
            cands.append(("ZScore_Fixed10", f"ZScore_Fixed(w={w},z={z_ent},h=10)", p))
    p_zr = STRATEGY_REGISTRY["ZScore_Revert"].generate_positions(dev, {"w": 20, "z_entry": 1.5, "z_exit": 0.25, "max_hold": 20, "max_er": 0.50, "atr_stop": 2.5})
    cands.append(("ZScore_Revert", "ZScore_Revert(w=20,z=1.5,mh=20)", p_zr))
    p_zr_def = STRATEGY_REGISTRY["ZScore_Revert"].generate_positions(dev)
    cands.append(("ZScore_Revert", "ZScore_Revert(def)", p_zr_def))

    # 2. Prim_ShockRevert (急跌冲击反转)
    for ks in (1.5, 2.0):
        p_sh = cp.shock_signal(dev, k_sigma=ks, n_vol=20, hold_bars=10, mode="revert")
        cands.append(("Prim_ShockRevert", f"ShockRevert(k={ks},h=10)", p_sh))

    # 3. Donchian_Filtered_Rev (下破陷阱反转 + 独立退出)
    for n in (10, 20, 40):
        p_dr = STRATEGY_REGISTRY["Donchian_Filtered_Rev"].generate_positions(dev, {"n": n})
        cands.append(("Donchian_Filtered_Rev", f"Donchian_Filtered_Rev(n={n})", p_dr))
        if n == 20:
            cands.append(("Donchian_Filtered_Rev", "Donchian_Filtered_Rev(20)+TimeExit(10)",
                          cp.compose_custom_strategy(dev, p_dr, "time_decay", {"hold_bars": 10})))

    # 4. OutsideBar_Rev (+ 独立退出)
    p_ob = STRATEGY_REGISTRY["OutsideBar_Rev"].generate_positions(dev)
    cands.append(("OutsideBar_Rev", "OutsideBar_Rev", p_ob))
    cands.append(("OutsideBar_Rev", "OutsideBar_Rev+TimeExit(10)",
                  cp.compose_custom_strategy(dev, p_ob, "time_decay", {"hold_bars": 10})))

    # 5. Prim_TSMOM (粗尺度动量高原 + Chandelier)
    for n in (10, 20, 40, 60):
        p_ts = cp.tsmom_signal(dev, n=n)
        cands.append(("Prim_TSMOM", f"TSMOM(n={n})", p_ts))
        if n in (20, 40):
            cands.append(("Prim_TSMOM", f"TSMOM(n={n})+Chandelier(14,3.0)",
                          cp.compose_custom_strategy(dev, p_ts, "chandelier", {"atr_n": 14, "atr_mult": 3.0})))
    return cands


def build_1h_candidates(dev: pd.DataFrame):
    cands = []
    # 1. Prim_TSMOM (对应 1h 唯一 L3 显著单元 Momentum(5,5) 及粗尺度降换手对比)
    for n in (5, 10, 20, 40):
        p_ts = cp.tsmom_signal(dev, n=n)
        cands.append(("Prim_TSMOM", f"TSMOM(n={n})", p_ts))
    p_ts5_te = cp.compose_custom_strategy(dev, cp.tsmom_signal(dev, n=5), "time_decay", {"hold_bars": 5})
    cands.append(("Prim_TSMOM", "TSMOM(n=5)+TimeExit(5)", p_ts5_te))

    # 2. Base_SAR (实盘台账策略同口径审计)
    p_sar = STRATEGY_REGISTRY["SAR"].generate_positions(dev)
    cands.append(("Base_SAR", "SAR(0.02,0.20)", p_sar))

    # 3. Base_KDJ (画像卡优先低费率候选)
    for lbl, prm in (("9,3,3", {"n": 9, "m1": 3, "m2": 3}), ("14,3,3", {"n": 14, "m1": 3, "m2": 3}), ("21,5,5", {"n": 21, "m1": 5, "m2": 5})):
        cands.append(("Base_KDJ", f"KDJ({lbl})", STRATEGY_REGISTRY["KDJ"].generate_positions(dev, prm)))

    # 4. Base_HULLMA
    for lbl, prm in (("10,20,4", {"n1": 10, "n2": 20, "n3": 4}), ("20,40,6", {"n1": 20, "n2": 40, "n3": 6})):
        cands.append(("Base_HULLMA", f"HULLMA({lbl})", STRATEGY_REGISTRY["HULLMA"].generate_positions(dev, prm)))

    # 5. Prim_OIVolBO (对应 1h behavior_response 最强正向事件 OISurge_Up)
    for n in (10, 20, 40):
        p_oi = cp.oi_vol_breakout_signal(dev, n=n, k_vol=1.2, oi_lb=1)
        cands.append(("Prim_OIVolBO", f"OIVolBO(n={n},1.2)", p_oi))
        if n == 20:
            cands.append(("Prim_OIVolBO", "OIVolBO(20,1.2)+TimeExit(10)",
                          cp.compose_custom_strategy(dev, p_oi, "time_decay", {"hold_bars": 10})))
    return cands


def main(record_trials: bool = False):
    dossier = json.loads((OUT / "dev_dossier.json").read_text(encoding="utf-8"))
    if record_trials:
        tpath = OUT / "research_trials.csv"
        if tpath.exists():
            tpath.unlink()

    rows = []
    for tf, builder in (("1day", build_1day_candidates), ("1h", build_1h_candidates)):
        min_tpy, max_gap = ACTIVITY[tf]
        profile = dossier["timeframes"][tf]["stat_profile_dev"]
        dev = load_dev(tf, profile)
        end = len(dev)
        mid = START + (end - START) // 2
        ann = re_eng.estimate_train_ann_factor(dev, end, tf)
        dt = dev["datetime"].astype(str).to_numpy()
        op = dev["open"].to_numpy(dtype=float)
        cl = dev["close"].to_numpy(dtype=float)
        nw_lags = 5 if tf == "1day" else 8
        years = (pd.Timestamp(dt[-1]) - pd.Timestamp(dt[START])).total_seconds() / (365.25 * 86400.0)

        if record_trials:
            st.log_research_trial(
                SYMBOL, tf, "Stage1_Dossier", "L3_behavior_hypotheses", "none", "",
                "DEV_ONLY", reason=f"dev_bars={end}, as_of={dt[-1]}",
            )

        for family, name, signed_pos in builder(dev):
            for direction in re_eng.DIRECTION_MODES:
                pos = re_eng.apply_direction_mode(signed_pos, direction)
                eq, trades, _ = re_eng.simulate_1lot_ledger(
                    pos, dt, op, cl, START, end, ann, multiplier=MULTIPLIER, cost_per_side=COST_3BPS
                )
                stats = re_eng.calc_bar_trade_stats(eq, trades, ann, nw_lags)
                eq1, tr1, _ = re_eng.simulate_1lot_ledger(
                    pos, dt, op, cl, START, end, ann, multiplier=MULTIPLIER, cost_per_side=COST_1BPS
                )
                stats1 = re_eng.calc_bar_trade_stats(eq1, tr1, ann, nw_lags)

                diagnostic = diagnose_python_strategy(
                    pos, dev, START, end, ann, tf, multiplier=MULTIPLIER, cost_per_side=COST_3BPS
                )
                halves = [
                    re_eng.eval_fast_1lot_metrics(pos, op, cl, s_i, e_i, ann, MULTIPLIER, COST_3BPS)[1]
                    for s_i, e_i in ((START, mid), (mid, end))
                ]
                exposure = float(eq["pos"].mean())
                benchmark = st._eval_weighted_exposure_series(
                    np.full(end, exposure), op, cl, START, end, ann
                )["total_pnl"] * MULTIPLIER
                net = float(stats["total_pnl"])
                notional = float((trades["entry_px"] + trades["exit_px"]).sum() * MULTIPLIER) if len(trades) else 0.0
                gross = net + COST_3BPS * notional
                be = 10000.0 * gross / notional if notional > 0 else np.nan
                tpy = len(trades) / years
                gap = max_flat_days(eq)
                tags = list(diagnostic["failure_tags"])
                sparse = (tpy < min_tpy) or (gap > max_gap) or ("Type_G_Sparse_Signals" in tags)
                if sparse and "Type_G_Sparse_Signals" not in tags:
                    tags = [t for t in tags if t != "Healthy_Pass"] + ["Type_G_Sparse_Signals"]

                if sparse:
                    status = "REJECTED_SPARSE"
                elif stats["sharpe"] >= 0.35 and (np.isfinite(be) and be >= 8.0) and min(halves) > 0 and net > benchmark:
                    status = "DEV_PASS"
                elif net > 0 and net > benchmark:
                    status = "EXPLORATORY"
                elif stats1["sharpe"] >= 0.35 and float(stats1["total_pnl"]) > benchmark:
                    status = "THIN_1BPS_ONLY"
                else:
                    status = "REJECTED_EDGE"

                rows.append({
                    "timeframe": tf,
                    "family": family,
                    "candidate": name,
                    "direction": direction,
                    "status": status,
                    "sr_3bps": round(float(stats["sharpe"]), 4),
                    "sr_1bps": round(float(stats1["sharpe"]), 4),
                    "sr_h1": round(float(halves[0]), 4),
                    "sr_h2": round(float(halves[1]), 4),
                    "calmar_3bps": round(float(stats["calmar"]), 4) if np.isfinite(stats["calmar"]) else np.nan,
                    "net_rmb_3bps": round(net, 1),
                    "net_rmb_1bps": round(float(stats1["total_pnl"]), 1),
                    "max_dd_pct": round(100.0 * float(stats["max_dd_pct"]), 2),
                    "be_bps": round(float(be), 2) if np.isfinite(be) else np.nan,
                    "trades": int(len(trades)),
                    "trades_per_year": round(tpy, 2),
                    "max_flat_days": round(gap, 1),
                    "exposure": round(exposure, 4),
                    "exp_hold_rmb": round(benchmark, 1),
                    "alpha_rmb": round(net - benchmark, 1),
                    "wr": round(float(stats["win_rate"]), 4) if np.isfinite(stats["win_rate"]) else np.nan,
                    "cap_ratio": diagnostic["trade_path_mfe_mae"].get("median_capture_ratio"),
                    "top3_sh": diagnostic["tail_dependence"].get("top3_share_of_total_pnl"),
                    "failure_tags": " | ".join(tags),
                })

                if record_trials:
                    st.log_research_trial(
                        SYMBOL, tf, "Stage2_Base", name, "none", direction, status,
                        dev_sharpe=round(float(stats["sharpe"]), 4),
                        dev_calmar=round(float(stats["calmar"]), 4) if np.isfinite(stats["calmar"]) else None,
                        alpha_vs_exp_hold=round(net - benchmark, 1),
                        reason=f"1bps_SR={stats1['sharpe']:.3f}; BE={be:.2f}; H1/H2={halves[0]:.3f}/{halves[1]:.3f}; t/yr={tpy:.1f}; flat={gap:.1f}d; {','.join(tags)}",
                    )

    screen = pd.DataFrame(rows)
    screen.to_csv(OUT / "stage2_dev_screening.csv", index=False, encoding="utf-8-sig")
    print("=== TOP 1DAY (Non-Sparse or All Sorted by sr_3bps) ===")
    d1 = screen[screen["timeframe"] == "1day"].sort_values(["status", "sr_3bps"], ascending=[True, False])
    print(d1[["candidate", "direction", "status", "sr_3bps", "sr_h1", "sr_h2", "be_bps", "trades_per_year", "max_flat_days", "alpha_rmb", "failure_tags"]].to_string(index=False))
    print("\n=== TOP 1H ===")
    h1 = screen[screen["timeframe"] == "1h"].sort_values(["status", "sr_1bps"], ascending=[True, False])
    print(h1[["candidate", "direction", "status", "sr_3bps", "sr_1bps", "sr_h1", "sr_h2", "be_bps", "trades_per_year", "max_flat_days", "alpha_rmb", "failure_tags"]].to_string(index=False))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-trials", action="store_true")
    main(parser.parse_args().record_trials)
