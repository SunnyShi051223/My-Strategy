from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy


def _adx_vec(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int) -> np.ndarray:
    c_p = np.concatenate(([c[0]], c[:-1]))
    tr = np.maximum(h - l, np.maximum(np.abs(h - c_p), np.abs(l - c_p)))
    up_m = np.diff(h, prepend=h[0])
    dn_m = np.diff(-l, prepend=-l[0])
    pdm = np.where((up_m > dn_m) & (up_m > 0), up_m, 0.0)
    mdm = np.where((dn_m > up_m) & (dn_m > 0), dn_m, 0.0)
    tr_s = pd.Series(tr).ewm(alpha=1.0 / n, adjust=False).mean()
    pdi = 100.0 * pd.Series(pdm).ewm(alpha=1.0 / n, adjust=False).mean() / tr_s.replace(0, np.nan)
    mdi = 100.0 * pd.Series(mdm).ewm(alpha=1.0 / n, adjust=False).mean() / tr_s.replace(0, np.nan)
    dx = 100.0 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1.0 / n, adjust=False).mean().to_numpy(dtype=float)


class RSIADXStrategy(BaseStrategy):
    """实盘常用 RSI+ADX 共振趋势动量策略 (覆盖燃油等实盘记录)。"""
    def __init__(self):
        super().__init__(
            name="RSI_ADX",
            category="volume_combo",
            source="archive_highfreq",
            behavior_type="trend_like",
            description="ADX 趋势强度门控 + RSI 动量方向共振",
            default_params={"rsi_n": 14, "adx_n": 14, "adx_th": 20.0, "rsi_hi": 55.0, "rsi_lo": 45.0},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(10,14,18)", {"rsi_n": 10, "adx_n": 14, "adx_th": 18.0, "rsi_hi": 55.0, "rsi_lo": 45.0}),
            ("(14,14,20)(def)", dict(self.default_params)),
            ("(14,14,25)", {"rsi_n": 14, "adx_n": 14, "adx_th": 25.0, "rsi_hi": 58.0, "rsi_lo": 42.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        diff = np.diff(c, prepend=c[0])
        up = pd.Series(np.where(diff > 0, diff, 0.0)).ewm(alpha=1.0 / int(p["rsi_n"]), adjust=False).mean().to_numpy(dtype=float)
        dn = pd.Series(np.where(diff < 0, -diff, 0.0)).ewm(alpha=1.0 / int(p["rsi_n"]), adjust=False).mean().to_numpy(dtype=float)
        rsi = 100.0 * up / np.where(up + dn > 1e-12, up + dn, np.nan)
        adx = _adx_vec(h, l, c, int(p["adx_n"]))
        gate = np.isfinite(adx) & (adx >= float(p["adx_th"])) & np.isfinite(rsi)
        pos = np.where(gate & (rsi >= float(p["rsi_hi"])), 1, np.where(gate & (rsi <= float(p["rsi_lo"])), -1, 0)).astype(np.int8)
        pos[: max(int(p["rsi_n"]), int(p["adx_n"]) * 2)] = 0
        return pos
