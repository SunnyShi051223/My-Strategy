from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy


@njit
def _calc_ama_dir(close: np.ndarray, n_er: int, fast_n: int, slow_n: int) -> np.ndarray:
    n = len(close)
    ama = np.empty(n, dtype=np.float64)
    direction = np.zeros(n, dtype=np.int8)
    if n == 0:
        return direction
    fast_sc, slow_sc = 2.0 / (fast_n + 1.0), 2.0 / (slow_n + 1.0)
    ama[0] = close[0]
    for i in range(1, n):
        if i < n_er:
            ama[i] = close[i]
        else:
            change = abs(close[i] - close[i - n_er])
            vol_sum = 0.0
            for j in range(i - n_er + 1, i + 1):
                vol_sum += abs(close[j] - close[j - 1])
            er = change / vol_sum if vol_sum > 1e-12 else 0.0
            sc = (er * (fast_sc - slow_sc) + slow_sc) ** 2
            ama[i] = ama[i - 1] + sc * (close[i] - ama[i - 1])
        if close[i] > ama[i] and ama[i] >= ama[i - 1]:
            direction[i] = 1
        elif close[i] < ama[i] and ama[i] <= ama[i - 1]:
            direction[i] = -1
        else:
            direction[i] = direction[i - 1]
    return direction


class AMAStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(
            name="AMA",
            category="trend",
            source="classic",
            description="Kaufman 自适应均线趋势跟踪",
            default_params={"n_er": 10, "fast_n": 2, "slow_n": 30},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(8,2,24)", {"n_er": 8, "fast_n": 2, "slow_n": 24}),
            ("(10,2,30)", {"n_er": 10, "fast_n": 2, "slow_n": 30}),
            ("(14,2,30)", {"n_er": 14, "fast_n": 2, "slow_n": 30}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        return _calc_ama_dir(
            df["close"].to_numpy(dtype=float),
            int(p["n_er"]),
            int(p["fast_n"]),
            int(p["slow_n"]),
        )
