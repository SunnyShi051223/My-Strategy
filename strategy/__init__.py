"""
策略库统一注册表 (strategy package V3.0):
四大分类:
  1. trend          (趋势跟踪: SAR, Supertrend, MACD, AMA, BBI, DKX, TRIX, MA, DMA, HULLMA, DMI, GUPPYMA, AROON)
  2. mean_reversion (震荡/均值回归/网格: ZScore, RobustZ, KDJ, DPO, RSI, BOLL, WR, CCI, ROC, BIAS, ADTM, PSY, StochRSI, VWAP_Revert + ATRBandGrid, PercentStepGrid, BollingerGrid)
  3. breakout       (突破与波动: Donchian, Turtle, OutsideBar, HCL, BarUpDn, Channel5, ATR_Breakout, Keltner)
  4. volume_combo   (量价与共振: BOLL_RSI, SAR_EMA120, OBV, RSI_ADX)
所有基础策略均配有完整 _Rev 反做版本，并可在回测引擎层叠加 多空(LS) / 仅多(LongOnly) / 仅空(ShortOnly) 三种执行模式。
"""
from __future__ import annotations
from typing import Dict, List, Optional
import pandas as pd

STRATEGY_REGISTRY_VERSION = "3.1.0-curated"

# V3.1 正交精简策略池 (62 个机制互补且涵盖全部实盘/待实盘指标家族; 剔除未过滤克隆、双层 ZScore 重复与反向网格噪声)
CURATED_V31_NAMES = (
    # --- 1. trend (24) ---
    "SAR", "SAR_Rev",
    "Supertrend", "Supertrend_Rev",
    "MACD", "MACD_Rev",
    "AMA",
    "BBI", "BBI_Rev",
    "DKX", "DKX_Rev",
    "TRIX", "TRIX_Rev",
    "GUPPYMA", "GUPPYMA_Rev",
    "AROON", "AROON_Rev",
    "MA_Cross", "MA_Cross_Rev",
    "DMA", "DMA_Rev",
    "HULLMA", "HULLMA_Rev",
    "DMI",
    # --- 2. mean_reversion & single-lot grid timing (20) ---
    "ZScore_Revert", "ZScore_Fixed3",
    "KDJ", "KDJ_Rev",
    "DPO", "DPO_Rev",
    "RSI", "RSI_Rev",
    "BOLL", "BOLL_Rev",
    "StochRSI",
    "VWAP_Revert",
    "ATRBandGrid", "PercentStepGrid", "BollingerGrid",
    "WR",
    "CCI", "CCI_Rev",
    "ADTM", "ADTM_Rev",
    # --- 3. breakout (11) ---
    "Donchian_Filtered", "Donchian_Filtered_Rev",
    "Turtle", "Turtle_Rev",
    "OutsideBar", "OutsideBar_Rev",
    "HCL", "HCL_Rev",
    "ATR_Breakout", "ATR_Breakout_Rev",
    "Keltner",
    # --- 4. volume_combo (7) ---
    "BOLL_RSI", "BOLL_RSI_Rev",
    "SAR_EMA120", "SAR_EMA120_Rev",
    "RSI_ADX",
    "OBV", "OBV_Rev",
)

from .base import BaseStrategy, ReversedStrategy
from .trend import (
    SARStrategy, SupertrendStrategy, MACDStrategy, AMAStrategy,
    BBIStrategy, DKXStrategy, TRIXStrategy,
    MACrossStrategy, DMAStrategy, HullMAStrategy, DMIStrategy,
    GuppyMAStrategy, AroonStrategy,
)
from .mean_reversion import (
    ZScoreStrategy, KDJStrategy, DPOStrategy, RSICrossStrategy, BOLLStrategy,
    WRStrategy, CCIStrategy, ROCStrategy, BIASStrategy, ADTMStrategy, PSYStrategy,
    ATRBandGridStrategy, PercentStepGridStrategy, BollingerGridStrategy,
    StochRSIStrategy, VWAPRevertStrategy,
)
from .breakout import (
    DonchianStrategy, TurtleStrategy, OutsideBarStrategy,
    HCLStrategy, BarUpDnStrategy, Channel5Strategy,
    ATRBreakoutStrategy, KeltnerStrategy,
)
from .volume_combo import (
    BOLLRSIStrategy, SAREMA120Strategy, OBVStrategy, RSIADXStrategy,
)


