from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy, atr_series, compute_er_and_bbw_gate


@njit
def _calc_supertrend_dir(high: np.ndarray, low: np.ndarray, close: np.ndarray, atr: np.ndarray, mult: float) -> np.ndarray:
    n = len(close)
    direction = np.ones(n, dtype=np.int8)
    upper_final = np.empty(n, dtype=np.float64)
    lower_final = np.empty(n, dtype=np.float64)
    for i in range(n):
        hl2 = 0.5 * (high[i] + low[i])
        a = atr[i] if np.isfinite(atr[i]) else (high[i] - low[i])
        ub = hl2 + mult * a
        lb = hl2 - mult * a
        if i == 0:
            upper_final[i], lower_final[i], direction[i] = ub, lb, 1
        else:
            upper_final[i] = ub if (ub < upper_final[i - 1] or close[i - 1] > upper_final[i - 1]) else upper_final[i - 1]
            lower_final[i] = lb if (lb > lower_final[i - 1] or close[i - 1] < lower_final[i - 1]) else lower_final[i - 1]
            if direction[i - 1] == 1:
                direction[i] = -1 if close[i] < lower_final[i] else 1
            else:
                direction[i] = 1 if close[i] > upper_final[i] else -1
    return direction


class SupertrendStrategy(BaseStrategy):
    def __init__(self, filtered: bool = False):
        super().__init__(
            name="Supertrend_Filtered" if filtered else "Supertrend",
            category="trend",
            source="classic",
            description="超级趋势 + ER/BBW震荡过滤" if filtered else "经典 ATR 超级趋势转向",
            default_params={"atr_n": 14, "mult": 3.0},
        )
        self.filtered = filtered

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        m0 = float(anchor.get("st_mult", 3.0)) if anchor else 3.0
        sfx = "+ER/BBW" if self.filtered else ""
        return [
            (f"mult={round(max(1.8, m0 - 0.4), 2)}(tight){sfx}", {"atr_n": 14, "mult": round(max(1.8, m0 - 0.4), 2)}),
            (f"mult={m0}(anchor){sfx}", {"atr_n": 14, "mult": m0}),
            (f"mult={round(min(4.0, m0 + 0.4), 2)}(wide){sfx}", {"atr_n": 14, "mult": round(min(4.0, m0 + 0.4), 2)}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        atr = atr_series(h, l, c, int(p["atr_n"]))
        pos = _calc_supertrend_dir(h, l, c, atr, float(p["mult"]))
        if self.filtered:
            pos = (pos * compute_er_and_bbw_gate(df)).astype(np.int8)
        return pos
