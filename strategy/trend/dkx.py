from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, reverse_pos


class DKXStrategy(BaseStrategy):
    """归档高频(21条): DKX 多空线，MID=(3C+L+O+H)/6 的 20 期线性加权移动平均 vs M 期均线。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="DKX_Rev" if reverse else "DKX",
            category="trend",
            source="archive_highfreq",
            description="DKX 反做 (DKXV<MADKX做多)" if reverse else "DKX 多空线趋势 (DKXV>MADKX做多)",
            default_params={"w_len": 20, "m": 10},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(20,8)", {"w_len": 20, "m": 8}),
            ("(20,10)(def)", dict(self.default_params)),
            ("(20,14)", {"w_len": 20, "m": 14}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        o = df["open"].to_numpy(dtype=float)
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        mid = pd.Series((3.0 * c + l + o + h) / 6.0, dtype=float)
        w_len = int(p["w_len"])
        weights = np.arange(1, w_len + 1, dtype=float)
        w_sum = float(weights.sum())
        dkxv = mid.rolling(w_len, min_periods=w_len).apply(lambda x: float(np.dot(x, weights) / w_sum), raw=True).to_numpy(dtype=float)
        madkxv = sma_series(dkxv, int(p["m"]))
        valid = np.isfinite(dkxv) & np.isfinite(madkxv)
        pos = np.where(valid & (dkxv > madkxv), 1, np.where(valid & (dkxv < madkxv), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
