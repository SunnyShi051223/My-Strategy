# -*- coding: utf-8 -*-
"""
独立分支实验（Path A：黑色系 5 品种截面择优 / 共振过滤 vs 单品种基准，严格 Dev-Only [:dev_end]）
存储隔离路径：feature/experiments/Sector_CrossSection_Dev/
绝不改动 V3_1_Curated、sop_workspace、strategy 或任何品种主目录！
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from strategy import STRATEGY_REGISTRY, custom_primitives as cp
import research_engine as re_eng
import sop_toolkit as st
import strategy_diagnostics as sd

OUT_DIR = Path(__file__).resolve().parent
FERROUS_5 = ("焦炭主连", "焦煤主连", "铁矿主连", "螺纹主连", "热卷主连")
COST_3BPS = 0.0003


def load_dev_aligned(tf: str) -> Tuple[Dict[str, pd.DataFrame], Dict[str, int], Dict[str, float]]:
    raw_dfs, dev_ends, anns = {}, {}, {}
    min_end_dt = None
    for sym in FERROUS_5:
        df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
        sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=False)
        de = int(sp["dev_end"])
        dev_df = df.iloc[:de].copy().reset_index(drop=True)
        dev_df["_dt_naive"] = pd.to_datetime(dev_df["datetime"]).dt.tz_localize(None)
        dev_df["_tday"] = pd.DatetimeIndex(re_eng.map_futures_trading_day(dev_df["_dt_naive"]))
        last_tday = dev_df["_tday"].max()
        min_end_dt = last_tday if min_end_dt is None else min(min_end_dt, last_tday)
        raw_dfs[sym] = dev_df
        anns[sym] = float(re_eng.estimate_train_ann_factor(dev_df, len(dev_df), tf))

    for sym in FERROUS_5:
        d = raw_dfs[sym]
        d = d[d["_tday"] <= min_end_dt].reset_index(drop=True)
        raw_dfs[sym] = d
        dev_ends[sym] = len(d)
    return raw_dfs, dev_ends, anns


def build_daily_cross_sectional_signals(d1_dfs: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    严格基于昨日收盘 (t-1 = shift(1)) 构建黑色 5 品种截面状态表（按 trade_date 索引）：
      - 波动率标准化动量 score_{sym}_n{N}
      - 组内排名 rank_{sym}_n{N} in {1..5} (1=最强, 5=最弱)
      - 板块扩散度 bull_cnt_n{N} in {0..5}
      - 成材(螺纹+热卷) vs 原料(焦炭+焦煤+铁矿) 强弱差 finished_vs_raw_n{N}
    """
    panel = None
    for sym in FERROUS_5:
        df = d1_dfs[sym][["_tday", "close", "natr_14"]].copy()
        df = df.drop_duplicates("_tday", keep="last").sort_values("_tday").reset_index(drop=True)
        c_lag = df["close"].shift(1)
        natr_lag = df["natr_14"].shift(1).clip(lower=1e-4)
        out_sym = pd.DataFrame({"_tday": df["_tday"]})
        for n in (10, 20):
            mom_lag = c_lag / c_lag.shift(n) - 1.0
            out_sym[f"score_{sym}_{n}"] = mom_lag / natr_lag
            out_sym[f"up_{sym}_{n}"] = (mom_lag > 0.0).astype(float)
        panel = out_sym if panel is None else panel.merge(out_sym, on="_tday", how="inner")

    panel = panel.sort_values("_tday").reset_index(drop=True)
    for n in (10, 20):
        sc_cols = [f"score_{s}_{n}" for s in FERROUS_5]
        up_cols = [f"up_{s}_{n}" for s in FERROUS_5]
        sc_mat = panel[sc_cols].to_numpy(dtype=float)
        # rank: 1 = highest score, 5 = lowest score
        ranks = pd.DataFrame(sc_mat, columns=FERROUS_5).rank(axis=1, ascending=False, method="min")
        for s in FERROUS_5:
            panel[f"rank_{s}_{n}"] = ranks[s].to_numpy(dtype=float)
        panel[f"bull_cnt_{n}"] = panel[up_cols].sum(axis=1)
        fin = 0.5 * (panel[f"score_螺纹主连_{n}"] + panel[f"score_热卷主连_{n}"])
        raw = (panel[f"score_焦炭主连_{n}"] + panel[f"score_焦煤主连_{n}"] + panel[f"score_铁矿主连_{n}"]) / 3.0
        panel[f"fin_minus_raw_{n}"] = fin - raw
    return panel


