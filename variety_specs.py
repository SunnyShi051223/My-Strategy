# -*- coding: utf-8 -*-
"""
全市场期货品种统一合约乘数与交易所标准手续费表 (来源: 国金期货 交易所手续费标准):
  - 支持按品种名称 ("沪金主连" / "沪金")、交易所代码 ("au" / "AU") 或主连代码 ("KQ.m@SHFE.au") 查询
  - 区分按成交额比例 ("rate", 如 万分之1 = 1e-4) 与按手固定金额 ("fixed", 如 10 元/手)
  - 区分普通开/平仓手续费与平今手续费 (含 "平今及对应开仓" 特殊调整标识)
  - 提供等效单边比例折算与逐笔精确人民币账本参数
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class VarietySpec:
    name: str
    code: str
    symbol: str
    exchange: str
    multiplier: float
    fee_type: str               # "rate" (比例, e.g. 1e-4) or "fixed" (元/手)
    open_close_fee: float       # 非平今开/平仓单边费用
    close_today_fee: float      # 平今单边费用 (当 close_today_includes_open=True 时为开+平各自标准)
    close_today_includes_open: bool = False  # 对应 "平今及对应开仓..." (如焦炭/生猪)
    notes: str = ""


def _bp(x: float) -> float:
    """将万分之 X (bps) 转换为小数比例 (e.g. 万分之1 -> 0.0001)."""
    return float(x) * 1e-4


# 全部 88 个已建档主连品种的合约乘数与国金期货交易所标准手续费
ALL_VARIETY_SPECS: Tuple[VarietySpec, ...] = (
    # ==================== 中金所 CFFEX ====================
    VarietySpec("沪深主连", "KQ.m@CFFEX.IF", "IF", "CFFEX", 300.0, "rate", _bp(0.23), _bp(2.3)),
    VarietySpec("上证主连", "KQ.m@CFFEX.IH", "IH", "CFFEX", 300.0, "rate", _bp(0.23), _bp(2.3)),
    VarietySpec("中证主连", "KQ.m@CFFEX.IC", "IC", "CFFEX", 200.0, "rate", _bp(0.23), _bp(2.3)),
    VarietySpec("IM主连", "KQ.m@CFFEX.IM", "IM", "CFFEX", 200.0, "rate", _bp(0.23), _bp(2.3)),
    VarietySpec("债二主连", "KQ.m@CFFEX.TS", "TS", "CFFEX", 20000.0, "fixed", 3.0, 0.0),
    VarietySpec("债五主连", "KQ.m@CFFEX.TF", "TF", "CFFEX", 10000.0, "fixed", 3.0, 0.0),
    VarietySpec("债十主连", "KQ.m@CFFEX.T", "T", "CFFEX", 10000.0, "fixed", 3.0, 0.0),
    VarietySpec("债三十主连", "KQ.m@CFFEX.TL", "TL", "CFFEX", 10000.0, "fixed", 3.0, 0.0),

    # ==================== 郑商所 CZCE ====================
    VarietySpec("苹果主连", "KQ.m@CZCE.AP", "AP", "CZCE", 10.0, "fixed", 5.0, 20.0),
    VarietySpec("棉花主连", "KQ.m@CZCE.CF", "CF", "CZCE", 5.0, "fixed", 4.3, 0.0),
    VarietySpec("红枣主连", "KQ.m@CZCE.CJ", "CJ", "CZCE", 5.0, "fixed", 3.0, 3.0),
    VarietySpec("棉纱主连", "KQ.m@CZCE.CY", "CY", "CZCE", 5.0, "fixed", 1.0, 0.0),
    VarietySpec("玻璃主连", "KQ.m@CZCE.FG", "FG", "CZCE", 20.0, "fixed", 6.0, 6.0),
    VarietySpec("粳稻主连", "KQ.m@CZCE.JR", "JR", "CZCE", 20.0, "fixed", 3.0, 3.0),
    VarietySpec("晚稻主连", "KQ.m@CZCE.LR", "LR", "CZCE", 20.0, "fixed", 3.0, 3.0),
    VarietySpec("甲醇主连", "KQ.m@CZCE.MA", "MA", "CZCE", 10.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("菜油主连", "KQ.m@CZCE.OI", "OI", "CZCE", 10.0, "fixed", 2.0, 2.0),
    VarietySpec("短纤主连", "KQ.m@CZCE.PF", "PF", "CZCE", 5.0, "fixed", 2.0, 0.0),
    VarietySpec("花生仁主连", "KQ.m@CZCE.PK", "PK", "CZCE", 5.0, "fixed", 4.0, 4.0),
    VarietySpec("丙烯主连", "KQ.m@CZCE.PL", "PL", "CZCE", 20.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("普麦主连", "KQ.m@CZCE.PM", "PM", "CZCE", 50.0, "fixed", 30.0, 30.0),
    VarietySpec("瓶片主连", "KQ.m@CZCE.PR", "PR", "CZCE", 15.0, "rate", _bp(0.5), 0.0),
    VarietySpec("对二甲苯主连", "KQ.m@CZCE.PX", "PX", "CZCE", 5.0, "rate", _bp(1.0), 0.0),
    VarietySpec("早稻主连", "KQ.m@CZCE.RI", "RI", "CZCE", 20.0, "fixed", 2.5, 2.5),
    VarietySpec("菜粕主连", "KQ.m@CZCE.RM", "RM", "CZCE", 10.0, "fixed", 1.5, 1.5),
    VarietySpec("菜籽主连", "KQ.m@CZCE.RS", "RS", "CZCE", 10.0, "fixed", 2.0, 2.0),
    VarietySpec("纯碱主连", "KQ.m@CZCE.SA", "SA", "CZCE", 20.0, "rate", _bp(2.0), _bp(2.0)),
    VarietySpec("硅铁主连", "KQ.m@CZCE.SF", "SF", "CZCE", 5.0, "fixed", 3.0, 0.0),
    VarietySpec("烧碱主连", "KQ.m@CZCE.SH", "SH", "CZCE", 30.0, "rate", _bp(1.0), 0.0),
    VarietySpec("锰硅主连", "KQ.m@CZCE.SM", "SM", "CZCE", 5.0, "fixed", 3.0, 0.0),
    VarietySpec("白糖主连", "KQ.m@CZCE.SR", "SR", "CZCE", 10.0, "fixed", 3.0, 0.0),
    VarietySpec("PTA主连", "KQ.m@CZCE.TA", "TA", "CZCE", 5.0, "fixed", 3.0, 0.0),
    VarietySpec("尿素主连", "KQ.m@CZCE.UR", "UR", "CZCE", 20.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("强麦主连", "KQ.m@CZCE.WH", "WH", "CZCE", 20.0, "fixed", 30.0, 30.0),
    VarietySpec("郑煤主连", "KQ.m@CZCE.ZC", "ZC", "CZCE", 100.0, "fixed", 150.0, 150.0),

    # ==================== 大商所 DCE ====================
    VarietySpec("豆一主连", "KQ.m@DCE.a", "a", "DCE", 10.0, "fixed", 2.0, 2.0),
    VarietySpec("豆二主连", "KQ.m@DCE.b", "b", "DCE", 10.0, "fixed", 1.0, 1.0),
    VarietySpec("胶板主连", "KQ.m@DCE.bb", "bb", "DCE", 500.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("纯苯主连", "KQ.m@DCE.bz", "bz", "DCE", 30.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("玉米主连", "KQ.m@DCE.c", "c", "DCE", 10.0, "fixed", 1.2, 1.2),
    VarietySpec("淀粉主连", "KQ.m@DCE.cs", "cs", "DCE", 10.0, "fixed", 1.5, 1.5),
    VarietySpec("苯乙烯主连", "KQ.m@DCE.eb", "eb", "DCE", 5.0, "fixed", 3.0, 3.0),
    VarietySpec("甘醇主连", "KQ.m@DCE.eg", "eg", "DCE", 10.0, "fixed", 3.0, 3.0),
    VarietySpec("纤板主连", "KQ.m@DCE.fb", "fb", "DCE", 10.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("铁矿主连", "KQ.m@DCE.i", "i", "DCE", 100.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("焦炭主连", "KQ.m@DCE.j", "j", "DCE", 100.0, "rate", _bp(1.0), _bp(1.4), close_today_includes_open=True, notes="平今及对应开仓万分之1.4"),
    VarietySpec("鸡蛋主连", "KQ.m@DCE.jd", "jd", "DCE", 10.0, "rate", _bp(1.5), _bp(1.5)),
    VarietySpec("焦煤主连", "KQ.m@DCE.jm", "jm", "DCE", 60.0, "rate", _bp(1.0), _bp(1.0), close_today_includes_open=True, notes="平今及对应开仓万分之1"),
    VarietySpec("聚乙烯主连", "KQ.m@DCE.l", "l", "DCE", 5.0, "fixed", 1.0, 1.0),
    VarietySpec("原木主连", "KQ.m@DCE.lg", "lg", "DCE", 90.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("生猪主连", "KQ.m@DCE.lh", "lh", "DCE", 16.0, "rate", _bp(1.0), _bp(2.0), close_today_includes_open=True, notes="平今及对应开仓万分之2"),
    VarietySpec("豆粕主连", "KQ.m@DCE.m", "m", "DCE", 10.0, "fixed", 1.5, 1.5),
    VarietySpec("棕榈主连", "KQ.m@DCE.p", "p", "DCE", 10.0, "fixed", 2.5, 2.5),
    VarietySpec("LPG主连", "KQ.m@DCE.pg", "pg", "DCE", 20.0, "fixed", 6.0, 6.0, notes="pg2606 平今及对应开仓12元/手"),
    VarietySpec("PP主连", "KQ.m@DCE.pp", "pp", "DCE", 5.0, "fixed", 1.0, 1.0),
    VarietySpec("粳米主连", "KQ.m@DCE.rr", "rr", "DCE", 10.0, "fixed", 1.0, 1.0),
    VarietySpec("PVC主连", "KQ.m@DCE.v", "v", "DCE", 5.0, "fixed", 1.0, 1.0),
    VarietySpec("豆油主连", "KQ.m@DCE.y", "y", "DCE", 10.0, "fixed", 2.5, 2.5),

    # ==================== 广期所 GFEX ====================
    VarietySpec("碳酸锂主连", "KQ.m@GFEX.lc", "lc", "GFEX", 1.0, "rate", _bp(0.8), 0.0, notes="lc已上市合约万分之3.2"),
    VarietySpec("钯主连", "KQ.m@GFEX.pd", "pd", "GFEX", 1000.0, "rate", _bp(1.0), 0.0, notes="pd2606平今万分之1"),
    VarietySpec("多晶硅主连", "KQ.m@GFEX.ps", "ps", "GFEX", 3.0, "rate", _bp(1.0), _bp(1.0), notes="ps已上市合约万分之2.5"),
    VarietySpec("铂主连", "KQ.m@GFEX.pt", "pt", "GFEX", 1000.0, "rate", _bp(1.0), 0.0, notes="pt2606平今万分之1"),
    VarietySpec("工业硅主连", "KQ.m@GFEX.si", "si", "GFEX", 5.0, "rate", _bp(1.0), 0.0),

    # ==================== 能源中心 INE ====================
    VarietySpec("国际铜主连", "KQ.m@INE.bc", "bc", "INE", 5.0, "rate", _bp(0.1), 0.0),
    VarietySpec("欧线集运主连", "KQ.m@INE.ec", "ec", "INE", 50.0, "rate", _bp(6.0), _bp(12.0)),
    VarietySpec("低硫燃料油主连", "KQ.m@INE.lu", "lu", "INE", 10.0, "rate", _bp(0.1), _bp(0.1), notes="lu2607-2608 万分之1/3; lu2609-2703 万分之0.1/0.3"),
    VarietySpec("20号胶主连", "KQ.m@INE.nr", "nr", "INE", 10.0, "rate", _bp(0.2), 0.0),
    VarietySpec("原油主连", "KQ.m@INE.sc", "sc", "INE", 1000.0, "fixed", 20.0, 0.0, notes="sc2607-2608 40/240; 其他已上市合约 20/60"),

    # ==================== 上期所 SHFE ====================
    VarietySpec("铝合金主连", "KQ.m@SHFE.ad", "ad", "SHFE", 10.0, "rate", _bp(0.5), 0.0),
    VarietySpec("沪银主连", "KQ.m@SHFE.ag", "ag", "SHFE", 15.0, "rate", _bp(0.1), _bp(0.1), notes="ag2607-2608 万分之0.5"),
    VarietySpec("沪铝主连", "KQ.m@SHFE.al", "al", "SHFE", 5.0, "fixed", 3.0, 3.0),
    VarietySpec("氧化铝主连", "KQ.m@SHFE.ao", "ao", "SHFE", 20.0, "rate", _bp(1.0), _bp(1.0)),
    VarietySpec("沪金主连", "KQ.m@SHFE.au", "au", "SHFE", 1000.0, "fixed", 10.0, 0.0, notes="au2607-2608[6/12月] 20元/手"),
    VarietySpec("丁橡胶主连", "KQ.m@SHFE.br", "br", "SHFE", 5.0, "rate", _bp(0.2), _bp(0.2)),
    VarietySpec("沥青主连", "KQ.m@SHFE.bu", "bu", "SHFE", 10.0, "rate", _bp(0.5), 0.0),
    VarietySpec("沪铜主连", "KQ.m@SHFE.cu", "cu", "SHFE", 5.0, "rate", _bp(0.5), _bp(1.0)),
    VarietySpec("燃油主连", "KQ.m@SHFE.fu", "fu", "SHFE", 10.0, "rate", _bp(0.1), 0.0, notes="fu2607-2703 万分之1/3; fu2705 万分之0.5/0"),
    VarietySpec("热卷主连", "KQ.m@SHFE.hc", "hc", "SHFE", 10.0, "rate", _bp(0.2), _bp(0.2), notes="hc2606-2608[1/5/10月] 万分之1"),
    VarietySpec("沪镍主连", "KQ.m@SHFE.ni", "ni", "SHFE", 1.0, "fixed", 3.0, 3.0),
    VarietySpec("胶版纸主连", "KQ.m@SHFE.op", "op", "SHFE", 40.0, "rate", _bp(0.5), 0.0),
    VarietySpec("沪铅主连", "KQ.m@SHFE.pb", "pb", "SHFE", 5.0, "rate", _bp(0.4), 0.0),
    VarietySpec("螺纹主连", "KQ.m@SHFE.rb", "rb", "SHFE", 10.0, "rate", _bp(0.2), _bp(0.2), notes="rb2606-2608[1/5/10月] 万分之1"),
    VarietySpec("橡胶主连", "KQ.m@SHFE.ru", "ru", "SHFE", 10.0, "fixed", 3.0, 0.0),
    VarietySpec("沪锡主连", "KQ.m@SHFE.sn", "sn", "SHFE", 1.0, "fixed", 3.0, 3.0),
    VarietySpec("纸浆主连", "KQ.m@SHFE.sp", "sp", "SHFE", 10.0, "rate", _bp(0.5), 0.0),
    VarietySpec("不锈钢主连", "KQ.m@SHFE.ss", "ss", "SHFE", 5.0, "fixed", 2.0, 0.0),
    VarietySpec("线材主连", "KQ.m@SHFE.wr", "wr", "SHFE", 10.0, "rate", _bp(0.4), 0.0),
    VarietySpec("沪锌主连", "KQ.m@SHFE.zn", "zn", "SHFE", 5.0, "fixed", 3.0, 0.0),
)

_ALIAS_MAP: Dict[str, VarietySpec] = {}
_COMMON_ALIASES: Dict[str, str] = {
    "螺纹钢": "rb",
    "螺纹钢主连": "rb",
    "沪深300": "if",
    "沪深300主连": "if",
    "沪深300指数主连": "if",
    "橡胶": "ru",
    "天胶": "ru",
    "玻璃": "fg",
    "PTA": "ta",
    "塑料": "l",
    "聚乙烯": "l",
    "胶版印刷纸": "op",
    "双胶纸": "op",
    "铸造铝合金": "ad",
    "合成橡胶": "br",
    "燃料油": "fu",
    "动力煤": "zc",
    "菜籽油": "oi",
    "菜籽粕": "rm",
    "白砂糖": "sr",
    "乙二醇": "eg",
    "液化石油气": "pg",
    "聚氯乙烯": "v",
    "聚丙烯": "pp",
    "黄金": "au",
    "白银": "ag",
    "铜": "cu",
    "铝": "al",
    "锌": "zn",
    "铅": "pb",
    "镍": "ni",
    "锡": "sn",
    "铁矿石": "i",
    "纤维板": "fb",
    "胶合板": "bb",
    "玉米淀粉": "cs",
    "棕榈油": "p",
    "花生": "pk",
    "漂针浆": "sp",
}


def _build_alias_map() -> None:
    for spec in ALL_VARIETY_SPECS:
        _ALIAS_MAP[spec.name.lower()] = spec
        if spec.name.endswith("主连"):
            _ALIAS_MAP[spec.name[:-2].lower()] = spec
        _ALIAS_MAP[spec.code.lower()] = spec
        _ALIAS_MAP[spec.symbol.lower()] = spec
    for alias, sym in _COMMON_ALIASES.items():
        if sym.lower() in _ALIAS_MAP:
            _ALIAS_MAP[alias.lower()] = _ALIAS_MAP[sym.lower()]


_build_alias_map()

VARIETY_SPECS: Dict[str, VarietySpec] = {s.name: s for s in ALL_VARIETY_SPECS}


def get_variety_spec(variety: str) -> VarietySpec:
    """按品种名('沪金主连'/'沪金')、代码('au'/'AU')或主连代码('KQ.m@SHFE.au')检索统一合约与手续费标准."""
    if not variety or not str(variety).strip():
        raise KeyError("Empty variety identifier")
    raw = str(variety).strip()
    key = raw.lower()
    if key in _ALIAS_MAP:
        return _ALIAS_MAP[key]
    if "." in key:
        tail = key.split(".")[-1]
        if tail in _ALIAS_MAP:
            return _ALIAS_MAP[tail]
    raise KeyError(f"Unknown futures variety: {variety!r}")


def list_all_varieties() -> List[VarietySpec]:
    return list(ALL_VARIETY_SPECS)


def estimate_effective_cost_per_side(
    variety: str,
    ref_price: Optional[float] = None,
    *,
    use_close_today: bool = False,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> float:
    """
    将品种标准手续费折算为等效单边比例费率 (可用于快速评估或兼容仅接收比例费率的旧函数):
      - 比例手续费品种: 直接返回 rate * fee_multiplier (+ slippage)
      - 固定元/手品种: 按 fee_rmb / (ref_price * multiplier) 折算 (+ slippage)
    """
    spec = get_variety_spec(variety)
    fee_val = spec.close_today_fee if use_close_today else spec.open_close_fee
    if spec.fee_type == "rate":
        rate = fee_val * float(fee_multiplier)
    else:
        if ref_price is None or float(ref_price) <= 0.0:
            raise ValueError(f"{spec.name} uses fixed fee ({fee_val} RMB/lot); positive ref_price is required")
        notional = float(ref_price) * spec.multiplier
        rate = (fee_val * float(fee_multiplier)) / notional
    return float(rate + float(slippage_bps) * 1e-4)


def get_ledger_fee_kwargs(
    variety: str,
    *,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> Dict[str, object]:
    """返回可直接解包传入 simulate_1lot_ledger / diagnose_python_strategy 的精确手续费参数."""
    spec = get_variety_spec(variety)
    mult = spec.multiplier
    fm = float(fee_multiplier)
    slip = float(slippage_bps) * 1e-4
    if spec.fee_type == "rate":
        return {
            "multiplier": mult,
            "cost_per_side": spec.open_close_fee * fm,
            "cost_fixed_per_side": 0.0,
            "close_today_cost_per_side": spec.close_today_fee * fm,
            "close_today_fixed_per_side": 0.0,
            "close_today_includes_open": spec.close_today_includes_open,
            "slippage_per_side": slip,
        }
    return {
        "multiplier": mult,
        "cost_per_side": 0.0,
        "cost_fixed_per_side": spec.open_close_fee * fm,
        "close_today_cost_per_side": 0.0,
        "close_today_fixed_per_side": spec.close_today_fee * fm,
        "close_today_includes_open": spec.close_today_includes_open,
        "slippage_per_side": slip,
    }


def describe_variety_fee(variety: str, ref_price: Optional[float] = None) -> dict:
    """生成用于档案 JSON 或日志的可读费用说明字典."""
    spec = get_variety_spec(variety)
    out = {
        "name": spec.name,
        "code": spec.code,
        "symbol": spec.symbol,
        "exchange": spec.exchange,
        "multiplier": spec.multiplier,
        "fee_type": spec.fee_type,
        "open_close_fee": spec.open_close_fee,
        "close_today_fee": spec.close_today_fee,
        "close_today_includes_open": spec.close_today_includes_open,
        "notes": spec.notes,
    }
    if ref_price is not None and float(ref_price) > 0:
        out["est_open_close_bps"] = round(estimate_effective_cost_per_side(spec.name, float(ref_price)) * 10000.0, 4)
        out["est_close_today_bps"] = round(
            estimate_effective_cost_per_side(spec.name, float(ref_price), use_close_today=True) * 10000.0, 4
        )
    return out
