from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, wh8_sma_numba, reverse_pos


class RSICrossStrategy(BaseStrategy):
    """归档高频(12条): 双周期 RSI(N1) vs RSI(N2) 交叉策略。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="RSI_Rev" if reverse else "RSI",
            category="mean_reversion",
            source="archive_highfreq",
            description="双RSI反做" if reverse else "双RSI交叉 (RSI_fast > RSI_slow 做多)",
            default_params={"n1": 6, "n2": 14},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(6,12)", {"n1": 6, "n2": 12}),
            ("(6,14)(def)", dict(self.default_params)),
            ("(9,21)", {"n1": 9, "n2": 21}),
        ]

    def _calc_rsi(self, c: np.ndarray, n: int) -> np.ndarray:
        dc = np.concatenate(([np.nan], c[1:] - c[:-1]))
        up = np.where(np.isfinite(dc), np.maximum(dc, 0.0), np.nan)
        ab = np.where(np.isfinite(dc), np.abs(dc), np.nan)
        su = wh8_sma_numba(up, n, 1.0)
        sa = wh8_sma_numba(ab, n, 1.0)
        return np.divide(su * 100.0, sa, out=np.full_like(su, np.nan), where=sa > 1e-12)

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        r1 = self._calc_rsi(c, int(p["n1"]))
        r2 = self._calc_rsi(c, int(p["n2"]))
        valid = np.isfinite(r1) & np.isfinite(r2)
        pos = np.where(valid & (r1 > r2), 1, np.where(valid & (r1 < r2), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
