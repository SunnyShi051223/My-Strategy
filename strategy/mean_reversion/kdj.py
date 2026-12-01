from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, wh8_sma_numba, reverse_pos


class KDJStrategy(BaseStrategy):
    """归档高频(15条): KDJ 随机指标 (K>D 做多 / 反做)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="KDJ_Rev" if reverse else "KDJ",
            category="mean_reversion",
            source="archive_highfreq",
            description="KDJ 反做趋势/动量 (K>D做空)" if reverse else "KDJ 经典交叉 (K>D做多)",
            default_params={"n": 9, "m1": 3, "m2": 3},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(9,3,3)(def)", dict(self.default_params)),
            ("(14,3,3)", {"n": 14, "m1": 3, "m2": 3}),
            ("(21,5,5)", {"n": 21, "m1": 5, "m2": 5}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n, m1, m2 = int(p["n"]), int(p["m1"]), int(p["m2"])
        h = pd.Series(df["high"].to_numpy(dtype=float))
        l = pd.Series(df["low"].to_numpy(dtype=float))
        c = df["close"].to_numpy(dtype=float)
        llv = l.rolling(n, min_periods=n).min().to_numpy(dtype=float)
        hhv = h.rolling(n, min_periods=n).max().to_numpy(dtype=float)
        den = hhv - llv
        rsv = np.divide((c - llv) * 100.0, den, out=np.full_like(c, 50.0), where=den > 1e-12)
        rsv[: n - 1] = np.nan
        kv = wh8_sma_numba(rsv, m1, 1.0)
        dv = wh8_sma_numba(kv, m2, 1.0)
        valid = np.isfinite(kv) & np.isfinite(dv)
        pos = np.where(valid & (kv > dv), 1, np.where(valid & (kv < dv), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
