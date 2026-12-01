from __future__ import annotations
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from ..base import BaseStrategy, ema_series


class GuppyMAStrategy(BaseStrategy):
    """实盘常用 GUPPYMA 顾比复合均线多空排列策略 (覆盖钯/生猪等实盘记录)。"""
    def __init__(self):
        super().__init__(
            name="GUPPYMA",
            category="trend",
            source="archive_highfreq",
            behavior_type="trend_like",
            description="顾比复合均线短长组多空排列顺势",
            default_params={"mode": "mean"},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return [
            ("mean(def)", {"mode": "mean"}),
            ("strict", {"mode": "strict"}),
            ("fast_3_15_vs_30_45", {"mode": "fast"}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        c = df["close"].to_numpy(dtype=float)
        shorts = np.vstack([ema_series(c, w) for w in (3, 5, 8, 10, 12, 15)])
        longs = np.vstack([ema_series(c, w) for w in ((30, 35, 40, 45) if p["mode"] == "fast" else (30, 35, 40, 45, 50, 60))])
        if p["mode"] == "strict":
            up = np.min(shorts, axis=0) > np.max(longs, axis=0)
            dn = np.max(shorts, axis=0) < np.min(longs, axis=0)
        else:
            up = np.mean(shorts, axis=0) > np.mean(longs, axis=0)
            dn = np.mean(shorts, axis=0) < np.mean(longs, axis=0)
        pos = np.where(up, 1, np.where(dn, -1, 0)).astype(np.int8)
        pos[:60] = 0
        return pos


class AroonStrategy(BaseStrategy):
    """实盘常用 AROON 阿隆指标趋势方向策略 (覆盖瓶片反AROON等实盘记录)。"""
    def __init__(self):
        super().__init__(
            name="AROON",
            category="trend",
            source="archive_highfreq",
            behavior_type="trend_like",
            description="Aroon Up/Down 趋势动量状态",
            default_params={"n": 25, "thresh": 50.0},
        )

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        n0 = int(anchor.get("n_trend", 25)) if anchor else 25
        return [
            (f"({max(14, n0-5)},50)", {"n": max(14, n0 - 5), "thresh": 50.0}),
            ("(25,50)(def)", dict(self.default_params)),
            (f"({min(40, n0+5)},60)", {"n": min(40, n0 + 5), "thresh": 60.0}),
        ]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        p = {**self.default_params, **(params or {})}
        n = int(p["n"])
        th = float(p["thresh"])
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        m = len(h)
        pos = np.zeros(m, dtype=np.int8)
        for i in range(n, m):
            wh = h[i - n : i + 1]
            wl = l[i - n : i + 1]
            # 距离最高/最低经过的周期数 (用最后出现位置保持因果)
            idx_h = n - int(np.argmax(wh[::-1]))
            idx_l = n - int(np.argmin(wl[::-1]))
            ar_up = 100.0 * idx_h / n
            ar_dn = 100.0 * idx_l / n
            if ar_up > ar_dn and ar_up >= th:
                pos[i] = 1
            elif ar_dn > ar_up and ar_dn >= th:
                pos[i] = -1
        return pos
