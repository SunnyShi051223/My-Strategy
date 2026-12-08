# -*- coding: utf-8 -*-
"""沪金主连 (KQ.m@SHFE.au) Stage 3 Dev-only A+B 机制门控、反事实与姊妹品种交叉检验脚本."""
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
from strategy.base import atr_series, ema_series, sma_series
from strategy_diagnostics import diagnose_python_strategy

SYMBOL = "沪金主连"
SISTER = "沪银主连"
MULT_AU = 1000.0
MULT_AG = 15.0
COST_3BPS = 0.0003
COST_1BPS = 0.0001
START = 250
ACTIVITY = {"1day": (10.0, 120.0), "1h": (25.0, 45.0)}


def load_dev_prefix(sym: str, tf: str) -> pd.DataFrame:
    source = st.FEATURE_DIR / sym / tf / "ts_features.csv"
    with source.open(encoding="utf-8-sig", newline="") as stream:
        n_rows = sum(1 for _ in csv.reader(stream)) - 1
    split = re_eng.compute_dev_holdout_split(n_rows, tf)
    return pd.read_csv(source, nrows=split["dev_end"])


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


def build_causal_gates(df: pd.DataFrame, tf: str) -> dict:
    """构建严格因果的异类结构门控 B (返回 (cond_long, cond_short))."""
    c = df["close"].to_numpy(dtype=float)
    h = df["high"].to_numpy(dtype=float)
    l = df["low"].to_numpy(dtype=float)
    n = len(c)

    # 1. 大周期均线顺势滤波 (1day: 60/240; 1h: 120/480)
    f_w, s_w = (60, 240) if tf == "1day" else (120, 480)
    ma_f = sma_series(c, f_w)
    ma_s = sma_series(c, s_w)
    ma_ok = np.isfinite(ma_f) & np.isfinite(ma_s)
    b_ma = (ma_ok & (ma_f > ma_s), ma_ok & (ma_f < ma_s))

    # 2. 波动率政权门控 (HighVol: natr_14 >= roll_med(120/360), LowVol: <)
    atr14 = atr_series(h, l, c, 14)
    natr14 = pd.Series(atr14 / np.maximum(c, 1e-8))
    v_win = 120 if tf == "1day" else 360
    v_med = natr14.rolling(v_win, min_periods=v_win // 3).median().shift(1).to_numpy(dtype=float)
    v_arr = natr14.to_numpy(dtype=float)
    v_ok = np.isfinite(v_arr) & np.isfinite(v_med)
    b_hvol = (v_ok & (v_arr >= v_med), v_ok & (v_arr >= v_med))
    b_lvol = (v_ok & (v_arr < v_med), v_ok & (v_arr < v_med))

    # 3. 因果效率比 ER20 门控 (HighER >= 0.25 vs LowER < 0.25)
    cs = pd.Series(c)
    er20 = (cs.diff(20).abs() / cs.diff().abs().rolling(20, min_periods=10).sum().replace(0.0, np.nan)).to_numpy(dtype=float)
    er_ok = np.isfinite(er20)
    b_her = (er_ok & (er20 >= 0.25), er_ok & (er20 >= 0.25))
    b_ler = (er_ok & (er20 < 0.25), er_ok & (er20 < 0.25))

    # 4. ADX 趋势强度 (>= 20)
    c_prev = np.concatenate(([c[0]], c[:-1]))
    h_prev = np.concatenate(([h[0]], h[:-1]))
    l_prev = np.concatenate(([l[0]], l[:-1]))
    tr = np.maximum(h - l, np.maximum(np.abs(h - c_prev), np.abs(l - c_prev)))
    hd, ld = h - h_prev, l_prev - l
    dmp = np.where((hd > 0) & (hd > ld), hd, 0.0)
    dmm = np.where((ld > 0) & (ld > hd), ld, 0.0)
    tr_s = pd.Series(tr).rolling(14, min_periods=14).sum().to_numpy(dtype=float)
    pdi = np.divide(pd.Series(dmp).rolling(14, min_periods=14).sum().to_numpy(dtype=float) * 100.0, tr_s, out=np.full_like(tr_s, np.nan), where=tr_s > 1e-12)
    mdi = np.divide(pd.Series(dmm).rolling(14, min_periods=14).sum().to_numpy(dtype=float) * 100.0, tr_s, out=np.full_like(tr_s, np.nan), where=tr_s > 1e-12)
    dx = np.divide(np.abs(mdi - pdi) * 100.0, pdi + mdi, out=np.full_like(pdi, np.nan), where=(pdi + mdi) > 1e-12)
    adx = pd.Series(dx).rolling(14, min_periods=14).mean().to_numpy(dtype=float)
    adx_ok = np.isfinite(adx) & (adx >= 20.0)
    b_adx = (adx_ok, adx_ok)

    # 5. ADTM 双向辅助 / 止损过滤 (使用已有策略信号当辅助门控)
    adtm_pos = STRATEGY_REGISTRY["ADTM"].generate_positions(df)
    b_adtm = (adtm_pos >= 0, adtm_pos <= 0)

    return {
        "MA_Trend": b_ma,
        "HighVol": b_hvol,
        "LowVol": b_lvol,
        "HighER25": b_her,
        "ADX20": b_adx,
        "ADTM_Agree": b_adtm,
    }


def eval_pos(
    pos_ab: np.ndarray,
    pos_a: np.ndarray,
    df: pd.DataFrame,
    ann: float,
    tf: str,
    mult: float,
    cost: float,
):
    end = len(df)
    mid = START + (end - START) // 2
    dt = df["datetime"].astype(str).to_numpy()
    op = df["open"].to_numpy(dtype=float)
    cl = df["close"].to_numpy(dtype=float)
    nw = 5 if tf == "1day" else 8
    years = (pd.Timestamp(dt[-1]) - pd.Timestamp(dt[START])).total_seconds() / (365.25 * 86400.0)

    eq, tr, _ = re_eng.simulate_1lot_ledger(pos_ab, dt, op, cl, START, end, ann, multiplier=mult, cost_per_side=cost)
    st_ab = re_eng.calc_bar_trade_stats(eq, tr, ann, nw)
    dg = diagnose_python_strategy(pos_ab, df, START, end, ann, tf, multiplier=mult, cost_per_side=cost, base_pos_a=pos_a)
    h1 = re_eng.eval_fast_1lot_metrics(pos_ab, op, cl, START, mid, ann, mult, cost)[1]
    h2 = re_eng.eval_fast_1lot_metrics(pos_ab, op, cl, mid, end, ann, mult, cost)[1]

    exposure = float(eq["pos"].mean())
    exp_hold = st._eval_weighted_exposure_series(np.full(end, exposure), op, cl, START, end, ann)["total_pnl"] * mult
    net = float(st_ab["total_pnl"])
    notional = float((tr["entry_px"] + tr["exit_px"]).sum() * mult) if len(tr) else 0.0
    gross = net + cost * notional
    be = 10000.0 * gross / notional if notional > 0 else np.nan
    tpy = len(tr) / years
    gap = max_flat_days(eq)
    return {
        "sr": round(float(st_ab["sharpe"]), 4),
        "cal": round(float(st_ab["calmar"]), 4) if np.isfinite(st_ab["calmar"]) else np.nan,
        "h1_sr": round(float(h1), 4),
        "h2_sr": round(float(h2), 4),
        "net_rmb": round(net, 1),
        "dd_pct": round(100.0 * float(st_ab["max_dd_pct"]), 2),
        "be_bps": round(float(be), 2) if np.isfinite(be) else np.nan,
        "trades": int(len(tr)),
        "tpy": round(tpy, 2),
        "flat_d": round(gap, 1),
        "exp": round(exposure, 4),
        "alpha_rmb": round(net - exp_hold, 1),
        "diag": dg,
    }


def main():
    au_1d = load_dev_prefix(SYMBOL, "1day")
    au_1h = load_dev_prefix(SYMBOL, "1h")
    ag_1d = load_dev_prefix(SISTER, "1day")
    ag_1h = load_dev_prefix(SISTER, "1h")

    # 1. 先检查裸 Donchian_Rev(10/20) 无 ER/BBW 过滤的活跃度与表现
    print("=== [Check] Pure Unfiltered Donchian_Rev on 1day AU & AG ===", flush=True)
    ann_1d_au = re_eng.estimate_train_ann_factor(au_1d, len(au_1d), "1day")
    ann_1d_ag = re_eng.estimate_train_ann_factor(ag_1d, len(ag_1d), "1day")
    for n in (10, 20):
        raw = STRATEGY_REGISTRY["Donchian_Rev"].generate_positions(au_1d, {"n": n}) if "Donchian_Rev" in STRATEGY_REGISTRY else -STRATEGY_REGISTRY["Donchian"].generate_positions(au_1d, {"n": n})
        raw_ag = -STRATEGY_REGISTRY["Donchian"].generate_positions(ag_1d, {"n": n})
        for dm in ("LS", "LongOnly"):
            p = re_eng.apply_direction_mode(raw, dm)
            p_ag = re_eng.apply_direction_mode(raw_ag, dm)
            r = eval_pos(p, p, au_1d, ann_1d_au, "1day", MULT_AU, COST_3BPS)
            r_ag = eval_pos(p_ag, p_ag, ag_1d, ann_1d_ag, "1day", MULT_AG, COST_3BPS)
            print(f"Pure Donchian_Rev({n})@{dm}: SR={r['sr']} (H1={r['h1_sr']},H2={r['h2_sr']}), BE={r['be_bps']}, tpy={r['tpy']}, flat={r['flat_d']}d, alpha={r['alpha_rmb']} | AG_SR={r_ag['sr']}", flush=True)

    rows = []

    # 2. 1day Stage 3: 基石 A = TSMOM(60)@LS, TSMOM(40)@LS, Donchian_Filtered_Rev(10)@LS
    gates_1d_au = build_causal_gates(au_1d, "1day")
    gates_1d_ag = build_causal_gates(ag_1d, "1day")
    bases_1d = [
        ("TSMOM(60)@LS", cp.tsmom_signal(au_1d, 60), cp.tsmom_signal(ag_1d, 60), ("MA_Trend", "HighVol", "LowVol", "HighER25", "ADX20")),
        ("TSMOM(40)@LS", cp.tsmom_signal(au_1d, 40), cp.tsmom_signal(ag_1d, 40), ("MA_Trend", "HighVol", "LowVol", "ADX20")),
        ("Donchian_Filt_Rev(10)@LS", STRATEGY_REGISTRY["Donchian_Filtered_Rev"].generate_positions(au_1d, {"n": 10}),
         STRATEGY_REGISTRY["Donchian_Filtered_Rev"].generate_positions(ag_1d, {"n": 10}), ("MA_Trend", "HighVol", "LowVol", "ADTM_Agree")),
    ]

    for bname, pos_a_au, pos_a_ag, gate_keys in bases_1d:
        base_r = eval_pos(pos_a_au, pos_a_au, au_1d, ann_1d_au, "1day", MULT_AU, COST_3BPS)
        base_ag = eval_pos(pos_a_ag, pos_a_ag, ag_1d, ann_1d_ag, "1day", MULT_AG, COST_3BPS)
        rows.append({
            "tf": "1day", "base": bname, "gate": "NONE", "mode": "base",
            "cost_bps": 3, "sr": base_r["sr"], "h1_sr": base_r["h1_sr"], "h2_sr": base_r["h2_sr"],
            "cal": base_r["cal"], "dd_pct": base_r["dd_pct"], "be_bps": base_r["be_bps"],
            "tpy": base_r["tpy"], "flat_d": base_r["flat_d"], "alpha_rmb": base_r["alpha_rmb"],
            "beats_rand_shift": np.nan, "beats_rand_runs": np.nan,
            "missed_gain": 0.0, "avoided_loss": 0.0, "ag_sr": base_ag["sr"],
            "tags": "|".join(base_r["diag"]["failure_tags"]),
        })
        for gk in gate_keys:
            cl_au, cs_au = gates_1d_au[gk]
            cl_ag, cs_ag = gates_1d_ag[gk]
            for gm in ("state_gate", "hard_and"):
                pos_ab = st.apply_gate_structure(pos_a_au, cl_au, cs_au, mode=gm)
                pos_ab_ag = st.apply_gate_structure(pos_a_ag, cl_ag, cs_ag, mode=gm)
                r = eval_pos(pos_ab, pos_a_au, au_1d, ann_1d_au, "1day", MULT_AU, COST_3BPS)
                r_ag = eval_pos(pos_ab_ag, pos_a_ag, ag_1d, ann_1d_ag, "1day", MULT_AG, COST_3BPS)
                # Exposure-matched random controls
                ctrl_shift = st.evaluate_gate_with_exposure_control(
                    pos_a_au, cl_au, au_1d, START, len(au_1d), ann_1d_au,
                    cond_short_b=cs_au, gate_mode=gm, cost_per_side=COST_3BPS,
                    n_rand=30, seed=42, random_method="exposure_shift",
                )
                ctrl_runs = st.evaluate_gate_with_exposure_control(
                    pos_a_au, cl_au, au_1d, START, len(au_1d), ann_1d_au,
                    cond_short_b=cs_au, gate_mode=gm, cost_per_side=COST_3BPS,
                    n_rand=30, seed=42, random_method="base_runs",
                )
                br_s = ctrl_shift["random_gate_control"]["ab_beats_rand_prob"]
                br_r = ctrl_runs["random_gate_control"]["ab_beats_rand_prob"]
                cf = r["diag"]["gate_counterfactual"] or {}
                mg = cf.get("missed_gain_pnl", 0.0)
                al = cf.get("avoided_loss_pnl", 0.0)
                sparse = r["tpy"] < ACTIVITY["1day"][0] or r["flat_d"] > ACTIVITY["1day"][1]
                passed = (not sparse) and (r["sr"] > base_r["sr"]) and ((br_s or 0) >= 0.65) and ((br_r or 0) >= 0.65) and r["alpha_rmb"] > 0
                status = "GATE_PASS" if passed else ("GATE_SPARSE" if sparse else "GATE_REJECT")
                st.log_research_trial(
                    SYMBOL, "1day", "Stage3_Gate", f"{bname}+{gk}", gm, "LS", status,
                    dev_sharpe=r["sr"], dev_calmar=r["cal"], alpha_vs_exp_hold=r["alpha_rmb"],
                    beats_rand_prob=br_s,
                    reason=f"base_SR={base_r['sr']}; br_shift={br_s}; br_runs={br_r}; miss={mg}; avoid={al}; ag_SR={r_ag['sr']}; flat={r['flat_d']}d",
                )
                rows.append({
                    "tf": "1day", "base": bname, "gate": gk, "mode": gm,
                    "cost_bps": 3, "sr": r["sr"], "h1_sr": r["h1_sr"], "h2_sr": r["h2_sr"],
                    "cal": r["cal"], "dd_pct": r["dd_pct"], "be_bps": r["be_bps"],
                    "tpy": r["tpy"], "flat_d": r["flat_d"], "alpha_rmb": r["alpha_rmb"],
                    "beats_rand_shift": br_s, "beats_rand_runs": br_r,
                    "missed_gain": mg, "avoided_loss": al, "ag_sr": r_ag["sr"],
                    "tags": "|".join(r["diag"]["failure_tags"]),
                })

    # 3. 1h Stage 3: 检验台账 SAR(0.02,0.20)@LS, HULLMA(20,40,6)@LS/LongOnly, KDJ(21,5,5)@LS/LongOnly 在 3bps & 1bps 下能否靠降换手/门控产生正 Alpha
    print("=== Running 1h Stage 3 Gate Screening ===", flush=True)
    ann_1h_au = re_eng.estimate_train_ann_factor(au_1h, len(au_1h), "1h")
    ann_1h_ag = re_eng.estimate_train_ann_factor(ag_1h, len(ag_1h), "1h")
    gates_1h_au = build_causal_gates(au_1h, "1h")
    gates_1h_ag = build_causal_gates(ag_1h, "1h")

    bases_1h = [
        ("SAR(0.02,0.20)@LS", STRATEGY_REGISTRY["SAR"].generate_positions(au_1h), STRATEGY_REGISTRY["SAR"].generate_positions(ag_1h)),
        ("HULLMA(20,40,6)@LS", STRATEGY_REGISTRY["HULLMA"].generate_positions(au_1h, {"n1": 20, "n2": 40, "n3": 6}),
         STRATEGY_REGISTRY["HULLMA"].generate_positions(ag_1h, {"n1": 20, "n2": 40, "n3": 6})),
        ("KDJ(21,5,5)@LS", STRATEGY_REGISTRY["KDJ"].generate_positions(au_1h, {"n": 21, "m1": 5, "m2": 5}),
         STRATEGY_REGISTRY["KDJ"].generate_positions(ag_1h, {"n": 21, "m1": 5, "m2": 5})),
    ]
    for bname, pos_a_au, pos_a_ag in bases_1h:
        base_r3 = eval_pos(pos_a_au, pos_a_au, au_1h, ann_1h_au, "1h", MULT_AU, COST_3BPS)
        base_r1 = eval_pos(pos_a_au, pos_a_au, au_1h, ann_1h_au, "1h", MULT_AU, COST_1BPS)
        base_ag1 = eval_pos(pos_a_ag, pos_a_ag, ag_1h, ann_1h_ag, "1h", MULT_AG, COST_1BPS)
        rows.append({
            "tf": "1h", "base": bname, "gate": "NONE", "mode": "base",
            "cost_bps": 1, "sr": base_r1["sr"], "h1_sr": base_r1["h1_sr"], "h2_sr": base_r1["h2_sr"],
            "cal": base_r1["cal"], "dd_pct": base_r1["dd_pct"], "be_bps": base_r1["be_bps"],
            "tpy": base_r1["tpy"], "flat_d": base_r1["flat_d"], "alpha_rmb": base_r1["alpha_rmb"],
            "beats_rand_shift": np.nan, "beats_rand_runs": np.nan,
            "missed_gain": 0.0, "avoided_loss": 0.0, "ag_sr": base_ag1["sr"],
            "tags": f"3bps_SR={base_r3['sr']}",
        })
        for gk in ("MA_Trend", "HighVol", "ADX20", "HighER25"):
            cl_au, cs_au = gates_1h_au[gk]
            cl_ag, cs_ag = gates_1h_ag[gk]
            pos_ab = st.apply_gate_structure(pos_a_au, cl_au, cs_au, mode="hard_and")
            pos_ab_ag = st.apply_gate_structure(pos_a_ag, cl_ag, cs_ag, mode="hard_and")
            r3 = eval_pos(pos_ab, pos_a_au, au_1h, ann_1h_au, "1h", MULT_AU, COST_3BPS)
            r1 = eval_pos(pos_ab, pos_a_au, au_1h, ann_1h_au, "1h", MULT_AU, COST_1BPS)
            r_ag1 = eval_pos(pos_ab_ag, pos_a_ag, ag_1h, ann_1h_ag, "1h", MULT_AG, COST_1BPS)
            ctrl_shift = st.evaluate_gate_with_exposure_control(
                pos_a_au, cl_au, au_1h, START, len(au_1h), ann_1h_au,
                cond_short_b=cs_au, gate_mode="hard_and", cost_per_side=COST_1BPS,
                n_rand=20, seed=42, random_method="exposure_shift",
            )
            br_s = ctrl_shift["random_gate_control"]["ab_beats_rand_prob"]
            cf = r1["diag"]["gate_counterfactual"] or {}
            mg, al = cf.get("missed_gain_pnl", 0.0), cf.get("avoided_loss_pnl", 0.0)
            sparse = r1["tpy"] < ACTIVITY["1h"][0] or r1["flat_d"] > ACTIVITY["1h"][1]
            status = "GATE_1BPS_PASS" if (not sparse and r1["sr"] > max(base_r1["sr"], 0.35) and (br_s or 0) >= 0.65 and r1["alpha_rmb"] > 0) else ("GATE_SPARSE" if sparse else "GATE_REJECT")
            st.log_research_trial(
                SYMBOL, "1h", "Stage3_Gate", f"{bname}+{gk}", "hard_and", "LS", status,
                dev_sharpe=r3["sr"], dev_calmar=r3["cal"], alpha_vs_exp_hold=r1["alpha_rmb"],
                beats_rand_prob=br_s,
                reason=f"1bps_SR={r1['sr']} (base={base_r1['sr']}); BE={r1['be_bps']}; br_shift={br_s}; ag_1bps_SR={r_ag1['sr']}; flat={r1['flat_d']}d",
            )
            rows.append({
                "tf": "1h", "base": bname, "gate": gk, "mode": "hard_and",
                "cost_bps": 1, "sr": r1["sr"], "h1_sr": r1["h1_sr"], "h2_sr": r1["h2_sr"],
                "cal": r1["cal"], "dd_pct": r1["dd_pct"], "be_bps": r1["be_bps"],
                "tpy": r1["tpy"], "flat_d": r1["flat_d"], "alpha_rmb": r1["alpha_rmb"],
                "beats_rand_shift": br_s, "beats_rand_runs": np.nan,
                "missed_gain": mg, "avoided_loss": al, "ag_sr": r_ag1["sr"],
                "tags": f"3bps_SR={r3['sr']}",
            })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT / "stage3_dev_gate_screening.csv", index=False, encoding="utf-8-sig")
    print("\n=== 1DAY STAGE 3 SUMMARY ===", flush=True)
    print(out_df[out_df["tf"] == "1day"].to_string(index=False), flush=True)
    print("\n=== 1H STAGE 3 SUMMARY (1bps view + 3bps tag) ===", flush=True)
    print(out_df[out_df["tf"] == "1h"].to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
