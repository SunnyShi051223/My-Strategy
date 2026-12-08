# -*- coding: utf-8 -*-
"""
My-Strategy 核心单 CSV 择时研究与回测引擎 (Step A 加固版)
- 单一可信数据源: 调用 strategy.get_core_strategies() (35 核心策略)
- 100% 单 CSV 独立闭环: 严禁全市场横向排名或未来数据泄漏
- 严格信息边界: 1h 年化因子仅由 Train 窗口估计; 末尾保留独立密封 Final Holdout 区间
- 唯一固定 1 手不复利 50w 账本 + 快速选模端到端费用一致性
- 自动生成 experiment_manifest.json 保障版本与参数可追溯
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from numba import njit
from scipy import stats

from strategy import (
    BEHAVIOR_TYPE_MAP,
    STRATEGY_REGISTRY_VERSION,
    get_core_strategies,
    get_curated_strategies,
    get_full_strategy_pool,
)
from variety_specs import (
    describe_variety_fee,
    estimate_effective_cost_per_side,
    get_ledger_fee_kwargs,
    get_variety_spec,
)

warnings.filterwarnings("ignore")

INIT_CAPITAL: float = 500_000.0
MULTIPLIER: float = 1.0
COST_PER_SIDE: float = 0.0
PURGE_BARS: int = 5
HOLDOUT_RATIO: float = 0.15

CORE_STRATEGIES = get_core_strategies(include_reverse=True)
CORE_BY_NAME = {s.name: s for s in CORE_STRATEGIES}
CURATED_STRATEGIES = get_curated_strategies(include_reverse=True)
CURATED_BY_NAME = {s.name: s for s in CURATED_STRATEGIES}
FULL_STRATEGIES = get_full_strategy_pool(include_reverse=True)
FULL_BY_NAME = {s.name: s for s in FULL_STRATEGIES}
DIRECTION_MODES: Tuple[str, ...] = ("LS", "LongOnly", "ShortOnly")


def get_strategy_pool(pool_mode: str = "curated") -> List:
    if pool_mode == "core":
        return CORE_STRATEGIES
    if pool_mode == "curated":
        return CURATED_STRATEGIES
    if pool_mode == "full":
        return FULL_STRATEGIES
    raise ValueError(f"Unknown pool_mode: {pool_mode}")


def map_futures_trading_day(dt_values) -> pd.DatetimeIndex:
    """用周历将中国期货夜盘映射到所属交易日，合并周五晚与周六凌晨。"""
    ts = pd.DatetimeIndex(pd.to_datetime(dt_values))
    night_mask = ts.hour >= 20
    friday_night = night_mask & (ts.weekday == 4)
    saturday_overnight = (ts.weekday == 5) & (ts.hour < 3)
    shift_days = np.select([friday_night, saturday_overnight, night_mask], [3, 2, 1], default=0)
    return (ts + pd.to_timedelta(shift_days, unit="D")).normalize()


def build_strategy_spec(
    strategy_id: str,
    dir_mode: str,
    params: dict,
    train_end_idx: int,
    timeframe: str,
    anchor: Optional[dict] = None,
    state_init_policy: str = "reset",
    cost_bps_per_side: float = 0.0,
) -> dict:
    """构建可序列化的冻结策略规格，避免 Holdout 还原时重新推导参数或静默退回。"""
    return {
        "registry_version": STRATEGY_REGISTRY_VERSION,
        "strategy_id": str(strategy_id),
        "dir_mode": str(dir_mode),
        "params": dict(params) if params is not None else {},
        "train_end_idx": int(train_end_idx),
        "timeframe": str(timeframe),
        "anchor": dict(anchor) if anchor is not None else {},
        "state_init_policy": str(state_init_policy),
        "cost_bps_per_side": float(cost_bps_per_side),
    }


def resolve_strategy_spec(spec: dict, df_ts: pd.DataFrame) -> np.ndarray:
    """严格按照冻结的 strategy_spec 生成持仓序列；禁止静默退回默认参数。"""
    sid = str(spec.get("strategy_id") or "Cash_NoStrategy")
    dmode = str(spec.get("dir_mode") or "Cash")
    if sid == "Cash_NoStrategy" or dmode == "Cash":
        return np.zeros(len(df_ts), dtype=np.int8)
    if sid not in FULL_BY_NAME:
        raise KeyError(f"Unknown strategy_id in strategy_spec: {sid}")
    strat = FULL_BY_NAME[sid]
    params = spec.get("params")
    if not isinstance(params, dict):
        raise ValueError(f"strategy_spec.params must be dict for {sid}, got {type(params)}")
    raw_pos = strat.generate_positions(df_ts, params)
    return apply_direction_mode(raw_pos, dmode)


def resolve_exp_wf_dir(feature_dir: Path, sym: str, timeframe: str, exp_dir: Optional[Path] = None) -> Path:
    if exp_dir is not None:
        return exp_dir / "walk_forward" / sym / timeframe
    return feature_dir / sym / timeframe


def apply_direction_mode(pos: np.ndarray, dir_mode: str) -> np.ndarray:
    """将基础双向信号映射为 多空(LS) / 仅多(LongOnly) / 仅空(ShortOnly)。"""
    if dir_mode == "LS":
        return pos
    if dir_mode == "LongOnly":
        return np.where(pos > 0, 1, 0).astype(np.int8)
    if dir_mode == "ShortOnly":
        return np.where(pos < 0, -1, 0).astype(np.int8)
    raise ValueError(f"Unknown dir_mode: {dir_mode}")


def format_cn_direction(strat_name: str, dir_mode: str) -> str:
    is_rev = strat_name.endswith("_Rev")
    pfx = "反" if is_rev else "正"
    sfx = {"LS": "多空", "LongOnly": "多头", "ShortOnly": "空头"}[dir_mode]
    return f"{pfx}{sfx}"


def _sf(v) -> float:
    if v is None:
        return np.nan
    try:
        f = float(v)
        return f if np.isfinite(f) else np.nan
    except Exception:
        return np.nan


def _safe_filename(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_\-\u4e00-\u9fff]+", "_", str(s)).strip("_") or "None"


def _hurst_dfa(series: np.ndarray, min_box: int = 8) -> float:
    x = np.asarray(series, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < max(64, min_box * 4):
        return np.nan
    y = np.cumsum(x - np.mean(x))
    boxes = np.unique(np.floor(np.geomspace(min_box, max(min_box * 2, n // 4), num=16)).astype(int))
    boxes = boxes[boxes >= min_box]
    flucts, vboxes = [], []
    for b in boxes:
        n_seg = n // b
        if n_seg < 2:
            continue
        seg = y[: n_seg * b].reshape(n_seg, b)
        t = np.arange(b, dtype=float)
        t_mean = t.mean()
        t_var = np.sum((t - t_mean) ** 2)
        if t_var <= 0:
            continue
        seg_mean = seg.mean(axis=1, keepdims=True)
        slopes = np.sum((seg - seg_mean) * (t - t_mean), axis=1, keepdims=True) / t_var
        trend = slopes * t + (seg_mean - slopes * t_mean)
        f_val = np.sqrt(np.mean((seg - trend) ** 2))
        if np.isfinite(f_val) and f_val > 1e-15:
            flucts.append(np.log(f_val))
            vboxes.append(np.log(b))
    if len(vboxes) < 4:
        return np.nan
    slope, _ = np.polyfit(vboxes, flucts, 1)
    return _sf(slope)


def _vr_val(ret: np.ndarray, q: int = 5) -> float:
    x = np.asarray(ret, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < max(40, q * 4):
        return np.nan
    mu = np.mean(x)
    var1 = np.sum((x - mu) ** 2) / (n - 1)
    if var1 <= 1e-18:
        return np.nan
    xq = np.convolve(x, np.ones(q), mode="valid")
    m = q * (n - q + 1) * (1.0 - q / n)
    if m <= 0:
        return np.nan
    return _sf((np.sum((xq - q * mu) ** 2) / m) / var1)


def window_dq_check(df_win: pd.DataFrame) -> dict:
    """对单段窗口执行严格数据质量核验 (涵盖缺失、乱序、极端跳空与零成交停盘)。"""
    if len(df_win) == 0:
        return {"dq_severity": "Empty", "max_gap_days": np.nan, "neg_vol_cnt": 0, "abn_gap_cnt": 0, "zero_vol_ratio": 1.0}
    dt = pd.to_datetime(df_win["datetime"])
    dup_ts = int(dt.duplicated().sum())
    non_mono = int((dt.diff().dt.total_seconds().iloc[1:] <= 0).sum()) if len(dt) > 1 else 0
    o, h, l, c = df_win["open"], df_win["high"], df_win["low"], df_win["close"]
    vol, oi_o, oi_c = df_win["volume"], df_win["open_oi"], df_win["close_oi"]
    miss = int(df_win[["open", "high", "low", "close", "volume", "open_oi", "close_oi"]].isna().sum().sum())
    non_pos = int(((o <= 0) | (h <= 0) | (l <= 0) | (c <= 0)).sum())
    bad_ohlc = int(((h < np.maximum(o, c)) | (l > np.minimum(o, c)) | (h < l)).sum())
    neg_vol = int((vol < 0).sum())
    neg_oi = int(((oi_o < 0) | (oi_c < 0)).sum())
    zero_vol_ratio = float((vol == 0).mean())
    gaps = dt.diff().dt.total_seconds().iloc[1:] / 86400.0 if len(dt) > 1 else pd.Series(dtype=float)
    max_gap = float(gaps.max()) if len(gaps) > 0 else 0.0
    abn_gap = int((gaps > 15.0).sum()) if len(gaps) > 0 else 0
    unmap_h = int(df_win["eff_minutes"].isna().sum()) if "eff_minutes" in df_win.columns and df_win["eff_minutes"].notna().any() else 0

    severe = any([
        dup_ts > 0, non_mono > 0, miss > 0, non_pos > 0,
        bad_ohlc > 0, abn_gap > 0, unmap_h > 0, zero_vol_ratio > 0.30,
    ])
    minor = (not severe) and ((neg_vol > 0) or (neg_oi > 0))
    sev = "Severe" if severe else ("Minor_Sanitized" if minor else "Clean")
    return {
        "dq_severity": sev,
        "max_gap_days": round(max_gap, 2),
        "neg_vol_cnt": neg_vol,
        "abn_gap_cnt": abn_gap,
        "zero_vol_ratio": round(zero_vol_ratio, 4),
    }


def estimate_train_ann_factor(df_full: pd.DataFrame, train_end: int, timeframe: str) -> float:
    """
    严格仅使用当前折 Train [0 : train_end] 估算年化 Bar 数。
    日线固定 252.0；小时线仅由 Train 起止历法跨度推算，绝不读取外部日线或未来样本长度。
    """
    if timeframe == "1day":
        return 252.0
    dt_tr = pd.to_datetime(df_full["datetime"].iloc[:train_end])
    if len(dt_tr) < 20:
        return 252.0 * 6.0
    elapsed_years = max((dt_tr.iloc[-1] - dt_tr.iloc[0]).total_seconds() / (365.25 * 86400.0), 1.0 / 252.0)
    est = float(train_end / elapsed_years)
    return float(np.clip(est, 252.0, 252.0 * 16.0))


def compute_dev_holdout_split(n: int, timeframe: str, allow_short_history: bool = False) -> dict:
    """
    将单 CSV 划分为:
      - 标准长历史 (Standard_Holdout): 前 ~85% 开发研究区 [0 : dev_end] + 末尾 15% Holdout
      - 短历史探索 (<1.5年新品种, allow_short_history=True): 启用缩短版 Walk-Forward (不单切 Holdout)
    """
    if timeframe == "1day":
        min_train, min_val, min_test, nw_lags = 240, 120, 120, 5
        sh_train, sh_val, sh_test, sh_purge, sh_req = 80, 45, 45, 3, 180
    else:
        min_train, min_val, min_test, nw_lags = 1200, 600, 600, 8
        sh_train, sh_val, sh_test, sh_purge, sh_req = 360, 200, 200, 3, 800

    holdout_len = max(min_test, int(round(n * HOLDOUT_RATIO)))
    dev_end = n - holdout_len - PURGE_BARS
    holdout_start = dev_end + PURGE_BARS
    min_dev_req = min_train + min_val + min_test + 2 * PURGE_BARS
    std_ok = bool(dev_end >= min_dev_req and (n - holdout_start) >= min_test)

    if std_ok:
        return {
            "n_total": int(n), "dev_end": int(dev_end),
            "holdout_start": int(holdout_start), "holdout_end": int(n),
            "holdout_len": int(max(0, n - holdout_start)),
            "min_train": min_train, "min_val": min_val, "min_test": min_test,
            "purge_bars": PURGE_BARS, "nw_lags": nw_lags,
            "data_tier": "Standard_Holdout", "sufficient": True,
        }

    if allow_short_history and n >= sh_req:
        return {
            "n_total": int(n), "dev_end": int(n),
            "holdout_start": int(n), "holdout_end": int(n),
            "holdout_len": 0,
            "min_train": sh_train, "min_val": sh_val, "min_test": sh_test,
            "purge_bars": sh_purge, "nw_lags": nw_lags,
            "data_tier": "ShortHistory_Exploratory", "sufficient": True,
        }

    return {
        "n_total": int(n), "dev_end": int(max(0, dev_end)),
        "holdout_start": int(holdout_start), "holdout_end": int(n),
        "holdout_len": int(max(0, n - holdout_start)),
        "min_train": min_train, "min_val": min_val, "min_test": min_test,
        "purge_bars": PURGE_BARS, "nw_lags": nw_lags,
        "data_tier": "Insufficient_Bars", "sufficient": False,
    }


def classify_train_behavior_and_anchor(df_full: pd.DataFrame, train_end: int, timeframe: str = "1h") -> dict:
    """
    仅使用单 CSV 自身 [0 : train_end] 数据完成:
      1) 方向画像分类: trend / mr / neutral (日线融入 ER_20 状态与更严的 mr 触发条件)
      2) 物理参数锚点计算
    """
    df_tr = df_full.iloc[:train_end]
    r_tr = df_tr["log_ret"].dropna().to_numpy(dtype=float) if "log_ret" in df_tr.columns else np.diff(np.log(np.maximum(df_tr["close"].to_numpy(dtype=float), 1e-8)))
    vr5 = _vr_val(r_tr, 5)
    vr20 = _vr_val(r_tr, 20)
    dfa = _hurst_dfa(r_tr)
    vr5 = 1.0 if not np.isfinite(vr5) else vr5
    vr20 = 1.0 if not np.isfinite(vr20) else vr20
    dfa = 0.50 if not np.isfinite(dfa) else dfa

    er20_med = float(df_tr["er_20"].median()) if "er_20" in df_tr.columns and df_tr["er_20"].notna().any() else 0.23
    wick_med = float(df_tr["wick_ratio"].median()) if "wick_ratio" in df_tr.columns and df_tr["wick_ratio"].notna().any() else 0.56
    ov_r = float(np.var(df_tr["overnight_ret"].dropna())) / max(
        float(np.var(df_tr["overnight_ret"].dropna()) + np.var(df_tr["intraday_ret"].dropna())), 1e-12
    ) if len(df_tr) > 20 and "overnight_ret" in df_tr.columns else 0.25

    if len(r_tr) > 20:
        q01, q99 = np.percentile(r_tr, [1.0, 99.0])
        rw = np.clip(r_tr, q01, q99)
        kurt_w = float(stats.kurtosis(rw, fisher=True, bias=False)) if np.std(rw) > 1e-15 else 1.5
    else:
        kurt_w = 1.5

    z_vr5 = (vr5 - 1.0) / 0.06
    z_vr20 = (vr20 - 1.0) / 0.12
    z_dfa = (dfa - 0.50) / 0.04
    z_er = (er20_med - 0.23) / 0.04
    trend_score = float(0.30 * z_vr5 + 0.30 * z_vr20 + 0.25 * z_dfa + 0.15 * z_er)

    if timeframe == "1day":
        # 结合 Step B & Step C 发现: 日线 trend 阈值有效; 仅当强烈反持续且低效率 (ER<0.23 & VR5<0.93) 才归 mr，其余开放竞争
        if trend_score >= 0.20:
            direction = "trend"
        elif trend_score <= -0.60 and vr5 < 0.93 and er20_med < 0.23:
            direction = "mr"
        else:
            direction = "neutral"
    else:
        if trend_score >= 0.25:
            direction = "trend"
        elif trend_score <= -0.25:
            direction = "mr"
        else:
            direction = "neutral"

    vr_ratio = np.clip(vr20 / max(vr5, 0.5), 0.7, 1.5)
    n_tr_anchor = int(np.rint(np.clip(20.0 + 18.0 * (vr_ratio - 1.0) - 10.0 * (er20_med - 0.24), 14, 40)))
    noise_f = float(np.clip(0.5 * (wick_med - 0.52) / 0.08 + 0.5 * (ov_r - 0.15) / 0.35, 0.0, 1.0))
    fat_idx = float(np.clip((kurt_w - 1.5) / 2.5, 0.0, 1.0))

    anchor = {
        "n_trend": n_tr_anchor,
        "n_mr": int(np.clip(n_tr_anchor, 14, 30)),
        "af_step": float(np.round(np.clip(0.024 - 0.014 * noise_f, 0.010, 0.025), 4)),
        "af_max": float(np.round(np.clip(0.22 - 0.10 * noise_f, 0.12, 0.22), 3)),
        "st_mult": float(np.round(np.clip(2.4 + 0.9 * noise_f + 0.5 * fat_idx, 2.0, 3.8), 2)),
        "z_entry": float(np.round(np.clip(1.8 + 0.6 * fat_idx, 1.6, 2.5), 2)),
    }
    return {
        "direction": direction,
        "trend_score": round(trend_score, 4),
        "vr_5": round(vr5, 4),
        "vr_20": round(vr20, 4),
        "hurst_dfa": round(dfa, 4),
        "er_20_med": round(er20_med, 4),
        "anchor": anchor,
    }


@njit
def eval_fast_1lot_metrics(pos: np.ndarray, open_px: np.ndarray, close_px: np.ndarray,
                           start_idx: int, end_idx: int, ann_factor: float,
                           multiplier: float = 1.0, cost_per_side: float = 0.0):
    """
    快速 1 手不复利估值器: 与 simulate_1lot_ledger 保持逐 Bar 与期末强平费用完全一致。
    """
    n_seg = end_idx - start_idx - 1
    if n_seg < 2:
        return 0.0, -9.0, 0.0, 0
    pnl = np.zeros(n_seg, dtype=np.float64)
    p_prev = 0
    n_entries = 0
    for k in range(n_seg):
        t = start_idx + k
        p_cur = pos[t]
        if p_cur != p_prev and p_cur != 0:
            n_entries += 1
        gap = open_px[t + 1] - close_px[t]
        intra = close_px[t + 1] - open_px[t + 1]
        turnover = abs(p_cur - p_prev)
        cost = cost_per_side * turnover * open_px[t + 1] * multiplier
        pnl[k] = multiplier * (p_prev * gap + p_cur * intra) - cost
        p_prev = p_cur

    if p_prev != 0:
        pnl[n_seg - 1] -= cost_per_side * close_px[end_idx - 1] * multiplier

    mean_p = np.mean(pnl)
    var_p = np.sum((pnl - mean_p) ** 2) / max(n_seg - 1, 1)
    std_p = np.sqrt(var_p)
    sharpe = (mean_p / std_p) * np.sqrt(ann_factor) if std_p > 1e-12 else 0.0

    cum = np.cumsum(pnl)
    peak = 0.0
    max_dd = 0.0
    for k in range(n_seg):
        if cum[k] > peak:
            peak = cum[k]
        dd = peak - cum[k]
        if dd > max_dd:
            max_dd = dd
    return float(cum[-1]), float(sharpe), float(max_dd), int(n_entries)


def _build_trading_day_codes(dt_strs: np.ndarray, start_idx: int, end_idx: int) -> np.ndarray:
    """将 [start_idx : end_idx] 的时间序列安全转换为期货交易日整数编码，不可解析时间赋予唯一负值。"""
    sub = dt_strs[start_idx:end_idx]
    parsed = pd.to_datetime(sub, errors="coerce")
    codes = np.arange(-1, -len(sub) - 1, -1, dtype=np.int64)
    valid_mask = ~pd.isna(parsed)
    if np.any(valid_mask):
        ts_valid = pd.DatetimeIndex(parsed[valid_mask])
        if ts_valid.tz is not None:
            ts_valid = ts_valid.tz_localize(None)
        td_valid = map_futures_trading_day(ts_valid)
        codes[valid_mask] = td_valid.asi8 // 86_400_000_000_000
    return codes


def resolve_variety_execution_config(
    variety: Optional[str],
    multiplier: Optional[float] = None,
    cost_per_side: Optional[float] = None,
    cost_fixed_per_side: Optional[float] = None,
    close_today_cost_per_side: Optional[float] = None,
    close_today_fixed_per_side: Optional[float] = None,
    close_today_includes_open: Optional[bool] = None,
    fee_multiplier: float = 1.0,
    slippage_per_side: Optional[float] = None,
) -> dict:
    """统一解析品种合约乘数与交易所标准手续费参数 (支持手动覆写任意字段)."""
    base = {
        "multiplier": float(MULTIPLIER if multiplier is None else multiplier),
        "cost_per_side": float(COST_PER_SIDE if cost_per_side is None else cost_per_side),
        "cost_fixed_per_side": float(0.0 if cost_fixed_per_side is None else cost_fixed_per_side),
        "close_today_cost_per_side": None if close_today_cost_per_side is None else float(close_today_cost_per_side),
        "close_today_fixed_per_side": None if close_today_fixed_per_side is None else float(close_today_fixed_per_side),
        "close_today_includes_open": bool(False if close_today_includes_open is None else close_today_includes_open),
        "slippage_per_side": float(0.0 if slippage_per_side is None else slippage_per_side),
    }
    if variety is not None:
        vk = get_ledger_fee_kwargs(variety, fee_multiplier=fee_multiplier)
        if multiplier is None:
            base["multiplier"] = float(vk["multiplier"])
        if cost_per_side is None:
            base["cost_per_side"] = float(vk["cost_per_side"])
        if cost_fixed_per_side is None:
            base["cost_fixed_per_side"] = float(vk["cost_fixed_per_side"])
        if close_today_cost_per_side is None:
            base["close_today_cost_per_side"] = float(vk["close_today_cost_per_side"])
        if close_today_fixed_per_side is None:
            base["close_today_fixed_per_side"] = float(vk["close_today_fixed_per_side"])
        if close_today_includes_open is None:
            base["close_today_includes_open"] = bool(vk["close_today_includes_open"])
        if slippage_per_side is None:
            base["slippage_per_side"] = float(vk["slippage_per_side"])
    if base["close_today_cost_per_side"] is None:
        base["close_today_cost_per_side"] = base["cost_per_side"]
    if base["close_today_fixed_per_side"] is None:
        base["close_today_fixed_per_side"] = base["cost_fixed_per_side"]
    return base


def eval_fast_1lot_metrics_with_fees(
    pos: np.ndarray,
    dt_strs: np.ndarray,
    open_px: np.ndarray,
    close_px: np.ndarray,
    start_idx: int,
    end_idx: int,
    ann_factor: float,
    multiplier: float = MULTIPLIER,
    cost_per_side: float = COST_PER_SIDE,
    *,
    cost_fixed_per_side: float = 0.0,
    close_today_cost_per_side: Optional[float] = None,
    close_today_fixed_per_side: Optional[float] = None,
    close_today_includes_open: bool = False,
    slippage_per_side: float = 0.0,
    variety: Optional[str] = None,
    fee_multiplier: float = 1.0,
):
    """兼容固定元/手与平今差异的快速 1 手不复利估值器; 纯比例无平今差时直接走 Numba 快速路径."""
    cfg = resolve_variety_execution_config(
        variety,
        multiplier=None if (variety is not None and multiplier == MULTIPLIER) else multiplier,
        cost_per_side=None if (variety is not None and cost_per_side == COST_PER_SIDE) else cost_per_side,
        cost_fixed_per_side=None if (variety is not None and cost_fixed_per_side == 0.0) else cost_fixed_per_side,
        close_today_cost_per_side=close_today_cost_per_side,
        close_today_fixed_per_side=close_today_fixed_per_side,
        close_today_includes_open=close_today_includes_open if variety is None else None,
        fee_multiplier=fee_multiplier,
        slippage_per_side=None if (variety is not None and slippage_per_side == 0.0) else slippage_per_side,
    )
    if (
        cfg["cost_fixed_per_side"] == 0.0
        and cfg["close_today_fixed_per_side"] == 0.0
        and cfg["close_today_cost_per_side"] == cfg["cost_per_side"]
        and cfg["slippage_per_side"] == 0.0
    ):
        return eval_fast_1lot_metrics(pos, open_px, close_px, start_idx, end_idx, ann_factor, cfg["multiplier"], cfg["cost_per_side"])
    _, _, sm = simulate_1lot_ledger(
        pos, dt_strs, open_px, close_px, start_idx, end_idx, ann_factor, INIT_CAPITAL,
        multiplier=cfg["multiplier"], cost_per_side=cfg["cost_per_side"],
        cost_fixed_per_side=cfg["cost_fixed_per_side"],
        close_today_cost_per_side=cfg["close_today_cost_per_side"],
        close_today_fixed_per_side=cfg["close_today_fixed_per_side"],
        close_today_includes_open=cfg["close_today_includes_open"],
        slippage_per_side=cfg["slippage_per_side"],
    )
    return float(sm["total_pnl"]), float(sm["sharpe"]) if np.isfinite(sm["sharpe"]) else 0.0, float(sm["max_dd_rmb"]), int(sm["n_trades"])


def simulate_1lot_ledger(pos: np.ndarray, dt_strs: np.ndarray, open_px: np.ndarray, close_px: np.ndarray,
                         start_idx: int, end_idx: int, ann_factor: float,
                         init_capital: float = INIT_CAPITAL, multiplier: float = MULTIPLIER,
                         cost_per_side: float = COST_PER_SIDE, fold_id: int = 0,
                         *,
                         cost_fixed_per_side: float = 0.0,
                         close_today_cost_per_side: Optional[float] = None,
                         close_today_fixed_per_side: Optional[float] = None,
                         close_today_includes_open: bool = False,
                         slippage_per_side: float = 0.0,
                         variety: Optional[str] = None,
                         fee_multiplier: float = 1.0):
    """
    唯一权威交易账本模拟器 (固定1手、不复利、次根Open成交、期末强平结算):
    支持统一交易所标准手续费 (比例 / 固定元每手 / 平今区分 / 可选滑点),
    严格保证 sum(trades_df['trade_pnl']) == sum(equity_df['bar_pnl'])。
    """
    cfg = resolve_variety_execution_config(
        variety,
        multiplier=None if (variety is not None and multiplier == MULTIPLIER) else multiplier,
        cost_per_side=None if (variety is not None and cost_per_side == COST_PER_SIDE) else cost_per_side,
        cost_fixed_per_side=None if (variety is not None and cost_fixed_per_side == 0.0) else cost_fixed_per_side,
        close_today_cost_per_side=close_today_cost_per_side,
        close_today_fixed_per_side=close_today_fixed_per_side,
        close_today_includes_open=close_today_includes_open if variety is None else None,
        fee_multiplier=fee_multiplier,
        slippage_per_side=None if (variety is not None and slippage_per_side == 0.0) else slippage_per_side,
    )
    mult = cfg["multiplier"]
    oc_rate = cfg["cost_per_side"]
    oc_fixed = cfg["cost_fixed_per_side"]
    ct_rate = cfg["close_today_cost_per_side"]
    ct_fixed = cfg["close_today_fixed_per_side"]
    ct_inc_open = cfg["close_today_includes_open"]
    slip_rate = cfg["slippage_per_side"]

    n_seg = end_idx - start_idx - 1
    if n_seg < 2:
        return pd.DataFrame(), pd.DataFrame(), {"total_pnl": 0.0, "sharpe": np.nan, "max_dd_rmb": 0.0, "n_trades": 0, "reconcile_err": 0.0}

    need_td = (ct_rate != oc_rate) or (ct_fixed != oc_fixed)
    td_codes = _build_trading_day_codes(dt_strs, start_idx, end_idx) if need_td else None

    bar_pnl = np.zeros(n_seg, dtype=np.float64)
    bar_pos = np.zeros(n_seg, dtype=np.int8)
    bar_dt = dt_strs[start_idx + 1 : end_idx]

    trades = []
    cur_pos = 0
    entry_px = 0.0
    entry_time = ""
    entry_td = -999999999
    entry_open_cost = 0.0
    hold_bars = 0
    n_reversals = 0

    for k in range(n_seg):
        t = start_idx + k
        p_target = int(pos[t])
        o_next = float(open_px[t + 1])
        c_cur = float(close_px[t])
        c_next = float(close_px[t + 1])
        t_next_str = str(dt_strs[t + 1])
        next_td = int(td_codes[k + 1]) if td_codes is not None else k + 1

        bar_cost = 0.0
        if p_target != cur_pos:
            if cur_pos != 0:
                is_today = (next_td == entry_td) if td_codes is not None else False
                cl_rate = ct_rate if is_today else oc_rate
                cl_fixed = ct_fixed if is_today else oc_fixed
                open_adj = 0.0
                if is_today and ct_inc_open:
                    open_adj = (ct_rate - oc_rate) * entry_px * mult + (ct_fixed - oc_fixed)
                close_cost = (cl_rate + slip_rate) * o_next * mult + cl_fixed
                bar_cost += close_cost + open_adj
                raw_pnl = cur_pos * mult * (o_next - entry_px)
                tr_cost = entry_open_cost + open_adj + close_cost
                trades.append({
                    "fold_id": fold_id,
                    "direction": cur_pos,
                    "entry_time": entry_time,
                    "exit_time": t_next_str,
                    "entry_px": entry_px,
                    "exit_px": o_next,
                    "hold_bars": hold_bars,
                    "trade_pnl": raw_pnl - tr_cost,
                    "trade_cost": tr_cost,
                    "is_close_today": bool(is_today),
                    "is_reversal_exit": bool(p_target != 0),
                    "forced_eod_exit": False,
                })
                if p_target != 0:
                    n_reversals += 1
            if p_target != 0:
                open_cost = (oc_rate + slip_rate) * o_next * mult + oc_fixed
                bar_cost += open_cost
                entry_px = o_next
                entry_time = t_next_str
                entry_td = next_td
                entry_open_cost = open_cost
                hold_bars = 1
            else:
                entry_open_cost = 0.0
                hold_bars = 0
            cur_pos = p_target
        else:
            if cur_pos != 0:
                hold_bars += 1

        prev_eff = 0 if k == 0 else int(bar_pos[k - 1])
        bar_pnl[k] = mult * (prev_eff * (o_next - c_cur) + p_target * (c_next - o_next)) - bar_cost
        bar_pos[k] = p_target

    if cur_pos != 0:
        c_last = float(close_px[end_idx - 1])
        t_last = str(dt_strs[end_idx - 1])
        last_td = int(td_codes[-1]) if td_codes is not None else n_seg
        is_today = (last_td == entry_td) if td_codes is not None else False
        cl_rate = ct_rate if is_today else oc_rate
        cl_fixed = ct_fixed if is_today else oc_fixed
        open_adj = 0.0
        if is_today and ct_inc_open:
            open_adj = (ct_rate - oc_rate) * entry_px * mult + (ct_fixed - oc_fixed)
        close_cost = (cl_rate + slip_rate) * c_last * mult + cl_fixed
        raw_pnl = cur_pos * mult * (c_last - entry_px)
        tr_cost = entry_open_cost + open_adj + close_cost
        bar_pnl[-1] -= (close_cost + open_adj)
        trades.append({
            "fold_id": fold_id,
            "direction": cur_pos,
            "entry_time": entry_time,
            "exit_time": t_last,
            "entry_px": entry_px,
            "exit_px": c_last,
            "hold_bars": hold_bars,
            "trade_pnl": raw_pnl - tr_cost,
            "trade_cost": tr_cost,
            "is_close_today": bool(is_today),
            "is_reversal_exit": False,
            "forced_eod_exit": True,
        })

    eq_df = pd.DataFrame({
        "datetime": bar_dt,
        "fold_id": fold_id,
        "pos": bar_pos,
        "open": open_px[start_idx + 1 : end_idx],
        "close": close_px[start_idx + 1 : end_idx],
        "bar_pnl": bar_pnl,
    })
    trades_df = pd.DataFrame(trades)
    if len(trades_df) > 0:
        reconcile_err = abs(float(trades_df["trade_pnl"].sum()) - float(eq_df["bar_pnl"].sum()))
        assert reconcile_err < 1e-6, f"账本对账失败! err={reconcile_err}"
    else:
        reconcile_err = 0.0

    mean_p = float(np.mean(bar_pnl))
    std_p = float(np.std(bar_pnl, ddof=1))
    sharpe = float((mean_p / std_p) * np.sqrt(ann_factor)) if std_p > 1e-12 else 0.0
    cum = np.cumsum(bar_pnl)
    peak = np.maximum.accumulate(np.concatenate(([0.0], cum)))[1:]
    max_dd = float(np.max(peak - cum)) if len(cum) > 0 else 0.0

    summary = {
        "total_pnl": float(cum[-1]),
        "sharpe": sharpe,
        "max_dd_rmb": max_dd,
        "n_trades": len(trades_df),
        "n_reversals": n_reversals,
        "reconcile_err": reconcile_err,
    }
    return eq_df, trades_df, summary


def newey_west_t_test(x: np.ndarray, maxlags: int) -> Tuple[float, float]:
    arr = np.asarray(x, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 20:
        return np.nan, np.nan
    mean_v = float(np.mean(arr))
    e = arr - mean_v
    gamma0 = float(np.dot(e, e) / n)
    if gamma0 <= 1e-24:
        return 0.0, 1.0
    nw_var = gamma0
    L = min(maxlags, max(1, n // 4))
    for l in range(1, L + 1):
        w = 1.0 - l / (L + 1.0)
        nw_var += 2.0 * w * float(np.dot(e[l:], e[:-l]) / n)
    nw_var = max(nw_var, gamma0 * 0.25)
    se = np.sqrt(nw_var / n)
    t_stat = mean_v / se if se > 1e-18 else 0.0
    p_val = float(2.0 * (1.0 - stats.t.cdf(abs(t_stat), df=n - 1)))
    return float(t_stat), p_val


def _freeze_params(params: dict) -> tuple:
    return tuple(sorted((k, (round(float(v), 6) if isinstance(v, float) else v)) for k, v in params.items()))


def get_cached_positions(strat, df_full: pd.DataFrame, params: dict, pos_cache: dict) -> np.ndarray:
    p_key = _freeze_params(params)
    cache_key = (strat.name, p_key)
    if cache_key in pos_cache:
        return pos_cache[cache_key]
    if strat.name.endswith("_Rev"):
        base_name = strat.name[:-4]
        base_key = (base_name, p_key)
        if base_key in pos_cache:
            arr = (-pos_cache[base_key]).astype(np.int8)
            pos_cache[cache_key] = arr
            return arr
        if base_name in FULL_BY_NAME:
            base_arr = FULL_BY_NAME[base_name].generate_positions(df_full, params)
            pos_cache[base_key] = base_arr
            arr = (-base_arr).astype(np.int8)
            pos_cache[cache_key] = arr
            return arr
    arr = strat.generate_positions(df_full, params)
    pos_cache[cache_key] = arr
    return arr


def calc_bar_trade_stats(
    eq_df: pd.DataFrame,
    tr_df: pd.DataFrame,
    ann_factor: float,
    nw_lags: int,
    multiplier: float = 1.0,
) -> dict:
    keys = [
        "total_pnl", "ann_ret_on_500k", "sharpe", "daily_sharpe", "calmar",
        "max_dd_rmb", "max_dd_pct", "hac_tstat", "hac_pval", "n_trades",
        "win_rate", "profit_factor", "avg_hold_bars", "active_ratio",
        "breakeven_pts_per_side", "breakeven_bps_per_side",
    ]
    if len(eq_df) == 0:
        return {k: np.nan for k in keys}
    oos_pnls = eq_df["bar_pnl"].to_numpy(dtype=float)
    total_pnl = float(np.sum(oos_pnls))
    ann_ret = float(np.mean(oos_pnls) * ann_factor / INIT_CAPITAL)
    sd = float(np.std(oos_pnls, ddof=1))
    sharpe = float((np.mean(oos_pnls) / sd) * np.sqrt(ann_factor)) if sd > 1e-12 else 0.0

    # 按期货交易日(夜盘>=20:00归入次交易日)聚合日频 Sharpe
    dt_days = map_futures_trading_day(eq_df["datetime"])
    daily_pnls = pd.Series(oos_pnls).groupby(dt_days.to_numpy()).sum().to_numpy(dtype=float)
    d_sd = float(np.std(daily_pnls, ddof=1)) if len(daily_pnls) > 2 else 0.0
    daily_sharpe = float((np.mean(daily_pnls) / d_sd) * np.sqrt(252.0)) if d_sd > 1e-12 else 0.0

    cum = np.cumsum(oos_pnls)
    peak = np.maximum.accumulate(np.concatenate(([0.0], cum)))[1:]
    max_dd_rmb = float(np.max(peak - cum))
    max_dd_pct = float(max_dd_rmb / INIT_CAPITAL)
    calmar = float(ann_ret / max_dd_pct) if max_dd_pct > 1e-12 else np.nan
    t_hac, p_hac = newey_west_t_test(oos_pnls, nw_lags)
    act_ratio = float(np.mean(eq_df["pos"].to_numpy() != 0))
    if len(tr_df) > 0:
        tr_pnls = tr_df["trade_pnl"].to_numpy(dtype=float)
        win_rate = float(np.mean(tr_pnls > 0))
        gw = float(np.sum(tr_pnls[tr_pnls > 0]))
        gl = float(np.abs(np.sum(tr_pnls[tr_pnls < 0])))
        pf = float(gw / gl) if gl > 1e-9 else (np.inf if gw > 0 else np.nan)
        avg_hold = float(tr_df["hold_bars"].mean())
        mult = max(float(multiplier), 1e-12)
        breakeven_pts = float(total_pnl / (2.0 * len(tr_df) * mult)) if total_pnl > 0 else 0.0
        notional_sum = float((tr_df["entry_px"].to_numpy(dtype=float) + tr_df["exit_px"].to_numpy(dtype=float)).sum() * mult)
        breakeven_bps = float(10000.0 * total_pnl / notional_sum) if (total_pnl > 0 and notional_sum > 1e-9) else 0.0
    else:
        win_rate = pf = avg_hold = np.nan
        breakeven_pts = 0.0
        breakeven_bps = 0.0
    return {
        "total_pnl": total_pnl, "ann_ret_on_500k": ann_ret, "sharpe": sharpe, "daily_sharpe": daily_sharpe,
        "calmar": calmar, "max_dd_rmb": max_dd_rmb, "max_dd_pct": max_dd_pct,
        "hac_tstat": t_hac, "hac_pval": p_hac, "n_trades": int(len(tr_df)),
        "win_rate": win_rate, "profit_factor": pf, "avg_hold_bars": avg_hold,
        "active_ratio": act_ratio, "breakeven_pts_per_side": breakeven_pts,
        "breakeven_bps_per_side": breakeven_bps,
    }


def _estimate_trades_exchange_cost(
    tr_df: pd.DataFrame,
    sym: str,
    multiplier: float,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> float:
    """按交易明细估算交易所标准手续费总额（自动识别跨日/日内平今及大连双边平今）。"""
    if len(tr_df) == 0:
        return 0.0
    vk = get_ledger_fee_kwargs(sym, fee_multiplier=fee_multiplier, slippage_bps=slippage_bps)
    mult = float(multiplier)
    oc_rate = float(vk["cost_per_side"])
    oc_fixed = float(vk["cost_fixed_per_side"])
    ct_rate = float(vk["close_today_cost_per_side"])
    ct_fixed = float(vk["close_today_fixed_per_side"])
    ct_inc_open = bool(vk["close_today_includes_open"])
    slip_rate = float(vk["slippage_per_side"])

    en_px = tr_df["entry_px"].to_numpy(dtype=float)
    ex_px = tr_df["exit_px"].to_numpy(dtype=float)
    has_times = ("entry_time" in tr_df.columns and "exit_time" in tr_df.columns)
    is_today_arr = np.zeros(len(tr_df), dtype=bool)
    if has_times and (abs(ct_rate - oc_rate) > 1e-15 or abs(ct_fixed - oc_fixed) > 1e-15):
        en_td = map_futures_trading_day(tr_df["entry_time"])
        ex_td = map_futures_trading_day(tr_df["exit_time"])
        is_today_arr = np.asarray(en_td == ex_td, dtype=bool)

    open_fee = (oc_rate + slip_rate) * en_px * mult + oc_fixed
    cl_rate = np.where(is_today_arr, ct_rate, oc_rate)
    cl_fixed = np.where(is_today_arr, ct_fixed, oc_fixed)
    close_fee = (cl_rate + slip_rate) * ex_px * mult + cl_fixed
    open_adj = 0.0
    if ct_inc_open:
        open_adj = np.where(is_today_arr, (ct_rate - oc_rate) * en_px * mult + (ct_fixed - oc_fixed), 0.0)
    return float(np.sum(open_fee + open_adj + close_fee))


def calc_dev_cost_and_liquidity(
    df_dev: pd.DataFrame,
    eq_df: pd.DataFrame,
    tr_df: pd.DataFrame,
    ann_factor: float,
    multiplier: float = 1.0,
    sym: Optional[str] = None,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> dict:
    """严格基于开发区 [0:dev_end] 统计中位价、均成交量、准确盈亏平衡bps、万3参考净值及交易所标准费后参考净值。"""
    med_c = float(df_dev["close"].median()) if len(df_dev) > 0 else np.nan
    avg_vol = float(df_dev["volume"].mean()) if ("volume" in df_dev.columns and len(df_dev) > 0) else np.nan
    mult = max(float(multiplier), 1e-12)
    if len(tr_df) > 0 and len(eq_df) > 0:
        notional = float((tr_df["entry_px"].to_numpy(dtype=float) + tr_df["exit_px"].to_numpy(dtype=float)).sum() * mult)
        gross_pnl = float(eq_df["bar_pnl"].sum())
        cost_3bps = 0.0003 * notional
        net_pnl_3bps = gross_pnl - cost_3bps
        be_bps = float(10000.0 * gross_pnl / notional) if (gross_pnl > 0 and notional > 1e-9) else 0.0
        n_bars = max(len(eq_df), 1)
        net_ann_3bps = float(net_pnl_3bps / n_bars * ann_factor / INIT_CAPITAL)
    else:
        notional = 0.0
        gross_pnl = 0.0
        net_pnl_3bps = 0.0
        be_bps = 0.0
        n_bars = max(len(eq_df), 1)
        net_ann_3bps = 0.0

    out = {
        "dev_med_close": round(med_c, 4) if np.isfinite(med_c) else np.nan,
        "dev_avg_volume": round(avg_vol, 2) if np.isfinite(avg_vol) else np.nan,
        "dev_notional_sum": round(notional, 2),
        "dev_be_bps": round(be_bps, 2),
        "dev_net_pnl_3bps": round(net_pnl_3bps, 2),
        "dev_net_ann_ret_3bps": round(net_ann_3bps, 4),
    }
    if sym is not None:
        try:
            spec = get_variety_spec(sym)
            eff_cost = estimate_effective_cost_per_side(
                sym, ref_price=med_c if np.isfinite(med_c) else None,
                use_close_today=False, fee_multiplier=fee_multiplier, slippage_bps=slippage_bps,
            )
            exch_fee_total = _estimate_trades_exchange_cost(
                tr_df, sym, multiplier=mult, fee_multiplier=fee_multiplier, slippage_bps=slippage_bps
            ) if len(tr_df) > 0 else 0.0
            net_pnl_exch = gross_pnl - exch_fee_total
            net_ann_exch = float(net_pnl_exch / max(n_bars, 1) * ann_factor / INIT_CAPITAL) if len(eq_df) > 0 else 0.0
            out["dev_exchange_multiplier"] = float(spec.multiplier)
            out["dev_exchange_fee_type"] = spec.fee_type
            out["dev_exchange_bps"] = round(float(eff_cost * 10000.0), 4)
            out["dev_net_pnl_exchange"] = round(float(net_pnl_exch), 2)
            out["dev_net_ann_ret_exchange"] = round(float(net_ann_exch), 4)
        except KeyError:
            pass
    return out


def min_val_trades_rule(val_len: int, timeframe: str) -> int:
    if timeframe == "1day":
        return max(6, int(round(val_len / 40.0)))
    return max(15, int(round(val_len / 60.0)))


def run_single_csv_walkforward(
    sym: str,
    code: str,
    timeframe: str,
    feature_dir: Path,
    prior_mode: str = "train_direction",
    run_multi_eval: bool = True,
) -> Tuple[dict, List[dict]]:
    """
    单 CSV 滚动 Walk-Forward + 同区间多策略基准对比 (仅在 dev_end 内进行, 严禁触碰 Final Holdout)。
    prior_mode:
      - 'train_direction': 按本折 Train 单序列画像过滤 trend_like / mr_like / all
      - 'open_all': 全 35 个核心策略同台竞争 (供 Step B 消融实验直接调用)
    """
    ts_df = pd.read_csv(feature_dir / sym / timeframe / "ts_features.csv")
    n_total = len(ts_df)
    dt_strs = ts_df["datetime"].astype(str).to_numpy()
    o_arr = ts_df["open"].to_numpy(dtype=float)
    c_arr = ts_df["close"].to_numpy(dtype=float)

    split_info = compute_dev_holdout_split(n_total, timeframe)
    dev_end = split_info["dev_end"]
    min_train = split_info["min_train"]
    min_val = split_info["min_val"]
    min_test = split_info["min_test"]
    nw_lags = split_info["nw_lags"]

    out_dir = feature_dir / sym / timeframe
    out_dir.mkdir(parents=True, exist_ok=True)

    holdout_start = split_info["holdout_start"]
    holdout_start_time = str(dt_strs[holdout_start]) if 0 <= holdout_start < n_total else None
    holdout_end_time = str(dt_strs[-1]) if n_total > 0 else None

    if not split_info["sufficient"]:
        summary = {
            "品种名称": sym, "主连代码": code, "timeframe": timeframe,
            "n_bars_total": int(n_total), "dev_bars": int(max(0, dev_end)),
            "holdout_start": int(holdout_start), "holdout_bars": int(split_info["holdout_len"]),
            "holdout_start_time": holdout_start_time, "holdout_end_time": holdout_end_time,
            "holdout_status": "Insufficient_Bars",
            "init_capital": INIT_CAPITAL, "multiplier": MULTIPLIER, "cost_per_side": COST_PER_SIDE,
            "status": "Insufficient_Bars", "n_folds": 0, "primary_strategy": "None",
            "latest_train_direction": "Unknown",
            "oos_total_pnl": np.nan, "oos_ann_ret_on_500k": np.nan, "oos_sharpe": np.nan,
            "oos_daily_sharpe": np.nan, "oos_max_dd_rmb": np.nan, "oos_max_dd_pct": np.nan,
            "reconcile_diff": 0.0, "test_dq_alert": "Clean", "test_validity": "Insufficient_Bars",
        }
        for fn in ["wf_folds.csv", "oos_equity.csv", "oos_trades.csv", "all_strategies_eval.csv"]:
            pd.DataFrame().to_csv(out_dir / fn, index=False, encoding="utf-8-sig")
        with open(out_dir / "strategy_summary.json", "w", encoding="utf-8") as f:
            json.dump({k: (None if (isinstance(v, float) and not np.isfinite(v)) else v) for k, v in summary.items()}, f, ensure_ascii=False, indent=2)
        return summary, []

    # 严格限制所有特征与策略计算仅在 [0 : dev_end] 进行, 确保 Final Holdout 零泄漏
    df_dev = ts_df.iloc[:dev_end].reset_index(drop=True)
    dt_dev = dt_strs[:dev_end]
    o_dev = o_arr[:dev_end]
    c_dev = c_arr[:dev_end]

    train_end = max(min_train, int(dev_end * 0.40))
    val_len = max(min_val, int(dev_end * 0.20))
    step_test = max(min_test, int(dev_end * 0.15))
    min_val_trades = min_val_trades_rule(val_len, timeframe)

    pos_cache = {}
    fold_records = []
    eq_parts = []
    trade_parts = []
    bh_parts = []
    first_test_start = None
    last_test_end = None

    fold_id = 0
    while True:
        val_start = train_end + PURGE_BARS
        val_end = val_start + val_len
        test_start = val_end + PURGE_BARS
        if test_start + min_test > dev_end:
            break
        test_end = min(dev_end, test_start + step_test)
        if dev_end - test_end < min_test:
            test_end = dev_end

        if first_test_start is None:
            first_test_start = test_start
        last_test_end = test_end
        fold_id += 1

        ann_factor = estimate_train_ann_factor(df_dev, train_end, timeframe)
        dq_train = window_dq_check(df_dev.iloc[:train_end])
        dq_val = window_dq_check(df_dev.iloc[val_start:val_end])
        dq_test = window_dq_check(df_dev.iloc[test_start:test_end])

        prof_tr = classify_train_behavior_and_anchor(df_dev, train_end, timeframe=timeframe)
        train_dir = prof_tr["direction"]
        anchor = prof_tr["anchor"]

        if prior_mode == "train_direction":
            if train_dir == "trend":
                eligible_strats = [s for s in CORE_STRATEGIES if s.behavior_type == "trend_like"]
            elif train_dir == "mr":
                eligible_strats = [s for s in CORE_STRATEGIES if s.behavior_type == "mr_like"]
            else:
                eligible_strats = list(CORE_STRATEGIES)
        else:
            eligible_strats = list(CORE_STRATEGIES)

        best_score = -1e9
        best_fam = "Cash_NoStrategy"
        best_beh = "cash"
        best_pstr = "flat"
        best_pos = np.zeros(dev_end, dtype=np.int8)
        best_val_sharpe = 0.0
        best_val_nbr_sharpe = 0.0
        best_val_dd_rmb = 0.0
        best_val_trades = 0

        if dq_train["dq_severity"] != "Severe" and dq_val["dq_severity"] != "Severe":
            for strat in eligible_strats:
                variants = strat.get_param_variants(anchor)
                v_sharpes = []
                v_stats = []
                for pstr, p_dict in variants:
                    pos_arr = get_cached_positions(strat, df_dev, p_dict, pos_cache)
                    pnl_v, sh_v, dd_v, ntr_v = eval_fast_1lot_metrics(
                        pos_arr, o_dev, c_dev, val_start, val_end, ann_factor, MULTIPLIER, COST_PER_SIDE
                    )
                    v_sharpes.append(sh_v if np.isfinite(sh_v) else -9.0)
                    v_stats.append((pstr, pos_arr, pnl_v, sh_v, dd_v, ntr_v))

                nbr_mean = float(np.mean(v_sharpes))
                for pstr, pos_arr, pnl_v, sh_v, dd_v, ntr_v in v_stats:
                    if ntr_v < min_val_trades or not np.isfinite(sh_v):
                        continue
                    # Step A 加固 Val 选模门槛: 交易笔数达标 + Sharpe > 0.15 + 邻域均值 > 0 + 回撤收益比 >= 0.25
                    pnl_dd_ok = (pnl_v > 0.0) and (dd_v > 1e-9 and (pnl_v / dd_v) >= 0.25)
                    if sh_v > 0.15 and nbr_mean > 0.0 and pnl_dd_ok:
                        stab_score = 0.5 * sh_v + 0.5 * nbr_mean
                        if stab_score > best_score:
                            best_score = stab_score
                            best_fam = strat.name
                            best_beh = strat.behavior_type
                            best_pstr = pstr
                            best_pos = pos_arr
                            best_val_sharpe = sh_v
                            best_val_nbr_sharpe = nbr_mean
                            best_val_dd_rmb = dd_v
                            best_val_trades = ntr_v

        eq_te, tr_te, sum_te = simulate_1lot_ledger(
            best_pos, dt_dev, o_dev, c_dev, test_start, test_end, ann_factor, INIT_CAPITAL, MULTIPLIER, COST_PER_SIDE, fold_id
        )
        bh_pos = np.ones(dev_end, dtype=np.int8)
        eq_bh, _, _ = simulate_1lot_ledger(
            bh_pos, dt_dev, o_dev, c_dev, test_start, test_end, ann_factor, INIT_CAPITAL, MULTIPLIER, COST_PER_SIDE, fold_id
        )
        if len(eq_te) > 0:
            eq_te["strategy_name"] = best_fam
            eq_parts.append(eq_te)
        if len(tr_te) > 0:
            tr_te["strategy_name"] = best_fam
            trade_parts.append(tr_te)
        if len(eq_bh) > 0:
            bh_parts.append(eq_bh)

        fold_records.append({
            "fold_id": fold_id,
            "train_end_idx": train_end,
            "val_start_idx": val_start,
            "val_end_idx": val_end,
            "test_start_idx": test_start,
            "test_end_idx": test_end,
            "test_start_time": str(dt_dev[test_start]),
            "test_end_time": str(dt_dev[test_end - 1]),
            "train_ann_factor": round(ann_factor, 2),
            "dq_train": dq_train["dq_severity"],
            "dq_val": dq_val["dq_severity"],
            "dq_test": dq_test["dq_severity"],
            "train_direction": train_dir,
            "train_trend_score": prof_tr["trend_score"],
            "n_candidates_eval": len(eligible_strats),
            "min_val_trades_req": min_val_trades,
            "selected_strategy": best_fam,
            "selected_behavior": best_beh,
            "selected_params": best_pstr,
            "val_sharpe": round(float(best_val_sharpe), 4),
            "val_nbr_sharpe": round(float(best_val_nbr_sharpe), 4),
            "val_max_dd_rmb": round(float(best_val_dd_rmb), 2),
            "val_trades": int(best_val_trades),
            "test_pnl": round(float(sum_te["total_pnl"]), 2),
            "test_sharpe": round(_sf(sum_te["sharpe"]), 4) if np.isfinite(sum_te["sharpe"]) else np.nan,
            "test_max_dd_rmb": round(float(sum_te["max_dd_rmb"]), 2),
            "test_trades": int(sum_te["n_trades"]),
        })
        if test_end >= dev_end:
            break
        train_end += step_test

    folds_df = pd.DataFrame(fold_records)
    oos_eq_df = pd.concat(eq_parts, ignore_index=True) if eq_parts else pd.DataFrame()
    oos_tr_df = pd.concat(trade_parts, ignore_index=True) if trade_parts else pd.DataFrame()
    oos_bh_df = pd.concat(bh_parts, ignore_index=True) if bh_parts else pd.DataFrame()

    # 汇总统计采用末折 Train 年化因子 (严格不依赖未来与外部日线)
    final_ann_factor = float(folds_df["train_ann_factor"].iloc[-1]) if len(folds_df) > 0 else 252.0
    wf_stats = calc_bar_trade_stats(oos_eq_df, oos_tr_df, final_ann_factor, nw_lags)
    bh_stats = calc_bar_trade_stats(oos_bh_df, pd.DataFrame(), final_ann_factor, nw_lags)
    reconcile_diff = abs(float(oos_tr_df["trade_pnl"].sum()) - wf_stats["total_pnl"]) if len(oos_tr_df) > 0 else 0.0
    assert reconcile_diff < 1e-5, f"{sym} {timeframe} 总账本对账差 {reconcile_diff}"

    test_has_severe = bool((folds_df["dq_test"] == "Severe").any()) if len(folds_df) > 0 else False
    test_has_minor = bool((folds_df["dq_test"] == "Minor_Sanitized").any()) if len(folds_df) > 0 else False
    non_cash_folds = folds_df[folds_df["selected_strategy"] != "Cash_NoStrategy"]
    prim_strat = str(non_cash_folds["selected_strategy"].mode().iloc[0]) if len(non_cash_folds) > 0 else "Cash_NoStrategy"
    prim_beh = str(BEHAVIOR_TYPE_MAP.get(prim_strat, "cash")) if prim_strat != "Cash_NoStrategy" else "cash"
    last_strat = str(folds_df["selected_strategy"].iloc[-1]) if len(folds_df) > 0 else "None"
    last_params = str(folds_df["selected_params"].iloc[-1]) if len(folds_df) > 0 else ""
    last_train_dir = str(folds_df["train_direction"].iloc[-1]) if len(folds_df) > 0 else "Unknown"
    last_trend_sc = float(folds_df["train_trend_score"].iloc[-1]) if len(folds_df) > 0 else np.nan

    if test_has_severe:
        test_validity = "Test_Quality_Alert"
    elif prim_strat == "Cash_NoStrategy":
        test_validity = "Valid_NoStrategy_Cash"
    elif np.isfinite(wf_stats["sharpe"]) and wf_stats["sharpe"] > 0 and (folds_df["test_pnl"] > 0).mean() >= 0.5:
        test_validity = "Valid_OOS_Positive"
    else:
        test_validity = "Valid_OOS_Weak"

    is_clean_test = not test_has_severe

    multi_rows = []
    if run_multi_eval and first_test_start is not None and last_test_end is not None:
        multi_rows.append({
            "品种名称": sym, "主连代码": code, "timeframe": timeframe,
            "is_clean_test": is_clean_test,
            "strategy_name": f"WF[{prim_strat}]", "base_strategy": prim_strat,
            "eval_mode": "WalkForward_OOS",
            "category": CORE_BY_NAME[prim_strat].category if prim_strat in CORE_BY_NAME else "cash",
            "source": CORE_BY_NAME[prim_strat].source if prim_strat in CORE_BY_NAME else "wf",
            "behavior_type": prim_beh, "params_str": last_params,
            "matches_latest_train_prior": True, "oos_bars": int(len(oos_eq_df)),
            "reconcile_diff": float(reconcile_diff),
            **{k: _sf(v) if k != "n_trades" else int(v) for k, v in wf_stats.items()},
        })
        for strat in CORE_STRATEGIES:
            pos_def = get_cached_positions(strat, df_dev, strat.default_params, pos_cache)
            eq_s, tr_s, sum_s = simulate_1lot_ledger(
                pos_def, dt_dev, o_dev, c_dev, first_test_start, last_test_end, final_ann_factor, INIT_CAPITAL, MULTIPLIER, COST_PER_SIDE, 0
            )
            st_s = calc_bar_trade_stats(eq_s, tr_s, final_ann_factor, nw_lags)
            matches_prior = (
                True if last_train_dir == "neutral"
                else (strat.behavior_type == "trend_like" if last_train_dir == "trend" else strat.behavior_type == "mr_like")
            )
            multi_rows.append({
                "品种名称": sym, "主连代码": code, "timeframe": timeframe,
                "is_clean_test": is_clean_test,
                "strategy_name": strat.name, "base_strategy": strat.name,
                "eval_mode": "CoreDefault_OOS", "category": strat.category,
                "source": strat.source, "behavior_type": strat.behavior_type,
                "params_str": json.dumps(strat.default_params, ensure_ascii=False),
                "matches_latest_train_prior": bool(matches_prior),
                "oos_bars": int(len(eq_s)),
                "reconcile_diff": float(sum_s["reconcile_err"]),
                **{k: _sf(v) if k != "n_trades" else int(v) for k, v in st_s.items()},
            })
        eq_b, tr_b, sum_b = simulate_1lot_ledger(
            np.ones(dev_end, dtype=np.int8), dt_dev, o_dev, c_dev, first_test_start, last_test_end, final_ann_factor, INIT_CAPITAL, MULTIPLIER, COST_PER_SIDE, 0
        )
        st_b = calc_bar_trade_stats(eq_b, tr_b, final_ann_factor, nw_lags)
        multi_rows.append({
            "品种名称": sym, "主连代码": code, "timeframe": timeframe,
            "is_clean_test": is_clean_test,
            "strategy_name": "BuyAndHold", "base_strategy": "BuyAndHold",
            "eval_mode": "Benchmark_BH", "category": "benchmark",
            "source": "benchmark", "behavior_type": "long_only", "params_str": "pos=1",
            "matches_latest_train_prior": True, "oos_bars": int(len(eq_b)),
            "reconcile_diff": float(sum_b["reconcile_err"]),
            **{k: _sf(v) if k != "n_trades" else int(v) for k, v in st_b.items()},
        })

    all_eval_df = pd.DataFrame(multi_rows)
    if len(all_eval_df) > 0:
        core_only = all_eval_df[all_eval_df["eval_mode"] == "CoreDefault_OOS"]
        core_valid = core_only[core_only["n_trades"] >= (6 if timeframe == "1day" else 15)].sort_values("sharpe", ascending=False)
        if len(core_valid) == 0:
            core_valid = core_only.sort_values("sharpe", ascending=False)
        top_core_name = str(core_valid.iloc[0]["strategy_name"])
        top_core_sharpe = _sf(core_valid.iloc[0]["sharpe"])
        top_core_ann = _sf(core_valid.iloc[0]["ann_ret_on_500k"])
    else:
        top_core_name, top_core_sharpe, top_core_ann = "None", np.nan, np.nan

    folds_df.to_csv(out_dir / "wf_folds.csv", index=False, encoding="utf-8-sig")
    oos_eq_df.to_csv(out_dir / "oos_equity.csv", index=False, encoding="utf-8-sig")
    oos_tr_df.to_csv(out_dir / "oos_trades.csv", index=False, encoding="utf-8-sig")
    all_eval_df.to_csv(out_dir / "all_strategies_eval.csv", index=False, encoding="utf-8-sig")

    summary = {
        "品种名称": sym, "主连代码": code, "timeframe": timeframe,
        "n_bars_total": int(n_total), "dev_bars": int(dev_end),
        "holdout_start": int(holdout_start), "holdout_bars": int(split_info["holdout_len"]),
        "holdout_start_time": holdout_start_time, "holdout_end_time": holdout_end_time,
        "holdout_status": "Sealed_Untouched",
        "init_capital": INIT_CAPITAL, "multiplier": MULTIPLIER, "cost_per_side": COST_PER_SIDE,
        "status": "Completed", "n_folds": int(len(folds_df)),
        "first_test_start": int(first_test_start), "last_test_end": int(last_test_end),
        "oos_bars": int(len(oos_eq_df)),
        "train_ann_factor_last": round(final_ann_factor, 2),
        "latest_train_direction": last_train_dir,
        "latest_trend_score": _sf(last_trend_sc),
        "primary_strategy_mode": prim_strat,
        "primary_strategy": prim_strat,
        "primary_behavior": prim_beh,
        "latest_fold_strategy": last_strat,
        "latest_fold_params": last_params,
        "non_cash_fold_ratio": round(float(len(non_cash_folds) / max(len(folds_df), 1)), 3),
        "top_core_default_strategy": top_core_name,
        "top_core_default_sharpe": _sf(top_core_sharpe),
        "top_core_default_ann_ret_500k": _sf(top_core_ann),
        "oos_total_pnl": _sf(wf_stats["total_pnl"]),
        "oos_ann_ret_on_500k": _sf(wf_stats["ann_ret_on_500k"]),
        "oos_sharpe": _sf(wf_stats["sharpe"]),
        "oos_daily_sharpe": _sf(wf_stats["daily_sharpe"]),
        "oos_calmar": _sf(wf_stats["calmar"]),
        "oos_max_dd_rmb": _sf(wf_stats["max_dd_rmb"]),
        "oos_max_dd_pct": _sf(wf_stats["max_dd_pct"]),
        "oos_hac_tstat": _sf(wf_stats["hac_tstat"]),
        "oos_hac_pval": _sf(wf_stats["hac_pval"]),
        "oos_n_trades": int(wf_stats["n_trades"]),
        "oos_win_rate": _sf(wf_stats["win_rate"]),
        "oos_profit_factor": _sf(wf_stats["profit_factor"]),
        "oos_avg_hold_bars": _sf(wf_stats["avg_hold_bars"]),
        "oos_active_ratio": _sf(wf_stats["active_ratio"]),
        "oos_breakeven_pts_per_side": _sf(wf_stats["breakeven_pts_per_side"]),
        "bh_oos_total_pnl": _sf(bh_stats["total_pnl"]),
        "bh_oos_sharpe": _sf(bh_stats["sharpe"]),
        "beat_bh_sharpe": bool(np.isfinite(wf_stats["sharpe"]) and np.isfinite(bh_stats["sharpe"]) and wf_stats["sharpe"] > bh_stats["sharpe"] and wf_stats["total_pnl"] > 0),
        "test_dq_alert": "Severe" if test_has_severe else ("Minor_Sanitized" if test_has_minor else "Clean"),
        "test_validity": test_validity,
        "reconcile_diff": float(reconcile_diff),
    }
    with open(out_dir / "strategy_summary.json", "w", encoding="utf-8") as f:
        json.dump({k: (None if (isinstance(v, float) and not np.isfinite(v)) else v) for k, v in summary.items()}, f, ensure_ascii=False, indent=2)
    return summary, multi_rows


def _get_git_commit(workdir: Path) -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=str(workdir), stderr=subprocess.DEVNULL, text=True).strip()
        dirty = subprocess.call(["git", "diff", "--quiet"], cwd=str(workdir), stderr=subprocess.DEVNULL) != 0
        return f"{out}-dirty" if dirty else out
    except Exception:
        return "unknown"


def _sha256_file(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def write_experiment_manifest(
    workdir: Path,
    feature_dir: Path,
    data_dir: Path,
    extra_summary: dict | None = None,
    exp_id: str | None = None,
    out_dir: Path | None = None,
    pool_mode: str = "core",
    selection_config: dict | None = None,
) -> Path:
    strats = get_strategy_pool(pool_mode)
    target_dir = out_dir if out_dir is not None else feature_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "experiment_id": exp_id or f"WF_STEP_A_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": _get_git_commit(workdir),
        "future_list_sha256_16": _sha256_file(data_dir / "future_list.csv"),
        "strategy_registry_version": STRATEGY_REGISTRY_VERSION,
        "pool_mode": pool_mode,
        "candidate_count": len(strats),
        "strategy_ids": [s.name for s in strats],
        "behavior_counts": {
            "trend_like": sum(1 for s in strats if s.behavior_type == "trend_like"),
            "mr_like": sum(1 for s in strats if s.behavior_type == "mr_like"),
        },
        "split_config": {
            "holdout_ratio": HOLDOUT_RATIO,
            "holdout_policy": "Sealed_Untouched_During_Dev",
            "purge_bars": PURGE_BARS,
            "1day": {"min_train": 240, "min_val": 120, "min_test": 120, "dev_init_train_ratio": 0.40, "val_ratio": 0.20, "step_ratio": 0.15},
            "1h": {"min_train": 1200, "min_val": 600, "min_test": 600, "dev_init_train_ratio": 0.40, "val_ratio": 0.20, "step_ratio": 0.15, "ann_factor_source": "Train_Window_Only"},
        },
        "execution_config": {
            "init_capital": INIT_CAPITAL,
            "multiplier": MULTIPLIER,
            "cost_per_side": COST_PER_SIDE,
            "position_mode": "fixed_1lot_non_compounding",
            "fill_rule": "next_bar_open_forced_fold_eod_close",
        },
        "selection_config": selection_config or {
            "prior_mode": "train_direction",
            "min_val_sharpe": 0.15,
            "min_val_nbr_sharpe": 0.0,
            "min_val_pnl_dd_ratio": 0.25,
            "min_val_trades_rule": "1d: max(6, round(val_len/40)); 1h: max(15, round(val_len/60))",
            "dq_test_severe_isolation": True,
        },
        "summary": extra_summary or {},
    }
    fn = "manifest.json" if out_dir is not None else "experiment_manifest.json"
    out_path = target_dir / fn
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def _pick_winner_from_fold_table(eligible_names: List[str], strat_best_map: dict, dev_end: int):
    best_score = -1e9
    best_tup = ("Cash_NoStrategy", "cash", "flat", np.zeros(dev_end, dtype=np.int8), 0.0, 0.0, 0.0, 0)
    for sname in eligible_names:
        cand = strat_best_map.get(sname)
        if cand is None:
            continue
        stab_score = cand[0]
        if stab_score > best_score:
            best_score = stab_score
            best_tup = cand[1:]
    return best_tup


def run_csv_ablation_and_cost_sweep(
    sym: str,
    code: str,
    timeframe: str,
    feature_dir: Path,
    n_random_seeds: int = 10,
    cost_bps_list: Tuple[float, ...] = (0.0, 1.5, 3.0, 5.0),
    use_exchange_fee: bool = False,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> Optional[dict]:
    """
    Step B 核心消融与成本敏感性引擎 (严格仅在开发期 [0 : dev_end] 运行, Final Holdout 保持封存):
      1) 同池四组配对消融:
         - prior_dir: Train画像方向过滤 (trend/mr/neutral)
         - open_all:  35核心池无先验全开放竞争
         - anti_dir:  反向画像对照 (验证方向标签本身是否有效)
         - rand_0..9: 与 prior_dir 等规模随机子集 (剥离候选数缩减效应)
      2) 真实账本单边费率敏感性阶梯测试: 0 / 1.5 / 3.0 / 5.0 bps (WF先验 vs 全开放 vs 35个体策略)
    """
    ts_df = pd.read_csv(feature_dir / sym / timeframe / "ts_features.csv")
    n_total = len(ts_df)
    split_info = compute_dev_holdout_split(n_total, timeframe)
    if not split_info["sufficient"]:
        return None

    dev_end = split_info["dev_end"]
    min_train = split_info["min_train"]
    min_val = split_info["min_val"]
    min_test = split_info["min_test"]
    nw_lags = split_info["nw_lags"]

    df_dev = ts_df.iloc[:dev_end].reset_index(drop=True)
    dt_dev = ts_df["datetime"].astype(str).to_numpy()[:dev_end]
    o_dev = ts_df["open"].to_numpy(dtype=float)[:dev_end]
    c_dev = ts_df["close"].to_numpy(dtype=float)[:dev_end]

    exec_cfg = resolve_variety_execution_config(
        sym if use_exchange_fee else None,
        fee_multiplier=fee_multiplier,
        slippage_per_side=slippage_bps * 1e-4,
    )
    eff_mult = float(exec_cfg["multiplier"])
    ledger_kw = {
        "cost_fixed_per_side": float(exec_cfg["cost_fixed_per_side"]),
        "close_today_cost_per_side": float(exec_cfg["close_today_cost_per_side"]),
        "close_today_fixed_per_side": float(exec_cfg["close_today_fixed_per_side"]),
        "close_today_includes_open": bool(exec_cfg["close_today_includes_open"]),
        "slippage_per_side": float(exec_cfg["slippage_per_side"]),
    }

    train_end = max(min_train, int(dev_end * 0.40))
    val_len = max(min_val, int(dev_end * 0.20))
    step_test = max(min_test, int(dev_end * 0.15))
    min_val_trades = min_val_trades_rule(val_len, timeframe)

    pos_cache = {}
    arm_names = ["prior_dir", "open_all", "anti_dir"] + [f"rand_{k}" for k in range(n_random_seeds)]
    arm_eq_parts = {a: [] for a in arm_names}
    arm_tr_parts = {a: [] for a in arm_names}
    arm_fold_pnls = {a: [] for a in arm_names}
    arm_fold_strats = {a: [] for a in arm_names}

    fold_winners_for_cost = {"prior_dir": [], "open_all": []}
    fold_bounds = []
    dq_severe_any = False
    dir_counts = {"trend": 0, "mr": 0, "neutral": 0}
    first_test_start = None
    last_test_end = None
    final_ann_factor = 252.0

    fold_id = 0
    while True:
        val_start = train_end + PURGE_BARS
        val_end = val_start + val_len
        test_start = val_end + PURGE_BARS
        if test_start + min_test > dev_end:
            break
        test_end = min(dev_end, test_start + step_test)
        if dev_end - test_end < min_test:
            test_end = dev_end
        if first_test_start is None:
            first_test_start = test_start
        last_test_end = test_end
        fold_id += 1

        ann_factor = estimate_train_ann_factor(df_dev, train_end, timeframe)
        final_ann_factor = round(ann_factor, 2)
        dq_train = window_dq_check(df_dev.iloc[:train_end])
        dq_val = window_dq_check(df_dev.iloc[val_start:val_end])
        dq_test = window_dq_check(df_dev.iloc[test_start:test_end])
        if dq_test["dq_severity"] == "Severe":
            dq_severe_any = True

        prof_tr = classify_train_behavior_and_anchor(df_dev, train_end, timeframe=timeframe)
        train_dir = prof_tr["direction"]
        dir_counts[train_dir] += 1
        anchor = prof_tr["anchor"]

        # 一次性为当前折评估全部 35 个核心策略在 Val 上的最优变体
        strat_best_map = {}
        if dq_train["dq_severity"] != "Severe" and dq_val["dq_severity"] != "Severe":
            for strat in CORE_STRATEGIES:
                variants = strat.get_param_variants(anchor)
                v_sharpes = []
                v_stats = []
                for pstr, p_dict in variants:
                    pos_arr = get_cached_positions(strat, df_dev, p_dict, pos_cache)
                    pnl_v, sh_v, dd_v, ntr_v = eval_fast_1lot_metrics_with_fees(
                        pos_arr, dt_dev, o_dev, c_dev, val_start, val_end, ann_factor,
                        multiplier=eff_mult,
                        cost_per_side=exec_cfg["cost_per_side"],
                        cost_fixed_per_side=ledger_kw["cost_fixed_per_side"],
                        close_today_cost_per_side=ledger_kw["close_today_cost_per_side"],
                        close_today_fixed_per_side=ledger_kw["close_today_fixed_per_side"],
                        close_today_includes_open=ledger_kw["close_today_includes_open"],
                        slippage_per_side=ledger_kw["slippage_per_side"],
                    )
                    v_sharpes.append(sh_v if np.isfinite(sh_v) else -9.0)
                    v_stats.append((pstr, pos_arr, pnl_v, sh_v, dd_v, ntr_v))

                nbr_mean = float(np.mean(v_sharpes))
                best_s_stab = -1e9
                best_s_tup = None
                for pstr, pos_arr, pnl_v, sh_v, dd_v, ntr_v in v_stats:
                    if ntr_v < min_val_trades or not np.isfinite(sh_v):
                        continue
                    pnl_dd_ok = (pnl_v > 0.0) and (dd_v > 1e-9 and (pnl_v / dd_v) >= 0.25)
                    if sh_v > 0.15 and nbr_mean > 0.0 and pnl_dd_ok:
                        stab = 0.5 * sh_v + 0.5 * nbr_mean
                        if stab > best_s_stab:
                            best_s_stab = stab
                            best_s_tup = (stab, strat.name, strat.behavior_type, pstr, pos_arr, sh_v, nbr_mean, dd_v, ntr_v)
                if best_s_tup is not None:
                    strat_best_map[strat.name] = best_s_tup

        all_names = [s.name for s in CORE_STRATEGIES]
        trend_names = [s.name for s in CORE_STRATEGIES if s.behavior_type == "trend_like"]
        mr_names = [s.name for s in CORE_STRATEGIES if s.behavior_type == "mr_like"]

        if train_dir == "trend":
            prior_names, anti_names = trend_names, mr_names
        elif train_dir == "mr":
            prior_names, anti_names = mr_names, trend_names
        else:
            prior_names, anti_names = all_names, all_names

        arm_subsets = {"prior_dir": prior_names, "open_all": all_names, "anti_dir": anti_names}
        seed_base = int(hashlib.md5(f"{sym}_{timeframe}_{fold_id}".encode("utf-8")).hexdigest()[:8], 16)
        k_sub = len(prior_names)
        for rk in range(n_random_seeds):
            if k_sub >= len(all_names):
                arm_subsets[f"rand_{rk}"] = all_names
            else:
                rng = np.random.default_rng(seed_base + rk * 1009)
                chosen_idx = sorted(rng.choice(len(all_names), size=k_sub, replace=False).tolist())
                arm_subsets[f"rand_{rk}"] = [all_names[i] for i in chosen_idx]

        fold_bounds.append((fold_id, test_start, test_end, ann_factor))
        test_sim_cache = {}
        for arm in arm_names:
            fam, beh, pstr, pos_arr, _, _, _, _ = _pick_winner_from_fold_table(arm_subsets[arm], strat_best_map, dev_end)
            sim_key = (fam, pstr)
            if sim_key not in test_sim_cache:
                test_sim_cache[sim_key] = simulate_1lot_ledger(
                    pos_arr, dt_dev, o_dev, c_dev, test_start, test_end, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], fold_id, **ledger_kw
                )
            eq_te, tr_te, sum_te = test_sim_cache[sim_key]
            arm_eq_parts[arm].append(eq_te)
            if len(tr_te) > 0:
                arm_tr_parts[arm].append(tr_te)
            arm_fold_pnls[arm].append(float(sum_te["total_pnl"]))
            arm_fold_strats[arm].append(fam)
            if arm in fold_winners_for_cost:
                fold_winners_for_cost[arm].append((fold_id, test_start, test_end, ann_factor, pos_arr, fam))

        if test_end >= dev_end:
            break
        train_end += step_test

    if dq_severe_any:
        return {"品种名称": sym, "主连代码": code, "timeframe": timeframe, "is_clean_test": False}

    arm_stats = {}
    arm_bar_pnls = {}
    for arm in arm_names:
        eq_df = pd.concat(arm_eq_parts[arm], ignore_index=True) if arm_eq_parts[arm] else pd.DataFrame()
        tr_df = pd.concat(arm_tr_parts[arm], ignore_index=True) if arm_tr_parts[arm] else pd.DataFrame()
        st = calc_bar_trade_stats(eq_df, tr_df, final_ann_factor, nw_lags, multiplier=eff_mult)
        st["pos_fold_ratio"] = float(np.mean(np.array(arm_fold_pnls[arm]) > 0)) if arm_fold_pnls[arm] else 0.0
        st["cash_fold_ratio"] = float(np.mean([s == "Cash_NoStrategy" for s in arm_fold_strats[arm]]))
        st["valid_pos"] = bool(np.isfinite(st["sharpe"]) and st["sharpe"] > 0 and st["pos_fold_ratio"] >= 0.5 and st["cash_fold_ratio"] < 1.0)
        arm_stats[arm] = st
        arm_bar_pnls[arm] = eq_df["bar_pnl"].to_numpy(dtype=float) if len(eq_df) > 0 else np.array([])

    # 配对检验: prior_dir vs open_all / anti_dir / 10随机种子均值
    rand_sharpes = [arm_stats[f"rand_{k}"]["sharpe"] for k in range(n_random_seeds)]
    rand_daily_sharpes = [arm_stats[f"rand_{k}"]["daily_sharpe"] for k in range(n_random_seeds)]
    rand_pnls = [arm_stats[f"rand_{k}"]["total_pnl"] for k in range(n_random_seeds)]
    rand_bar_mat = np.vstack([arm_bar_pnls[f"rand_{k}"] for k in range(n_random_seeds)])
    rand_bar_mean = np.mean(rand_bar_mat, axis=0)

    paired_row = {
        "品种名称": sym, "主连代码": code, "timeframe": timeframe, "is_clean_test": True,
        "n_folds": fold_id, "oos_bars": int(len(arm_bar_pnls["prior_dir"])),
        "n_trend_folds": dir_counts["trend"], "n_mr_folds": dir_counts["mr"], "n_neutral_folds": dir_counts["neutral"],
        # prior_dir
        "prior_sharpe": _sf(arm_stats["prior_dir"]["sharpe"]),
        "prior_daily_sharpe": _sf(arm_stats["prior_dir"]["daily_sharpe"]),
        "prior_pnl": _sf(arm_stats["prior_dir"]["total_pnl"]),
        "prior_max_dd_pct": _sf(arm_stats["prior_dir"]["max_dd_pct"]),
        "prior_trades": int(arm_stats["prior_dir"]["n_trades"]),
        "prior_cash_ratio": _sf(arm_stats["prior_dir"]["cash_fold_ratio"]),
        "prior_valid_pos": arm_stats["prior_dir"]["valid_pos"],
        # open_all
        "open_sharpe": _sf(arm_stats["open_all"]["sharpe"]),
        "open_daily_sharpe": _sf(arm_stats["open_all"]["daily_sharpe"]),
        "open_pnl": _sf(arm_stats["open_all"]["total_pnl"]),
        "open_max_dd_pct": _sf(arm_stats["open_all"]["max_dd_pct"]),
        "open_trades": int(arm_stats["open_all"]["n_trades"]),
        "open_cash_ratio": _sf(arm_stats["open_all"]["cash_fold_ratio"]),
        "open_valid_pos": arm_stats["open_all"]["valid_pos"],
        # anti_dir
        "anti_sharpe": _sf(arm_stats["anti_dir"]["sharpe"]),
        "anti_daily_sharpe": _sf(arm_stats["anti_dir"]["daily_sharpe"]),
        "anti_pnl": _sf(arm_stats["anti_dir"]["total_pnl"]),
        "anti_valid_pos": arm_stats["anti_dir"]["valid_pos"],
        # rand_equal mean (10 seeds)
        "rand_mean_sharpe": float(np.mean(rand_sharpes)),
        "rand_mean_daily_sharpe": float(np.mean(rand_daily_sharpes)),
        "rand_mean_pnl": float(np.mean(rand_pnls)),
        "rand_pos_prob": float(np.mean([arm_stats[f"rand_{k}"]["valid_pos"] for k in range(n_random_seeds)])),
        # 关键配对差值
        "d_sharpe_prior_vs_open": _sf(arm_stats["prior_dir"]["sharpe"] - arm_stats["open_all"]["sharpe"]),
        "d_pnl_prior_vs_open": _sf(arm_stats["prior_dir"]["total_pnl"] - arm_stats["open_all"]["total_pnl"]),
        "d_sharpe_prior_vs_rand": _sf(arm_stats["prior_dir"]["sharpe"] - np.mean(rand_sharpes)),
        "d_pnl_prior_vs_rand": _sf(arm_stats["prior_dir"]["total_pnl"] - np.mean(rand_pnls)),
        "d_sharpe_prior_vs_anti": _sf(arm_stats["prior_dir"]["sharpe"] - arm_stats["anti_dir"]["sharpe"]),
        "d_pnl_prior_vs_anti": _sf(arm_stats["prior_dir"]["total_pnl"] - arm_stats["anti_dir"]["total_pnl"]),
        "hac_t_prior_vs_open": newey_west_t_test(arm_bar_pnls["prior_dir"] - arm_bar_pnls["open_all"], nw_lags)[0],
        "hac_t_prior_vs_rand": newey_west_t_test(arm_bar_pnls["prior_dir"] - rand_bar_mean, nw_lags)[0],
        "hac_t_prior_vs_anti": newey_west_t_test(arm_bar_pnls["prior_dir"] - arm_bar_pnls["anti_dir"], nw_lags)[0],
    }

    # === 成本阶梯敏感性 (严格按 simulate_1lot_ledger 扣单边费率 bps) ===
    wf_cost_rows = []
    for bps in cost_bps_list:
        c_rate = bps * 1e-4
        for arm_c in ["prior_dir", "open_all"]:
            eq_c_parts, tr_c_parts, fp_c = [], [], []
            for fid, ts_i, te_i, af_i, p_arr, fam_c in fold_winners_for_cost[arm_c]:
                eq_c, tr_c, sum_c = simulate_1lot_ledger(
                    p_arr, dt_dev, o_dev, c_dev, ts_i, te_i, af_i, INIT_CAPITAL, eff_mult, c_rate, fid
                )
                eq_c_parts.append(eq_c)
                if len(tr_c) > 0:
                    tr_c_parts.append(tr_c)
                fp_c.append(float(sum_c["total_pnl"]))
            eq_all_c = pd.concat(eq_c_parts, ignore_index=True)
            tr_all_c = pd.concat(tr_c_parts, ignore_index=True) if tr_c_parts else pd.DataFrame()
            st_c = calc_bar_trade_stats(eq_all_c, tr_all_c, final_ann_factor, nw_lags, multiplier=eff_mult)
            v_pos_c = bool(np.isfinite(st_c["sharpe"]) and st_c["sharpe"] > 0 and np.mean(np.array(fp_c) > 0) >= 0.5 and arm_stats[arm_c]["cash_fold_ratio"] < 1.0)
            wf_cost_rows.append({
                "品种名称": sym, "timeframe": timeframe, "arm": arm_c, "cost_bps_per_side": bps,
                "total_pnl": _sf(st_c["total_pnl"]), "sharpe": _sf(st_c["sharpe"]),
                "daily_sharpe": _sf(st_c["daily_sharpe"]), "max_dd_pct": _sf(st_c["max_dd_pct"]),
                "n_trades": int(st_c["n_trades"]), "valid_pos": v_pos_c,
            })

    core_cost_rows = []
    for bps in cost_bps_list:
        c_rate = bps * 1e-4
        for strat in CORE_STRATEGIES:
            pos_def = get_cached_positions(strat, df_dev, strat.default_params, pos_cache)
            eq_s, tr_s, _ = simulate_1lot_ledger(
                pos_def, dt_dev, o_dev, c_dev, first_test_start, last_test_end, final_ann_factor, INIT_CAPITAL, eff_mult, c_rate, 0
            )
            st_s = calc_bar_trade_stats(eq_s, tr_s, final_ann_factor, nw_lags, multiplier=eff_mult)
            core_cost_rows.append({
                "品种名称": sym, "timeframe": timeframe, "strategy_name": strat.name,
                "behavior_type": strat.behavior_type, "cost_bps_per_side": bps,
                "total_pnl": _sf(st_s["total_pnl"]), "sharpe": _sf(st_s["sharpe"]),
                "daily_sharpe": _sf(st_s["daily_sharpe"]), "n_trades": int(st_s["n_trades"]),
                "is_positive": bool(np.isfinite(st_s["sharpe"]) and st_s["sharpe"] > 0 and st_s["total_pnl"] > 0),
            })

    return {
        "is_clean_test": True,
        "paired_row": paired_row,
        "wf_cost_rows": wf_cost_rows,
        "core_cost_rows": core_cost_rows,
    }


def compute_signal_response_for_csv(
    sym: str,
    timeframe: str,
    feature_dir: Path,
    strategy_names: Tuple[str, ...] = ("SAR_EMA120_Rev", "Turtle_Rev", "BOLL_RSI", "BBI_Rev", "Donchian_Filtered", "SAR_EMA120"),
    horizons: Tuple[int, ...] = (1, 3, 5, 10, 20),
) -> List[dict]:
    """
    Step C 信号响应事件提取器 (严格仅在开发期 OOS [first_test_start : dev_end] 内执行, Holdout 封存):
      对每个策略的真实入场事件 (pos[t] != 0 且 pos[t] != pos[t-1]),
      统一以次根 open[t+1] 作为可执行入场价, 测量未来 h 根 close[t+h] 的条件方向收益(bps)、MFE、MAE 与市场状态。
    """
    ts_df = pd.read_csv(feature_dir / sym / timeframe / "ts_features.csv")
    split_info = compute_dev_holdout_split(len(ts_df), timeframe)
    if not split_info["sufficient"]:
        return []

    dev_end = split_info["dev_end"]
    min_train = split_info["min_train"]
    min_val = split_info["min_val"]
    train_end_0 = max(min_train, int(dev_end * 0.40))
    val_len = max(min_val, int(dev_end * 0.20))
    first_test_start = train_end_0 + PURGE_BARS + val_len + PURGE_BARS
    max_h = max(horizons)
    if dev_end - first_test_start <= max_h + 10:
        return []

    df_dev = ts_df.iloc[:dev_end].reset_index(drop=True)
    o_arr = df_dev["open"].to_numpy(dtype=float)
    h_arr = df_dev["high"].to_numpy(dtype=float)
    l_arr = df_dev["low"].to_numpy(dtype=float)
    c_arr = df_dev["close"].to_numpy(dtype=float)
    er_arr = df_dev["er_20"].to_numpy(dtype=float) if "er_20" in df_dev.columns else np.full(dev_end, np.nan)
    train_dir_0 = classify_train_behavior_and_anchor(df_dev, train_end_0, timeframe=timeframe)["direction"]

    pos_cache = {}
    events = []
    for sname in strategy_names:
        strat = FULL_BY_NAME[sname]
        pos_arr = get_cached_positions(strat, df_dev, strat.default_params, pos_cache)
        for t in range(first_test_start, dev_end - max_h):
            s_t = int(pos_arr[t])
            if s_t == 0 or s_t == int(pos_arr[t - 1]):
                continue
            entry_px = o_arr[t + 1]
            if not np.isfinite(entry_px) or entry_px <= 0:
                continue
            er_val = float(er_arr[t]) if np.isfinite(er_arr[t]) else np.nan
            er_regime = "Unknown" if not np.isfinite(er_val) else ("Low_ER(<0.20)" if er_val < 0.20 else ("High_ER(>=0.32)" if er_val >= 0.32 else "Mid_ER(0.20-0.32)"))

            row = {
                "品种名称": sym,
                "timeframe": timeframe,
                "strategy_name": sname,
                "behavior_type": strat.behavior_type,
                "train_dir_0": train_dir_0,
                "entry_idx": t,
                "direction": s_t,
                "er_regime": er_regime,
            }
            for h in horizons:
                exit_px = c_arr[t + h]
                hi_win = np.max(h_arr[t + 1 : t + h + 1])
                lo_win = np.min(l_arr[t + 1 : t + h + 1])
                ret_bps = s_t * (exit_px - entry_px) / entry_px * 10000.0
                if s_t > 0:
                    mfe_bps = (hi_win - entry_px) / entry_px * 10000.0
                    mae_bps = (entry_px - lo_win) / entry_px * 10000.0
                else:
                    mfe_bps = (entry_px - lo_win) / entry_px * 10000.0
                    mae_bps = (hi_win - entry_px) / entry_px * 10000.0
                row[f"ret_bps_h{h}"] = float(ret_bps)
                row[f"mfe_bps_h{h}"] = float(mfe_bps)
                row[f"mae_bps_h{h}"] = float(mae_bps)
            events.append(row)
    return events


def _restore_legacy_positions(
    ts_df: pd.DataFrame,
    wf_df: pd.DataFrame,
    strat_full: str,
    pstr: str,
    timeframe: str,
    use_default_params: bool = False,
) -> np.ndarray:
    """兼容旧版 V2/V3 未写入 strategy_spec 的产物: 精确还原策略名与 LS/LongOnly/ShortOnly。"""
    n = len(ts_df)
    if not strat_full or strat_full in ("Cash_NoStrategy", "None", "nan"):
        return np.zeros(n, dtype=np.int8)
    if "@" in strat_full:
        base_name, dir_mode = strat_full.split("@", 1)
    else:
        base_name, dir_mode = strat_full, "LS"
    if base_name not in FULL_BY_NAME:
        raise KeyError(f"Holdout 无法识别策略 '{base_name}' (来自 '{strat_full}')")
    strat = FULL_BY_NAME[base_name]
    if use_default_params:
        p_dict = dict(strat.default_params)
    else:
        p_dict = None
        if pstr and pstr.strip().startswith("{"):
            try:
                parsed = json.loads(pstr)
                if isinstance(parsed, dict):
                    p_dict = parsed
            except Exception:
                p_dict = None
        if p_dict is None:
            if "train_end_idx" not in wf_df.columns or len(wf_df) == 0:
                raise ValueError(f"缺少 strategy_spec 且 wf_folds.csv 无 train_end_idx，无法精确还原参数: {strat_full} / {pstr}")
            tr_end_last = int(wf_df["train_end_idx"].iloc[-1])
            anchor_last = classify_train_behavior_and_anchor(ts_df, tr_end_last, timeframe=timeframe)["anchor"]
            variants_map = dict(strat.get_param_variants(anchor_last))
            if pstr not in variants_map:
                raise KeyError(f"Holdout 禁止静默退回默认参数: '{pstr}' 不在 {base_name} 候选参数中")
            p_dict = variants_map[pstr]
    raw = strat.generate_positions(ts_df, p_dict)
    return apply_direction_mode(raw, dir_mode)


def evaluate_holdout_for_csv(
    sym: str,
    timeframe: str,
    feature_dir: Path,
    cost_per_side: float = COST_PER_SIDE,
    multiplier: float = MULTIPLIER,
    exp_dir: Optional[Path] = None,
    use_exchange_fee: bool = False,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> Optional[dict]:
    """
    Final Holdout 盲测评估器 (兼容 V2/V3 与 V3.1 strategy_spec):
      优先直接加载开发区冻结的 latest_fold_spec 与 primary_spec，
      支持 FULL_BY_NAME 及 LS / LongOnly / ShortOnly，严格禁止静默退回默认参数。
    """
    var_dir = resolve_exp_wf_dir(feature_dir, sym, timeframe, exp_dir=exp_dir)
    sum_path = var_dir / "strategy_summary.json"
    wf_path = var_dir / "wf_folds.csv"
    ts_path = feature_dir / sym / timeframe / "ts_features.csv"
    if not (sum_path.exists() and wf_path.exists() and ts_path.exists()):
        return None

    dev_sum = json.loads(sum_path.read_text(encoding="utf-8"))
    if dev_sum.get("status") != "Completed" or dev_sum.get("test_dq_alert") == "Severe":
        return None

    ts_df = pd.read_csv(ts_path)
    wf_df = pd.read_csv(wf_path)
    n = len(ts_df)
    holdout_start = int(dev_sum["holdout_start"])
    if holdout_start >= n - 5 or int(dev_sum.get("holdout_bars", n - holdout_start)) <= 0:
        return None

    ann_factor = float(dev_sum.get("train_ann_factor_last") or 252.0)
    nw_lags = 5 if timeframe == "1day" else 8
    dq_h = window_dq_check(ts_df.iloc[holdout_start:])

    dt_strs = ts_df["datetime"].astype(str).to_numpy()
    o_arr = ts_df["open"].to_numpy(dtype=float)
    c_arr = ts_df["close"].to_numpy(dtype=float)

    # 1) 还原开发期末折冻结策略与参数
    last_spec = dev_sum.get("latest_fold_spec")
    last_strat = str(dev_sum.get("latest_fold_strategy_full") or dev_sum.get("latest_fold_strategy") or "Cash_NoStrategy")
    last_pstr = str(dev_sum.get("latest_fold_params") or "flat")
    if isinstance(last_spec, dict) and "strategy_id" in last_spec:
        pos_last = resolve_strategy_spec(last_spec, ts_df)
    else:
        pos_last = _restore_legacy_positions(ts_df, wf_df, last_strat, last_pstr, timeframe, use_default_params=False)

    # 2) 还原历史众数主策略 (优先 primary_spec, 兼容旧版 default_params)
    prim_spec = dev_sum.get("primary_spec")
    prim_strat = str(dev_sum.get("primary_strategy_full") or dev_sum.get("primary_strategy") or "Cash_NoStrategy")
    if isinstance(prim_spec, dict) and "strategy_id" in prim_spec:
        pos_mode = resolve_strategy_spec(prim_spec, ts_df)
    else:
        pos_mode = _restore_legacy_positions(ts_df, wf_df, prim_strat, "", timeframe, use_default_params=True)

    # 3) Buy & Hold 基准 (仅作被动对照，不作单边策略淘汰门槛)
    pos_bh = np.ones(n, dtype=np.int8)

    exec_cfg = resolve_variety_execution_config(
        sym if use_exchange_fee else None,
        multiplier=multiplier if (not use_exchange_fee or multiplier != MULTIPLIER) else None,
        cost_per_side=None if use_exchange_fee else cost_per_side,
        fee_multiplier=fee_multiplier,
        slippage_per_side=slippage_bps * 1e-4,
    )
    eff_mult = float(exec_cfg["multiplier"])
    ledger_kw = {
        "cost_fixed_per_side": float(exec_cfg["cost_fixed_per_side"]),
        "close_today_cost_per_side": float(exec_cfg["close_today_cost_per_side"]),
        "close_today_fixed_per_side": float(exec_cfg["close_today_fixed_per_side"]),
        "close_today_includes_open": bool(exec_cfg["close_today_includes_open"]),
        "slippage_per_side": float(exec_cfg["slippage_per_side"]),
    }

    eq_last, tr_last, sm_last = simulate_1lot_ledger(pos_last, dt_strs, o_arr, c_arr, holdout_start, n, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], 0, **ledger_kw)
    eq_mode, tr_mode, sm_mode = simulate_1lot_ledger(pos_mode, dt_strs, o_arr, c_arr, holdout_start, n, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], 0, **ledger_kw)
    eq_bh, tr_bh, sm_bh = simulate_1lot_ledger(pos_bh, dt_strs, o_arr, c_arr, holdout_start, n, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], 0, **ledger_kw)

    st_last = calc_bar_trade_stats(eq_last, tr_last, ann_factor, nw_lags, multiplier=eff_mult)
    st_mode = calc_bar_trade_stats(eq_mode, tr_mode, ann_factor, nw_lags, multiplier=eff_mult)
    st_bh = calc_bar_trade_stats(eq_bh, tr_bh, ann_factor, nw_lags, multiplier=eff_mult)

    row = {
        "品种名称": sym,
        "主连代码": dev_sum.get("主连代码", ""),
        "timeframe": timeframe,
        "holdout_start_time": str(dt_strs[holdout_start]),
        "holdout_end_time": str(dt_strs[-1]),
        "holdout_bars": int(n - holdout_start),
        "holdout_dq": dq_h["dq_severity"],
        "holdout_zero_vol_ratio": dq_h["zero_vol_ratio"],
        "dev_primary_strategy": prim_strat,
        "dev_last_strategy": last_strat,
        "dev_last_params": last_pstr,
        "is_consistent_last_eq_mode": bool(prim_strat == last_strat),
        "dev_oos_sharpe": _sf(dev_sum.get("oos_sharpe")),
        "dev_oos_calmar": _sf(dev_sum.get("oos_calmar")),
        "dev_oos_ann_ret_pct": _sf(dev_sum.get("oos_ann_ret_on_500k")) * 100.0 if dev_sum.get("oos_ann_ret_on_500k") is not None else np.nan,
        "dev_oos_max_dd_pct": _sf(dev_sum.get("oos_max_dd_pct")) * 100.0 if dev_sum.get("oos_max_dd_pct") is not None else np.nan,
        "dev_be_pts": _sf(dev_sum.get("oos_breakeven_pts_per_side")),
        "dev_be_bps": _sf(dev_sum.get("dev_be_bps", dev_sum.get("oos_breakeven_bps_per_side"))),
        # Frozen latest fold policy on Holdout
        "hold_last_pnl": _sf(st_last["total_pnl"]),
        "hold_last_ann_ret_pct": _sf(st_last["ann_ret_on_500k"]) * 100.0,
        "hold_last_max_dd_pct": _sf(st_last["max_dd_pct"]) * 100.0,
        "hold_last_sharpe": _sf(st_last["sharpe"]),
        "hold_last_daily_sharpe": _sf(st_last["daily_sharpe"]),
        "hold_last_calmar": _sf(st_last["calmar"]),
        "hold_last_trades": int(st_last["n_trades"]),
        "hold_last_win_rate": _sf(st_last["win_rate"]),
        "hold_last_pf": _sf(st_last["profit_factor"]),
        "hold_last_be_pts": _sf(st_last["breakeven_pts_per_side"]),
        "hold_last_be_bps": _sf(st_last["breakeven_bps_per_side"]),
        "hold_last_reconcile": float(sm_last["reconcile_err"]),
        # Frozen primary mode policy on Holdout
        "hold_mode_pnl": _sf(st_mode["total_pnl"]),
        "hold_mode_ann_ret_pct": _sf(st_mode["ann_ret_on_500k"]) * 100.0,
        "hold_mode_max_dd_pct": _sf(st_mode["max_dd_pct"]) * 100.0,
        "hold_mode_sharpe": _sf(st_mode["sharpe"]),
        "hold_mode_daily_sharpe": _sf(st_mode["daily_sharpe"]),
        "hold_mode_calmar": _sf(st_mode["calmar"]),
        "hold_mode_trades": int(st_mode["n_trades"]),
        "hold_mode_win_rate": _sf(st_mode["win_rate"]),
        "hold_mode_be_pts": _sf(st_mode["breakeven_pts_per_side"]),
        "hold_mode_be_bps": _sf(st_mode["breakeven_bps_per_side"]),
        "hold_mode_reconcile": float(sm_mode["reconcile_err"]),
        # Buy & Hold reference
        "hold_bh_pnl": _sf(st_bh["total_pnl"]),
        "hold_bh_sharpe": _sf(st_bh["sharpe"]),
        "hold_bh_calmar": _sf(st_bh["calmar"]),
    }
    return {
        "row": row,
        "eq_last": eq_last,
        "eq_mode": eq_mode,
        "eq_bh": eq_bh,
    }


def _score_val_candidate(
    v_sharpes: List[float],
    sh_v: float,
    pnl_v: float,
    dd_v: float,
    ntr_v: int,
    min_val_trades: int,
    plateau_std_penalty: float = 0.0,
    require_nbr_median_pos: bool = False,
    prior_adj: float = 0.0,
) -> Optional[float]:
    if ntr_v < min_val_trades or not np.isfinite(sh_v):
        return None
    nbr_mean = float(np.mean(v_sharpes))
    nbr_med = float(np.median(v_sharpes))
    nbr_std = float(np.std(v_sharpes))
    pnl_dd_ok = (pnl_v > 0.0) and (dd_v > 1e-9 and (pnl_v / dd_v) >= 0.25)
    med_ok = (nbr_med > 0.0) if require_nbr_median_pos else True
    if sh_v > 0.15 and nbr_mean > 0.0 and med_ok and pnl_dd_ok:
        return float(0.45 * sh_v + 0.55 * nbr_mean - plateau_std_penalty * nbr_std + prior_adj)
    return None


def run_v3_single_csv_walkforward(
    sym: str,
    code: str,
    timeframe: str,
    feature_dir: Path,
    include_single_side: bool = True,
    allow_short_history: bool = True,
    save_artifacts: bool = False,
    pool_mode: str = "full",
    prior_mode: str = "hard",
    soft_prior_penalty: float = 0.15,
    plateau_std_penalty: float = 0.0,
    require_nbr_median_pos: bool = False,
    exp_dir: Optional[Path] = None,
    use_exchange_fee: bool = False,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> dict:
    """
    V3 / V3.1 单 CSV 滚动 Walk-Forward 引擎:
      - 策略池: 'full' (92) / 'curated' (V3.1 62 正交精简池) / 'core' (66)
      - 方向池: LS (多空) / LongOnly (仅多) / ShortOnly (仅空), 单边不以 Buy&Hold 淘汰
      - 先验模式: 'hard' (按行为截断) / 'soft' (温和软先验扣分) / 'open' (全开放)
      - 历史分级: Standard_Holdout (~85% 开发 + 15% 封存) 与 ShortHistory_Exploratory (<1.5 年缩短窗口)
      - 产物隔离: 当传入 exp_dir 时严格写入 exp_dir/walk_forward/<品种>/<tf>/，不覆盖旧版本
    """
    ts_df = pd.read_csv(feature_dir / sym / timeframe / "ts_features.csv")
    n_total = len(ts_df)
    split_info = compute_dev_holdout_split(n_total, timeframe, allow_short_history=allow_short_history)
    data_tier = split_info["data_tier"]
    pool_strats = get_strategy_pool(pool_mode)

    if not split_info["sufficient"]:
        return {
            "summary": {
                "品种名称": sym, "主连代码": code, "timeframe": timeframe,
                "pool_mode": pool_mode, "prior_mode": prior_mode,
                "n_bars_total": int(n_total), "dev_bars": 0, "data_tier": data_tier,
                "status": "Insufficient_Bars", "n_folds": 0,
                "latest_train_direction": "Unknown",
                "primary_strategy_full": "None", "primary_strategy": "None",
                "primary_dir_mode": "None", "primary_dir_cn": "无", "primary_behavior": "none",
                "latest_fold_strategy_full": "None", "latest_fold_params": "",
                "oos_sharpe": np.nan, "oos_daily_sharpe": np.nan, "oos_calmar": np.nan,
                "oos_ann_ret_on_500k": np.nan, "oos_max_dd_pct": np.nan,
                "oos_n_trades": 0, "oos_win_rate": np.nan, "oos_breakeven_pts_per_side": np.nan,
                "dev_be_bps": np.nan, "dev_avg_volume": np.nan,
                "top1_default_full": "None", "top1_default_sharpe": np.nan,
                "top2_default_full": "None", "top3_default_full": "None",
                "test_dq_alert": "Clean", "test_validity": "Insufficient_Bars", "reconcile_diff": 0.0,
            }
        }

    dev_end = split_info["dev_end"]
    min_train = split_info["min_train"]
    min_val = split_info["min_val"]
    min_test = split_info["min_test"]
    purge_b = split_info["purge_bars"]
    nw_lags = split_info["nw_lags"]

    df_dev = ts_df.iloc[:dev_end].reset_index(drop=True)
    dt_dev = ts_df["datetime"].astype(str).to_numpy()[:dev_end]
    o_dev = ts_df["open"].to_numpy(dtype=float)[:dev_end]
    c_dev = ts_df["close"].to_numpy(dtype=float)[:dev_end]

    exec_cfg = resolve_variety_execution_config(
        sym if use_exchange_fee else None,
        fee_multiplier=fee_multiplier,
        slippage_per_side=slippage_bps * 1e-4,
    )
    eff_mult = float(exec_cfg["multiplier"])
    ledger_kw = {
        "cost_fixed_per_side": float(exec_cfg["cost_fixed_per_side"]),
        "close_today_cost_per_side": float(exec_cfg["close_today_cost_per_side"]),
        "close_today_fixed_per_side": float(exec_cfg["close_today_fixed_per_side"]),
        "close_today_includes_open": bool(exec_cfg["close_today_includes_open"]),
        "slippage_per_side": float(exec_cfg["slippage_per_side"]),
    }

    if data_tier == "ShortHistory_Exploratory":
        train_end = max(min_train, int(dev_end * 0.45))
        val_len = max(min_val, int(dev_end * 0.25))
        step_test = max(min_test, int(dev_end * 0.20))
        min_val_trades = max(3, int(round(val_len / 25.0))) if timeframe == "1day" else max(6, int(round(val_len / 45.0)))
    else:
        train_end = max(min_train, int(dev_end * 0.40))
        val_len = max(min_val, int(dev_end * 0.20))
        step_test = max(min_test, int(dev_end * 0.15))
        min_val_trades = min_val_trades_rule(val_len, timeframe)

    dir_modes = DIRECTION_MODES if include_single_side else ("LS",)
    pos_cache = {}
    fold_records = []
    eq_parts, trade_parts, bh_parts = [], [], []
    first_test_start = None
    last_test_end = None
    last_anchor = {}
    last_train_end_idx = train_end
    last_pdict = {}

    fold_id = 0
    while True:
        val_start = train_end + purge_b
        val_end = val_start + val_len
        test_start = val_end + purge_b
        if test_start + min_test > dev_end:
            break
        test_end = min(dev_end, test_start + step_test)
        if dev_end - test_end < min_test:
            test_end = dev_end
        if first_test_start is None:
            first_test_start = test_start
        last_test_end = test_end
        fold_id += 1

        ann_factor = estimate_train_ann_factor(df_dev, train_end, timeframe)
        dq_train = window_dq_check(df_dev.iloc[:train_end])
        dq_val = window_dq_check(df_dev.iloc[val_start:val_end])
        dq_test = window_dq_check(df_dev.iloc[test_start:test_end])

        prof_tr = classify_train_behavior_and_anchor(df_dev, train_end, timeframe=timeframe)
        train_dir = prof_tr["direction"]
        anchor = prof_tr["anchor"]
        last_anchor = anchor
        last_train_end_idx = train_end

        if prior_mode == "hard" and train_dir == "trend":
            eligible_strats = [s for s in pool_strats if s.behavior_type == "trend_like"]
        elif prior_mode == "hard" and train_dir == "mr":
            eligible_strats = [s for s in pool_strats if s.behavior_type == "mr_like"]
        else:
            eligible_strats = list(pool_strats)

        best_score = -1e9
        best_full_name = "Cash_NoStrategy"
        best_base_name = "Cash_NoStrategy"
        best_dmode = "Cash"
        best_beh = "cash"
        best_pstr = "flat"
        best_pdict: dict = {}
        best_pos = np.zeros(dev_end, dtype=np.int8)
        best_val_sharpe = 0.0

        if dq_train["dq_severity"] != "Severe" and dq_val["dq_severity"] != "Severe":
            for strat in eligible_strats:
                if prior_mode == "soft" and train_dir in ("trend", "mr"):
                    exp_beh = "trend_like" if train_dir == "trend" else "mr_like"
                    prior_adj = 0.0 if strat.behavior_type == exp_beh else -abs(soft_prior_penalty)
                else:
                    prior_adj = 0.0

                variants = strat.get_param_variants(anchor)
                raw_vars = [(pstr, p_dict, get_cached_positions(strat, df_dev, p_dict, pos_cache)) for pstr, p_dict in variants]
                for dmode in dir_modes:
                    v_sharpes = []
                    v_stats = []
                    for pstr, p_dict, pos_raw in raw_vars:
                        pos_d = apply_direction_mode(pos_raw, dmode)
                        pnl_v, sh_v, dd_v, ntr_v = eval_fast_1lot_metrics_with_fees(
                            pos_d, dt_dev, o_dev, c_dev, val_start, val_end, ann_factor,
                            multiplier=eff_mult,
                            cost_per_side=exec_cfg["cost_per_side"],
                            cost_fixed_per_side=ledger_kw["cost_fixed_per_side"],
                            close_today_cost_per_side=ledger_kw["close_today_cost_per_side"],
                            close_today_fixed_per_side=ledger_kw["close_today_fixed_per_side"],
                            close_today_includes_open=ledger_kw["close_today_includes_open"],
                            slippage_per_side=ledger_kw["slippage_per_side"],
                        )
                        v_sharpes.append(sh_v if np.isfinite(sh_v) else -9.0)
                        v_stats.append((pstr, p_dict, pos_d, pnl_v, sh_v, dd_v, ntr_v))

                    for pstr, p_dict, pos_d, pnl_v, sh_v, dd_v, ntr_v in v_stats:
                        stab_score = _score_val_candidate(
                            v_sharpes, sh_v, pnl_v, dd_v, ntr_v, min_val_trades,
                            plateau_std_penalty=plateau_std_penalty,
                            require_nbr_median_pos=require_nbr_median_pos,
                            prior_adj=prior_adj,
                        )
                        if stab_score is not None and stab_score > best_score:
                            best_score = stab_score
                            best_base_name = strat.name
                            best_dmode = dmode
                            best_full_name = f"{strat.name}@{dmode}"
                            best_beh = strat.behavior_type
                            best_pstr = pstr
                            best_pdict = dict(p_dict)
                            best_pos = pos_d
                            best_val_sharpe = sh_v

        last_pdict = dict(best_pdict)
        eq_te, tr_te, sum_te = simulate_1lot_ledger(
            best_pos, dt_dev, o_dev, c_dev, test_start, test_end, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], fold_id, **ledger_kw
        )
        eq_bh, _, _ = simulate_1lot_ledger(
            np.ones(dev_end, dtype=np.int8), dt_dev, o_dev, c_dev, test_start, test_end, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], fold_id, **ledger_kw
        )
        if len(eq_te) > 0:
            eq_parts.append(eq_te)
        if len(tr_te) > 0:
            trade_parts.append(tr_te)
        if len(eq_bh) > 0:
            bh_parts.append(eq_bh)

        fold_records.append({
            "fold_id": fold_id,
            "train_end_idx": train_end,
            "val_start_idx": val_start,
            "val_end_idx": val_end,
            "test_start_idx": test_start,
            "test_end_idx": test_end,
            "train_direction": train_dir,
            "train_trend_score": prof_tr["trend_score"],
            "dq_test": dq_test["dq_severity"],
            "train_ann_factor": round(ann_factor, 2),
            "selected_full": best_full_name,
            "selected_base": best_base_name,
            "selected_dir": best_dmode,
            "selected_params": best_pstr,
            "selected_params_json": json.dumps(best_pdict, ensure_ascii=False),
            "val_sharpe": round(float(best_val_sharpe), 4),
            "test_pnl": round(float(sum_te["total_pnl"]), 2),
        })
        if test_end >= dev_end:
            break
        train_end += step_test

    folds_df = pd.DataFrame(fold_records)
    oos_eq_df = pd.concat(eq_parts, ignore_index=True) if eq_parts else pd.DataFrame()
    oos_tr_df = pd.concat(trade_parts, ignore_index=True) if trade_parts else pd.DataFrame()
    oos_bh_df = pd.concat(bh_parts, ignore_index=True) if bh_parts else pd.DataFrame()

    final_ann_factor = float(folds_df["train_ann_factor"].iloc[-1]) if len(folds_df) > 0 else 252.0
    wf_stats = calc_bar_trade_stats(oos_eq_df, oos_tr_df, final_ann_factor, nw_lags, multiplier=eff_mult)
    bh_stats = calc_bar_trade_stats(oos_bh_df, pd.DataFrame(), final_ann_factor, nw_lags, multiplier=eff_mult)
    dev_cost_info = calc_dev_cost_and_liquidity(
        df_dev, oos_eq_df, oos_tr_df, final_ann_factor,
        multiplier=eff_mult, sym=sym, fee_multiplier=fee_multiplier, slippage_bps=slippage_bps,
    )
    reconcile_diff = abs(float(oos_tr_df["trade_pnl"].sum()) - wf_stats["total_pnl"]) if len(oos_tr_df) > 0 else 0.0
    assert reconcile_diff < 1e-5, f"V3 账本对账失败: {sym} {timeframe} {reconcile_diff}"

    test_has_severe = bool((folds_df["dq_test"] == "Severe").any()) if len(folds_df) > 0 else False
    non_cash = folds_df[folds_df["selected_full"] != "Cash_NoStrategy"]
    prim_full = str(non_cash["selected_full"].mode().iloc[0]) if len(non_cash) > 0 else "Cash_NoStrategy"
    if "@" in prim_full:
        prim_base, prim_dmode = prim_full.split("@", 1)
        prim_dir_cn = format_cn_direction(prim_base, prim_dmode)
        prim_beh = FULL_BY_NAME[prim_base].behavior_type if prim_base in FULL_BY_NAME else "unknown"
        prim_def_params = FULL_BY_NAME[prim_base].default_params if prim_base in FULL_BY_NAME else {}
    else:
        prim_base, prim_dmode, prim_dir_cn, prim_beh, prim_def_params = "Cash_NoStrategy", "Cash", "空仓", "cash", {}

    last_full = str(folds_df["selected_full"].iloc[-1]) if len(folds_df) > 0 else "None"
    last_base = str(folds_df["selected_base"].iloc[-1]) if len(folds_df) > 0 else "Cash_NoStrategy"
    last_dmode = str(folds_df["selected_dir"].iloc[-1]) if len(folds_df) > 0 else "Cash"
    last_params = str(folds_df["selected_params"].iloc[-1]) if len(folds_df) > 0 else ""
    last_train_dir = str(folds_df["train_direction"].iloc[-1]) if len(folds_df) > 0 else "Unknown"

    latest_fold_spec = build_strategy_spec(
        last_base, last_dmode, last_pdict, last_train_end_idx, timeframe, anchor=last_anchor, cost_bps_per_side=0.0
    )
    primary_spec = build_strategy_spec(
        prim_base, prim_dmode, prim_def_params, last_train_end_idx, timeframe, anchor=last_anchor, cost_bps_per_side=0.0
    )

    if test_has_severe:
        test_validity = "Test_Quality_Alert"
    elif prim_full == "Cash_NoStrategy":
        test_validity = "Valid_NoStrategy_Cash"
    elif np.isfinite(wf_stats["sharpe"]) and wf_stats["sharpe"] > 0 and (folds_df["test_pnl"] > 0).mean() >= 0.5:
        test_validity = "Valid_OOS_Positive"
    else:
        test_validity = "Valid_OOS_Weak"

    # 同开发期 OOS 区间内用 Numba 快速扫描池内静态默认候选，给出 Top 3 静态对比
    top_cands = []
    min_static_tr = 6 if (timeframe == "1day" and data_tier == "Standard_Holdout") else (3 if timeframe == "1day" else (15 if data_tier == "Standard_Holdout" else 6))
    if first_test_start is not None and last_test_end is not None:
        for strat in pool_strats:
            pos_raw = get_cached_positions(strat, df_dev, strat.default_params, pos_cache)
            for dmode in dir_modes:
                pos_d = apply_direction_mode(pos_raw, dmode)
                pnl_c, sh_c, dd_c, ntr_c = eval_fast_1lot_metrics_with_fees(
                    pos_d, dt_dev, o_dev, c_dev, first_test_start, last_test_end, final_ann_factor,
                    multiplier=eff_mult,
                    cost_per_side=exec_cfg["cost_per_side"],
                    cost_fixed_per_side=ledger_kw["cost_fixed_per_side"],
                    close_today_cost_per_side=ledger_kw["close_today_cost_per_side"],
                    close_today_fixed_per_side=ledger_kw["close_today_fixed_per_side"],
                    close_today_includes_open=ledger_kw["close_today_includes_open"],
                    slippage_per_side=ledger_kw["slippage_per_side"],
                )
                if ntr_c >= min_static_tr and np.isfinite(sh_c):
                    top_cands.append((sh_c, f"{strat.name}@{dmode}", format_cn_direction(strat.name, dmode), strat.behavior_type, pnl_c, dd_c, ntr_c))
        top_cands.sort(key=lambda x: x[0], reverse=True)

    t1_name = f"{top_cands[0][1]}({top_cands[0][2]},SR={top_cands[0][0]:.2f})" if len(top_cands) >= 1 else "None"
    t2_name = f"{top_cands[1][1]}({top_cands[1][2]},SR={top_cands[1][0]:.2f})" if len(top_cands) >= 2 else "None"
    t3_name = f"{top_cands[2][1]}({top_cands[2][2]},SR={top_cands[2][0]:.2f})" if len(top_cands) >= 3 else "None"

    try:
        exch_fee_desc = describe_variety_fee(sym, ref_price=dev_cost_info.get("dev_med_close"))
    except KeyError:
        exch_fee_desc = None

    summary = {
        "品种名称": sym, "主连代码": code, "timeframe": timeframe,
        "pool_mode": pool_mode, "prior_mode": prior_mode,
        "use_exchange_fee": bool(use_exchange_fee),
        "exec_multiplier": eff_mult,
        "exchange_fee_spec": exch_fee_desc,
        "registry_version": STRATEGY_REGISTRY_VERSION,
        "n_bars_total": int(n_total), "dev_bars": int(dev_end),
        "first_test_start": int(first_test_start) if first_test_start is not None else 0,
        "last_test_end": int(last_test_end) if last_test_end is not None else dev_end,
        "holdout_start": int(split_info["holdout_start"]),
        "holdout_bars": int(split_info["holdout_len"]),
        "data_tier": data_tier,
        "holdout_status": "Sealed_Untouched" if data_tier == "Standard_Holdout" else "ShortHistory_NoHoldout",
        "status": "Completed", "n_folds": int(len(folds_df)), "oos_bars": int(len(oos_eq_df)),
        "train_ann_factor_last": round(final_ann_factor, 2),
        "latest_train_direction": last_train_dir,
        "primary_strategy_full": prim_full,
        "primary_strategy": prim_base,
        "primary_strategy_mode": prim_base,
        "primary_dir_mode": prim_dmode,
        "primary_dir_cn": prim_dir_cn,
        "primary_behavior": prim_beh,
        "latest_fold_strategy_full": last_full,
        "latest_fold_strategy": last_base,
        "latest_fold_params": last_params,
        "latest_fold_spec": latest_fold_spec,
        "primary_spec": primary_spec,
        "non_cash_fold_ratio": round(float(len(non_cash) / max(len(folds_df), 1)), 3),
        "oos_total_pnl": _sf(wf_stats["total_pnl"]),
        "oos_ann_ret_on_500k": _sf(wf_stats["ann_ret_on_500k"]),
        "oos_sharpe": _sf(wf_stats["sharpe"]),
        "oos_daily_sharpe": _sf(wf_stats["daily_sharpe"]),
        "oos_calmar": _sf(wf_stats["calmar"]),
        "oos_max_dd_rmb": _sf(wf_stats["max_dd_rmb"]),
        "oos_max_dd_pct": _sf(wf_stats["max_dd_pct"]),
        "oos_hac_tstat": _sf(wf_stats["hac_tstat"]),
        "oos_hac_pval": _sf(wf_stats["hac_pval"]),
        "oos_n_trades": int(wf_stats["n_trades"]),
        "oos_win_rate": _sf(wf_stats["win_rate"]),
        "oos_profit_factor": _sf(wf_stats["profit_factor"]),
        "oos_avg_hold_bars": _sf(wf_stats["avg_hold_bars"]),
        "oos_active_ratio": _sf(wf_stats["active_ratio"]),
        "oos_breakeven_pts_per_side": _sf(wf_stats["breakeven_pts_per_side"]),
        **dev_cost_info,
        "bh_oos_total_pnl": _sf(bh_stats["total_pnl"]),
        "bh_oos_sharpe": _sf(bh_stats["sharpe"]),
        "beat_bh_sharpe": bool(np.isfinite(wf_stats["sharpe"]) and np.isfinite(bh_stats["sharpe"]) and wf_stats["sharpe"] > bh_stats["sharpe"] and wf_stats["total_pnl"] > 0),
        "top_core_default_strategy": top_cands[0][1] if len(top_cands) >= 1 else "None",
        "top_core_default_sharpe": round(float(top_cands[0][0]), 4) if len(top_cands) >= 1 else np.nan,
        "top_core_default_ann_ret_500k": _sf(top_cands[0][4] / max(len(oos_eq_df), 1) * final_ann_factor / INIT_CAPITAL) if len(top_cands) >= 1 else np.nan,
        "top1_default_full": t1_name,
        "top1_default_sharpe": round(float(top_cands[0][0]), 4) if len(top_cands) >= 1 else np.nan,
        "top2_default_full": t2_name,
        "top3_default_full": t3_name,
        "test_dq_alert": "Severe" if test_has_severe else "Clean",
        "test_validity": test_validity,
        "reconcile_diff": float(reconcile_diff),
    }

    top3_eq_list = []
    top20_rows = []
    if save_artifacts and first_test_start is not None and last_test_end is not None:
        out_dir = resolve_exp_wf_dir(feature_dir, sym, timeframe, exp_dir=exp_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        top20_rows.append({
            "品种名称": sym, "主连代码": code, "timeframe": timeframe,
            "strategy_name": f"WF[{prim_full}]", "base_strategy": prim_base, "dir_mode": prim_dmode, "dir_cn": prim_dir_cn,
            "eval_mode": "WalkForward_OOS", "behavior_type": prim_beh, "params_str": last_params,
            "oos_bars": int(len(oos_eq_df)), "reconcile_diff": float(reconcile_diff),
            **{k: _sf(v) if k != "n_trades" else int(v) for k, v in wf_stats.items()},
        })
        for idx_c, cand in enumerate(top_cands[:20]):
            full_c = cand[1]
            b_n, d_m = full_c.split("@", 1)
            strat_c = FULL_BY_NAME[b_n]
            pos_raw_c = get_cached_positions(strat_c, df_dev, strat_c.default_params, pos_cache)
            pos_d_c = apply_direction_mode(pos_raw_c, d_m)
            eq_c, tr_c, sum_c = simulate_1lot_ledger(
                pos_d_c, dt_dev, o_dev, c_dev, first_test_start, last_test_end, final_ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], 0, **ledger_kw
            )
            st_c = calc_bar_trade_stats(eq_c, tr_c, final_ann_factor, nw_lags, multiplier=eff_mult)
            row_c = {
                "品种名称": sym, "主连代码": code, "timeframe": timeframe,
                "strategy_name": full_c, "base_strategy": b_n, "dir_mode": d_m, "dir_cn": cand[2],
                "eval_mode": "V3Top20_OOS", "behavior_type": cand[3], "params_str": json.dumps(strat_c.default_params, ensure_ascii=False),
                "oos_bars": int(len(eq_c)), "reconcile_diff": float(sum_c["reconcile_err"]),
                **{k: _sf(v) if k != "n_trades" else int(v) for k, v in st_c.items()},
            }
            top20_rows.append(row_c)
            if idx_c < 3:
                top3_eq_list.append((row_c, eq_c))

        top20_rows.append({
            "品种名称": sym, "主连代码": code, "timeframe": timeframe,
            "strategy_name": "BuyAndHold", "base_strategy": "BuyAndHold", "dir_mode": "LongOnly", "dir_cn": "持有",
            "eval_mode": "Benchmark_BH", "behavior_type": "long_only", "params_str": "pos=1",
            "oos_bars": int(len(oos_bh_df)), "reconcile_diff": 0.0,
            **{k: _sf(v) if k != "n_trades" else int(v) for k, v in bh_stats.items()},
        })

        folds_df.to_csv(out_dir / "wf_folds.csv", index=False, encoding="utf-8-sig")
        oos_eq_df.to_csv(out_dir / "oos_equity.csv", index=False, encoding="utf-8-sig")
        oos_tr_df.to_csv(out_dir / "oos_trades.csv", index=False, encoding="utf-8-sig")
        pd.DataFrame(top20_rows).to_csv(out_dir / "all_strategies_eval.csv", index=False, encoding="utf-8-sig")
        with open(out_dir / "strategy_summary.json", "w", encoding="utf-8") as f:
            json.dump({k: (None if (isinstance(v, float) and not np.isfinite(v)) else v) for k, v in summary.items()}, f, ensure_ascii=False, indent=2)

    return {
        "summary": summary,
        "oos_eq_df": oos_eq_df,
        "oos_bh_df": oos_bh_df,
        "top3_eq_list": top3_eq_list,
        "top20_df": pd.DataFrame(top20_rows) if top20_rows else pd.DataFrame(),
    }


def run_v31_single_csv_walkforward(
    sym: str,
    code: str,
    timeframe: str,
    feature_dir: Path,
    exp_dir: Optional[Path] = None,
    save_artifacts: bool = False,
    allow_short_history: bool = True,
    use_exchange_fee: bool = False,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> dict:
    """V3.1 推荐入口: 62正交策略池 × 3方向 + 温和软先验(0.15) + 参数平台稳健惩罚(0.25) + 0成本Val。"""
    return run_v3_single_csv_walkforward(
        sym=sym, code=code, timeframe=timeframe, feature_dir=feature_dir,
        include_single_side=True, allow_short_history=allow_short_history,
        save_artifacts=save_artifacts, pool_mode="curated",
        prior_mode="soft", soft_prior_penalty=0.15,
        plateau_std_penalty=0.25, require_nbr_median_pos=True,
        exp_dir=exp_dir,
        use_exchange_fee=use_exchange_fee,
        fee_multiplier=fee_multiplier,
        slippage_bps=slippage_bps,
    )


def run_v31_ablation_and_cost_sweep(
    sym: str,
    code: str,
    timeframe: str,
    feature_dir: Path,
    n_random_seeds: int = 10,
    cost_bps_list: Tuple[float, ...] = (0.0, 1.5, 3.0, 5.0),
    soft_prior_penalty: float = 0.15,
    plateau_std_penalty: float = 0.25,
    use_exchange_fee: bool = False,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> Optional[dict]:
    """
    V3.1 开发区消融与费率诊断引擎 (严格 [0 : dev_end]):
      对比 soft_prior / hard_prior / open_all / anti_dir / 10组等规模随机，
      并输出按期货交易日聚合的截面日收益序列以消除品种同涨同跌自由度虚胖。
    """
    ts_df = pd.read_csv(feature_dir / sym / timeframe / "ts_features.csv")
    split_info = compute_dev_holdout_split(len(ts_df), timeframe, allow_short_history=False)
    if not split_info["sufficient"]:
        return None
    dev_end = split_info["dev_end"]
    min_train = split_info["min_train"]
    min_val = split_info["min_val"]
    min_test = split_info["min_test"]
    nw_lags = split_info["nw_lags"]

    df_dev = ts_df.iloc[:dev_end].reset_index(drop=True)
    dt_dev = ts_df["datetime"].astype(str).to_numpy()[:dev_end]
    o_dev = ts_df["open"].to_numpy(dtype=float)[:dev_end]
    c_dev = ts_df["close"].to_numpy(dtype=float)[:dev_end]

    exec_cfg = resolve_variety_execution_config(
        sym if use_exchange_fee else None,
        fee_multiplier=fee_multiplier,
        slippage_per_side=slippage_bps * 1e-4,
    )
    eff_mult = float(exec_cfg["multiplier"])
    ledger_kw = {
        "cost_fixed_per_side": float(exec_cfg["cost_fixed_per_side"]),
        "close_today_cost_per_side": float(exec_cfg["close_today_cost_per_side"]),
        "close_today_fixed_per_side": float(exec_cfg["close_today_fixed_per_side"]),
        "close_today_includes_open": bool(exec_cfg["close_today_includes_open"]),
        "slippage_per_side": float(exec_cfg["slippage_per_side"]),
    }

    train_end = max(min_train, int(dev_end * 0.40))
    val_len = max(min_val, int(dev_end * 0.20))
    step_test = max(min_test, int(dev_end * 0.15))
    min_val_trades = min_val_trades_rule(val_len, timeframe)

    arm_names = ["soft_prior", "hard_prior", "open_all", "anti_dir"] + [f"rand_{k}" for k in range(n_random_seeds)]
    arm_eq_parts = {a: [] for a in arm_names}
    arm_tr_parts = {a: [] for a in arm_names}
    arm_fold_pnls = {a: [] for a in arm_names}
    arm_fold_cands = {a: [] for a in arm_names}
    fold_winners_cost = {"soft_prior": [], "open_all": []}

    pos_cache = {}
    dq_severe_any = False
    dir_counts = {"trend": 0, "mr": 0, "neutral": 0}
    final_ann_factor = 252.0
    fold_id = 0

    all_cands = [(s.name, d) for s in CURATED_STRATEGIES for d in DIRECTION_MODES]
    trend_cands = [(s.name, d) for s in CURATED_STRATEGIES if s.behavior_type == "trend_like" for d in DIRECTION_MODES]
    mr_cands = [(s.name, d) for s in CURATED_STRATEGIES if s.behavior_type == "mr_like" for d in DIRECTION_MODES]

    while True:
        val_start = train_end + PURGE_BARS
        val_end = val_start + val_len
        test_start = val_end + PURGE_BARS
        if test_start + min_test > dev_end:
            break
        test_end = min(dev_end, test_start + step_test)
        if dev_end - test_end < min_test:
            test_end = dev_end
        fold_id += 1

        ann_factor = estimate_train_ann_factor(df_dev, train_end, timeframe)
        final_ann_factor = round(ann_factor, 2)
        dq_train = window_dq_check(df_dev.iloc[:train_end])
        dq_val = window_dq_check(df_dev.iloc[val_start:val_end])
        dq_test = window_dq_check(df_dev.iloc[test_start:test_end])
        if dq_test["dq_severity"] == "Severe":
            dq_severe_any = True

        prof_tr = classify_train_behavior_and_anchor(df_dev, train_end, timeframe=timeframe)
        train_dir = prof_tr["direction"]
        dir_counts[train_dir] += 1
        anchor = prof_tr["anchor"]

        # Base score (without prior penalty) per (strat_name, dir_mode)
        cand_best_base = {}
        if dq_train["dq_severity"] != "Severe" and dq_val["dq_severity"] != "Severe":
            for strat in CURATED_STRATEGIES:
                variants = strat.get_param_variants(anchor)
                raw_vars = [(pstr, get_cached_positions(strat, df_dev, p_dict, pos_cache)) for pstr, p_dict in variants]
                for dmode in DIRECTION_MODES:
                    v_sharpes, v_stats = [], []
                    for pstr, pos_raw in raw_vars:
                        pos_d = apply_direction_mode(pos_raw, dmode)
                        pnl_v, sh_v, dd_v, ntr_v = eval_fast_1lot_metrics_with_fees(
                            pos_d, dt_dev, o_dev, c_dev, val_start, val_end, ann_factor,
                            multiplier=eff_mult,
                            cost_per_side=exec_cfg["cost_per_side"],
                            cost_fixed_per_side=ledger_kw["cost_fixed_per_side"],
                            close_today_cost_per_side=ledger_kw["close_today_cost_per_side"],
                            close_today_fixed_per_side=ledger_kw["close_today_fixed_per_side"],
                            close_today_includes_open=ledger_kw["close_today_includes_open"],
                            slippage_per_side=ledger_kw["slippage_per_side"],
                        )
                        v_sharpes.append(sh_v if np.isfinite(sh_v) else -9.0)
                        v_stats.append((pstr, pos_d, pnl_v, sh_v, dd_v, ntr_v))
                    best_b = -1e9
                    best_tup = None
                    for pstr, pos_d, pnl_v, sh_v, dd_v, ntr_v in v_stats:
                        sc = _score_val_candidate(
                            v_sharpes, sh_v, pnl_v, dd_v, ntr_v, min_val_trades,
                            plateau_std_penalty=plateau_std_penalty, require_nbr_median_pos=True, prior_adj=0.0,
                        )
                        if sc is not None and sc > best_b:
                            best_b = sc
                            best_tup = (sc, strat.behavior_type, f"{strat.name}@{dmode}", pstr, pos_d)
                    if best_tup is not None:
                        cand_best_base[(strat.name, dmode)] = best_tup

        if train_dir == "trend":
            hard_sub, anti_sub, exp_beh = trend_cands, mr_cands, "trend_like"
        elif train_dir == "mr":
            hard_sub, anti_sub, exp_beh = mr_cands, trend_cands, "mr_like"
        else:
            hard_sub, anti_sub, exp_beh = all_cands, all_cands, None

        arm_sub = {"soft_prior": all_cands, "hard_prior": hard_sub, "open_all": all_cands, "anti_dir": anti_sub}
        seed_base = int(hashlib.md5(f"v31_{sym}_{timeframe}_{fold_id}".encode("utf-8")).hexdigest()[:8], 16)
        k_sub = len(hard_sub)
        for rk in range(n_random_seeds):
            if k_sub >= len(all_cands):
                arm_sub[f"rand_{rk}"] = all_cands
            else:
                rng = np.random.default_rng(seed_base + rk * 1009)
                idx_c = sorted(rng.choice(len(all_cands), size=k_sub, replace=False).tolist())
                arm_sub[f"rand_{rk}"] = [all_cands[i] for i in idx_c]

        sim_cache = {}
        for arm in arm_names:
            b_sc = -1e9
            b_lbl, b_pstr, b_pos = "Cash_NoStrategy", "flat", np.zeros(dev_end, dtype=np.int8)
            for key in arm_sub[arm]:
                tup = cand_best_base.get(key)
                if tup is None:
                    continue
                sc, beh, lbl, pstr, p_arr = tup
                if arm == "soft_prior" and exp_beh is not None and beh != exp_beh:
                    sc = sc - abs(soft_prior_penalty)
                if sc > b_sc:
                    b_sc, b_lbl, b_pstr, b_pos = sc, lbl, pstr, p_arr

            skey = (b_lbl, b_pstr)
            if skey not in sim_cache:
                sim_cache[skey] = simulate_1lot_ledger(
                    b_pos, dt_dev, o_dev, c_dev, test_start, test_end, ann_factor, INIT_CAPITAL, eff_mult, exec_cfg["cost_per_side"], fold_id, **ledger_kw
                )
            eq_te, tr_te, sum_te = sim_cache[skey]
            arm_eq_parts[arm].append(eq_te)
            if len(tr_te) > 0:
                arm_tr_parts[arm].append(tr_te)
            arm_fold_pnls[arm].append(float(sum_te["total_pnl"]))
            arm_fold_cands[arm].append(b_lbl)
            if arm in fold_winners_cost:
                fold_winners_cost[arm].append((fold_id, test_start, test_end, ann_factor, b_pos))

        if test_end >= dev_end:
            break
        train_end += step_test

    if dq_severe_any or fold_id == 0:
        return {"品种名称": sym, "主连代码": code, "timeframe": timeframe, "is_clean_test": False}

    arm_stats, daily_series = {}, {}
    for arm in arm_names:
        eq_df = pd.concat(arm_eq_parts[arm], ignore_index=True) if arm_eq_parts[arm] else pd.DataFrame()
        tr_df = pd.concat(arm_tr_parts[arm], ignore_index=True) if arm_tr_parts[arm] else pd.DataFrame()
        st = calc_bar_trade_stats(eq_df, tr_df, final_ann_factor, nw_lags, multiplier=eff_mult)
        st["pos_fold_ratio"] = float(np.mean(np.array(arm_fold_pnls[arm]) > 0)) if arm_fold_pnls[arm] else 0.0
        st["cash_fold_ratio"] = float(np.mean([s == "Cash_NoStrategy" for s in arm_fold_cands[arm]]))
        st["valid_pos"] = bool(np.isfinite(st["sharpe"]) and st["sharpe"] > 0 and st["pos_fold_ratio"] >= 0.5 and st["cash_fold_ratio"] < 1.0)
        arm_stats[arm] = st
        if arm in ("soft_prior", "hard_prior", "open_all", "anti_dir") and len(eq_df) > 0:
            t_days = map_futures_trading_day(eq_df["datetime"])
            daily_series[arm] = pd.Series(eq_df["bar_pnl"].to_numpy(dtype=float)).groupby(t_days).sum()

    rand_sharpes = [arm_stats[f"rand_{k}"]["sharpe"] for k in range(n_random_seeds)]
    rand_pnls = [arm_stats[f"rand_{k}"]["total_pnl"] for k in range(n_random_seeds)]
    paired_row = {
        "品种名称": sym, "主连代码": code, "timeframe": timeframe, "is_clean_test": True,
        "n_folds": fold_id, "n_trend_folds": dir_counts["trend"], "n_mr_folds": dir_counts["mr"], "n_neutral_folds": dir_counts["neutral"],
        "soft_sharpe": _sf(arm_stats["soft_prior"]["sharpe"]),
        "soft_daily_sharpe": _sf(arm_stats["soft_prior"]["daily_sharpe"]),
        "soft_calmar": _sf(arm_stats["soft_prior"]["calmar"]),
        "soft_pnl": _sf(arm_stats["soft_prior"]["total_pnl"]),
        "soft_cash_ratio": _sf(arm_stats["soft_prior"]["cash_fold_ratio"]),
        "soft_valid_pos": arm_stats["soft_prior"]["valid_pos"],
        "hard_sharpe": _sf(arm_stats["hard_prior"]["sharpe"]),
        "hard_daily_sharpe": _sf(arm_stats["hard_prior"]["daily_sharpe"]),
        "hard_pnl": _sf(arm_stats["hard_prior"]["total_pnl"]),
        "hard_valid_pos": arm_stats["hard_prior"]["valid_pos"],
        "open_sharpe": _sf(arm_stats["open_all"]["sharpe"]),
        "open_daily_sharpe": _sf(arm_stats["open_all"]["daily_sharpe"]),
        "open_pnl": _sf(arm_stats["open_all"]["total_pnl"]),
        "open_valid_pos": arm_stats["open_all"]["valid_pos"],
        "anti_sharpe": _sf(arm_stats["anti_dir"]["sharpe"]),
        "anti_pnl": _sf(arm_stats["anti_dir"]["total_pnl"]),
        "anti_valid_pos": arm_stats["anti_dir"]["valid_pos"],
        "rand_mean_sharpe": float(np.mean(rand_sharpes)),
        "rand_mean_pnl": float(np.mean(rand_pnls)),
        "d_sharpe_soft_vs_hard": _sf(arm_stats["soft_prior"]["sharpe"] - arm_stats["hard_prior"]["sharpe"]),
        "d_sharpe_soft_vs_open": _sf(arm_stats["soft_prior"]["sharpe"] - arm_stats["open_all"]["sharpe"]),
        "d_sharpe_soft_vs_rand": _sf(arm_stats["soft_prior"]["sharpe"] - np.mean(rand_sharpes)),
        "d_sharpe_soft_vs_anti": _sf(arm_stats["soft_prior"]["sharpe"] - arm_stats["anti_dir"]["sharpe"]),
    }

    wf_cost_rows = []
    for bps in cost_bps_list:
        c_rate = bps * 1e-4
        for arm_c in ["soft_prior", "open_all"]:
            eq_cp, tr_cp, fp_c = [], [], []
            for fid, ts_i, te_i, af_i, p_arr in fold_winners_cost[arm_c]:
                eq_c, tr_c, sum_c = simulate_1lot_ledger(p_arr, dt_dev, o_dev, c_dev, ts_i, te_i, af_i, INIT_CAPITAL, eff_mult, c_rate, fid)
                eq_cp.append(eq_c)
                if len(tr_c) > 0:
                    tr_cp.append(tr_c)
                fp_c.append(float(sum_c["total_pnl"]))
            eq_all_c = pd.concat(eq_cp, ignore_index=True)
            tr_all_c = pd.concat(tr_cp, ignore_index=True) if tr_cp else pd.DataFrame()
            st_c = calc_bar_trade_stats(eq_all_c, tr_all_c, final_ann_factor, nw_lags, multiplier=eff_mult)
            wf_cost_rows.append({
                "品种名称": sym, "timeframe": timeframe, "arm": arm_c, "cost_bps_per_side": bps,
                "total_pnl": _sf(st_c["total_pnl"]), "sharpe": _sf(st_c["sharpe"]),
                "daily_sharpe": _sf(st_c["daily_sharpe"]), "calmar": _sf(st_c["calmar"]),
                "max_dd_pct": _sf(st_c["max_dd_pct"]), "n_trades": int(st_c["n_trades"]),
            })

    # 追加一档: 交易所真实标准手续费 (含按手固定/按成交额及平今规则)
    try:
        exch_cfg = resolve_variety_execution_config(sym, fee_multiplier=fee_multiplier, slippage_per_side=slippage_bps * 1e-4)
    except KeyError:
        exch_cfg = None
    if exch_cfg is not None:
        exch_kw = {
            "cost_fixed_per_side": float(exch_cfg["cost_fixed_per_side"]),
            "close_today_cost_per_side": float(exch_cfg["close_today_cost_per_side"]),
            "close_today_fixed_per_side": float(exch_cfg["close_today_fixed_per_side"]),
            "close_today_includes_open": bool(exch_cfg["close_today_includes_open"]),
            "slippage_per_side": float(exch_cfg["slippage_per_side"]),
        }
        exch_mult = float(exch_cfg["multiplier"])
        exch_eff_bps = round(float(estimate_effective_cost_per_side(
            sym, ref_price=float(df_dev["close"].median()), fee_multiplier=fee_multiplier, slippage_bps=slippage_bps
        ) * 10000.0), 4)
        for arm_c in ["soft_prior", "open_all"]:
            eq_cp, tr_cp = [], []
            for fid, ts_i, te_i, af_i, p_arr in fold_winners_cost[arm_c]:
                eq_c, tr_c, _ = simulate_1lot_ledger(
                    p_arr, dt_dev, o_dev, c_dev, ts_i, te_i, af_i, INIT_CAPITAL, exch_mult, exch_cfg["cost_per_side"], fid, **exch_kw
                )
                eq_cp.append(eq_c)
                if len(tr_c) > 0:
                    tr_cp.append(tr_c)
            eq_all_c = pd.concat(eq_cp, ignore_index=True)
            tr_all_c = pd.concat(tr_cp, ignore_index=True) if tr_cp else pd.DataFrame()
            st_c = calc_bar_trade_stats(eq_all_c, tr_all_c, final_ann_factor, nw_lags, multiplier=exch_mult)
            wf_cost_rows.append({
                "品种名称": sym, "timeframe": timeframe, "arm": arm_c, "cost_bps_per_side": f"exchange({exch_eff_bps}bps)",
                "total_pnl": _sf(st_c["total_pnl"]), "sharpe": _sf(st_c["sharpe"]),
                "daily_sharpe": _sf(st_c["daily_sharpe"]), "calmar": _sf(st_c["calmar"]),
                "max_dd_pct": _sf(st_c["max_dd_pct"]), "n_trades": int(st_c["n_trades"]),
            })

    return {
        "is_clean_test": True,
        "paired_row": paired_row,
        "wf_cost_rows": wf_cost_rows,
        "daily_series": daily_series,
    }