BEHAVIOR_TYPE_MAP: Dict[str, str] = {
    "SAR": "trend_like",
    "Supertrend": "trend_like",
    "Supertrend_Filtered": "trend_like",
    "MACD": "trend_like",
    "AMA": "trend_like",
    "BBI": "trend_like",
    "DKX": "trend_like",
    "TRIX": "trend_like",
    "MA_Cross": "trend_like",
    "DMA": "trend_like",
    "HULLMA": "trend_like",
    "DMI": "trend_like",
    "GUPPYMA": "trend_like",
    "AROON": "trend_like",
    "Donchian": "trend_like",
    "Donchian_Filtered": "trend_like",
    "Turtle": "trend_like",
    "OutsideBar": "trend_like",
    "HCL": "trend_like",
    "BarUpDn": "trend_like",
    "Channel5": "trend_like",
    "ATR_Breakout": "trend_like",
    "Keltner": "trend_like",
    "SAR_EMA120": "trend_like",
    "OBV": "trend_like",
    "RSI_ADX": "trend_like",
    # 震荡交叉实质行为为顺势动量:
    "KDJ": "trend_like",
    "RSI": "trend_like",
    "DPO": "trend_like",
    "ROC": "trend_like",
    # 真正均值回归 / 网格 / 高抛低吸:
    "ZScore_Revert": "mr_like",
    "ZScore_Fixed3": "mr_like",
    "RobustZ_Revert": "mr_like",
    "RobustZ_Fixed3": "mr_like",
    "BOLL": "mr_like",
    "BOLL_RSI": "mr_like",
    "WR": "mr_like",
    "CCI": "mr_like",
    "BIAS": "mr_like",
    "ADTM": "mr_like",
    "PSY": "mr_like",
    "StochRSI": "mr_like",
    "VWAP_Revert": "mr_like",
    "ATRBandGrid": "mr_like",
    "PercentStepGrid": "mr_like",
    "BollingerGrid": "mr_like",
}


def _assign_behaviors(strats: List[BaseStrategy]) -> List[BaseStrategy]:
    for s in strats:
        if s.name in BEHAVIOR_TYPE_MAP:
            s.behavior_type = BEHAVIOR_TYPE_MAP[s.name]
        elif s.name.endswith("_Rev"):
            base_n = s.name[:-4]
            base_b = BEHAVIOR_TYPE_MAP.get(base_n, "trend_like")
            s.behavior_type = "mr_like" if base_b == "trend_like" else "trend_like"
    return strats


def build_all_strategies(include_reverse: bool = True, include_secondary: bool = True) -> List[BaseStrategy]:
    """构建策略实例列表; 所有基础策略在 include_reverse=True 时均补齐 _Rev 反做对称版本。"""
    base_core: List[BaseStrategy] = [
        # --- 1. trend ---
        SARStrategy(),
        SupertrendStrategy(filtered=False),
        SupertrendStrategy(filtered=True),
        MACDStrategy(),
        AMAStrategy(),
        BBIStrategy(reverse=False),
        DKXStrategy(reverse=False),
        TRIXStrategy(reverse=False),
        GuppyMAStrategy(),
        AroonStrategy(),
        # --- 2. mean_reversion (含网格与经典回归) ---
        ZScoreStrategy(robust=False, fixed_hold=False),
        ZScoreStrategy(robust=False, fixed_hold=True),
        ZScoreStrategy(robust=True, fixed_hold=False),
        ZScoreStrategy(robust=True, fixed_hold=True),
        KDJStrategy(reverse=False),
        DPOStrategy(reverse=False),
        RSICrossStrategy(reverse=False),
        BOLLStrategy(reverse=False),
        StochRSIStrategy(),
        VWAPRevertStrategy(),
        ATRBandGridStrategy(),
        PercentStepGridStrategy(),
        BollingerGridStrategy(),
        # --- 3. breakout ---
        DonchianStrategy(filtered=False),
        DonchianStrategy(filtered=True),
        TurtleStrategy(reverse=False),
        OutsideBarStrategy(reverse=False),
        HCLStrategy(reverse=False),
        ATRBreakoutStrategy(),
        KeltnerStrategy(),
        # --- 4. volume_combo ---
        BOLLRSIStrategy(reverse=False),
        SAREMA120Strategy(reverse=False),
        RSIADXStrategy(),
    ]

    if include_secondary:
        base_core.extend([
            OBVStrategy(reverse=False),
            MACrossStrategy(reverse=False),
            DMAStrategy(reverse=False),
            HullMAStrategy(),
            DMIStrategy(),
            WRStrategy(reverse=False),
            CCIStrategy(reverse=False),
            ROCStrategy(reverse=False),
            BIASStrategy(reverse=False),
            ADTMStrategy(reverse=False),
            PSYStrategy(reverse=False),
            BarUpDnStrategy(reverse=False),
            Channel5Strategy(reverse=False),
        ])

    _assign_behaviors(base_core)
    if not include_reverse:
        return base_core

    # 对每个基础策略统一挂载对应反做策略 (优先复用已有 reverse=True 类，其余用 ReversedStrategy)
    rev_explicit = {
        "BBI": lambda: BBIStrategy(reverse=True),
        "DKX": lambda: DKXStrategy(reverse=True),
        "TRIX": lambda: TRIXStrategy(reverse=True),
        "KDJ": lambda: KDJStrategy(reverse=True),
        "DPO": lambda: DPOStrategy(reverse=True),
        "RSI": lambda: RSICrossStrategy(reverse=True),
        "BOLL": lambda: BOLLStrategy(reverse=True),
        "Turtle": lambda: TurtleStrategy(reverse=True),
        "OutsideBar": lambda: OutsideBarStrategy(reverse=True),
        "HCL": lambda: HCLStrategy(reverse=True),
        "BOLL_RSI": lambda: BOLLRSIStrategy(reverse=True),
        "SAR_EMA120": lambda: SAREMA120Strategy(reverse=True),
        "OBV": lambda: OBVStrategy(reverse=True),
        "MA_Cross": lambda: MACrossStrategy(reverse=True),
        "DMA": lambda: DMAStrategy(reverse=True),
        "WR": lambda: WRStrategy(reverse=True),
        "CCI": lambda: CCIStrategy(reverse=True),
        "ROC": lambda: ROCStrategy(reverse=True),
        "BIAS": lambda: BIASStrategy(reverse=True),
        "ADTM": lambda: ADTMStrategy(reverse=True),
        "PSY": lambda: PSYStrategy(reverse=True),
        "BarUpDn": lambda: BarUpDnStrategy(reverse=True),
        "Channel5": lambda: Channel5Strategy(reverse=True),
    }

    revs: List[BaseStrategy] = []
    for bs in base_core:
        if bs.name in rev_explicit:
            revs.append(rev_explicit[bs.name]())
        else:
            revs.append(ReversedStrategy(bs))
    return _assign_behaviors(base_core + revs)


