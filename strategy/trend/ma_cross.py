from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, ema_series, wh8_sma_numba, state_hold_from_signals, reverse_pos


class MACrossStrategy(BaseStrategy):
    """归档(8条): 双均线交叉 MA(N1) vs MA(N2)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="MA_Cross_Rev" if reverse else "MA_Cross",
            category="trend",
            source="archive",
            description="双均线反做" if reverse else "经典双均线交叉趋势",
            default_params={"n1": 5, "n2": 10},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(5,10)(def)", {"n1": 5, "n2": 10}),
            ("(5,20)", {"n1": 5, "n2": 20}),
            ("(10,30)", {"n1": 10, "n2": 30}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        ma1 = sma_series(c, int(p["n1"]))
        ma2 = sma_series(c, int(p["n2"]))
        valid = np.isfinite(ma1) & np.isfinite(ma2)
        pos = np.where(valid & (ma1 > ma2), 1, np.where(valid & (ma1 < ma2), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos


class DMAStrategy(BaseStrategy):
    """归档(9条): DMA 平行线差 (MA(10)-MA(50) vs MA(10))。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="DMA_Rev" if reverse else "DMA",
            category="trend",
            source="archive",
            description="DMA 反做" if reverse else "DMA 平行线差趋势",
            default_params={"short": 10, "long": 50, "m": 10},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(10,50,10)(def)", dict(self.default_params)),
            ("(8,34,8)", {"short": 8, "long": 34, "m": 8}),
            ("(12,60,12)", {"short": 12, "long": 60, "m": 12}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        ddd = sma_series(c, int(p["short"])) - sma_series(c, int(p["long"]))
        ama = sma_series(ddd, int(p["m"]))
        valid = np.isfinite(ddd) & np.isfinite(ama)
        pos = np.where(valid & (ddd > ama), 1, np.where(valid & (ddd < ama), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos


class HullMAStrategy(BaseStrategy):
    """归档(5条): HULLMA 赫尔移动平均线斜率转向。"""
    def __init__(self):
        super().__init__(
            name="HULLMA",
            category="trend",
            source="archive",
            description="HULLMA 赫尔均线方向状态",
            default_params={"n1": 10, "n2": 20, "n3": 4},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(10,20,4)(def)", dict(self.default_params)),
            ("(8,16,4)", {"n1": 8, "n2": 16, "n3": 4}),
            ("(14,28,5)", {"n1": 14, "n2": 28, "n3": 5}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        raw = 2.0 * ema_series(c, int(p["n1"])) - ema_series(c, int(p["n2"]))
        hma = ema_series(raw, int(p["n3"]))
        delta = np.concatenate(([np.nan], hma[1:] - hma[:-1]))
        warm = np.arange(len(c)) >= int(p["n2"]) + 4
        lc = warm & np.isfinite(delta) & (delta > 0)
        sc = warm & np.isfinite(delta) & (delta < 0)
        return state_hold_from_signals(lc, sc)


class DMIStrategy(BaseStrategy):
    """归档: DMI 趋向指标 (PDI vs MDI 且 ADX > 阈值)。"""
    def __init__(self):
        super().__init__(
            name="DMI",
            category="trend",
            source="archive",
            description="DMI/ADX 趋势强度方向",
            default_params={"n": 14, "adx_limit": 20.0},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(14,18)", {"n": 14, "adx_limit": 18.0}),
            ("(14,20)(def)", {"n": 14, "adx_limit": 20.0}),
            ("(14,25)", {"n": 14, "adx_limit": 25.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        n = int(p["n"])
        lim = float(p["adx_limit"])
        c_prev = np.concatenate(([c[0]], c[:-1]))
        h_prev = np.concatenate(([h[0]], h[:-1]))
        l_prev = np.concatenate(([l[0]], l[:-1]))
        tr = np.maximum(h - l, np.maximum(np.abs(h - c_prev), np.abs(l - c_prev)))
        hd = h - h_prev
        ld = l_prev - l
        dmp = np.where((hd > 0) & (hd > ld), hd, 0.0)
        dmm = np.where((ld > 0) & (ld > hd), ld, 0.0)
        tr_s = pd.Series(tr).rolling(n, min_periods=n).sum().to_numpy(dtype=float)
        dmp_s = pd.Series(dmp).rolling(n, min_periods=n).sum().to_numpy(dtype=float) * 100.0
        dmm_s = pd.Series(dmm).rolling(n, min_periods=n).sum().to_numpy(dtype=float) * 100.0
        pdi = np.divide(dmp_s, tr_s, out=np.full_like(tr_s, np.nan), where=tr_s > 1e-12)
        mdi = np.divide(dmm_s, tr_s, out=np.full_like(tr_s, np.nan), where=tr_s > 1e-12)
        pm_sum = pdi + mdi
        dx = np.divide(np.abs(mdi - pdi) * 100.0, pm_sum, out=np.full_like(pm_sum, np.nan), where=(np.isfinite(pm_sum) & (pm_sum > 1e-12)))
        adx = pd.Series(dx).rolling(n, min_periods=n).mean().to_numpy(dtype=float)
        valid = np.isfinite(adx) & np.isfinite(pdi) & np.isfinite(mdi)
        pos = np.where(valid & (adx > lim) & (pdi > mdi), 1, np.where(valid & (adx > lim) & (mdi > pdi), -1, 0)).astype(np.int8)
        return pos
