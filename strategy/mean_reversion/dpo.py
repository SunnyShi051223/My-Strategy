from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, reverse_pos


class DPOStrategy(BaseStrategy):
    """归档高频(14条): DPO 区间震荡指标 CLOSE - REF(MA(CLOSE,N), SHIFT)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="DPO_Rev" if reverse else "DPO",
            category="mean_reversion",
            source="archive_highfreq",
            description="DPO 反做 (DPO>0做空)" if reverse else "DPO 震荡 (DPO>0做多)",
            default_params={"n": 20, "shift": 11},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(14,8)", {"n": 14, "shift": 8}),
            ("(20,11)(def)", dict(self.default_params)),
            ("(26,14)", {"n": 26, "shift": 14}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        ma = pd.Series(sma_series(c, int(p["n"])), dtype=float).shift(int(p["shift"])).to_numpy(dtype=float)
        dpo = c - ma
        valid = np.isfinite(dpo)
        pos = np.where(valid & (dpo > 0), 1, np.where(valid & (dpo < 0), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
