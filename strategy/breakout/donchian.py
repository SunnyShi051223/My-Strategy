from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy, compute_er_and_bbw_gate


@njit
def _calc_donchian_dir(high: np.ndarray, low: np.ndarray, close: np.ndarray, n_win: int) -> np.ndarray:
    n = len(close)
    direction = np.zeros(n, dtype=np.int8)
    cur_dir = 0
    for i in range(n_win, n):
        hh, ll = high[i - n_win], low[i - n_win]
        for j in range(i - n_win + 1, i):
            if high[j] > hh:
                hh = high[j]
            if low[j] < ll:
                ll = low[j]
        if close[i] > hh:
            cur_dir = 1
        elif close[i] < ll:
            cur_dir = -1
        direction[i] = cur_dir
    return direction


class DonchianStrategy(BaseStrategy):
    def __init__(self, filtered: bool = False):
        super().__init__(
            name="Donchian_Filtered" if filtered else "Donchian",
            category="breakout",
            source="classic",
            description="唐奇安通道突破 + ER/BBW过滤" if filtered else "经典唐奇安通道突破",
            default_params={"n": 20},
        )
        self.filtered = filtered

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        n0 = int(anchor.get("n_trend", 20)) if anchor else 20
        ns = sorted(set([max(10, n0 - 5), n0, min(45, n0 + 5), 20]))[:3]
        sfx = "+ER/BBW" if self.filtered else ""
        return [(f"n={nw}{sfx}", {"n": int(nw)}) for nw in ns]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        pos = _calc_donchian_dir(
            df["high"].to_numpy(dtype=float),
            df["low"].to_numpy(dtype=float),
            df["close"].to_numpy(dtype=float),
            int(p["n"]),
        )
        if self.filtered:
            pos = (pos * compute_er_and_bbw_gate(df)).astype(np.int8)
        return pos
