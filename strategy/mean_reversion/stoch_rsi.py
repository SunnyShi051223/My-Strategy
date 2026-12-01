from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, ema_series, state_hold_from_signals


def _calc_rsi_vec(c: np.ndarray, n: int) -> np.ndarray:
    diff = np.diff(c, prepend=c[0])
    up = np.where(diff > 0, diff, 0.0)
    dn = np.where(diff < 0, -diff, 0.0)
    up_s = pd.Series(up).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy(dtype=float)
    dn_s = pd.Series(dn).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy(dtype=float)
    rsi = 100.0 * up_s / np.where(up_s + dn_s > 1e-12, up_s + dn_s, np.nan)
    rsi[:n] = np.nan
    return rsi


class StochRSIStrategy(BaseStrategy):
    """经典 StochRSI 超买超卖均值回归: K上穿D且处于低位做多, 高位下穿做空。"""
    def __init__(self):
        super().__init__(
            name="StochRSI",
            category="mean_reversion",
            source="classic",
            behavior_type="mr_like",
            description="StochRSI 超买超卖区交叉反转",
            default_params={"rsi_n": 14, "stoch_n": 14, "k_smooth": 3, "low_th": 25.0, "high_th": 75.0},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(10,10,20-80)", {"rsi_n": 10, "stoch_n": 10, "k_smooth": 3, "low_th": 20.0, "high_th": 80.0}),
            ("(14,14,25-75)(def)", dict(self.default_params)),
            ("(21,14,30-70)", {"rsi_n": 21, "stoch_n": 14, "k_smooth": 3, "low_th": 30.0, "high_th": 70.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        rsi = _calc_rsi_vec(c, int(p["rsi_n"]))
        rs = pd.Series(rsi)
        sn = int(p["stoch_n"])
        lo = rs.rolling(sn, min_periods=sn).min()
        hi = rs.rolling(sn, min_periods=sn).max()
        raw = 100.0 * (rs - lo) / (hi - lo).replace(0, np.nan)
        k = raw.rolling(int(p["k_smooth"]), min_periods=1).mean().to_numpy(dtype=float)
        d = pd.Series(k).rolling(int(p["k_smooth"]), min_periods=1).mean().to_numpy(dtype=float)
        kp = np.concatenate(([np.nan], k[:-1]))
        dp = np.concatenate(([np.nan], d[:-1]))
        valid = np.isfinite(k) & np.isfinite(d) & np.isfinite(kp) & np.isfinite(dp)
        lc = valid & (k > d) & (kp <= dp) & (k < float(p["low_th"]))
        sc = valid & (k < d) & (kp >= dp) & (k > float(p["high_th"]))
        return state_hold_from_signals(lc, sc)


class VWAPRevertStrategy(BaseStrategy):
    """经典滚动 VWAP 成交量加权均价偏离回归策略。"""
    def __init__(self):
        super().__init__(
            name="VWAP_Revert",
            category="mean_reversion",
            source="classic",
            behavior_type="mr_like",
            description="滚动成交量加权均价偏离均值回归",
            default_params={"n": 20, "z_ent": 1.6},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        n0 = int(anchor.get("n_mr", 20)) if anchor else 20
        return [
            (f"({n0},1.3)", {"n": n0, "z_ent": 1.3}),
            ("(20,1.6)(def)", dict(self.default_params)),
            (f"({min(35, n0+6)},2.0)", {"n": min(35, n0 + 6), "z_ent": 2.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        tp = (df["high"].to_numpy(dtype=float) + df["low"].to_numpy(dtype=float) + df["close"].to_numpy(dtype=float)) / 3.0
        vol = np.maximum(df["volume"].to_numpy(dtype=float), 0.0)
        pv = pd.Series(tp * vol).rolling(n, min_periods=n).sum()
        vs = pd.Series(vol).rolling(n, min_periods=n).sum().replace(0, np.nan)
        vwap = (pv / vs).to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        diff = c - vwap
        sd = pd.Series(diff).rolling(n, min_periods=n).std(ddof=1).replace(0, np.nan).to_numpy(dtype=float)
        z = diff / sd
        lc = np.isfinite(z) & (z <= -float(p["z_ent"]))
        sc = np.isfinite(z) & (z >= float(p["z_ent"]))
        return state_hold_from_signals(lc, sc)
