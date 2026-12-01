from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, ema_series, state_hold_from_signals, reverse_pos
from ..trend.sar import _calc_sar_dir


class SAREMA120Strategy(BaseStrategy):
    """归档高频(6条): SAR + EMA120 长周期顺势过滤共振。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="SAR_EMA120_Rev" if reverse else "SAR_EMA120",
            category="volume_combo",
            source="archive_highfreq",
            description="SAR+EMA120 反做" if reverse else "SAR+EMA120 长线过滤顺势转向",
            default_params={"af_step": 0.02, "af_max": 0.20, "ema_n": 120},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(0.02,0.2,80)", {"af_step": 0.02, "af_max": 0.20, "ema_n": 80}),
            ("(0.02,0.2,120)(def)", dict(self.default_params)),
            ("(0.015,0.18,120)", {"af_step": 0.015, "af_max": 0.18, "ema_n": 120}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        sar_dir = _calc_sar_dir(h, l, float(p["af_step"]), float(p["af_max"]))
        ema_n = int(p["ema_n"])
        ema_line = ema_series(c, ema_n)
        warm = np.arange(len(c)) >= ema_n
        lc = warm & (c > ema_line) & (sar_dir > 0)
        sc = warm & (c < ema_line) & (sar_dir < 0)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos
