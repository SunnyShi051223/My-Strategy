"""
策略库统一注册表 (strategy package):
四大分类:
  1. trend          (趋势跟踪: 经典 + 归档高频 BBI/DKX/TRIX/MA/DMA/HULLMA/DMI)
  2. mean_reversion (震荡与均值回归: 经典 ZScore/RobustZ + 归档高频 KDJ/DPO/RSI/BOLL/WR/CCI/ROC/BIAS/ADTM/PSY)
  3. breakout       (突破与形态波动: 经典 Donchian + 归档 Turtle/OutsideBar/HCL/BarUpDn/Channel5)
  4. volume_combo   (量价与指标共振: 归档高频 BOLL_RSI/SAR_EMA120/OBV)
"""
from __future__ import annotations
from typing import Dict, List, Optional
import pandas as pd

from .base import BaseStrategy
from .trend import (
    SARStrategy, SupertrendStrategy, MACDStrategy, AMAStrategy,
    BBIStrategy, DKXStrategy, TRIXStrategy,
    MACrossStrategy, DMAStrategy, HullMAStrategy, DMIStrategy,
)
from .mean_reversion import (
    ZScoreStrategy, KDJStrategy, DPOStrategy, RSICrossStrategy, BOLLStrategy,
    WRStrategy, CCIStrategy, ROCStrategy, BIASStrategy, ADTMStrategy, PSYStrategy,
)
from .breakout import (
    DonchianStrategy, TurtleStrategy, OutsideBarStrategy,
    HCLStrategy, BarUpDnStrategy, Channel5Strategy,
)
from .volume_combo import (
    BOLLRSIStrategy, SAREMA120Strategy, OBVStrategy,
)


def build_all_strategies(include_reverse: bool = True, include_secondary: bool = True) -> List[BaseStrategy]:
    """构建策略实例列表。"""
    strats: List[BaseStrategy] = [
        # --- 1. trend ---
        SARStrategy(),
        SupertrendStrategy(filtered=False),
        SupertrendStrategy(filtered=True),
        MACDStrategy(),
        AMAStrategy(),
        BBIStrategy(reverse=False),
        DKXStrategy(reverse=False),
        TRIXStrategy(reverse=False),
        # --- 2. mean_reversion ---
        ZScoreStrategy(robust=False, fixed_hold=False),
        ZScoreStrategy(robust=False, fixed_hold=True),
        ZScoreStrategy(robust=True, fixed_hold=False),
        ZScoreStrategy(robust=True, fixed_hold=True),
        KDJStrategy(reverse=False),
        DPOStrategy(reverse=False),
        RSICrossStrategy(reverse=False),
        BOLLStrategy(reverse=False),
        # --- 3. breakout ---
        DonchianStrategy(filtered=False),
        DonchianStrategy(filtered=True),
        TurtleStrategy(reverse=False),
        OutsideBarStrategy(reverse=False),
        HCLStrategy(reverse=False),
        # --- 4. volume_combo ---
        BOLLRSIStrategy(reverse=False),
        SAREMA120Strategy(reverse=False),
        OBVStrategy(reverse=False),
    ]

    if include_secondary:
        strats.extend([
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

    if include_reverse:
        strats.extend([
            BBIStrategy(reverse=True),
            DKXStrategy(reverse=True),
            TRIXStrategy(reverse=True),
            KDJStrategy(reverse=True),
            DPOStrategy(reverse=True),
            RSICrossStrategy(reverse=True),
            BOLLStrategy(reverse=True),
            TurtleStrategy(reverse=True),
            OutsideBarStrategy(reverse=True),
            HCLStrategy(reverse=True),
            BOLLRSIStrategy(reverse=True),
            SAREMA120Strategy(reverse=True),
            OBVStrategy(reverse=True),
        ])
        if include_secondary:
            strats.extend([
                MACrossStrategy(reverse=True),
                DMAStrategy(reverse=True),
                WRStrategy(reverse=True),
                CCIStrategy(reverse=True),
                ROCStrategy(reverse=True),
                BIASStrategy(reverse=True),
                ADTMStrategy(reverse=True),
                PSYStrategy(reverse=True),
                BarUpDnStrategy(reverse=True),
                Channel5Strategy(reverse=True),
            ])

    return strats


# 实际交易经济行为标签: trend_like (顺势/动量/突破) vs mr_like (高抛低吸/均值回归/反趋势)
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
    "Donchian": "trend_like",
    "Donchian_Filtered": "trend_like",
    "Turtle": "trend_like",
    "OutsideBar": "trend_like",
    "HCL": "trend_like",
    "BarUpDn": "trend_like",
    "Channel5": "trend_like",
    "SAR_EMA120": "trend_like",
    "OBV": "trend_like",
    # 震荡指标正做中，KDJ/RSI/DPO/ROC 实为短周期动量交叉，反做为高抛低吸
    "KDJ": "trend_like",
    "RSI": "trend_like",
    "DPO": "trend_like",
    "ROC": "trend_like",
    # 突破类反做实质是趋势突破
    "BOLL_Rev": "trend_like",
    "BOLL_RSI_Rev": "trend_like",
    "WR_Rev": "trend_like",
    "CCI_Rev": "trend_like",
    "BIAS_Rev": "trend_like",
    "PSY_Rev": "trend_like",
    # 真正均值回归 / 高抛低吸 / 反趋势行为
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
    "BBI_Rev": "mr_like",
    "DKX_Rev": "mr_like",
    "TRIX_Rev": "mr_like",
    "MA_Cross_Rev": "mr_like",
    "DMA_Rev": "mr_like",
    "Turtle_Rev": "mr_like",
    "OutsideBar_Rev": "mr_like",
    "HCL_Rev": "mr_like",
    "BarUpDn_Rev": "mr_like",
    "Channel5_Rev": "mr_like",
    "SAR_EMA120_Rev": "mr_like",
    "OBV_Rev": "mr_like",
    "KDJ_Rev": "mr_like",
    "RSI_Rev": "mr_like",
    "DPO_Rev": "mr_like",
    "ROC_Rev": "mr_like",
    "ADTM_Rev": "mr_like",
}


def _assign_behaviors(strats: List[BaseStrategy]) -> List[BaseStrategy]:
    for s in strats:
        s.behavior_type = BEHAVIOR_TYPE_MAP.get(s.name, "trend_like")
    return strats


STRATEGY_REGISTRY: Dict[str, BaseStrategy] = {
    s.name: s for s in _assign_behaviors(build_all_strategies(include_reverse=True, include_secondary=True))
}


def get_core_strategies(include_reverse: bool = True) -> List[BaseStrategy]:
    """返回经典 + 归档高频核心池策略列表 (约 25~35 个)。"""
    return _assign_behaviors(build_all_strategies(include_reverse=include_reverse, include_secondary=False))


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
    "BEHAVIOR_TYPE_MAP",
    "STRATEGY_REGISTRY",
    "build_all_strategies",
    "get_core_strategies",
    "get_strategy",
    "list_strategies",
]
