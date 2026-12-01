from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy, reverse_pos


@njit
def _calc_turtle_dir(high: np.ndarray, low: np.ndarray, close: np.ndarray, n1: int, n2: int) -> np.ndarray:
    n = len(close)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    for i in range(n1, n):
        eh, el = high[i - n1], low[i - n1]
        for j in range(i - n1 + 1, i):
            if high[j] > eh:
                eh = high[j]
            if low[j] < el:
                el = low[j]
        xh, xl = high[i - n2], low[i - n2]
        for j in range(i - n2 + 1, i):
            if high[j] > xh:
                xh = high[j]
            if low[j] < xl:
                xl = low[j]
        if close[i] > eh:
            cur = 1
        elif close[i] < el:
            cur = -1
        elif cur == 1 and close[i] < xl:
            cur = 0
        elif cur == -1 and close[i] > xh:
            cur = 0
        pos[i] = cur
    return pos


class TurtleStrategy(BaseStrategy):
    """归档高频(6条): 海龟交易策略 (N1突破入场 / N2反向平仓, 支持反做)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="Turtle_Rev" if reverse else "Turtle",
            category="breakout",
            source="archive_highfreq",
            description="海龟反做 (突破做空回归平仓)" if reverse else "经典海龟双通道突破 (20入/10出)",
            default_params={"n1": 20, "n2": 10},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(15,8)", {"n1": 15, "n2": 8}), ("(20,10)(def)", {"n1": 20, "n2": 10}), ("(30,15)", {"n1": 30, "n2": 15})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        pos = _calc_turtle_dir(
            df["high"].to_numpy(dtype=float),
            df["low"].to_numpy(dtype=float),
            df["close"].to_numpy(dtype=float),
            int(p["n1"]),
            int(p["n2"]),
        )
        return reverse_pos(pos) if self.reverse else pos
