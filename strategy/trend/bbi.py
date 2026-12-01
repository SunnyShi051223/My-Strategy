from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, reverse_pos


class BBIStrategy(BaseStrategy):
    """归档高频(22条): BBI 多空指标 (MA3+MA6+MA12+MA24)/4。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="BBI_Rev" if reverse else "BBI",
            category="trend",
            source="archive_highfreq",
            description="BBI 反做均值回归 (C>BBI做空)" if reverse else "BBI 多空均线趋势 (C>BBI做多)",
            default_params={"n1": 3, "n2": 6, "n3": 12, "n4": 24},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(3,6,12,24)(def)", dict(self.default_params)),
            ("(3,6,12,20)", {"n1": 3, "n2": 6, "n3": 12, "n4": 20}),
            ("(5,10,20,30)", {"n1": 5, "n2": 10, "n3": 20, "n4": 30}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        bbi = 0.25 * (
            sma_series(c, int(p["n1"]))
            + sma_series(c, int(p["n2"]))
            + sma_series(c, int(p["n3"]))
            + sma_series(c, int(p["n4"]))
        )
        valid = np.isfinite(bbi)
        pos = np.where(valid & (c > bbi), 1, np.where(valid & (c < bbi), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
