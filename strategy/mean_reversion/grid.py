from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy, atr_series, ema_series, sma_series


@njit
def _atr_grid_state(close: np.ndarray, anchor: np.ndarray, atr: np.ndarray,
                    k_ent: float, k_exit: float, k_stop: float) -> np.ndarray:
    n = len(close)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    for i in range(n):
        c, a, at = close[i], anchor[i], atr[i]
        if not (np.isfinite(a) and np.isfinite(at) and at > 1e-12):
            cur = 0
            pos[i] = 0
            continue
        z = (c - a) / at
        if cur == 0:
            if z <= -k_ent and z > -k_stop:
                cur = 1
            elif z >= k_ent and z < k_stop:
                cur = -1
        elif cur == 1:
            if z >= k_exit or z <= -k_stop:
                cur = 0
        else:
            if z <= -k_exit or z >= k_stop:
                cur = 0
        pos[i] = cur
    return pos


@njit
def _pct_step_grid_state(close: np.ndarray, ema_init: np.ndarray,
                         step_pct: float, reset_steps: float) -> np.ndarray:
    n = len(close)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    pivot = np.nan
    for i in range(n):
        c = close[i]
        if not np.isfinite(ema_init[i]) or ema_init[i] <= 0:
            pos[i] = 0
            continue
        if not np.isfinite(pivot):
            pivot = ema_init[i]
        rel = (c - pivot) / pivot
        if cur == 0:
            if rel <= -step_pct:
                cur = 1
            elif rel >= step_pct:
                cur = -1
        elif cur == 1:
            if rel >= 0.0:
                cur = 0
                pivot = c
            elif rel <= -reset_steps * step_pct:
                cur = 0
                pivot = ema_init[i]
        else:
            if rel <= 0.0:
                cur = 0
                pivot = c
            elif rel >= reset_steps * step_pct:
                cur = 0
                pivot = ema_init[i]
        pos[i] = cur
    return pos


@njit
def _boll_grid_state(z: np.ndarray, z_ent: float, z_exit: float, z_stop: float) -> np.ndarray:
    n = len(z)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    for i in range(n):
        zv = z[i]
        if not np.isfinite(zv):
            cur = 0
            pos[i] = 0
            continue
        if cur == 0:
            if zv <= -z_ent and zv > -z_stop:
                cur = 1
            elif zv >= z_ent and zv < z_stop:
                cur = -1
        elif cur == 1:
            if zv >= -z_exit or zv <= -z_stop:
                cur = 0
        else:
            if zv <= z_exit or zv >= z_stop:
                cur = 0
        pos[i] = cur
    return pos


class ATRBandGridStrategy(BaseStrategy):
    """ATR 动态网格交易: 围绕均线中轴按 ATR 档位低吸高抛并设 ATR 止损。"""
    def __init__(self):
        super().__init__(
            name="ATRBandGrid",
            category="mean_reversion",
            source="classic",
            behavior_type="mr_like",
            description="ATR 动态网格低吸高抛 (1手定格锚定止损)",
            default_params={"n": 20, "k_ent": 1.5, "k_exit": 0.0, "k_stop": 3.5},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        n0 = int(anchor.get("n_mr", 20)) if anchor else 20
        return [
            (f"({n0},1.2,0.0)", {"n": n0, "k_ent": 1.2, "k_exit": 0.0, "k_stop": 3.2}),
            ("(20,1.5,0.0)(def)", dict(self.default_params)),
            (f"({min(35, n0+5)},1.8,0.2)", {"n": min(35, n0 + 5), "k_ent": 1.8, "k_exit": 0.2, "k_stop": 3.8}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        n = int(p["n"])
        anc = ema_series(c, n)
        atr = atr_series(h, l, c, n)
        return _atr_grid_state(c, anc, atr, float(p["k_ent"]), float(p["k_exit"]), float(p["k_stop"]))


class PercentStepGridStrategy(BaseStrategy):
    """等比阶梯网格交易: 以百分比步长触发高抛低吸并在趋势破位时重置中枢。"""
    def __init__(self):
        super().__init__(
            name="PercentStepGrid",
            category="mean_reversion",
            source="classic",
            behavior_type="mr_like",
            description="等比步长动态中枢网格交易",
            default_params={"n": 30, "step_pct": 0.015, "reset_steps": 2.5},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("step=1.0%", {"n": 25, "step_pct": 0.010, "reset_steps": 2.5}),
            ("step=1.5%(def)", dict(self.default_params)),
            ("step=2.5%", {"n": 35, "step_pct": 0.025, "reset_steps": 2.5}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        ema = ema_series(c, int(p["n"]))
        return _pct_step_grid_state(c, ema, float(p["step_pct"]), float(p["reset_steps"]))


class BollingerGridStrategy(BaseStrategy):
    """布林分档回归网格: 极端Z分位逆向开仓并在回归中轨区间时平仓止盈。"""
    def __init__(self):
        super().__init__(
            name="BollingerGrid",
            category="mean_reversion",
            source="classic",
            behavior_type="mr_like",
            description="布林分档均值回归网格",
            default_params={"n": 20, "z_ent": 1.5, "z_exit": 0.0, "z_stop": 3.2},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        n0 = int(anchor.get("n_mr", 20)) if anchor else 20
        return [
            (f"({n0},1.25)", {"n": n0, "z_ent": 1.25, "z_exit": 0.0, "z_stop": 3.0}),
            ("(20,1.5)(def)", dict(self.default_params)),
            (f"({min(35, n0+5)},2.0)", {"n": min(35, n0 + 5), "z_ent": 2.0, "z_exit": 0.2, "z_stop": 3.5}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        c = df["close"].to_numpy(dtype=float)
        mid = sma_series(c, n)
        sd = pd.Series(c).rolling(n, min_periods=n).std(ddof=1).to_numpy(dtype=float)
        z = np.where(sd > 1e-12, (c - mid) / sd, np.nan)
        return _boll_grid_state(z, float(p["z_ent"]), float(p["z_exit"]), float(p["z_stop"]))
