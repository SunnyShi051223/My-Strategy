from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, atr_series, state_hold_from_signals, reverse_pos


class BarUpDnStrategy(BaseStrategy):
    """归档(4条): BARUPDN K线缺口形态 (C>O & O>REF(C,1) 做多, C<O & O<REF(C,1) 做空)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="BarUpDn_Rev" if reverse else "BarUpDn",
            category="breakout",
            source="archive",
            description="BarUpDn 反做均值回归" if reverse else "BarUpDn 跳空阳阴形态突破",
            default_params={},
        )
        self.reverse = reverse

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        o = df["open"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        c_prev = np.concatenate(([np.nan], c[:-1]))
        lc = (c > o) & (o > c_prev)
        sc = (c < o) & (o < c_prev)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos


class Channel5Strategy(BaseStrategy):
    """归档(3条): 短周期通道突破 (H>REF(HHV(H,N),1) 做多, L<REF(LLV(L,N),1) 做空)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="Channel5_Rev" if reverse else "Channel5",
            category="breakout",
            source="archive",
            description="短周期通道反做" if reverse else "5周期高低点突破",
            default_params={"n": 5},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(5)(def)", {"n": 5}), ("(8)", {"n": 8}), ("(12)", {"n": 12})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        h = pd.Series(df["high"].to_numpy(dtype=float))
        l = pd.Series(df["low"].to_numpy(dtype=float))
        up = h.rolling(n, min_periods=n).max().shift(1).to_numpy(dtype=float)
        dn = l.rolling(n, min_periods=n).min().shift(1).to_numpy(dtype=float)
        lc = np.isfinite(up) & (h.to_numpy(dtype=float) > up)
        sc = np.isfinite(dn) & (l.to_numpy(dtype=float) < dn)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos
