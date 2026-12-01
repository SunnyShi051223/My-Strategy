from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, reverse_pos


class OBVStrategy(BaseStrategy):
    """归档(4条): OBV 能量潮 vs MA(OBV, N)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="OBV_Rev" if reverse else "OBV",
            category="volume_combo",
            source="archive",
            description="OBV 反做" if reverse else "OBV 量价能量潮趋势",
            default_params={"n": 30},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(20)", {"n": 20}), ("(30)(def)", {"n": 30}), ("(45)", {"n": 45})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        v = np.where(df["volume"].to_numpy(dtype=float) >= 0, df["volume"].to_numpy(dtype=float), 0.0)
        dc = np.concatenate(([0.0], c[1:] - c[:-1]))
        signed_v = np.where(dc > 0, v, np.where(dc < 0, -v, 0.0))
        obv = np.cumsum(signed_v)
        ma_obv = sma_series(obv, int(p["n"]))
        valid = np.isfinite(ma_obv)
        pos = np.where(valid & (obv > ma_obv), 1, np.where(valid & (obv < ma_obv), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos
