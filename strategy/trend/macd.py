from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, ema_series


class MACDStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(
            name="MACD",
            category="trend",
            source="classic",
            description="经典 MACD 柱状图多空动量跟踪",
            default_params={"fast": 12, "slow": 26, "sig": 9},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        base_n = int(anchor.get("n_trend", 20)) if anchor else 20
        sc_base = float(np.clip(base_n / 20.0, 0.8, 1.3))
        variants = []
        for mult in [0.8 * sc_base, 1.0 * sc_base, 1.25 * sc_base]:
            f_p = int(np.clip(round(12 * mult), 8, 18))
            s_p = int(np.clip(round(26 * mult), 20, 38))
            g_p = int(np.clip(round(9 * mult), 6, 14))
            variants.append((f"({f_p},{s_p},{g_p})", {"fast": f_p, "slow": s_p, "sig": g_p}))
        # 确保默认经典 (12,26,9) 在内
        if not any(v[1] == self.default_params for v in variants):
            variants[-1] = ("(12,26,9)(def)", dict(self.default_params))
        return variants

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        dif = ema_series(c, int(p["fast"])) - ema_series(c, int(p["slow"]))
        dea = ema_series(dif, int(p["sig"]))
        hist = dif - dea
        return np.where(hist > 0, 1, np.where(hist < 0, -1, 0)).astype(np.int8)
