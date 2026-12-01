from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, atr_series, ema_series, state_hold_from_signals


class ATRBreakoutStrategy(BaseStrategy):
    """ATR 波幅通道突破 (反做即实盘工业硅 反ATR 均值回归)。"""
    def __init__(self):
        super().__init__(
            name="ATR_Breakout",
            category="breakout",
            source="archive_highfreq",
            behavior_type="trend_like",
            description="前收 ± k*ATR 波幅通道突破",
            default_params={"n": 14, "mult": 1.8},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(14,1.5)", {"n": 14, "mult": 1.5}),
            ("(14,1.8)(def)", dict(self.default_params)),
            ("(20,2.2)", {"n": 20, "mult": 2.2}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        m_k = float(p["mult"])
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        atr = atr_series(h, l, c, n)
        c_prev = np.concatenate(([np.nan], c[:-1]))
        a_prev = np.concatenate(([np.nan], atr[:-1]))
        lc = np.isfinite(a_prev) & (c > c_prev + m_k * a_prev)
        sc = np.isfinite(a_prev) & (c < c_prev - m_k * a_prev)
        return state_hold_from_signals(lc, sc)


class KeltnerStrategy(BaseStrategy):
    """经典肯特纳通道突破策略 (EMA ± k*ATR 趋势突破)。"""
    def __init__(self):
        super().__init__(
            name="Keltner",
            category="breakout",
            source="classic",
            behavior_type="trend_like",
            description="Keltner 肯特纳通道趋势突破",
            default_params={"n": 20, "mult": 2.0},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        n0 = int(anchor.get("n_trend", 20)) if anchor else 20
        return [
            (f"({max(12, n0-4)},1.6)", {"n": max(12, n0 - 4), "mult": 1.6}),
            ("(20,2.0)(def)", dict(self.default_params)),
            (f"({min(35, n0+5)},2.4)", {"n": min(35, n0 + 5), "mult": 2.4}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        m_k = float(p["mult"])
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        mid = ema_series(c, n)
        atr = atr_series(h, l, c, n)
        up = mid + m_k * atr
        dn = mid - m_k * atr
        lc = np.isfinite(up) & (c > up)
        sc = np.isfinite(dn) & (c < dn)
        return state_hold_from_signals(lc, sc)
