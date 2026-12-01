from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy


@njit
def _calc_sar_dir(high: np.ndarray, low: np.ndarray, af_step: float, af_max: float) -> np.ndarray:
    n = len(high)
    direction = np.ones(n, dtype=np.int8)
    if n == 0:
        return direction
    sar = low[0]
    ep = high[0]
    af = af_step
    is_long = True
    for i in range(1, n):
        cur_sar = sar + af * (ep - sar)
        if is_long:
            cur_sar = min(cur_sar, low[i - 1], low[i - 2]) if i >= 2 else min(cur_sar, low[i - 1])
            if low[i] < cur_sar:
                is_long = False
                cur_sar = ep
                ep = low[i]
                af = af_step
            elif high[i] > ep:
                ep = high[i]
                af = min(af + af_step, af_max)
        else:
            cur_sar = max(cur_sar, high[i - 1], high[i - 2]) if i >= 2 else max(cur_sar, high[i - 1])
            if high[i] > cur_sar:
                is_long = True
                cur_sar = ep
                ep = high[i]
                af = af_step
            elif low[i] < ep:
                ep = low[i]
                af = min(af + af_step, af_max)
        sar = cur_sar
        direction[i] = 1 if is_long else -1
    return direction


class SARStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(
            name="SAR",
            category="trend",
            source="classic",
            description="Parabolic SAR 抛物线转向策略",
            default_params={"af_step": 0.02, "af_max": 0.20},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        s0 = float(anchor.get("af_step", 0.02)) if anchor else 0.02
        m0 = float(anchor.get("af_max", 0.20)) if anchor else 0.20
        return [
            (f"step={round(max(0.008, s0 * 0.8), 4)},max={round(max(0.10, m0 * 0.85), 3)}",
             {"af_step": max(0.008, s0 * 0.8), "af_max": max(0.10, m0 * 0.85)}),
            (f"step={s0},max={m0}", {"af_step": s0, "af_max": m0}),
            ("step=0.02,max=0.20(def)", {"af_step": 0.02, "af_max": 0.20}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        return _calc_sar_dir(
            df["high"].to_numpy(dtype=float),
            df["low"].to_numpy(dtype=float),
            float(p["af_step"]),
            float(p["af_max"]),
        )