def get_gate_masks_for_df(df: pd.DataFrame, sym: str, cs_panel: pd.DataFrame, gate_name: str) -> Tuple[np.ndarray, np.ndarray]:
    """将严格滞后 t-1 的日线截面信号按 _tday 对齐到目标 1day 或 1h df 的每根 Bar。"""
    merged = df[["_tday"]].merge(cs_panel, on="_tday", how="left")
    if gate_name.startswith("Leader_Top2_N"):
        n = int(gate_name.split("_N")[1])
        r = merged[f"rank_{sym}_{n}"].to_numpy(dtype=float)
        return (r <= 2.0), (r >= 4.0)
    if gate_name.startswith("Leader_Top1_N"):
        n = int(gate_name.split("_N")[1])
        r = merged[f"rank_{sym}_{n}"].to_numpy(dtype=float)
        return (r <= 1.0), (r >= 5.0)
    if gate_name.startswith("Breadth_4of5_N"):
        n = int(gate_name.split("_N")[1])
        bc = merged[f"bull_cnt_{n}"].to_numpy(dtype=float)
        return (bc >= 4.0), (bc <= 1.0)
    if gate_name.startswith("Breadth_3of5_N"):
        n = int(gate_name.split("_N")[1])
        bc = merged[f"bull_cnt_{n}"].to_numpy(dtype=float)
        return (bc >= 3.0), (bc <= 2.0)
    if gate_name.startswith("FinStrong_N"):
        n = int(gate_name.split("_N")[1])
        fmr = merged[f"fin_minus_raw_{n}"].to_numpy(dtype=float)
        return (fmr > 0.0), (fmr < 0.0)
    raise ValueError(gate_name)


def build_base_pos(df: pd.DataFrame, tf: str, base_name: str) -> np.ndarray:
    if base_name == "TSMOM(10)@LS":
        return cp.tsmom_signal(df, n=10)
    if base_name == "TSMOM(10)+Chand(14,3)@LS":
        return cp.compose_custom_strategy(df, cp.tsmom_signal(df, n=10), "chandelier", {"atr_n": 14, "atr_mult": 3.0})
    if base_name == "TSMOM(10)+Chand(14,3)@LongOnly":
        p = cp.compose_custom_strategy(df, cp.tsmom_signal(df, n=10), "chandelier", {"atr_n": 14, "atr_mult": 3.0})
        return np.where(p > 0, 1, 0).astype(np.int8)
    if base_name == "DMI(14,20)@LS":
        return STRATEGY_REGISTRY["DMI"].generate_positions(df, {"n": 14, "adx_limit": 20.0})
    if base_name == "DKX(20,10)@LS":
        return STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 20, "m": 10})
    if base_name == "GAP_CONT(1.5s,h10)@LS":
        return cp.gap_signal(df, k_sigma=1.5, n_vol=60, hold_bars=10, mode="cont")
    raise ValueError(base_name)