STRATEGY_REGISTRY: Dict[str, BaseStrategy] = {
    s.name: s for s in build_all_strategies(include_reverse=True, include_secondary=True)
}


def get_core_strategies(include_reverse: bool = True) -> List[BaseStrategy]:
    """返回经典 + 归档高频 + 网格核心池策略列表。"""
    return build_all_strategies(include_reverse=include_reverse, include_secondary=False)


def get_full_strategy_pool(include_reverse: bool = True) -> List[BaseStrategy]:
    """返回全部已注册策略 (含全部经典、归档高频、实盘补充、网格与对应 _Rev 反做版本)。"""
    return build_all_strategies(include_reverse=include_reverse, include_secondary=True)


def get_curated_strategies(include_reverse: bool = True) -> List[BaseStrategy]:
    """返回 V3.1 正交精简策略池 (62 个机制互补且涵盖全部实盘/待实盘指标家族)。"""
    res = [STRATEGY_REGISTRY[n] for n in CURATED_V31_NAMES]
    if not include_reverse:
        res = [s for s in res if not s.name.endswith("_Rev")]
    return res


def get_strategy(name: str) -> BaseStrategy:
    if name not in STRATEGY_REGISTRY:
        raise KeyError(f"未找到策略 '{name}'，可用策略: {list(STRATEGY_REGISTRY.keys())}")
    return STRATEGY_REGISTRY[name]


def list_strategies(category: Optional[str] = None, source: Optional[str] = None, behavior_type: Optional[str] = None) -> pd.DataFrame:
    rows = []
    for s in STRATEGY_REGISTRY.values():
        if category and s.category != category:
            continue
        if source and s.source != source:
            continue
        if behavior_type and s.behavior_type != behavior_type:
            continue
        rows.append({
            "name": s.name,
            "category": s.category,
            "source": s.source,
            "behavior_type": s.behavior_type,
            "default_params": s.default_params,
            "description": s.description,
        })
    return pd.DataFrame(rows)


__all__ = [
    "BaseStrategy",
    "ReversedStrategy",
    "BEHAVIOR_TYPE_MAP",
    "CURATED_V31_NAMES",
    "STRATEGY_REGISTRY",
    "STRATEGY_REGISTRY_VERSION",
    "build_all_strategies",
    "get_core_strategies",
    "get_curated_strategies",
    "get_full_strategy_pool",
    "get_strategy",
    "list_strategies",
]
