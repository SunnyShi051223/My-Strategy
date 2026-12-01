"""
策略库基础接口与通用无未来技术指标原语。
所有策略均严格满足：在 bar t 收盘基于 <= t 数据生成目标仓位 pos[t] ∈ {-1, 0, +1}。
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================
# 通用无未来基础序列算子 (对齐文华麦语言与标准量化口径)
# =====================================================================

def sma_series(x: np.ndarray, n: int) -> np.ndarray:
    """简单移动平均 MA(X, N)。"""
    return pd.Series(x, dtype=float).rolling(n, min_periods=n).mean().to_numpy(dtype=float)


def ema_series(x: np.ndarray, n: int) -> np.ndarray:
    """指数移动平均 EMA(X, N)。"""
    return pd.Series(x, dtype=float).ewm(span=n, adjust=False).mean().to_numpy(dtype=float)


@njit
def wh8_sma_numba(x: np.ndarray, n: int, weight: float = 1.0) -> np.ndarray:
    """文华财经麦语言 SMA(X, N, M): Y = (M*X + (N-M)*Y_prev) / N。"""
    length = len(x)
    out = np.full(length, np.nan, dtype=np.float64)
    if length == 0 or n <= 0:
        return out
    alpha = weight / float(n)
    started = False
    y = 0.0
    for i in range(length):
        v = x[i]
        if not np.isfinite(v):
            continue
        if not started:
            y = v
            started = True
        else:
            y = alpha * v + (1.0 - alpha) * y
        out[i] = y
    return out


def atr_series(high: np.ndarray, low: np.ndarray, close: np.ndarray, n: int = 14) -> np.ndarray:
    """真实波幅均值 ATR(N)。"""
    c_prev = np.concatenate(([close[0]], close[:-1]))
    tr = np.maximum(high - low, np.maximum(np.abs(high - c_prev), np.abs(low - c_prev)))
    return pd.Series(tr, dtype=float).rolling(n, min_periods=n).mean().to_numpy(dtype=float)


@njit
def rolling_pct_rank_numba(arr: np.ndarray, win: int = 120, min_p: int = 40) -> np.ndarray:
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    for i in range(n):
        if not np.isfinite(arr[i]):
            continue
        start = max(0, i - win + 1)
        cnt, le_cnt = 0, 0
        for j in range(start, i + 1):
            v = arr[j]
            if np.isfinite(v):
                cnt += 1
                if v <= arr[i]:
                    le_cnt += 1
        if cnt >= min_p:
            out[i] = le_cnt / cnt
    return out


@njit
def state_hold_from_signals(long_cond: np.ndarray, short_cond: np.ndarray) -> np.ndarray:
    """经典状态保持机：long_cond 为真切 +1，short_cond 为真切 -1，否则保持上一状态。"""
    n = len(long_cond)
    pos = np.zeros(n, dtype=np.int8)
    cur = 0
    for i in range(n):
        lc = long_cond[i]
        sc = short_cond[i]
        if lc and not sc:
            cur = 1
        elif sc and not lc:
            cur = -1
        pos[i] = cur
    return pos


def compute_er_and_bbw_gate(df: pd.DataFrame, er_thresh: float = 0.18, bbw_pct_thresh: float = 0.35) -> np.ndarray:
    """计算趋势效率/布林带宽过滤门控 (1=允许持仓, 0=死寂震荡观望)。"""
    c = df["close"].to_numpy(dtype=float)
    cs = pd.Series(c, dtype=float)
    abs_dc = cs.diff().abs()
    er20 = (cs.diff(20).abs() / abs_dc.rolling(20, min_periods=20).sum().replace(0, np.nan)).to_numpy(dtype=float)
    log_c = np.log(np.maximum(c, 1e-12))
    bb_bw = (4.0 * pd.Series(log_c).rolling(20, min_periods=20).std(ddof=1)).to_numpy(dtype=float)
    bb_pct = rolling_pct_rank_numba(bb_bw, 120, 40)
    gate = (np.where(np.isfinite(er20), er20, 0.0) >= er_thresh) | (np.where(np.isfinite(bb_pct), bb_pct, 0.0) >= bbw_pct_thresh)
    return gate.astype(np.int8)


def reverse_pos(pos: np.ndarray) -> np.ndarray:
    """反手方向取反 (+1 <-> -1, 0 保持 0)。"""
    return (-pos).astype(np.int8)


@dataclass
class BaseStrategy:
    """所有单 CSV 择时策略的统一基类。"""
    name: str
    category: str           # trend / mean_reversion / breakout / volume_combo
    source: str             # classic / archive_highfreq / archive
    behavior_type: str = "trend_like"  # 实际经济交易行为: trend_like / mr_like
    description: str = ""
    default_params: Dict = field(default_factory=dict)

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        """返回参数邻域列表 [(param_label, params_dict), ...]，供 Val 窗口稳定性择优。"""
        return [("default", dict(self.default_params))]

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        raise NotImplementedError


class ReversedStrategy(BaseStrategy):
    """通用反向封装: 严格保持参数变体一致, 对基础策略输出持仓取反 (+1 <-> -1, 0 保持 0)。"""
    def __init__(self, base: BaseStrategy):
        rev_beh = "mr_like" if base.behavior_type == "trend_like" else "trend_like"
        super().__init__(
            name=f"{base.name}_Rev",
            category=base.category,
            source=base.source,
            behavior_type=rev_beh,
            description=f"{base.description} [反做版]",
            default_params=dict(base.default_params),
        )
        self.base = base

    def get_param_variants(self, anchor: Dict | None = None) -> List[Tuple[str, Dict]]:
        return self.base.get_param_variants(anchor)

    def generate_positions(self, df: pd.DataFrame, params: Dict | None = None) -> np.ndarray:
        return reverse_pos(self.base.generate_positions(df, params))