def sim_daily_notional_ret(df: pd.DataFrame, pos: np.ndarray, start_idx: int, ann: float) -> Tuple[pd.Series, dict]:
    """向量化精确复刻 simulate_1lot_ledger 的 bar_pnl 与开平统计 (按 close[t] 归一化为日收益率)。"""
    de = len(df)
    p = np.asarray(pos, dtype=np.int8)
    o = df["open"].to_numpy(float)
    c = df["close"].to_numpy(float)

    p_target = p[start_idx : de - 1].astype(float)
    p_prev = np.concatenate(([0.0], p[start_idx : de - 2].astype(float)))
    o_next = o[start_idx + 1 : de]
    c_cur = c[start_idx : de - 1]
    c_next = c[start_idx + 1 : de]

    turnover = np.abs(p_target - p_prev)
    cost = COST_3BPS * turnover * o_next
    bar_pnl = p_prev * (o_next - c_cur) + p_target * (c_next - o_next) - cost
    bar_ret = bar_pnl / np.maximum(c_cur, 1e-8)

    tdays = df["_tday"].iloc[start_idx + 1 : de].reset_index(drop=True)
    daily_ret = pd.Series(bar_ret, index=tdays).groupby(level=0).sum()

    # Exact entry/exit tracking for trade count and flat gap
    years = max((df["_tday"].iloc[-1] - df["_tday"].iloc[start_idx]).days / 365.25, 0.25)
    td_arr = df["_tday"].iloc[start_idx + 1 : de].to_numpy()
    changed = np.flatnonzero(p_target != p_prev)
    n_trades = 0
    in_dates, out_dates = [], []
    cur_p = 0
    cur_in = None
    for idx_k in changed:
        np_v = int(p_target[idx_k])
        dt_ev = td_arr[idx_k]
        if cur_p != 0 and cur_in is not None:
            n_trades += 1
            in_dates.append(cur_in)
            out_dates.append(dt_ev)
        if np_v != 0:
            cur_in = dt_ev
        else:
            cur_in = None
        cur_p = np_v
    if cur_p != 0 and cur_in is not None:
        n_trades += 1
        in_dates.append(cur_in)
        out_dates.append(td_arr[-1])

    tr_yr = round(n_trades / years, 2)
    max_gap = 0
    if n_trades >= 2:
        gaps = (np.array(in_dates[1:], dtype="datetime64[D]") - np.array(out_dates[:-1], dtype="datetime64[D]")).astype(int)
        max_gap = int(np.maximum(gaps, 0).max())
    return daily_ret, {"n_trades": n_trades, "tr_yr": tr_yr, "max_gap": max_gap}


def summarize_daily_ret(r: pd.Series) -> dict:
    arr = r.to_numpy(dtype=float)
    n = len(arr)
    if n < 20:
        return {"sr": 0.0, "ann_ret_pct": 0.0, "max_dd_pct": 0.0, "calmar": 0.0, "h1_sr": 0.0, "h2_sr": 0.0}
    sd_val = float(np.std(arr, ddof=1))
    sr = float((np.mean(arr) / sd_val) * np.sqrt(252.0)) if sd_val > 1e-12 else 0.0
    cum = np.cumsum(arr)
    ann_ret = float(np.mean(arr) * 252.0 * 100.0)
    peak = np.maximum.accumulate(np.concatenate(([0.0], cum)))[1:]
    dd = peak - cum
    max_dd = float(np.max(dd) * 100.0)
    cal = float(ann_ret / max_dd) if max_dd > 1e-6 else 0.0
    mid = n // 2
    r1, r2 = arr[:mid], arr[mid:]
    sr1 = float((np.mean(r1) / np.std(r1, ddof=1)) * np.sqrt(252.0)) if np.std(r1, ddof=1) > 1e-12 else 0.0
    sr2 = float((np.mean(r2) / np.std(r2, ddof=1)) * np.sqrt(252.0)) if np.std(r2, ddof=1) > 1e-12 else 0.0
    return {
        "sr": round(sr, 4),
        "ann_ret_pct": round(ann_ret, 2),
        "max_dd_pct": round(max_dd, 2),
        "calmar": round(cal, 4),
        "h1_sr": round(sr1, 4),
        "h2_sr": round(sr2, 4),
    }


