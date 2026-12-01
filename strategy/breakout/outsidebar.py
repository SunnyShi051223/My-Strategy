from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, state_hold_from_signals, reverse_pos


class OutsideBarStrategy(BaseStrategy):
    """归档高频(10条): OUTSIDEBAR 包容外包线形态突破 (H>REF(H,1) & L<REF(L,1))。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="OutsideBar_Rev" if reverse else "OutsideBar",
            category="breakout",
            source="archive_highfreq",
            description="OutsideBar 反做" if reverse else "OutsideBar 外包线方向突破",
            default_params={},
        )
        self.reverse = reverse

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        o = df["open"].to_numpy(dtype=float)
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        h_prev = np.concatenate(([np.nan], h[:-1]))
        l_prev = np.concatenate(([np.nan], l[:-1]))
        outside = (h > h_prev) & (l < l_prev)
        lc = outside & (c > o)
        sc = outside & (c < o)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos
