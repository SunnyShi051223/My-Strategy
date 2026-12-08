# -*- coding: utf-8 -*-
"""
单品种定制策略 SOP 工具箱 (配合 sop/SOP_Core.md 使用):
  1. Dev-only 画像与前置行为响应 (build_dev_stage1_dossier): 严格封存 Holdout
  2. GATE 四种结构与同暴露随机对照 / Alpha-Beta 拆解 (evaluate_gate_with_exposure_control)
  3. WT8 信号明细 CSV 解析与逐日盯市权益重建 (reconstruct_wt8_daily_mtm)
  4. 研究预算检查与全量试验台账 (log_research_trial / check_research_budget)
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from io import BytesIO
from itertools import islice
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from research_engine import (
    INIT_CAPITAL,
    PURGE_BARS,
    _build_trading_day_codes,
    _hurst_dfa,
    _sf,
    _vr_val,
    calc_bar_trade_stats,
    compute_dev_holdout_split,
    estimate_train_ann_factor,
    eval_fast_1lot_metrics,
    eval_fast_1lot_metrics_with_fees,
    map_futures_trading_day,
    resolve_variety_execution_config,
    simulate_1lot_ledger,
)
from variety_specs import describe_variety_fee, get_variety_spec

WORKDIR = Path(__file__).resolve().parent
FEATURE_DIR = WORKDIR / "feature"
SOP_WORKSPACE_DIR = FEATURE_DIR / "experiments" / "V3_1_Curated" / "sop_workspace"

DEFAULT_BUDGET = {
    "max_base_per_tf": 5,
    "max_filters_per_base": 5,
    "max_rounds": 3,
    "max_frozen_per_tf": 3,
}


def _safe_corr(a: np.ndarray, b: np.ndarray) -> Optional[float]:
    m = np.isfinite(a) & np.isfinite(b)
    if np.sum(m) < 20:
        return None
    sa, sb = np.std(a[m]), np.std(b[m])
    if sa <= 1e-12 or sb <= 1e-12:
        return 0.0
    return round(float(np.corrcoef(a[m], b[m])[0, 1]), 4)


def compute_dev_stat_profile(ts_df: pd.DataFrame, dev_end: int, timeframe: str, holdout_start: int) -> dict:
    """严格仅基于 [0 : dev_end] 计算品种开发期统计画像与冲突提示，禁止读取 Holdout。"""
    df = ts_df.iloc[:dev_end].copy()
    ann_factor = estimate_train_ann_factor(df, len(df), timeframe)
    c = df["close"].to_numpy(dtype=float)
    r = df["log_ret"].dropna().to_numpy(dtype=float) if "log_ret" in df.columns else np.diff(np.log(np.maximum(c, 1e-8)))

    ret_mean_ann = float(np.mean(r) * ann_factor) if len(r) > 10 else 0.0
    ret_std_ann = float(np.std(r, ddof=1) * np.sqrt(ann_factor)) if len(r) > 10 else 0.0
    dfa = _hurst_dfa(r)
    vr5 = _vr_val(r, 5)
    vr20 = _vr_val(r, 20)
    acf1 = _safe_corr(r[:-1], r[1:]) if len(r) > 25 else None

    er10 = float(df["er_10"].median()) if "er_10" in df.columns and df["er_10"].notna().any() else None
    er20 = float(df["er_20"].median()) if "er_20" in df.columns and df["er_20"].notna().any() else None
    wick_med = float(df["wick_ratio"].median()) if "wick_ratio" in df.columns and df["wick_ratio"].notna().any() else None
    spec_med = float(df["spec_ratio"].median()) if "spec_ratio" in df.columns and df["spec_ratio"].notna().any() else None

    ov_ratio = None
    if "overnight_ret" in df.columns and "intraday_ret" in df.columns:
        ov_v = float(np.var(df["overnight_ret"].dropna())) if df["overnight_ret"].notna().sum() > 10 else 0.0
        in_v = float(np.var(df["intraday_ret"].dropna())) if df["intraday_ret"].notna().sum() > 10 else 0.0
        ov_ratio = round(ov_v / max(ov_v + in_v, 1e-12), 4)

    doi = df["delta_oi"].to_numpy(dtype=float) if "delta_oi" in df.columns else np.full(len(df), np.nan)
    lr_full = df["log_ret"].to_numpy(dtype=float) if "log_ret" in df.columns else np.concatenate(([np.nan], np.diff(np.log(np.maximum(c, 1e-8)))))
    vol = df["volume"].to_numpy(dtype=float)
    corr_ret_doi = _safe_corr(lr_full, doi)
    corr_doi_next = _safe_corr(doi[:-1], lr_full[1:]) if len(df) > 25 else None
    corr_vol_absr = _safe_corr(vol, np.abs(lr_full))

    dt_idx = pd.DatetimeIndex(pd.to_datetime(df["datetime"]))
    has_night = bool((dt_idx.hour >= 20).any()) if timeframe == "1h" else None

    contradictions = []
    if dfa is not None and np.isfinite(dfa) and abs(dfa - 0.50) < 0.04 and abs(ret_mean_ann) > 0.08:
        contradictions.append("存在明显历史年化漂移，但 DFA 接近随机游走，需拆解 Alpha 与漂移 Beta")
    if vr5 is not None and np.isfinite(vr5) and 0.94 <= vr5 <= 1.06 and vr20 is not None and np.isfinite(vr20) and 0.90 <= vr20 <= 1.10:
        contradictions.append("线性方差比接近随机游走，趋势或均值回归均需条件收益拆解而非盲猜")
    if corr_doi_next is not None and abs(corr_doi_next) < 0.03:
        contradictions.append("持仓变化对下期收益的线性领先预测弱，不宜单独用增减仓作入场信号")

    return {
        "timeframe": timeframe,
        "as_of_date": str(df["datetime"].iloc[-1]),
        "dev_bars": int(dev_end),
        "holdout_start_idx": int(holdout_start),
        "holdout_start_time_sealed": str(ts_df["datetime"].iloc[holdout_start]) if 0 <= holdout_start < len(ts_df) else None,
        "ann_factor_dev": round(float(ann_factor), 2),
        "avg_volume_dev": round(float(np.mean(vol)), 2),
        "avg_close_oi_dev": round(float(df["close_oi"].mean()), 2) if "close_oi" in df.columns else None,
        "zero_vol_ratio_dev": round(float((vol == 0).mean()), 4),
        "ret_mean_ann_dev": round(ret_mean_ann, 4),
        "ret_std_ann_dev": round(ret_std_ann, 4),
        "hurst_dfa_dev": round(float(dfa), 4) if dfa is not None and np.isfinite(dfa) else None,
        "vr_5_dev": round(float(vr5), 4) if vr5 is not None and np.isfinite(vr5) else None,
        "vr_20_dev": round(float(vr20), 4) if vr20 is not None and np.isfinite(vr20) else None,
        "acf_1_dev": acf1,
        "er_10_med_dev": round(er10, 4) if er10 is not None else None,
        "er_20_med_dev": round(er20, 4) if er20 is not None else None,
        "wick_ratio_med_dev": round(wick_med, 4) if wick_med is not None else None,
        "spec_ratio_med_dev": round(spec_med, 4) if spec_med is not None else None,
        "overnight_var_ratio_dev": ov_ratio,
        "has_night_session_dev": has_night,
        "corr_ret_doi_dev": corr_ret_doi,
        "corr_doi_next_ret_dev": corr_doi_next,
        "corr_vol_absret_dev": corr_vol_absr,
        "evidence_contradictions": contradictions,
    }


def compute_dev_behavior_response(
    ts_df: pd.DataFrame, dev_end: int, timeframe: str, horizons: Tuple[int, ...] = (1, 5, 10, 20)
) -> pd.DataFrame:
    """
    严格仅在开发期 [0 : dev_end] 内统计各类市场行为/形态发生后的条件前向收益 (bps, 次根开盘入场)。
    """
    df = ts_df.iloc[:dev_end].reset_index(drop=True)
    n = len(df)
    max_h = max(horizons)
    if n < 60 + max_h:
        return pd.DataFrame()

    o = df["open"].to_numpy(dtype=float)
    h = df["high"].to_numpy(dtype=float)
    l = df["low"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)
    v = df["volume"].to_numpy(dtype=float)
    cs = pd.Series(c, dtype=float)
    hs = pd.Series(h, dtype=float)
    ls = pd.Series(l, dtype=float)
    vs = pd.Series(v, dtype=float)

    h_prev = np.concatenate(([np.nan], h[:-1]))
    l_prev = np.concatenate(([np.nan], l[:-1]))
    outside = (h > h_prev) & (l < l_prev)

    hi20_prev = hs.rolling(20, min_periods=20).max().shift(1).to_numpy(dtype=float)
    lo20_prev = ls.rolling(20, min_periods=20).min().shift(1).to_numpy(dtype=float)
    ma20 = cs.rolling(20, min_periods=20).mean()
    sd20 = cs.rolling(20, min_periods=20).std(ddof=1).replace(0, np.nan)
    z20 = ((cs - ma20) / sd20).to_numpy(dtype=float)
    v_ma20 = vs.rolling(20, min_periods=20).mean().shift(1).to_numpy(dtype=float)

    er20 = df["er_20"].to_numpy(dtype=float) if "er_20" in df.columns else np.full(n, np.nan)
    natr14 = df["natr_14"].to_numpy(dtype=float) if "natr_14" in df.columns else np.full(n, np.nan)
    ov_ret = df["overnight_ret"].to_numpy(dtype=float) if "overnight_ret" in df.columns else np.full(n, np.nan)
    oi_chg = df["oi_chg_pct"].to_numpy(dtype=float) if "oi_chg_pct" in df.columns else np.full(n, np.nan)
    oi_q80 = pd.Series(oi_chg).rolling(120, min_periods=30).quantile(0.80).shift(1).to_numpy(dtype=float)

    log_price = np.log(cs.where(cs > 0))
    bar_ret = df["log_ret"] if "log_ret" in df else log_price.diff()
    gap_ret = df["overnight_ret"] if "overnight_ret" in df else np.log(o) - log_price.shift(1)
    shock_scale = bar_ret.rolling(20, min_periods=15).std().shift(1)
    gap_scale = gap_ret.rolling(60, min_periods=20).std().shift(1)
    shock_z = bar_ret / shock_scale.where(shock_scale > 1e-12)
    gap_z = gap_ret / gap_scale.where(gap_scale > 1e-12)

    triggers: List[Tuple[str, np.ndarray, int]] = [
        ("OutsideBar_Bull(+1)", outside & (c > o), 1),
        ("OutsideBar_Bear(-1)", outside & (c < o), -1),
        ("OutsideBar_Bull_HighER(+1)", outside & (c > o) & (er20 >= 0.25), 1),
        ("OutsideBar_Bull_LowER(+1)", outside & (c > o) & (er20 < 0.25), 1),
        ("Breakout20_High(+1)", c > hi20_prev, 1),
        ("Breakout20_Low(-1)", c < lo20_prev, -1),
        ("ZScore20_High_Revert(-1)", z20 > 2.0, -1),
        ("ZScore20_Low_Revert(+1)", z20 < -2.0, 1),
        ("VolSpike2x_Up(+1)", (v > 2.0 * v_ma20) & (c > o), 1),
        ("VolSpike2x_Down(-1)", (v > 2.0 * v_ma20) & (c < o), -1),
        ("OISurge_Up(+1)", (oi_chg > oi_q80) & (c > o), 1),
        ("OISurge_Down(-1)", (oi_chg > oi_q80) & (c < o), -1),
        ("GapUp_Cont(+1)", ov_ret > 1.5 * natr14, 1),
        ("GapDown_Cont(-1)", ov_ret < -1.5 * natr14, -1),
        ("GapUp_1p5Sigma_Cont(+1)", gap_z >= 1.5, 1),
        ("GapDown_1p5Sigma_Cont(-1)", gap_z <= -1.5, -1),
        ("ShockUp_2Sigma_Cont(+1)", shock_z >= 2.0, 1),
        ("ShockDown_2Sigma_Cont(-1)", shock_z <= -2.0, -1),
    ]

    rows = []
    valid_slice = slice(30, n - max_h)
    for bname, mask, sig in triggers:
        idxs = np.where(mask[valid_slice])[0] + 30
        if len(idxs) < 8:
            continue
        entry = o[idxs + 1]
        ok = np.isfinite(entry) & (entry > 0)
        idxs, entry = idxs[ok], entry[ok]
        if len(idxs) < 8:
            continue

        row = {"timeframe": timeframe, "behavior_event": bname, "eval_dir": sig, "n_events": int(len(idxs))}
        for hz in horizons:
            ex = c[idxs + hz]
            ret_bps = sig * (ex - entry) / entry * 10000.0
            row[f"mean_bps_h{hz}"] = round(float(np.mean(ret_bps)), 2)
            row[f"hit_h{hz}"] = round(float(np.mean(ret_bps > 0)), 4)
        # h=10 MFE/MAE ratio
        if 10 in horizons:
            mfes, maes = [], []
            for ti, ep in zip(idxs, entry):
                hi_w = np.max(h[ti + 1 : ti + 11])
                lo_w = np.min(l[ti + 1 : ti + 11])
                if sig > 0:
                    mfes.append((hi_w - ep) / ep * 10000.0)
                    maes.append((ep - lo_w) / ep * 10000.0)
                else:
                    mfes.append((ep - lo_w) / ep * 10000.0)
                    maes.append((hi_w - ep) / ep * 10000.0)
            row["mfe_mae_h10"] = round(float(np.mean(mfes) / max(np.mean(maes), 1e-6)), 3)
        rows.append(row)
    return pd.DataFrame(rows)


def _nw_tstat(x: np.ndarray, max_lag: int = 1) -> float:
    """Newey-West HAC t 统计量，防止重叠持有期 h 制造虚假高 t 值。"""
    arr = np.asarray(x, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 15:
        return 0.0
    mu = float(np.mean(arr))
    d = arr - mu
    gamma0 = float(np.dot(d, d) / n)
    var = gamma0
    lags = min(max(int(max_lag), 0), max(n // 5, 1))
    for k in range(1, lags + 1):
        w = 1.0 - k / (lags + 1.0)
        gk = float(np.dot(d[k:], d[:-k]) / n)
        var += 2.0 * w * gk
    se = np.sqrt(max(var / n, 1e-18))
    return float(mu / se)


def compute_dev_multiscale_matrix(
    ts_df: pd.DataFrame,
    dev_end: int,
    timeframe: str,
    lookbacks: Tuple[int, ...] = (5, 10, 20, 40, 60),
    horizons: Tuple[int, ...] = (1, 3, 5, 10, 20),
) -> pd.DataFrame:
    """
    L3 多尺度市场行为原语响应矩阵 (严格仅使用 [0 : dev_end]):
      - Momentum: sign(C_t/C_{t-n}-1) 顺势持有 h 根 (O_{t+1} -> C_{t+h})
      - Deviation_Revert_Long / Short: (ln C - MA_n)/STD_n 极端偏离(±2σ)回归
      - Breakout: n 根极值通道突破顺势
      同步汇报扣长期漂移超额收益 (excess_vs_drift_bps) 与 Newey-West HAC t 值。
    """
    df = ts_df.iloc[:dev_end].copy().reset_index(drop=True)
    n_len = len(df)
    max_n = max(lookbacks)
    max_h = max(horizons)
    if n_len < max_n + max_h + 20:
        return pd.DataFrame()

    o = df["open"].to_numpy(dtype=float)
    h_px = df["high"].to_numpy(dtype=float)
    l_px = df["low"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)
    log_c = np.log(np.maximum(c, 1e-8))
    c_ser = pd.Series(c)
    lc_ser = pd.Series(log_c)
    h_ser = pd.Series(h_px)
    l_ser = pd.Series(l_px)

    # 预先计算各持有期从次根开盘成交的前向收益 R_{t,h}^{exec} (bps) 及无条件漂移基线
    fwd_bps: Dict[int, np.ndarray] = {}
    drift_bps: Dict[int, float] = {}
    entry = np.concatenate((o[1:], [np.nan]))
    ok_e = np.isfinite(entry) & (entry > 0)
    for hz in horizons:
        ex = np.concatenate((c[hz:], np.full(hz, np.nan)))
        r = np.where(ok_e & np.isfinite(ex), (ex - entry) / np.maximum(entry, 1e-8) * 10000.0, np.nan)
        fwd_bps[hz] = r
        valid_r = r[max_n : n_len - max_h]
        drift_bps[hz] = float(np.nanmean(valid_r)) if np.isfinite(valid_r).any() else 0.0

    rows = []
    sl = slice(max_n, n_len - max_h)

    def _record(prim: str, lb: int, hz: int, sig: np.ndarray, idxs: np.ndarray):
        if len(idxs) < 15:
            return
        r_raw = fwd_bps[hz][idxs]
        ok = np.isfinite(r_raw)
        if np.sum(ok) < 15:
            return
        s_ok = sig[idxs][ok]
        r_ok = r_raw[ok]
        strat_ret = s_ok * r_ok
        excess = s_ok * (r_ok - drift_bps[hz])
        t_val = _nw_tstat(strat_ret, max_lag=hz)
        rows.append({
            "timeframe": timeframe,
            "primitive": prim,
            "lookback_n": int(lb),
            "horizon_h": int(hz),
            "n_obs": int(len(strat_ret)),
            "mean_bps": round(float(np.mean(strat_ret)), 2),
            "excess_vs_drift_bps": round(float(np.mean(excess)), 2),
            "hit_rate": round(float(np.mean(strat_ret > 0)), 4),
            "nw_t_stat": round(t_val, 2),
            "is_sig_2t": bool(abs(t_val) >= 2.0),
        })

    for lb in lookbacks:
        mom = c_ser.pct_change(lb).to_numpy(dtype=float)
        sig_m = np.where(mom > 0, 1.0, np.where(mom < 0, -1.0, 0.0))
        idx_m = np.where((sig_m != 0) & (np.arange(n_len) >= max_n) & (np.arange(n_len) < n_len - max_h))[0]

        mu = lc_ser.rolling(lb, min_periods=lb).mean().to_numpy(dtype=float)
        sd = lc_ser.rolling(lb, min_periods=lb).std(ddof=1).to_numpy(dtype=float)
        z = np.where(sd > 1e-12, (log_c - mu) / sd, np.nan)
        idx_zl = np.where((z < -2.0) & (np.arange(n_len) >= max_n) & (np.arange(n_len) < n_len - max_h))[0]
        idx_zs = np.where((z > 2.0) & (np.arange(n_len) >= max_n) & (np.arange(n_len) < n_len - max_h))[0]

        for hz in horizons:
            _record("Momentum", lb, hz, sig_m, idx_m)
            _record("Deviation_Revert_Long", lb, hz, np.ones(n_len), idx_zl)
            _record("Deviation_Revert_Short", lb, hz, -np.ones(n_len), idx_zs)

        if lb >= 10:
            hi_prev = h_ser.rolling(lb, min_periods=lb).max().shift(1).to_numpy(dtype=float)
            lo_prev = l_ser.rolling(lb, min_periods=lb).min().shift(1).to_numpy(dtype=float)
            sig_bo = np.where(c > hi_prev, 1.0, np.where(c < lo_prev, -1.0, 0.0))
            idx_bo = np.where((sig_bo != 0) & (np.arange(n_len) >= max_n) & (np.arange(n_len) < n_len - max_h))[0]
            for hz in horizons:
                if hz >= 5:
                    _record("Breakout", lb, hz, sig_bo, idx_bo)

    return pd.DataFrame(rows)


def compute_dev_shock_and_quadrants(ts_df: pd.DataFrame, dev_end: int, timeframe: str) -> dict:
    """
    L2/L3 状态与极端冲击响应表 (严格 Dev-only):
      1. 波动率标准化冲击 Shock_t = r_t / sigma_{t-1} (1~2σ, 2~3σ, >3σ 分多空)
      2. 隔夜跳空冲击 (|gap| > 1.5σ 上/下跳空后续延续 vs 回补)
      3. 因果 2x2 状态象限 (High/Low Vol x High/Low ER) 下的漂移、动量(20,10)与回归(20,5)
    """
    df = ts_df.iloc[:dev_end].copy().reset_index(drop=True)
    n_len = len(df)
    if n_len < 160:
        return {"sufficient": False}

    o = df["open"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)
    lr = df["log_ret"].to_numpy(dtype=float) if "log_ret" in df.columns else np.concatenate(([0.0], np.diff(np.log(np.maximum(c, 1e-8)))))
    sigma_lag = pd.Series(lr).rolling(20, min_periods=15).std(ddof=1).shift(1).to_numpy(dtype=float)
    shock = np.where(sigma_lag > 1e-12, lr / sigma_lag, np.nan)

    entry = np.concatenate((o[1:], [np.nan]))
    ok_e = np.isfinite(entry) & (entry > 0)
    fwd = {}
    for hz in (1, 5, 10, 20):
        ex = np.concatenate((c[hz:], np.full(hz, np.nan)))
        fwd[hz] = np.where(ok_e & np.isfinite(ex), (ex - entry) / np.maximum(entry, 1e-8) * 10000.0, np.nan)

    valid_idx = (np.arange(n_len) >= 40) & (np.arange(n_len) < n_len - 20)
    shock_rows = []
    buckets = [
        ("Up_1_2s", 1.0, 2.0, 1.0), ("Up_2_3s", 2.0, 3.0, 1.0), ("Up_gt3s", 3.0, 99.0, 1.0),
        ("Down_1_2s", -2.0, -1.0, -1.0), ("Down_2_3s", -3.0, -2.0, -1.0), ("Down_gt3s", -99.0, -3.0, -1.0),
    ]
    for bname, lo_b, hi_b, d in buckets:
        idxs = np.where(valid_idx & np.isfinite(shock) & (shock >= lo_b) & (shock < hi_b))[0]
        if len(idxs) < 8:
            continue
        rec = {"bucket": bname, "dir": int(d), "n_events": int(len(idxs))}
        for hz in (1, 5, 10, 20):
            r = d * fwd[hz][idxs]
            rec[f"cont_bps_h{hz}"] = round(float(np.nanmean(r)), 1)
            rec[f"cont_hit_h{hz}"] = round(float(np.nanmean(r > 0)), 3)
        shock_rows.append(rec)

    # 隔夜跳空冲击
    gap_rows = []
    if "overnight_ret" in df.columns:
        ov = df["overnight_ret"].to_numpy(dtype=float)
        ov_sd = pd.Series(ov).rolling(60, min_periods=20).std(ddof=1).shift(1).to_numpy(dtype=float)
        ov_z = np.where(ov_sd > 1e-12, ov / ov_sd, np.nan)
        for gname, mask, d in (
            ("GapUp_gt1.5s", valid_idx & (ov_z > 1.5), 1.0),
            ("GapDown_lt1.5s", valid_idx & (ov_z < -1.5), -1.0),
        ):
            idxs = np.where(mask)[0]
            if len(idxs) >= 8:
                gap_rows.append({
                    "gap_event": gname, "n_events": int(len(idxs)),
                    "cont_bps_h1": round(float(np.nanmean(d * fwd[1][idxs])), 1),
                    "cont_bps_h5": round(float(np.nanmean(d * fwd[5][idxs])), 1),
                    "cont_bps_h10": round(float(np.nanmean(d * fwd[10][idxs])), 1),
                })

    # 因果 2x2 市场状态象限
    win_q = 120 if timeframe == "1day" else 360
    min_q = 40 if timeframe == "1day" else 120
    natr = pd.Series(df["natr_14"].to_numpy(float)) if "natr_14" in df.columns else pd.Series(sigma_lag)
    er20 = pd.Series(df["er_20"].to_numpy(float)) if "er_20" in df.columns else (pd.Series(c).diff(20).abs() / pd.Series(c).diff().abs().rolling(20).sum())
    vm = natr.rolling(win_q, min_periods=min_q).median().shift(1).to_numpy(float)
    em = er20.rolling(win_q, min_periods=min_q).median().shift(1).to_numpy(float)
    v_a, e_a = natr.to_numpy(float), er20.to_numpy(float)
    ok_q = valid_idx & np.isfinite(vm) & np.isfinite(em) & np.isfinite(v_a) & np.isfinite(e_a)

    mom20 = pd.Series(c).pct_change(20).to_numpy(float)
    sig_m20 = np.where(mom20 > 0, 1.0, np.where(mom20 < 0, -1.0, np.nan))
    lc = np.log(np.maximum(c, 1e-8))
    z20 = ((pd.Series(lc) - pd.Series(lc).rolling(20).mean()) / pd.Series(lc).rolling(20).std(ddof=1)).to_numpy(float)

    quad_out = {}
    for qlbl, qmask in (
        ("HighVol_HighER", ok_q & (v_a >= vm) & (e_a >= em)),
        ("HighVol_LowER", ok_q & (v_a >= vm) & (e_a < em)),
        ("LowVol_HighER", ok_q & (v_a < vm) & (e_a >= em)),
        ("LowVol_LowER", ok_q & (v_a < vm) & (e_a < em)),
    ):
        idxs = np.where(qmask)[0]
        if len(idxs) < 20:
            continue
        m_ret = sig_m20[idxs] * fwd[10][idxs]
        z_idx = idxs[np.abs(z20[idxs]) > 2.0]
        z_ret = (-np.sign(z20[z_idx])) * fwd[5][z_idx] if len(z_idx) >= 5 else np.array([])
        quad_out[qlbl] = {
            "n_bars": int(len(idxs)),
            "drift_bps_h5": round(float(np.nanmean(fwd[5][idxs])), 1),
            "mom20_h10_bps": round(float(np.nanmean(m_ret)), 1) if np.isfinite(m_ret).any() else None,
            "mom20_h10_t": round(_nw_tstat(m_ret, 10), 2),
            "z20_rev_h5_bps": round(float(np.nanmean(z_ret)), 1) if len(z_ret) >= 5 else None,
            "z20_rev_n": int(len(z_ret)),
        }

    return {"sufficient": True, "shock_ladder": shock_rows, "gap_shocks": gap_rows, "regime_quadrants": quad_out}


def check_linear_tree_predictability(ts_df: pd.DataFrame, dev_end: int, horizon: int = 5) -> dict:
    """
    Dev 期时间序列可预测性天花板基准 (纯 NumPy 滚动 OOS):
      用 7 个基础因果特征 (mom_5, mom_20, z_20, er_20, natr_14, vol_z20, doi_chg)
      做 3 折扩展窗口 Ridge 回归与单层决策树桩预测 h 根后收益，判断量价特征空间是否存在可提取信号。
    """
    df = ts_df.iloc[:dev_end].copy().reset_index(drop=True)
    n_len = len(df)
    if n_len < 300:
        return {"sufficient": False}

    o = df["open"].to_numpy(float)
    c = df["close"].to_numpy(float)
    v = df["volume"].to_numpy(float)
    cs = pd.Series(c)
    lc = pd.Series(np.log(np.maximum(c, 1e-8)))
    vs = pd.Series(v)

    feats = pd.DataFrame({
        "mom5": cs.pct_change(5),
        "mom20": cs.pct_change(20),
        "z20": (lc - lc.rolling(20).mean()) / lc.rolling(20).std(ddof=1).replace(0, np.nan),
        "er20": df["er_20"] if "er_20" in df.columns else cs.diff(20).abs() / cs.diff().abs().rolling(20).sum(),
        "natr14": df["natr_14"] if "natr_14" in df.columns else cs.pct_change().rolling(14).std(),
        "vol_z20": (vs - vs.rolling(20).mean()) / vs.rolling(20).std(ddof=1).replace(0, np.nan),
        "doi_chg": df["oi_chg_pct"] if "oi_chg_pct" in df.columns else 0.0,
    })
    entry = np.concatenate((o[1:], [np.nan]))
    ex = np.concatenate((c[horizon:], np.full(horizon, np.nan)))
    y = np.where((entry > 0) & np.isfinite(entry) & np.isfinite(ex), (ex - entry) / np.maximum(entry, 1e-8), np.nan)

    valid = np.all(np.isfinite(feats.to_numpy(float)), axis=1) & np.isfinite(y)
    X_all = feats.to_numpy(float)
    idx_v = np.where(valid)[0]
    if len(idx_v) < 200:
        return {"sufficient": False}

    # 3 折严格时间序列扩展窗口验证 (后 60% 分 3 段 OOS)
    start_v = idx_v[0]
    n_v = len(idx_v)
    cuts = [int(n_v * 0.4), int(n_v * 0.6), int(n_v * 0.8), n_v]
    ridge_preds, stump_preds, y_true = [], [], []

    for f_i in range(3):
        tr_idx = idx_v[: cuts[f_i] - horizon]
        te_idx = idx_v[cuts[f_i] : cuts[f_i + 1]]
        if len(tr_idx) < 80 or len(te_idx) < 20:
            continue
        X_tr, y_tr = X_all[tr_idx], y[tr_idx]
        X_te, y_te = X_all[te_idx], y[te_idx]
        mu_x = X_tr.mean(axis=0)
        sd_x = np.where(X_tr.std(axis=0) > 1e-12, X_tr.std(axis=0), 1.0)
        Z_tr = (X_tr - mu_x) / sd_x
        Z_te = (X_te - mu_x) / sd_x
        y_mu = float(y_tr.mean())
        # Ridge 求解 (lambda = 50)
        d_f = Z_tr.shape[1]
        w = np.linalg.solve(Z_tr.T @ Z_tr + 50.0 * np.eye(d_f), Z_tr.T @ (y_tr - y_mu))
        ridge_preds.append(y_mu + Z_te @ w)

        # 单层最佳特征阈值树桩 (在训练集搜 5 分位切点)
        best_j, best_thr, best_left, best_right, best_sse = 0, 0.0, y_mu, y_mu, 1e18
        for j in range(d_f):
            col = Z_tr[:, j]
            for q in (0.2, 0.35, 0.5, 0.65, 0.8):
                thr = float(np.quantile(col, q))
                m_l = col <= thr
                if np.sum(m_l) < 15 or np.sum(~m_l) < 15:
                    continue
                ml, mr = float(y_tr[m_l].mean()), float(y_tr[~m_l].mean())
                sse = float(np.sum((y_tr[m_l] - ml) ** 2) + np.sum((y_tr[~m_l] - mr) ** 2))
                if sse < best_sse:
                    best_sse, best_j, best_thr, best_left, best_right = sse, j, thr, ml, mr
        stump_preds.append(np.where(Z_te[:, best_j] <= best_thr, best_left, best_right))
        y_true.append(y_te)

    if not y_true:
        return {"sufficient": False}
    yp_r = np.concatenate(ridge_preds)
    yp_s = np.concatenate(stump_preds)
    yt = np.concatenate(y_true)
    ic_r = _safe_corr(yp_r, yt)
    ic_s = _safe_corr(yp_s, yt)
    gross_r_bps = float(np.mean(np.sign(yp_r) * yt) * 10000.0)
    gross_s_bps = float(np.mean(np.sign(yp_s) * yt) * 10000.0)
    verdict = "Signal_Present" if ((ic_r or 0) > 0.04 or (ic_s or 0) > 0.04) else "Weak_Linear_Tree_Ceiling"
    return {
        "sufficient": True,
        "horizon_bars": horizon,
        "oos_samples": int(len(yt)),
        "ridge_oos_ic": ic_r,
        "ridge_sign_gross_bps": round(gross_r_bps, 2),
        "stump_oos_ic": ic_s,
        "stump_sign_gross_bps": round(gross_s_bps, 2),
        "ceiling_verdict": verdict,
    }


def _read_dev_csv_prefix(ts_path: Path, dev_end: int) -> pd.DataFrame:
    """Parse only the header and the locked Dev rows of a ts_features.csv."""
    if dev_end < 1:
        raise ValueError(f"{ts_path}: dev_end must be positive")
    # ts_features.csv has one physical line per bar. Pass only the prefix to pandas.
    with ts_path.open("rb") as stream:
        prefix = BytesIO(b"".join(islice(stream, dev_end + 1)))
    dev_df = pd.read_csv(prefix)
    if len(dev_df) != dev_end:
        raise ValueError(f"{ts_path}: expected {dev_end} Dev rows, read {len(dev_df)}")
    return dev_df


def build_dev_stage1_dossier(
    sym: str,
    feature_dir: Path = FEATURE_DIR,
    out_root: Path = SOP_WORKSPACE_DIR,
    *,
    sealed_dev_ends: Optional[Dict[str, int]] = None,
) -> dict:
    """生成 Dev-only 档案。已有 Standard_Holdout 边界可用 sealed_dev_ends 仅读取 CSV 前缀。"""
    var_out = out_root / sym
    var_out.mkdir(parents=True, exist_ok=True)
    dossier = {"variety_name": sym, "created_at_utc": datetime.now(timezone.utc).isoformat(), "timeframes": {}}

    for tf in ("1day", "1h"):
        ts_path = feature_dir / sym / tf / "ts_features.csv"
        if not ts_path.exists():
            continue
        if sealed_dev_ends is not None:
            dev_end = sealed_dev_ends[tf]
            ts_df = _read_dev_csv_prefix(ts_path, dev_end)
            holdout_start = dev_end + PURGE_BARS
            data_tier = "Standard_Holdout"
        else:
            ts_df = pd.read_csv(ts_path)
            split = compute_dev_holdout_split(len(ts_df), tf, allow_short_history=True)
            data_tier = split["data_tier"]
            if not split["sufficient"]:
                dossier["timeframes"][tf] = {"data_tier": data_tier, "sufficient": False}
                continue
            dev_end = int(split["dev_end"])
            holdout_start = int(split["holdout_start"])
        prof = compute_dev_stat_profile(ts_df, dev_end, tf, holdout_start)
        prof["data_tier"] = data_tier
        try:
            med_close = float(ts_df["close"].iloc[:dev_end].median()) if dev_end > 0 else None
            prof["exchange_fee_spec"] = describe_variety_fee(sym, ref_price=med_close)
        except KeyError:
            pass
        beh_df = compute_dev_behavior_response(ts_df, dev_end, tf)
        beh_path = var_out / f"behavior_response_{tf}.csv"
        beh_df.to_csv(beh_path, index=False, encoding="utf-8-sig")

        mat_df = compute_dev_multiscale_matrix(ts_df, dev_end, tf)
        mat_path = var_out / f"behavior_matrix_{tf}.csv"
        mat_df.to_csv(mat_path, index=False, encoding="utf-8-sig")

        shock_quad = compute_dev_shock_and_quadrants(ts_df, dev_end, tf)
        ceil = check_linear_tree_predictability(ts_df, dev_end, horizon=5)
        rs_obj = {"timeframe": tf, "as_of_date": prof["as_of_date"], "shock_and_quadrants": shock_quad, "stat_learning_ceiling": ceil}
        rs_path = var_out / f"regime_shock_{tf}.json"
        rs_path.write_text(json.dumps(rs_obj, ensure_ascii=False, indent=2), encoding="utf-8")

        sig_cells = mat_df[mat_df["is_sig_2t"]] if len(mat_df) > 0 else pd.DataFrame()
        top_cells = sig_cells.reindex(sig_cells["excess_vs_drift_bps"].abs().sort_values(ascending=False).index).head(6).to_dict(orient="records") if len(sig_cells) > 0 else []

        dossier["timeframes"][tf] = {
            "stat_profile_dev": prof,
            "behavior_response_file": str(beh_path.name),
            "behavior_events_count": int(len(beh_df)),
            "behavior_matrix_file": str(mat_path.name),
            "regime_shock_file": str(rs_path.name),
            "multiscale_sig_cells_count": int(len(sig_cells)),
            "top_multiscale_discoveries": top_cells,
            "stat_learning_ceiling": ceil,
        }

    dos_path = var_out / "dev_dossier.json"
    dos_path.write_text(json.dumps(dossier, ensure_ascii=False, indent=2), encoding="utf-8")
    return dossier


def apply_gate_structure(
    pos_a: np.ndarray,
    cond_long_b: np.ndarray,
    cond_short_b: Optional[np.ndarray] = None,
    mode: str = "state_gate",
) -> np.ndarray:
    """
    统一实现 4 种 GATE 组合语义 (绝无未来函数):
      - state_gate: A 持仓状态期间允许 B 延迟触发入场，平仓由 A 单独控制
      - event_gate: 仅当 A 刚开仓当日/当前 Bar 检查 B，错过即放弃本次信号
      - hard_and:   A 与 B 必须同时成立才持仓 (B 失效即提前平仓)
      - dual_latch: 双向同向共振切换并锁存至反向共振 (要求提供 cond_short_b)
    """
    n = len(pos_a)
    pa = np.asarray(pos_a, dtype=np.int8)
    bl = np.asarray(cond_long_b, dtype=bool)
    bs = np.asarray(cond_short_b, dtype=bool) if cond_short_b is not None else np.zeros(n, dtype=bool)
    out = np.zeros(n, dtype=np.int8)

    if mode == "hard_and":
        out[(pa == 1) & bl] = 1
        out[(pa == -1) & bs] = -1
        return out

    cur = 0
    for i in range(n):
        a_i = int(pa[i])
        a_prev = int(pa[i - 1]) if i > 0 else 0
        if mode == "state_gate":
            if cur == 1 and a_i != 1:
                cur = 0
            elif cur == -1 and a_i != -1:
                cur = 0
            if cur == 0:
                if a_i == 1 and bl[i]:
                    cur = 1
                elif a_i == -1 and bs[i]:
                    cur = -1
        elif mode == "event_gate":
            if cur == 1 and a_i != 1:
                cur = 0
            elif cur == -1 and a_i != -1:
                cur = 0
            if cur == 0:
                if a_i == 1 and a_prev != 1 and bl[i]:
                    cur = 1
                elif a_i == -1 and a_prev != -1 and bs[i]:
                    cur = -1
        elif mode == "dual_latch":
            lc = (a_i == 1) and bl[i]
            sc = (a_i == -1) and bs[i]
            if lc and not sc:
                cur = 1
            elif sc and not lc:
                cur = -1
        else:
            raise ValueError(f"Unknown gate mode: {mode}")
        out[i] = cur
    return out


def _eval_weighted_exposure_series(
    pos_series: np.ndarray,
    o_arr: np.ndarray,
    c_arr: np.ndarray,
    start_idx: int,
    end_idx: int,
    ann_factor: float,
    multiplier: float = 1.0,
) -> dict:
    """计算固定暴露基线 (如 Exposure-Matched Hold E[s]) 的收益与 Sharpe，用于分离 Beta 与择时 Alpha。"""
    n_seg = end_idx - start_idx - 1
    if n_seg < 2:
        return {"total_pnl": 0.0, "sharpe": 0.0}
    mult = float(multiplier)
    pnl = np.zeros(n_seg, dtype=float)
    for k in range(n_seg):
        t = start_idx + k
        p_prev = float(pos_series[t - 1]) if k > 0 else 0.0
        p_cur = float(pos_series[t])
        pnl[k] = mult * (p_prev * (o_arr[t + 1] - c_arr[t]) + p_cur * (c_arr[t + 1] - o_arr[t + 1]))
    sd = float(np.std(pnl, ddof=1))
    sr = float((np.mean(pnl) / sd) * np.sqrt(ann_factor)) if sd > 1e-12 else 0.0
    return {"total_pnl": float(np.sum(pnl)), "sharpe": sr}


def evaluate_gate_with_exposure_control(
    pos_a: np.ndarray,
    cond_long_b: np.ndarray,
    ts_df: pd.DataFrame,
    start_idx: int,
    end_idx: int,
    ann_factor: float,
    cond_short_b: Optional[np.ndarray] = None,
    gate_mode: str = "state_gate",
    cost_per_side: Optional[float] = None,
    n_rand: int = 20,
    seed: int = 42,
    *,
    random_method: str = "base_runs",
    multiplier: Optional[float] = None,
    variety: Optional[str] = None,
    cost_fixed_per_side: Optional[float] = None,
    close_today_cost_per_side: Optional[float] = None,
    close_today_fixed_per_side: Optional[float] = None,
    close_today_includes_open: Optional[bool] = None,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> dict:
    """
    定量检验 A+B 门控是否提供真实择时 Alpha:
      - 对比 Base A、A+B、Buy&Hold、Sell&Hold、Exposure-Matched Hold (剥离方向 Beta)
      - 随机对照可用 base_runs（原基石波段抽样）或 exposure_shift（严格匹配多空暴露和换手）
      - 诊断平均延迟入场步数与 A 反转后的延迟平仓盈亏
    """
    pos_ab = apply_gate_structure(pos_a, cond_long_b, cond_short_b, mode=gate_mode)
    dt_s = ts_df["datetime"].astype(str).to_numpy()
    o_arr = ts_df["open"].to_numpy(dtype=float)
    c_arr = ts_df["close"].to_numpy(dtype=float)
    nw_lags = 5 if ann_factor < 400 else 8

    if variety is not None:
        exec_cfg = resolve_variety_execution_config(
            variety,
            multiplier=multiplier,
            cost_per_side=cost_per_side,
            cost_fixed_per_side=cost_fixed_per_side,
            close_today_cost_per_side=close_today_cost_per_side,
            close_today_fixed_per_side=close_today_fixed_per_side,
            close_today_includes_open=close_today_includes_open,
            fee_multiplier=fee_multiplier,
            slippage_per_side=slippage_bps * 1e-4,
        )
    else:
        exec_cfg = resolve_variety_execution_config(
            None,
            multiplier=1.0 if multiplier is None else multiplier,
            cost_per_side=0.0 if cost_per_side is None else cost_per_side,
            cost_fixed_per_side=cost_fixed_per_side,
            close_today_cost_per_side=close_today_cost_per_side,
            close_today_fixed_per_side=close_today_fixed_per_side,
            close_today_includes_open=close_today_includes_open,
            fee_multiplier=fee_multiplier,
            slippage_per_side=slippage_bps * 1e-4,
        )
    eff_mult = float(exec_cfg["multiplier"])
    c_rate = float(exec_cfg["cost_per_side"])
    ledger_kw = {
        "cost_fixed_per_side": float(exec_cfg["cost_fixed_per_side"]),
        "close_today_cost_per_side": float(exec_cfg["close_today_cost_per_side"]),
        "close_today_fixed_per_side": float(exec_cfg["close_today_fixed_per_side"]),
        "close_today_includes_open": bool(exec_cfg["close_today_includes_open"]),
        "slippage_per_side": float(exec_cfg["slippage_per_side"]),
    }

    def _run_one(p_arr):
        eq, tr, sm = simulate_1lot_ledger(p_arr, dt_s, o_arr, c_arr, start_idx, end_idx, ann_factor, INIT_CAPITAL, eff_mult, c_rate, 0, **ledger_kw)
        st = calc_bar_trade_stats(eq, tr, ann_factor, nw_lags, multiplier=eff_mult)
        return st, eq

    st_a, eq_a = _run_one(pos_a)
    st_ab, eq_ab = _run_one(pos_ab)
    st_bh, _ = _run_one(np.ones(len(ts_df), dtype=np.int8))
    st_sh, _ = _run_one(-np.ones(len(ts_df), dtype=np.int8))

    # 剥离净方向暴露 Beta: 常数暴露 = mean(pos_ab[start:end])
    signed_exp = float(np.mean(pos_ab[start_idx : end_idx - 1]))
    exp_hold = _eval_weighted_exposure_series(np.full(len(ts_df), signed_exp), o_arr, c_arr, start_idx, end_idx, ann_factor, multiplier=eff_mult)

    # 门控延迟诊断
    pa_w = pos_a[start_idx : end_idx - 1]
    pab_w = pos_ab[start_idx : end_idx - 1]
    delay_hold_mask = (pab_w != 0) & (pa_w != pab_w)
    bars_after_a_flip = int(np.sum(delay_hold_mask))
    pnl_during_delay = float(np.sum(eq_ab["bar_pnl"].to_numpy()[delay_hold_mask])) if len(eq_ab) == len(delay_hold_mask) else 0.0

    # Exposure-Matched Random Gate: 随机保留与 A+B 近似相同比例的 A 交易分段
    rng = np.random.default_rng(seed)
    a_seg = pos_a[start_idx : end_idx - 1]
    ab_seg = pos_ab[start_idx : end_idx - 1]
    target_keep = float(np.sum(ab_seg != 0) / max(np.sum(a_seg != 0), 1))

    # 识别 A 在窗口内的连续同向波段
    runs = []
    cur_s, cur_start = 0, 0
    for idx_k, s_val in enumerate(pos_a):
        sv = int(s_val)
        if sv != cur_s:
            if cur_s != 0:
                runs.append((cur_start, idx_k, cur_s))
            cur_s, cur_start = sv, idx_k
    if cur_s != 0:
        runs.append((cur_start, len(pos_a), cur_s))

    rand_sharpes, rand_pnls, rand_dds, rand_uplifts = [], [], [], []
    if random_method == "exposure_shift":
        # Move A and A+B together, preserving their alignment, signed exposure and
        # turnover after including entry and liquidation at the evaluation boundaries.
        joint = np.stack((a_seg, ab_seg))
        left = np.roll(joint, 1, axis=1)
        edge_turn = np.abs(left) + np.abs(joint) - np.abs(joint - left)
        cuts = np.flatnonzero(np.all(edge_turn == edge_turn[:, :1], axis=0))
        cuts = cuts[cuts != 0]
        p_a_random = np.zeros_like(pos_a)
        p_ab_random = np.zeros_like(pos_a)
        for cut in rng.choice(cuts, size=min(n_rand, len(cuts)), replace=False):
            p_a_random[start_idx : end_idx - 1] = np.roll(a_seg, -int(cut))
            p_ab_random[start_idx : end_idx - 1] = np.roll(ab_seg, -int(cut))
            pnl, sr, dd, _ = eval_fast_1lot_metrics_with_fees(
                p_ab_random, dt_s, o_arr, c_arr, start_idx, end_idx, ann_factor,
                multiplier=eff_mult,
                cost_per_side=c_rate,
                cost_fixed_per_side=ledger_kw["cost_fixed_per_side"],
                close_today_cost_per_side=ledger_kw["close_today_cost_per_side"],
                close_today_fixed_per_side=ledger_kw["close_today_fixed_per_side"],
                close_today_includes_open=ledger_kw["close_today_includes_open"],
                slippage_per_side=ledger_kw["slippage_per_side"],
            )
            _, a_sr, _, _ = eval_fast_1lot_metrics_with_fees(
                p_a_random, dt_s, o_arr, c_arr, start_idx, end_idx, ann_factor,
                multiplier=eff_mult,
                cost_per_side=c_rate,
                cost_fixed_per_side=ledger_kw["cost_fixed_per_side"],
                close_today_cost_per_side=ledger_kw["close_today_cost_per_side"],
                close_today_fixed_per_side=ledger_kw["close_today_fixed_per_side"],
                close_today_includes_open=ledger_kw["close_today_includes_open"],
                slippage_per_side=ledger_kw["slippage_per_side"],
            )
            rand_sharpes.append(sr)
            rand_pnls.append(pnl)
            rand_dds.append(dd / INIT_CAPITAL)
            rand_uplifts.append(sr - a_sr)
    elif random_method == "base_runs":
        for _ in range(n_rand):
            p_rnd = np.zeros(len(pos_a), dtype=np.int8)
            for rs, re_i, sv in runs:
                if rng.random() <= target_keep:
                    p_rnd[rs:re_i] = sv
            st_r, _ = _run_one(p_rnd)
            rand_sharpes.append(_sf(st_r["sharpe"]))
            rand_pnls.append(_sf(st_r["total_pnl"]))
            rand_dds.append(_sf(st_r["max_dd_pct"]))
    else:
        raise ValueError(f"Unknown random gate method: {random_method}")

    valid_r_sr = [x for x in rand_sharpes if np.isfinite(x)]
    mean_r_sr = float(np.mean(valid_r_sr)) if valid_r_sr else np.nan
    beats_rand_prob = float(np.mean([st_ab["sharpe"] > x for x in valid_r_sr])) if valid_r_sr and np.isfinite(st_ab["sharpe"]) else np.nan

    return {
        "gate_mode": gate_mode,
        "base_a": {"sharpe": _sf(st_a["sharpe"]), "calmar": _sf(st_a["calmar"]), "total_pnl": _sf(st_a["total_pnl"]), "max_dd_pct": _sf(st_a["max_dd_pct"]), "active_ratio": _sf(st_a["active_ratio"]), "n_trades": int(st_a["n_trades"])},
        "gated_ab": {"sharpe": _sf(st_ab["sharpe"]), "calmar": _sf(st_ab["calmar"]), "total_pnl": _sf(st_ab["total_pnl"]), "max_dd_pct": _sf(st_ab["max_dd_pct"]), "active_ratio": _sf(st_ab["active_ratio"]), "n_trades": int(st_ab["n_trades"])},
        "benchmarks": {
            "buy_and_hold_sharpe": _sf(st_bh["sharpe"]),
            "sell_and_hold_sharpe": _sf(st_sh["sharpe"]),
            "mean_signed_exposure": round(signed_exp, 4),
            "exposure_matched_hold_pnl": round(exp_hold["total_pnl"], 2),
            "exposure_matched_hold_sharpe": round(exp_hold["sharpe"], 4),
            "timing_alpha_pnl_vs_exp_hold": round(_sf(st_ab["total_pnl"]) - exp_hold["total_pnl"], 2),
        },
        "random_gate_control": {
            "n_rand": len(valid_r_sr),
            "random_method": random_method,
            "target_keep_ratio": round(target_keep, 3),
            "rand_mean_sharpe": round(mean_r_sr, 4) if np.isfinite(mean_r_sr) else None,
            "rand_mean_pnl": round(float(np.nanmean(rand_pnls)), 2) if rand_pnls else None,
            "rand_mean_max_dd_pct": round(float(np.nanmean(rand_dds)), 5) if rand_dds else None,
            "ab_beats_rand_prob": round(beats_rand_prob, 3) if np.isfinite(beats_rand_prob) else None,
            "ab_uplift_beats_rand_prob": float(np.mean(
                st_ab["sharpe"] - st_a["sharpe"] > np.asarray(rand_uplifts)
            )) if rand_uplifts else None,
        },
        "gate_diagnostics": {
            "bars_held_after_a_flip": bars_after_a_flip,
            "pnl_during_a_flip_delay": round(pnl_during_delay, 2),
        },
    }


def _read_wt8_signal_prefix(path: Path, end_date: pd.Timestamp) -> bytes:
    """WT8 emits chronological, single-line records. Read only through the sealed trading day."""
    with path.open("rb") as stream:
        rows = [stream.readline()]
        header = next(csv.reader([rows[0].decode("gb18030" if not rows[0].startswith(b"\xef\xbb\xbf") else "utf-8-sig",
                                                 errors="replace")]))
        # Header field positions before lots do not depend on the unquoted comma in lots.
        time_col = next((i for i, key in enumerate(header)
                         if any(c in key for c in ("时间", "日期", "datetime"))), None)
        if time_col is None:
            header = next(csv.reader([rows[0].decode("utf-8-sig", errors="replace")]))
            time_col = next((i for i, key in enumerate(header)
                             if any(c in key for c in ("时间", "日期", "datetime"))), None)
        if time_col is None:
            raise ValueError(f"{path}: missing WT8 timestamp column")
        for line in stream:
            fields = line.split(b",", time_col + 1)
            if len(fields) <= time_col:
                continue
            timestamp = pd.to_datetime(fields[time_col].strip(b' "\t\r\n').decode("ascii", errors="ignore"),
                                       errors="coerce")
            if pd.isna(timestamp):
                continue
            if map_futures_trading_day([timestamp])[0].tz_localize(None) > end_date:
                break
            rows.append(line)
    return b"".join(rows)


def _parse_wt8_signal_rows(wt8_csv_path: Path, end_date: Optional[str] = None) -> pd.DataFrame:
    """兼容 GB18030/GBK/UTF-8 及 WT8 `手数(平,开)` 内置逗号错位问题。"""
    raw_bytes = (wt8_csv_path.read_bytes() if end_date is None else
                 _read_wt8_signal_prefix(wt8_csv_path, pd.Timestamp(end_date).tz_localize(None).normalize()))
    text = None
    for enc in ("utf-8-sig", "gb18030", "gbk"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw_bytes.decode("gb18030", errors="replace")

    lines = [ln for ln in text.splitlines() if ln.strip()]
    rows_raw = list(csv.reader(lines))
    header = [h.strip() for h in rows_raw[0]]
    idx_map = {h: i for i, h in enumerate(header)}

    def _find_col(cands: Tuple[str, ...]) -> Optional[int]:
        for c_name in cands:
            for k, v in idx_map.items():
                if c_name in k:
                    return v
        return None

    i_time = _find_col(("时间", "日期", "datetime"))
    i_sig = _find_col(("信号",))
    i_side = _find_col(("买卖", "方向"))
    i_oc = _find_col(("平开",))
    i_px = _find_col(("成交价", "价格", "price"))
    i_lots = _find_col(("手数",))
    i_fee = _find_col(("手续费", "fee"))
    i_pnl = _find_col(("平仓盈亏",))
    i_contract = _find_col(("合约", "contract"))
    i_equity = _find_col(("权益", "equity"))
    assert i_time is not None and i_px is not None and (i_sig is not None or i_oc is not None), f"WT8 CSV 缺少必要列: {header}"
    split_lots_header = i_lots is not None and i_lots + 1 < len(header) and header[i_lots + 1] == "开)"

    parsed = []
    for raw in rows_raw[1:]:
        if len(raw) < len(header):
            continue
        # 若因未加引号导致 `手数(平,开)` 多出一列 (例如 ...,0,1,...), 自动对 i_lots 后索引补齐偏移
        extra = len(raw) - len(header)
        def _val(idx: Optional[int]) -> str:
            if idx is None:
                return ""
            adj = idx + extra if (i_lots is not None and idx > i_lots and extra > 0) else idx
            return raw[adj].strip() if 0 <= adj < len(raw) else ""

        dt_str = _val(i_time)
        sig_parts = [x for x in (_val(i_sig), _val(i_side), _val(i_oc)) if x]
        sig_str = " ".join(sig_parts)
        if not sig_str:
            continue
        px_str = _val(i_px).replace(",", "")
        fee_str = _val(i_fee).replace(",", "") if i_fee is not None else "0"
        pnl_str = _val(i_pnl).replace(",", "") if i_pnl is not None else ""
        lots_str = _val(i_lots)
        if i_lots is not None and (split_lots_header or extra > 0):
            lots_width = 2 if split_lots_header else 1 + extra
            lots_str = ",".join(value.strip() for value in raw[i_lots : i_lots + lots_width])
        try:
            dt_val = pd.to_datetime(dt_str)
            px_val = float(px_str)
            fee_val = float(fee_str) if fee_str and fee_str != "---" else 0.0
            realized_pnl = float(pnl_str) if pnl_str and pnl_str != "---" else np.nan
        except (ValueError, TypeError):
            continue
        parsed.append({
            "datetime": dt_val,
            "signal": sig_str,
            "price": px_val,
            "lots": lots_str,
            "fee": fee_val,
            "wt8_realized_pnl": realized_pnl,
            "contract": _val(i_contract),
            "wt8_equity": pd.to_numeric(_val(i_equity).replace(",", ""), errors="coerce"),
        })
    if not parsed:
        return pd.DataFrame(columns=["datetime", "signal", "price", "lots", "fee", "wt8_realized_pnl",
                                     "contract", "wt8_equity"])
    df_out = pd.DataFrame(parsed).sort_values("datetime", kind="stable").reset_index(drop=True)
    return df_out


def _target_pos_after_wt8_signal(cur_pos: int, sig: str) -> int:
    s = sig.strip()
    if "全清" in s or "强平" in s:
        return 0
    if "反手" in s or "BPK" in s or "SPK" in s or "平开" in s:
        if "卖" in s or "空" in s or "SPK" in s:
            return -1
        if "买" in s or "多" in s or "BPK" in s:
            return 1
    if "开多" in s or "买开" in s or "BK" in s or ("买" in s and "开" in s):
        return 1
    if "开空" in s or "卖开" in s or "SK" in s or ("卖" in s and "开" in s):
        return -1
    if "平多" in s or "卖平" in s or "SP" in s or "平空" in s or "买平" in s or "BP" in s or "平" in s:
        return 0
    return cur_pos


def reconstruct_wt8_daily_mtm(
    wt8_csv_path: Path | pd.DataFrame,
    daily_ohlc: pd.DataFrame | Path,
    multiplier: Optional[float] = None,
    init_capital: float = INIT_CAPITAL,
    *,
    end_date: Optional[str] = None,
    contract_ohlc: Optional[pd.DataFrame] = None,
    variety: Optional[str] = None,
) -> dict:
    """
    结合 WT8 信号成交明细与日线收盘价重建逐交易日盯市权益 (Daily MTM)，
    暴露持仓期未实现浮亏与真实最大回撤。
    """
    if multiplier is None:
        multiplier = get_variety_spec(variety).multiplier if variety is not None else 5.0
    else:
        multiplier = float(multiplier)
    if isinstance(wt8_csv_path, pd.DataFrame):
        sig_df = wt8_csv_path.copy()
        if end_date is not None:
            sig_dates = map_futures_trading_day(sig_df["datetime"]).tz_localize(None)
            sig_df = sig_df.loc[sig_dates <= pd.Timestamp(end_date).tz_localize(None).normalize()]
    else:
        sig_df = _parse_wt8_signal_rows(Path(wt8_csv_path), end_date=end_date)
    if sig_df.empty:
        return {"mtm_df": pd.DataFrame(), "summary": {}}
    ohlc = pd.read_csv(daily_ohlc) if isinstance(daily_ohlc, (str, Path)) else daily_ohlc.copy()
    ohlc_dt = pd.DatetimeIndex(pd.to_datetime(ohlc["datetime"]))
    if ohlc_dt.tz is not None:
        ohlc_dt = ohlc_dt.tz_localize(None)
    ohlc["trade_date"] = ohlc_dt.normalize()
    ohlc = ohlc.sort_values("trade_date").drop_duplicates("trade_date", keep="last").reset_index(drop=True)

    sig_dt = map_futures_trading_day(sig_df["datetime"]) if len(sig_df) else pd.DatetimeIndex([])
    if getattr(sig_dt, "tz", None) is not None:
        sig_dt = sig_dt.tz_localize(None)
    sig_df["trade_date"] = sig_dt
    sig_by_date: Dict[pd.Timestamp, List[dict]] = {}
    for _, r in sig_df.iterrows():
        sig_by_date.setdefault(r["trade_date"], []).append(r.to_dict())

    start_d = sig_df["trade_date"].min()
    end_d = (pd.Timestamp(end_date).tz_localize(None).normalize() if end_date is not None
             else sig_df["trade_date"].max())
    ohlc_map = {r["trade_date"]: float(r["close"]) for _, r in ohlc.iterrows()}
    contract_marks = {}
    if contract_ohlc is not None:
        marks = contract_ohlc.assign(trade_date=pd.to_datetime(contract_ohlc["datetime"]).dt.normalize())
        contract_marks = marks.set_index(["trade_date", "contract"])["close"].to_dict()
    calendar = set(ohlc_map) | {day for day, _ in contract_marks} | set(sig_by_date)
    all_dates = sorted(day for day in calendar if start_d <= day <= end_d)

    pos = 0
    active_contract = ""
    avg_entry = 0.0
    cash_realized = 0.0
    prev_total_eq = init_capital
    last_px = float(sig_df["price"].iloc[0])
    rows = []

    for td in all_dates:
        day_events = sig_by_date.get(td, [])
        day_realized = 0.0
        day_fee = 0.0
        for ev in day_events:
            new_pos = _target_pos_after_wt8_signal(pos, ev["signal"])
            px = float(ev["price"])
            last_px = px
            fee = float(ev["fee"])
            day_fee += fee
            wt8_rpnl = ev.get("wt8_realized_pnl", np.nan)
            if new_pos != pos:
                if pos != 0:
                    if np.isfinite(wt8_rpnl):
                        day_realized += float(wt8_rpnl)
                    else:
                        day_realized += pos * multiplier * (px - avg_entry)
                if new_pos != 0:
                    avg_entry = px
                    active_contract = ev["contract"]
                else:
                    avg_entry = 0.0
                    active_contract = ""
                pos = new_pos
        if (td, active_contract) in contract_marks:
            c_px = contract_marks[(td, active_contract)]
            mark_source = "contract_close"
        elif td in ohlc_map:
            c_px = ohlc_map[td]
            mark_source = "daily_close"
        else:
            c_px = last_px
            mark_source = "last_fill"
        cash_realized += day_realized - day_fee
        unrealized = pos * multiplier * (c_px - avg_entry) if pos != 0 else 0.0
        total_eq = init_capital + cash_realized + unrealized
        daily_mtm_pnl = total_eq - prev_total_eq
        prev_total_eq = total_eq
        rows.append({
            "trade_date": td.strftime("%Y-%m-%d"),
            "close": c_px,
            "mark_source": mark_source,
            "active_contract": active_contract,
            "eod_pos": int(pos),
            "day_realized_pnl": round(day_realized, 2),
            "day_fee": round(day_fee, 2),
            "unrealized_pnl": round(unrealized, 2),
            "daily_mtm_pnl": round(daily_mtm_pnl, 2),
            "total_equity": round(total_eq, 2),
        })

    mtm_df = pd.DataFrame(rows)
    if len(mtm_df) < 2:
        return {"mtm_df": mtm_df, "summary": {}}
    pnls = mtm_df["daily_mtm_pnl"].to_numpy(dtype=float)
    sd = float(np.std(pnls, ddof=1))
    sharpe = float((np.mean(pnls) / sd) * np.sqrt(252.0)) if sd > 1e-12 else 0.0
    eq_arr = mtm_df["total_equity"].to_numpy(dtype=float)
    peak = np.maximum.accumulate(np.concatenate(([init_capital], eq_arr)))[1:]
    max_dd_rmb = float(np.max(peak - eq_arr))
    max_dd_pct = float(max_dd_rmb / init_capital)
    ann_ret = float((eq_arr[-1] - init_capital) / init_capital / max(len(mtm_df) / 252.0, 1.0 / 252.0))
    calmar = float(ann_ret / max_dd_pct) if max_dd_pct > 1e-12 else np.nan
    return {
        "mtm_df": mtm_df,
        "summary": {
            "n_days": len(mtm_df),
            "net_pnl": round(float(eq_arr[-1] - init_capital), 2),
            "ann_ret_pct": round(ann_ret * 100.0, 2),
            "max_dd_rmb": round(max_dd_rmb, 2),
            "max_dd_pct": round(max_dd_pct * 100.0, 2),
            "daily_mtm_sharpe": round(sharpe, 4),
            "daily_mtm_calmar": round(calmar, 4) if np.isfinite(calmar) else None,
        },
    }


def _summarize_mtm_slice(sub_df: pd.DataFrame, init_capital: float) -> dict:
    if len(sub_df) < 2:
        return {"n_days": int(len(sub_df)), "net_pnl": 0.0, "max_dd_pct": 0.0, "daily_mtm_sharpe": None, "daily_mtm_calmar": None}
    pnls = sub_df["daily_mtm_pnl"].to_numpy(dtype=float)
    sd = float(np.std(pnls, ddof=1))
    sr = float((np.mean(pnls) / sd) * np.sqrt(252.0)) if sd > 1e-12 else 0.0
    cum = np.cumsum(pnls)
    eq = init_capital + cum
    pk = np.maximum.accumulate(np.concatenate(([init_capital], eq)))[1:]
    max_dd = float(np.max(pk - eq))
    dd_pct = float(max_dd / init_capital)
    ann_ret = float((cum[-1] / init_capital) / max(len(sub_df) / 252.0, 1.0 / 252.0))
    cal = float(ann_ret / dd_pct) if dd_pct > 1e-12 else np.nan
    return {
        "start": str(sub_df["trade_date"].iloc[0]),
        "end": str(sub_df["trade_date"].iloc[-1]),
        "n_days": int(len(sub_df)),
        "net_pnl": round(float(cum[-1]), 2),
        "ann_ret_pct": round(ann_ret * 100.0, 2),
        "max_dd_rmb": round(max_dd, 2),
        "max_dd_pct": round(dd_pct * 100.0, 2),
        "daily_mtm_sharpe": round(sr, 4),
        "daily_mtm_calmar": round(cal, 4) if np.isfinite(cal) else None,
    }


def evaluate_wt8_csv_by_eras(
    wt8_csv_path: Path | pd.DataFrame,
    daily_ohlc: pd.DataFrame | Path,
    dev_end_date: str,
    early_cutoff_date: str = "2016-01-01",
    multiplier: Optional[float] = None,
    init_capital: float = INIT_CAPITAL,
    reveal_holdout: bool = False,
    *,
    contract_ohlc: Optional[pd.DataFrame] = None,
    holdout_start_date: Optional[str] = None,
    evaluation_end_date: Optional[str] = None,
    variety: Optional[str] = None,
) -> dict:
    """
    分时代评估 WT8 信号明细的逐日盯市表现 (Early / Pre-2016 vs Dev vs 封存 Holdout):
      - Stage 2~3 人机迭代期默认 `reveal_holdout=False`，仅返回 Early 与 Dev 绩效，防止 WT8 迭代泄漏 Holdout。
      - Stage 4 规则完全冻结后设置 `reveal_holdout=True`，执行唯一一次 Holdout 终审。
    """
    res = reconstruct_wt8_daily_mtm(
        wt8_csv_path, daily_ohlc, multiplier=multiplier, init_capital=init_capital,
        end_date=evaluation_end_date if reveal_holdout else dev_end_date,
        contract_ohlc=contract_ohlc,
        variety=variety,
    )
    mtm = res["mtm_df"]
    if len(mtm) == 0:
        return {"eras": {}, "mtm_df": mtm}
    td = pd.to_datetime(mtm["trade_date"])
    early_dt = pd.to_datetime(early_cutoff_date)
    dev_dt = pd.Timestamp(dev_end_date).tz_localize(None).normalize()

    eras = {
        "early_pre_cutoff": _summarize_mtm_slice(mtm[(td < early_dt) & (td <= dev_dt)], init_capital),
        "dev_window": _summarize_mtm_slice(mtm[(td >= early_dt) & (td <= dev_dt)], init_capital),
        "early_plus_dev": _summarize_mtm_slice(mtm[td <= dev_dt], init_capital),
    }
    if reveal_holdout:
        holdout_start = (pd.Timestamp(holdout_start_date).normalize() if holdout_start_date is not None
                         else dev_dt + pd.Timedelta(days=1))
        if holdout_start <= dev_dt:
            raise ValueError("Holdout must start after Dev")
        eras["holdout_once"] = _summarize_mtm_slice(mtm[td >= holdout_start], init_capital)
        eras["full_history"] = res["summary"]
    return {"eras": eras, "mtm_df": mtm[td <= dev_dt].copy() if not reveal_holdout else mtm}


def log_research_trial(
    sym: str,
    timeframe: str,
    stage: str,
    candidate_name: str,
    gate_mode: str,
    direction_mode: str,
    status: str,
    dev_sharpe: Optional[float] = None,
    dev_calmar: Optional[float] = None,
    alpha_vs_exp_hold: Optional[float] = None,
    beats_rand_prob: Optional[float] = None,
    reason: str = "",
    out_root: Path = SOP_WORKSPACE_DIR,
) -> Path:
    """记录单品种所有成功与失败试验至 research_trials.csv，防止只报冠军的选择偏差。"""
    tpath = out_root / sym / "research_trials.csv"
    tpath.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "variety_name": sym,
        "timeframe": timeframe,
        "stage": stage,
        "candidate_name": candidate_name,
        "gate_mode": gate_mode,
        "direction_mode": direction_mode,
        "status": status,
        "dev_sharpe": dev_sharpe,
        "dev_calmar": dev_calmar,
        "alpha_vs_exp_hold": alpha_vs_exp_hold,
        "beats_rand_prob": beats_rand_prob,
        "reason": reason,
    }
    df_new = pd.DataFrame([row])
    if tpath.exists():
        df_old = pd.read_csv(tpath)
        df_all = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_all = df_new
    df_all.to_csv(tpath, index=False, encoding="utf-8-sig")
    return tpath


def check_research_budget(sym: str, timeframe: str, out_root: Path = SOP_WORKSPACE_DIR) -> dict:
    """核算某品种-周期已消耗研究预算，防止结构搜索无限膨胀。"""
    tpath = out_root / sym / "research_trials.csv"
    if not tpath.exists():
        return {"timeframe": timeframe, "total_trials": 0, "stage1_bases": 0, "stage3_filters": 0, "within_budget": True}
    df = pd.read_csv(tpath)
    sub = df[df["timeframe"] == timeframe]
    s1 = int((sub["stage"].astype(str).str.contains("Stage1", case=False)).sum())
    s3 = int((sub["stage"].astype(str).str.contains("Stage3", case=False)).sum())
    max_s3 = DEFAULT_BUDGET["max_base_per_tf"] * DEFAULT_BUDGET["max_filters_per_base"]
    return {
        "timeframe": timeframe,
        "total_trials": int(len(sub)),
        "stage1_bases": s1,
        "stage3_filters": s3,
        "within_budget": bool(s1 <= DEFAULT_BUDGET["max_base_per_tf"] and s3 <= max_s3),
    }