def main():
    d1_dfs, d1_ends, d1_anns = load_dev_aligned("1day")
    h1_dfs, h1_ends, h1_anns = load_dev_aligned("1h")
    cs_panel = build_daily_cross_sectional_signals(d1_dfs)

    print(f"Aligned Dev 1day: {d1_dfs['焦炭主连']['_tday'].min().date()} -> {d1_dfs['焦炭主连']['_tday'].max().date()} ({len(d1_dfs['焦炭主连'])} bars)")
    print(f"Aligned Dev 1h:   {h1_dfs['焦炭主连']['_tday'].min().date()} -> {h1_dfs['焦炭主连']['_tday'].max().date()} ({len(h1_dfs['焦炭主连'])} bars)")

    gates = [
        "NONE",
        "Leader_Top2_N10", "Leader_Top2_N20",
        "Leader_Top1_N10", "Leader_Top1_N20",
        "Breadth_4of5_N10", "Breadth_4of5_N20",
        "Breadth_3of5_N10", "Breadth_3of5_N20",
        "FinStrong_N10", "FinStrong_N20",
    ]

    specs = [
        ("1day", "TSMOM(10)@LS", 80, 10.0, 120),
        ("1day", "TSMOM(10)+Chand(14,3)@LS", 80, 10.0, 120),
        ("1day", "TSMOM(10)+Chand(14,3)@LongOnly", 80, 10.0, 120),
        ("1day", "DMI(14,20)@LS", 80, 10.0, 120),
        ("1h", "DKX(20,10)@LS", 360, 25.0, 45),
        ("1h", "GAP_CONT(1.5s,h10)@LS", 360, 25.0, 45),
    ]

    rows = []
    for tf, base_name, s0, min_tr_yr, max_gap_lim in specs:
        dfs = d1_dfs if tf == "1day" else h1_dfs
        anns = d1_anns if tf == "1day" else h1_anns
        base_positions = {sym: build_base_pos(dfs[sym], tf, base_name) for sym in FERROUS_5}

        # Baseline first
        base_port_rets = []
        base_sym_stats = {}
        for sym in FERROUS_5:
            r, tr_info = sim_daily_notional_ret(dfs[sym], base_positions[sym], s0, anns[sym])
            base_port_rets.append(r)
            base_sym_stats[sym] = {**summarize_daily_ret(r), **tr_info}
        base_port = pd.concat(base_port_rets, axis=1).fillna(0.0).mean(axis=1)
        base_port_sum = summarize_daily_ret(base_port)
        j_base = base_sym_stats["焦炭主连"]
        rows.append({
            "tf": tf, "base": base_name, "gate": "NONE", "mode": "baseline",
            "port_sr": base_port_sum["sr"], "port_h1": base_port_sum["h1_sr"], "port_h2": base_port_sum["h2_sr"],
            "port_calmar": base_port_sum["calmar"], "port_dd_pct": base_port_sum["max_dd_pct"], "port_ann_pct": base_port_sum["ann_ret_pct"],
            "j_sr": j_base["sr"], "j_dd_pct": j_base["max_dd_pct"], "j_tr_yr": j_base["tr_yr"], "j_gap": j_base["max_gap"],
            "min_sym_tr_yr": min(v["tr_yr"] for v in base_sym_stats.values()),
            "max_sym_gap": max(v["max_gap"] for v in base_sym_stats.values()),
            "n_improved_syms": 0, "beats_rand_j": None,
            "pass_activity": True,
        })
        print(f"\n=== [{tf}] {base_name} BASELINE | Port SR={base_port_sum['sr']:.3f} (H1={base_port_sum['h1_sr']:.3f},H2={base_port_sum['h2_sr']:.3f}) DD={base_port_sum['max_dd_pct']:.2f}% Cal={base_port_sum['calmar']:.3f} | J_SR={j_base['sr']:.3f} tr/yr={j_base['tr_yr']} gap={j_base['max_gap']}d ===")

        for gname in gates[1:]:
            for mode in ("state_gate", "hard_and"):
                port_rets = []
                sym_stats = {}
                improved = 0
                for sym in FERROUS_5:
                    gl, gs = get_gate_masks_for_df(dfs[sym], sym, cs_panel, gname)
                    if "LongOnly" in base_name:
                        gs = np.zeros_like(gl, dtype=bool)
                    gp = st.apply_gate_structure(base_positions[sym], gl, gs, mode=mode)
                    if "LongOnly" in base_name:
                        gp = np.where(gp > 0, 1, 0).astype(np.int8)
                    r, tr_info = sim_daily_notional_ret(dfs[sym], gp, s0, anns[sym])
                    port_rets.append(r)
                    s_sum = summarize_daily_ret(r)
                    sym_stats[sym] = {**s_sum, **tr_info}
                    if s_sum["sr"] > base_sym_stats[sym]["sr"] + 0.02:
                        improved += 1

                port = pd.concat(port_rets, axis=1).fillna(0.0).mean(axis=1)
                p_sum = summarize_daily_ret(port)
                min_tr = min(v["tr_yr"] for v in sym_stats.values())
                max_g = max(v["max_gap"] for v in sym_stats.values())
                pass_act = (min_tr >= min_tr_yr) and (max_g <= max_gap_lim)

                # Defer random gate control to only top overall winners after loop (fast & clean)
                beats_j = None

                js = sym_stats["焦炭主连"]
                rows.append({
                    "tf": tf, "base": base_name, "gate": gname, "mode": mode,
                    "port_sr": p_sum["sr"], "port_h1": p_sum["h1_sr"], "port_h2": p_sum["h2_sr"],
                    "port_calmar": p_sum["calmar"], "port_dd_pct": p_sum["max_dd_pct"], "port_ann_pct": p_sum["ann_ret_pct"],
                    "j_sr": js["sr"], "j_dd_pct": js["max_dd_pct"], "j_tr_yr": js["tr_yr"], "j_gap": js["max_gap"],
                    "min_sym_tr_yr": min_tr, "max_sym_gap": max_g,
                    "n_improved_syms": improved, "beats_rand_j": beats_j,
                    "pass_activity": pass_act,
                })
                if p_sum["sr"] > base_port_sum["sr"] + 0.02 or js["sr"] > j_base["sr"] + 0.08:
                    tag = "ACT_OK" if pass_act else "SPARSE"
                    print(f"  + {gname:18s} [{mode:10s}] {tag:6s} | Port SR={p_sum['sr']:.3f} (H1={p_sum['h1_sr']:.3f},H2={p_sum['h2_sr']:.3f}) DD={p_sum['max_dd_pct']:.2f}% Cal={p_sum['calmar']:.3f} imp={improved}/5 | J_SR={js['sr']:.3f} tr={js['tr_yr']} gap={js['max_gap']}d beatsRandJ={beats_j}")

    out_df = pd.DataFrame(rows)
    out_csv = OUT_DIR / "ferrous_path_a_dev_summary.csv"
    out_df.to_csv(out_csv, index=False, encoding="utf-8-sig")

    # Top discoveries summary JSON
    winners = out_df[(out_df["mode"] != "baseline") & (out_df["pass_activity"])].copy()
    base_df = out_df[out_df["mode"] == "baseline"][["tf", "base", "port_sr", "port_calmar", "j_sr"]].rename(
        columns={"port_sr": "base_port_sr", "port_calmar": "base_port_cal", "j_sr": "base_j_sr"}
    )
    winners = winners.merge(base_df, on=["tf", "base"], how="left")
    winners["delta_port_sr"] = (winners["port_sr"] - winners["base_port_sr"]).round(4)
    winners["delta_j_sr"] = (winners["j_sr"] - winners["base_j_sr"]).round(4)
    top_port = winners.sort_values("delta_port_sr", ascending=False).head(10).to_dict(orient="records")
    top_j = winners.sort_values("delta_j_sr", ascending=False).head(10).to_dict(orient="records")

    rep = {
        "experiment": "Sector_CrossSection_Dev_Ferrous5",
        "varieties": list(FERROUS_5),
        "strict_dev_only": True,
        "1day_dev_range": f"{d1_dfs['焦炭主连']['_tday'].min().date()} ~ {d1_dfs['焦炭主连']['_tday'].max().date()}",
        "1h_dev_range": f"{h1_dfs['焦炭主连']['_tday'].min().date()} ~ {h1_dfs['焦炭主连']['_tday'].max().date()}",
        "total_trials": int(len(out_df)),
        "top_portfolio_improvements": top_port,
        "top_coke_improvements": top_j,
    }
    (OUT_DIR / "ferrous_path_a_dev_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nSAVED:", out_csv)


if __name__ == "__main__":
    main()
