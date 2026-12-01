from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, ema_series, sma_series, reverse_pos


class TRIXStrategy(BaseStrategy):
    """归档高频(13条): TRIX 三重指数平滑变化率 vs TRMA(三角均线)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="TRIX_Rev" if reverse else "TRIX",
            category="trend",
            source="archive_highfreq",
            description="TRIX 反做" if reverse else "TRIX 三重指数平滑趋势",
            default_params={"n": 12, "m": 20},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(9,15)", {"n": 9, "m": 15}),
            ("(12,20)(def)", dict(self.default_params)),
            ("(15,25)", {"n": 15, "m": 25}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        n = int(p["n"])
        m = int(p["m"])
        triple = ema_series(ema_series(ema_series(c, n), n), n)
        t_prev = np.concatenate(([np.nan], triple[:-1]))
        trix = np.where(np.abs(t_prev) > 1e-12, (triple - t_prev) / t_prev * 100.0, np.nan)
        # 文华 TRMA(X, M): 两次平滑三角移动平均
        m1 = max(1, (m + 1) // 2)
        m2 = max(1, (m // 2) + 1)
        trma = sma_series(sma_series(trix, m1), m2)
        valid = np.isfinite(trix) & np.isfinite(trma)
        pos = np.where(valid & (trix > trma), 1, np.where(valid & (trix < trma), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
