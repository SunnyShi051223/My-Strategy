from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy, atr_series


@njit
def _rolling_med_mad_numba(arr: np.ndarray, win: int):
    n = len(arr)
    med = np.full(n, np.nan, dtype=np.float64)
    mad = np.full(n, np.nan, dtype=np.float64)
    for i in range(win - 1, n):
        w = arr[i - win + 1 : i + 1]
        if np.any(~np.isfinite(w)):
            continue
        m = np.median(w)
        med[i] = m
        mad[i] = np.median(np.abs(w - m))
    return med, mad


@njit
def _mr_exit_mean_numba(z: np.ndarray, er20: np.ndarray, z_entry: float, z_exit: float,
                        max_hold: int, max_er: float, close: np.ndarray, atr: np.ndarray, atr_stop: float) -> np.ndarray:
    n = len(z)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    hold = 0
    entry_c = 0.0
    for i in range(n):
        zi = z[i]
        eri = er20[i] if np.isfinite(er20[i]) else 0.0
        ai = atr[i] if np.isfinite(atr[i]) else 0.0
        if not np.isfinite(zi):
            cur, hold = 0, 0
            pos[i] = 0
            continue
        if cur == 0:
            if eri <= max_er:
                if zi < -z_entry:
                    cur, hold, entry_c = 1, 1, close[i]
                elif zi > z_entry:
                    cur, hold, entry_c = -1, 1, close[i]
        else:
            hold += 1
            stop_hit = (ai > 0.0) and ((cur == 1 and close[i] <= entry_c - atr_stop * ai) or (cur == -1 and close[i] >= entry_c + atr_stop * ai))
            revert_hit = (cur == 1 and zi >= -z_exit) or (cur == -1 and zi <= z_exit)
            if revert_hit or stop_hit or (hold >= max_hold):
                cur, hold = 0, 0
        pos[i] = cur
    return pos


@njit
def _mr_fixed_hold_numba(z: np.ndarray, z_entry: float, hold_bars: int) -> np.ndarray:
    n = len(z)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    hold = 0
    for i in range(n):
        zi = z[i]
        if not np.isfinite(zi):
            cur, hold = 0, 0
            pos[i] = 0
            continue
        if cur == 0:
            if zi < -z_entry:
                cur, hold = 1, 1
            elif zi > z_entry:
                cur, hold = -1, 1
        else:
            if hold >= hold_bars:
                cur, hold = 0, 0
            else:
                hold += 1
        pos[i] = cur
    return pos


class ZScoreStrategy(BaseStrategy):
    """经典统计套利单序列 Z-score / Robust Z-score 均值回复策略。"""
    def __init__(self, robust: bool = False, fixed_hold: bool = False):
        mode_tag = "Fixed3" if fixed_hold else "Revert"
        prefix = "RobustZ" if robust else "ZScore"
        super().__init__(
            name=f"{prefix}_{mode_tag}",
            category="mean_reversion",
            source="classic",
            description=f"{'稳健MAD' if robust else '标准正态'} Z-score {'固定3根持仓' if fixed_hold else '回归中轴平仓+ATR止损'}",
            default_params={"w": 20, "z_entry": 2.0, "z_exit": 0.25, "max_hold": 10, "hold_bars": 3, "max_er": 0.35, "atr_stop": 2.5},
        )
        self.robust = robust
        self.fixed_hold = fixed_hold

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        w0 = int(anchor.get("n_mr", 20)) if anchor else 20
        z_ent = float(anchor.get("z_entry", 2.0)) if anchor else 2.0
        ws = sorted(set([max(12, w0 - 4), w0, min(35, w0 + 5)]))[:3]
        out = []
        for w in ws:
            p = {**self.default_params, "w": int(w), "z_entry": z_ent}
            lbl = f"w={w},ent={z_ent},h=3" if self.fixed_hold else f"w={w},ent={z_ent},exit=0.25"
            out.append((lbl, p))
        return out

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        log_c = np.log(np.maximum(c, 1e-12))
        w = int(p["w"])
        if self.robust:
            med, mad = _rolling_med_mad_numba(log_c, w)
            z = (log_c - med) / np.where(mad > 1e-15, 1.4826 * mad, np.nan)
        else:
            cs = pd.Series(log_c, dtype=float)
            mu = cs.rolling(w, min_periods=w).mean().to_numpy(dtype=float)
            sd = cs.rolling(w, min_periods=w).std(ddof=1).replace(0, np.nan).to_numpy(dtype=float)
            z = (log_c - mu) / sd

        if self.fixed_hold:
            return _mr_fixed_hold_numba(z, float(p["z_entry"]), int(p["hold_bars"]))
        cs_raw = pd.Series(c, dtype=float)
        er20 = (cs_raw.diff(20).abs() / cs_raw.diff().abs().rolling(20, min_periods=20).sum().replace(0, np.nan)).to_numpy(dtype=float)
        atr = atr_series(h, l, c, 14)
        return _mr_exit_mean_numba(z, er20, float(p["z_entry"]), float(p["z_exit"]), int(p["max_hold"]), float(p["max_er"]), c, atr, float(p["atr_stop"]))
