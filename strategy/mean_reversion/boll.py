from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, state_hold_from_signals, reverse_pos


class BOLLStrategy(BaseStrategy):
    """归档高频(12条): 布林带状态机 (下穿下轨做多/上穿上轨做空，反做即为布林带突破)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="BOLL_Rev" if reverse else "BOLL",
            category="mean_reversion",
            source="archive_highfreq",
            description="布林带突破反做趋势 (突破上轨做多)" if reverse else "布林带状态均值回归 (下穿下轨做多)",
            default_params={"n": 20, "p": 2.0},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(20,1.5)", {"n": 20, "p": 1.5}),
            ("(20,2.0)(def)", dict(self.default_params)),
            ("(26,2.0)", {"n": 26, "p": 2.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        prm = {**self.default_params, **(params or {})}
        n, k_sd = int(prm["n"]), float(prm["p"])
        cs = pd.Series(df["close"].to_numpy(dtype=float), dtype=float)
        mid = cs.rolling(n, min_periods=n).mean()
        sd = cs.rolling(n, min_periods=n).std(ddof=0)  # 文华 STD 使用总体/样本差异极小，此处用 ddof=0 对齐
        top = (mid + k_sd * sd).to_numpy(dtype=float)
        bot = (mid - k_sd * sd).to_numpy(dtype=float)
        c = cs.to_numpy(dtype=float)
        c_prev = np.concatenate(([np.nan], c[:-1]))
        t_prev = np.concatenate(([np.nan], top[:-1]))
        b_prev = np.concatenate(([np.nan], bot[:-1]))
        lc = np.isfinite(bot) & np.isfinite(b_prev) & (c < bot) & (c_prev >= b_prev)
        sc = np.isfinite(top) & np.isfinite(t_prev) & (c > top) & (c_prev <= t_prev)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos
