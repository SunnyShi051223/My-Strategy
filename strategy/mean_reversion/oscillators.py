from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, sma_series, state_hold_from_signals, reverse_pos


class WRStrategy(BaseStrategy):
    """归档(9条): 威廉指标 WR(14) 超买超卖状态机 (<= -80 做多, >= -20 做空)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="WR_Rev" if reverse else "WR",
            category="mean_reversion",
            source="archive",
            description="WR 反做" if reverse else "WR 威廉指标超买超卖",
            default_params={"n": 14, "os_lvl": -80.0, "ob_lvl": -20.0},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(10,-80,-20)", {"n": 10, "os_lvl": -80.0, "ob_lvl": -20.0}),
            ("(14,-80,-20)(def)", dict(self.default_params)),
            ("(21,-85,-15)", {"n": 21, "os_lvl": -85.0, "ob_lvl": -15.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        hh = pd.Series(df["high"].to_numpy(dtype=float)).rolling(n, min_periods=n).max().to_numpy(dtype=float)
        ll = pd.Series(df["low"].to_numpy(dtype=float)).rolling(n, min_periods=n).min().to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        hl_diff = hh - ll
        wr = np.divide(-100.0 * (hh - c), hl_diff, out=np.full_like(c, -50.0), where=hl_diff > 1e-12)
        wr[: n - 1] = np.nan
        lc = np.isfinite(wr) & (wr <= float(p["os_lvl"]))
        sc = np.isfinite(wr) & (wr >= float(p["ob_lvl"]))
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos


class CCIStrategy(BaseStrategy):
    """归档(7条): CCI 顺势指标 (<-100 做多, >100 做空; 反做为顺势突破)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="CCI_Rev" if reverse else "CCI",
            category="mean_reversion",
            source="archive",
            description="CCI 反做突破" if reverse else "CCI 超跌超买均值回归",
            default_params={"n": 14, "thresh": 100.0},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(14,100)(def)", dict(self.default_params)),
            ("(20,100)", {"n": 20, "thresh": 100.0}),
            ("(14,120)", {"n": 14, "thresh": 120.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        th = float(p["thresh"])
        tp = pd.Series((df["high"] + df["low"] + df["close"]).to_numpy(dtype=float) / 3.0)
        ma = tp.rolling(n, min_periods=n).mean()
        md = tp.rolling(n, min_periods=n).apply(lambda x: float(np.mean(np.abs(x - np.mean(x)))), raw=True)
        cci = ((tp - ma) / (0.015 * md.replace(0, np.nan))).to_numpy(dtype=float)
        lc = np.isfinite(cci) & (cci < -th)
        sc = np.isfinite(cci) & (cci > th)
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos


class ROCStrategy(BaseStrategy):
    """归档(8条): ROC 变动率 (ROC>0 做多, <0 做空; 反做)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="ROC_Rev" if reverse else "ROC",
            category="mean_reversion",
            source="archive",
            description="ROC 反做" if reverse else "ROC 零轴动量",
            default_params={"n": 12},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(10)", {"n": 10}), ("(12)(def)", {"n": 12}), ("(20)", {"n": 20})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = pd.Series(df["close"].to_numpy(dtype=float))
        roc = ((c - c.shift(int(p["n"]))) / c.shift(int(p["n"])).replace(0, np.nan) * 100.0).to_numpy(dtype=float)
        valid = np.isfinite(roc)
        pos = np.where(valid & (roc > 0), 1, np.where(valid & (roc < 0), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos


class BIASStrategy(BaseStrategy):
    """归档(5条): BIAS 乖离率阈值状态机。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="BIAS_Rev" if reverse else "BIAS",
            category="mean_reversion",
            source="archive",
            description="BIAS 反做" if reverse else "BIAS 乖离率均值回归",
            default_params={"n": 12, "low_lvl": -3.0, "high_lvl": 3.0},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("(12,-2,2)", {"n": 12, "low_lvl": -2.0, "high_lvl": 2.0}),
            ("(12,-3,3)(def)", dict(self.default_params)),
            ("(20,-4,4)", {"n": 20, "low_lvl": -4.0, "high_lvl": 4.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        ma = sma_series(c, int(p["n"]))
        bias = np.where(np.abs(ma) > 1e-12, (c - ma) / ma * 100.0, np.nan)
        lc = np.isfinite(bias) & (bias < float(p["low_lvl"]))
        sc = np.isfinite(bias) & (bias > float(p["high_lvl"]))
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos


class ADTMStrategy(BaseStrategy):
    """归档(6条): ADTM 动态买卖气指标 (ADTM vs MA)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="ADTM_Rev" if reverse else "ADTM",
            category="mean_reversion",
            source="archive",
            description="ADTM 反做" if reverse else "ADTM 动态买卖气指标",
            default_params={"n": 23, "m": 8},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(23,8)(def)", dict(self.default_params)), ("(16,6)", {"n": 16, "m": 6}), ("(30,10)", {"n": 30, "m": 10})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        o = df["open"].to_numpy(dtype=float)
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        o_prev = np.concatenate(([o[0]], o[:-1]))
        dtm = np.where(o <= o_prev, 0.0, np.maximum(h - o, o - o_prev))
        dbm = np.where(o >= o_prev, 0.0, np.maximum(o - l, o_prev - o))
        n = int(p["n"])
        stm = pd.Series(dtm).rolling(n, min_periods=n).sum().to_numpy(dtype=float)
        sbm = pd.Series(dbm).rolling(n, min_periods=n).sum().to_numpy(dtype=float)
        adtm = np.where(stm > sbm, (stm - sbm) / np.where(stm > 1e-12, stm, np.nan),
                        np.where(stm == sbm, 0.0, (stm - sbm) / np.where(sbm > 1e-12, sbm, np.nan)))
        adtm_ma = sma_series(adtm, int(p["m"]))
        valid = np.isfinite(adtm) & np.isfinite(adtm_ma)
        pos = np.where(valid & (adtm > adtm_ma), 1, np.where(valid & (adtm < adtm_ma), -1, 0)).astype(np.int8)
        return reverse_pos(pos) if self.reverse else pos


class PSYStrategy(BaseStrategy):
    """归档(5条): PSY 心理线 (<25 做多, >75 做空; 反做)。"""
    def __init__(self, reverse: bool = False):
        super().__init__(
            name="PSY_Rev" if reverse else "PSY",
            category="mean_reversion",
            source="archive",
            description="PSY 反做" if reverse else "PSY 心理线超买超卖",
            default_params={"n": 12, "low": 25.0, "high": 75.0},
        )
        self.reverse = reverse

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [("(12,25,75)(def)", dict(self.default_params)), ("(12,30,70)", {"n": 12, "low": 30.0, "high": 70.0}), ("(20,25,75)", {"n": 20, "low": 25.0, "high": 75.0})]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        up = np.concatenate(([0.0], (c[1:] > c[:-1]).astype(float)))
        n = int(p["n"])
        psy = pd.Series(up).rolling(n, min_periods=n).sum().to_numpy(dtype=float) / n * 100.0
        lc = np.isfinite(psy) & (psy < float(p["low"]))
        sc = np.isfinite(psy) & (psy > float(p["high"]))
        pos = state_hold_from_signals(lc, sc)
        return reverse_pos(pos) if self.reverse else pos
