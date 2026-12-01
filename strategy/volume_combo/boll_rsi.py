from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit
from ..base import BaseStrategy, reverse_pos


@njit
def _boll_rsi_pos_numba(c: np.ndarray, top: np.ndarray, bot: np.ndarray, rsi: np.ndarray,
                        rsi_low: float, rsi_high: float) -> np.ndarray:
    n = len(c)
    pos = np.zeros(n, dtype=np.int8)
    long_state = 0
    short_state = 0
    cur = 0
    for i in range(1, n):
        if not (np.isfinite(top[i]) and np.isfinite(bot[i]) and np.isfinite(rsi[i]) and np.isfinite(rsi[i - 1])):
            continue
        if c[i] < bot[i]:
            long_state = 1
        elif c[i] >= top[i]:
            long_state = 0

        if c[i] > top[i]:
            short_state = -1
        elif c[i] <= bot[i]:
            short_state = 0

        buy_sig = (long_state == 1) and (rsi[i] < rsi_low) and (rsi[i] > rsi[i - 1])
        sell_sig = (short_state == -1) and (rsi[i] > rsi_high) and (rsi[i] < rsi[i - 1])

        if cur == 1 and c[i] >= top[i]:
            cur = 0
        elif cur == -1 and c[i] <= bot[i]:
            cur = 0

        if buy_sig and not sell_sig:
            cur = 1
        elif sell_sig and not buy_sig:
            cur = -1
        pos[i] = cur
    return pos


class BOLLRSIStrategy(BaseStrategy):
    """归档高频(11条): BOLL+RSI 共振 (布林带超涨超跌状态 + RSI拐头确认)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="BOLL_RSI_Rev" if reverse else "BOLL_RSI",
            category="volume_combo",
            source="archive_highfreq",
            description="BOLL+RSI 反做突破动量" if reverse else "BOLL+RSI 极端超买超卖反转共振",
            default_params={"n": 20, "p": 2.0, "rsi_n": 14, "rsi_low": 30.0, "rsi_high": 70.0},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(20,2.0,14,30/70)(def)", dict(self.default_params)),
            ("(20,1.8,14,35/65)", {"n": 20, "p": 1.8, "rsi_n": 14, "rsi_low": 35.0, "rsi_high": 65.0}),
            ("(26,2.0,14,30/70)", {"n": 26, "p": 2.0, "rsi_n": 14, "rsi_low": 30.0, "rsi_high": 70.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        prm = {**self.default_params, **(params or {})}
        n, k_sd, rn = int(prm["n"]), float(prm["p"]), int(prm["rsi_n"])
        cs = pd.Series(df["close"].to_numpy(dtype=float), dtype=float)
        mid = cs.rolling(n, min_periods=n).mean()
        sd = cs.rolling(n, min_periods=n).std(ddof=0)
        top = (mid + k_sd * sd).to_numpy(dtype=float)
        bot = (mid - k_sd * sd).to_numpy(dtype=float)

        dc = cs.diff()
        up = dc.clip(lower=0.0).rolling(rn, min_periods=rn).sum()
        ab = dc.abs().rolling(rn, min_periods=rn).sum().replace(0, np.nan)
        rsi = (up / ab * 100.0).to_numpy(dtype=float)

        pos = _boll_rsi_pos_numba(cs.to_numpy(dtype=float), top, bot, rsi, float(prm["rsi_low"]), float(prm["rsi_high"]))
        return reverse_pos(pos) if self.reverse else pos
