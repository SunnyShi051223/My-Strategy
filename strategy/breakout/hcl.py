from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, state_hold_from_signals, reverse_pos


class HCLStrategy(BaseStrategy):
    """归档高频(9条): HCL 均线通道 (CLOSE > MA(HIGH,N) 做多, CLOSE < MA(LOW,N) 做空)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="HCL_Rev" if reverse else "HCL",
            category="breakout",
            source="archive_highfreq",
            description="HCL 均线通道反做" if reverse else "HCL 高低价均线通道突破",
            default_params={"n": 20},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(14)", {"n": 14}), ("(20)(def)", {"n": 20}), ("(30)", {"n": 30})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        h_ma = sma_series(df["high"].to_numpy(dtype=float), n)
        l_ma = sma_series(df["low"].to_numpy(dtype=float), n)
        c = df["close"].to_numpy(dtype=float)
        lc = np.isfinite(h_ma) & (c > h_ma)
        sc = np.isfinite(l_ma) & (c < l_ma)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos
