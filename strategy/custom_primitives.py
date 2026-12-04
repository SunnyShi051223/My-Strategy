# -*- coding: utf-8 -*-
"""
定制策略行为原语与独立退出模块 (strategy/custom_primitives.py):
  独立于 V3_1_Curated 初筛库 (不改动 CURATED_V31_NAMES)，专门服务单品种定制:
    - 4 类信号原语: tsmom_signal / shock_signal / gap_signal / oi_vol_breakout_signal
    - 3 类独立退出原语: Chandelier ATR 追踪止盈止损 / Time-Decay 定长退出 / Vol-Exhaustion 极端脉冲止盈
    - 统一组合器: compose_custom_strategy (Entry -> 可选 Regime Gate -> 可选 Exit)
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

from .base import atr_series, sma_series, state_hold_from_signals


def _lagged_log_ret_sigma(df: pd.DataFrame, n_vol: int = 20) -> Tuple[np.ndarray, np.ndarray]:
    c = df["close"].to_numpy(dtype=float)
    lr = df["log_ret"].to_numpy(dtype=float) if "log_ret" in df.columns else np.concatenate(([0.0], np.diff(np.log(np.maximum(c, 1e-8)))))
    sigma_lag = pd.Series(lr).rolling(n_vol, min_periods=max(5, n_vol // 2)).std(ddof=1).shift(1).to_numpy(dtype=float)
    return lr, sigma_lag


def tsmom_signal(df: pd.DataFrame, n: int = 20) -> np.ndarray:
    """时间序列动量原语: C_t 与 C_{t-n} 对比，直接输出 +1 / -1，消除均线交叉滞后。"""
    c = df["close"].to_numpy(dtype=float)
    c_lag = pd.Series(c).shift(int(n)).to_numpy(dtype=float)
    ok = np.isfinite(c) & np.isfinite(c_lag) & (c_lag > 0)
    return np.where(ok & (c > c_lag), 1, np.where(ok & (c < c_lag), -1, 0)).astype(np.int8)


def shock_signal(
    df: pd.DataFrame, k_sigma: float = 2.0, n_vol: int = 20, hold_bars: int = 5, mode: str = "revert"
) -> np.ndarray:
    """波动标准化冲击原语: Shock_t = r_t / sigma_{t-1} 超阈值后按 revert 或 cont 持有 hold_bars。"""
    lr, sigma_lag = _lagged_log_ret_sigma(df, n_vol=int(n_vol))
    n = len(df)
    shock = np.where(np.isfinite(sigma_lag) & (sigma_lag > 1e-12), lr / sigma_lag, np.nan)
    sign_mult = -1 if mode == "revert" else 1

    pos = np.zeros(n, dtype=np.int8)
    cur, h_cnt = 0, 0
    for i in range(n):
        sh = shock[i]
        if cur == 0:
            if np.isfinite(sh):
                if sh >= k_sigma:
                    cur, h_cnt = sign_mult, 1
                elif sh <= -k_sigma:
                    cur, h_cnt = -sign_mult, 1
        else:
            if h_cnt >= int(hold_bars):
                cur, h_cnt = 0, 0
            else:
                h_cnt += 1
        pos[i] = cur
    return pos


def gap_signal(
    df: pd.DataFrame, k_sigma: float = 1.5, n_vol: int = 60, hold_bars: int = 5, mode: str = "cont"
) -> np.ndarray:
    """隔夜/开盘跳空原语: overnight_ret / std_{t-1} 超阈值后延续或回补。"""
    if "overnight_ret" in df.columns:
        ov = df["overnight_ret"].to_numpy(dtype=float)
    else:
        o = df["open"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        c_prev = np.concatenate(([c[0]], c[:-1]))
        ov = np.log(np.maximum(o, 1e-8) / np.maximum(c_prev, 1e-8))

    ov_sd = pd.Series(ov).rolling(int(n_vol), min_periods=max(10, int(n_vol) // 3)).std(ddof=1).shift(1).to_numpy(dtype=float)
    ov_z = np.where(np.isfinite(ov_sd) & (ov_sd > 1e-12), ov / ov_sd, np.nan)
    sign_mult = 1 if mode == "cont" else -1
    n = len(df)
    pos = np.zeros(n, dtype=np.int8)
    cur, h_cnt = 0, 0
    for i in range(n):
        gz = ov_z[i]
        if cur == 0:
            if np.isfinite(gz):
                if gz >= k_sigma:
                    cur, h_cnt = sign_mult, 1
                elif gz <= -k_sigma:
                    cur, h_cnt = -sign_mult, 1
        else:
            if h_cnt >= int(hold_bars):
                cur, h_cnt = 0, 0
            else:
                h_cnt += 1
        pos[i] = cur
    return pos


def oi_vol_breakout_signal(
    df: pd.DataFrame, n: int = 20, k_vol: float = 1.2, oi_lb: int = 1, reverse: bool = False
) -> np.ndarray:
    """量仓协同突破原语: 突破前 n 期高低点 + 成交量 >= k_vol * MA_lag(VOL,n) + 持仓量净增加。"""
    c = df["close"].to_numpy(dtype=float)
    h = df["high"].to_numpy(dtype=float)
    l = df["low"].to_numpy(dtype=float)
    v = np.maximum(df["volume"].to_numpy(dtype=float), 0.0)

    hi_prev = pd.Series(h).rolling(int(n), min_periods=int(n)).max().shift(1).to_numpy(dtype=float)
    lo_prev = pd.Series(l).rolling(int(n), min_periods=int(n)).min().shift(1).to_numpy(dtype=float)
    vol_ma_lag = pd.Series(v).rolling(int(n), min_periods=max(5, int(n) // 2)).mean().shift(1).to_numpy(dtype=float)
    vol_ok = np.isfinite(vol_ma_lag) & (v >= k_vol * vol_ma_lag)

    if "close_oi" in df.columns:
        oi = df["close_oi"].to_numpy(dtype=float)
        oi_prev = pd.Series(oi).shift(int(oi_lb)).to_numpy(dtype=float)
        oi_ok = np.isfinite(oi) & np.isfinite(oi_prev) & (oi > oi_prev)
    else:
        oi_ok = np.ones(len(df), dtype=bool)

    lc = np.isfinite(hi_prev) & (c > hi_prev) & vol_ok & oi_ok
    sc = np.isfinite(lo_prev) & (c < lo_prev) & vol_ok & oi_ok
    pos = state_hold_from_signals(lc, sc)
    return (-pos).astype(np.int8) if reverse else pos


def apply_chandelier_trailing_exit(
    entry_pos: np.ndarray, df: pd.DataFrame, atr_n: int = 14, atr_mult: float = 3.0
) -> np.ndarray:
    """
    独立吊灯移动止盈止损退出:
      仅在入场信号新触发(或反向切换)时建仓; 持仓中跟踪极值 High/Low,
      一旦收盘跌破/涨破 Peak -/+ atr_mult*ATR 即平仓至 0, 且不重复在同波信号内立马复开。
    """
    ep = np.asarray(entry_pos, dtype=np.int8)
    h = df["high"].to_numpy(dtype=float)
    l = df["low"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)
    atr = atr_series(h, l, c, int(atr_n))

    n = len(ep)
    out = np.zeros(n, dtype=np.int8)
    cur = 0
    peak_h, trough_l = 0.0, 1e18

    for i in range(n):
        e_i = int(ep[i])
        e_prev = int(ep[i - 1]) if i > 0 else 0
        at_i = atr[i]

        # 反向/归零信号处理
        if cur == 1:
            if e_i <= 0:
                cur = 0
            else:
                peak_h = max(peak_h, h[i])
                if np.isfinite(at_i) and c[i] < (peak_h - float(atr_mult) * at_i):
                    cur = 0
        elif cur == -1:
            if e_i >= 0:
                cur = 0
            else:
                trough_l = min(trough_l, l[i])
                if np.isfinite(at_i) and c[i] > (trough_l + float(atr_mult) * at_i):
                    cur = 0

        # 仅当新信号触发 (e_i != e_prev 且 e_i != 0) 时激活新仓，防止止损后当波立刻重入
        if cur == 0 and e_i != 0 and e_i != e_prev:
            cur = e_i
            peak_h = h[i]
            trough_l = l[i]

        out[i] = cur
    return out


def apply_time_decay_exit(entry_pos: np.ndarray, hold_bars: int = 10) -> np.ndarray:
    """独立时间衰减退出: 新入场信号触发后最多持有 hold_bars 根即归零落袋。"""
    ep = np.asarray(entry_pos, dtype=np.int8)
    n = len(ep)
    out = np.zeros(n, dtype=np.int8)
    cur, h_cnt = 0, 0
    for i in range(n):
        e_i = int(ep[i])
        e_prev = int(ep[i - 1]) if i > 0 else 0
        if cur != 0:
            if e_i != cur:
                cur, h_cnt = 0, 0
            elif h_cnt >= int(hold_bars):
                cur, h_cnt = 0, 0
            else:
                h_cnt += 1
        if cur == 0 and e_i != 0 and e_i != e_prev:
            cur, h_cnt = e_i, 1
        out[i] = cur
    return out


def apply_vol_exhaustion_exit(
    entry_pos: np.ndarray, df: pd.DataFrame, k_sigma: float = 2.5, n_vol: int = 20
) -> np.ndarray:
    """独立极端脉冲止盈退出: 持仓期间出现顺向 >= k_sigma 的极值放量冲刺即兑现利润归零。"""
    ep = np.asarray(entry_pos, dtype=np.int8)
    lr, sigma_lag = _lagged_log_ret_sigma(df, n_vol=int(n_vol))
    shock = np.where(np.isfinite(sigma_lag) & (sigma_lag > 1e-12), lr / sigma_lag, 0.0)
    n = len(ep)
    out = np.zeros(n, dtype=np.int8)
    cur = 0
    for i in range(n):
        e_i = int(ep[i])
        e_prev = int(ep[i - 1]) if i > 0 else 0
        if cur != 0:
            if e_i != cur or (cur * shock[i] >= float(k_sigma)):
                cur = 0
        if cur == 0 and e_i != 0 and e_i != e_prev:
            cur = e_i
        out[i] = cur
    return out


def compose_custom_strategy(
    df: pd.DataFrame,
    entry_pos: np.ndarray,
    exit_mode: str = "none",
    exit_params: Optional[Dict] = None,
) -> np.ndarray:
    """将任意入场原语/老策略持仓与独立退出模块解耦组合 (不改动原 V3.1 策略池)。"""
    p = exit_params or {}
    if exit_mode == "none":
        return np.asarray(entry_pos, dtype=np.int8)
    if exit_mode == "chandelier":
        return apply_chandelier_trailing_exit(entry_pos, df, atr_n=int(p.get("atr_n", 14)), atr_mult=float(p.get("atr_mult", 3.0)))
    if exit_mode == "time_decay":
        return apply_time_decay_exit(entry_pos, hold_bars=int(p.get("hold_bars", 10)))
    if exit_mode == "vol_exhaustion":
        return apply_vol_exhaustion_exit(entry_pos, df, k_sigma=float(p.get("k_sigma", 2.5)), n_vol=int(p.get("n_vol", 20)))
    raise ValueError(f"Unknown exit_mode: {exit_mode}")
