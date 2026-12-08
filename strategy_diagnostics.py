# -*- coding: utf-8 -*-
"""
确定性策略失败归因诊断引擎 (Strategy Diagnostics Engine):
  1. 逐笔 MFE / MAE / 利润回吐 / 持仓历时分析 (区分 Entry 失效 vs Exit 回吐)
  2. 极端行情依赖度 (Top-3 交易贡献占比与剔除后残差 Sharpe)
  3. 严格因果 2x2 市场状态象限归因 (High/Low Vol x High/Low ER)
  4. 多空方向 + 隔夜/日内收益分解 + 成本拖累率
  5. GATE 反事实诊断 (被过滤信号事后赚赔、延迟入场损失 vs 避免亏损)
  6. 确定性失败类型打标 (Type A~F)，供 LLM 与研究员对症单变量修正
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from research_engine import (
    INIT_CAPITAL,
    calc_bar_trade_stats,
    map_futures_trading_day,
    resolve_variety_execution_config,
    simulate_1lot_ledger,
)
from variety_specs import get_variety_spec
import sop_toolkit as st


def _strip_tz(dt_values) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(pd.to_datetime(dt_values))
    return idx.tz_localize(None) if idx.tz is not None else idx


def build_causal_regime_labels(ts_df: pd.DataFrame, timeframe: str = "1day") -> np.ndarray:
    """
    严格因果 2x2 市场状态标签 (High/Low Vol x High/Low Efficiency):
    仅使用向后滚动中位数作为阈值，杜绝任何未来函数泄漏。
    """
    n = len(ts_df)
    win = 120 if timeframe == "1day" else 360
    min_p = 40 if timeframe == "1day" else 120

    if "natr_14" in ts_df.columns:
        natr = pd.Series(ts_df["natr_14"].to_numpy(dtype=float))
    else:
        c = ts_df["close"].to_numpy(dtype=float)
        h = ts_df["high"].to_numpy(dtype=float)
        l = ts_df["low"].to_numpy(dtype=float)
        c_prev = np.concatenate(([c[0]], c[:-1]))
        tr = np.maximum(h - l, np.maximum(np.abs(h - c_prev), np.abs(l - c_prev)))
        natr = pd.Series(tr / np.maximum(c, 1e-8)).rolling(14, min_periods=5).mean()

    if "er_20" in ts_df.columns:
        er = pd.Series(ts_df["er_20"].to_numpy(dtype=float))
    else:
        cs = pd.Series(ts_df["close"].to_numpy(dtype=float))
        er = cs.diff(20).abs() / cs.diff().abs().rolling(20, min_periods=10).sum().replace(0.0, np.nan)

    vol_med = natr.rolling(win, min_periods=min_p).median().shift(1)
    er_med = er.rolling(win, min_periods=min_p).median().shift(1)

    labels = np.full(n, "Warmup", dtype=object)
    v_arr, vm_arr = natr.to_numpy(dtype=float), vol_med.to_numpy(dtype=float)
    e_arr, em_arr = er.to_numpy(dtype=float), er_med.to_numpy(dtype=float)
    ok = np.isfinite(v_arr) & np.isfinite(vm_arr) & np.isfinite(e_arr) & np.isfinite(em_arr)

    hv = v_arr >= vm_arr
    he = e_arr >= em_arr
    labels[ok & hv & he] = "HighVol_HighER"
    labels[ok & hv & (~he)] = "HighVol_LowER"
    labels[ok & (~hv) & he] = "LowVol_HighER"
    labels[ok & (~hv) & (~he)] = "LowVol_LowER"
    return labels


def _extract_runs(pos: np.ndarray, start_idx: int, end_idx: int) -> List[Tuple[int, int, int]]:
    """提取 [start_idx : end_idx-1) 窗口内连续非零同向持仓波段 (entry_bar, exit_bar, dir)."""
    runs: List[Tuple[int, int, int]] = []
    cur_d, s_b = 0, start_idx
    for t in range(start_idx, end_idx - 1):
        p = int(pos[t])
        if p != cur_d:
            if cur_d != 0:
                runs.append((s_b, t, cur_d))
            cur_d = p
            s_b = t
    if cur_d != 0:
        runs.append((s_b, end_idx - 1, cur_d))
    return runs


def _classify_failure_tags(
    overall: dict,
    mfe_mae: dict,
    tail: dict,
    regime_attr: dict,
    cost_drag: dict,
    counterfactual: Optional[dict],
) -> Tuple[List[str], str]:
    tags: List[str] = []
    notes: List[str] = []

    sr = overall.get("sharpe")
    net_pnl = float(overall.get("total_pnl", 0.0) or 0.0)
    gross_pnl = float(cost_drag.get("gross_pnl", 0.0) or 0.0)

    if gross_pnl <= 0 or (sr is not None and np.isfinite(sr) and sr < 0.05 and cost_drag.get("cost_total", 0.0) < abs(gross_pnl)):
        tags.append("Type_A_No_Alpha")
        notes.append("扣费前毛收益未建立正期望优势，优先淘汰或重设信号机制")

    if gross_pnl > 0 and cost_drag.get("cost_drag_ratio", 0.0) >= 0.45:
        tags.append("Type_E_Cost_Drag")
        notes.append(f"交易成本吞噬 {cost_drag['cost_drag_ratio']*100:.1f}% 毛收益，须降换手或放宽尺度")

    if mfe_mae.get("n_path_trades", 0) >= 1:
        cap = mfe_mae.get("median_capture_ratio")
        med_mfe = mfe_mae.get("median_mfe_bps", 0.0)
        med_mae = mfe_mae.get("median_mae_bps", 0.0)
        if med_mfe > max(med_mae * 1.4, 80.0) and cap is not None and cap < 0.35:
            tags.append("Type_C_Exit_Giveback")
            notes.append(f"盘中 MFE 中位数达 {med_mfe:.0f}bps 但利润捕获率仅 {cap*100:.1f}%，主因退出回吐")
        elif mfe_mae.get("entry_favorable_rate", 1.0) < 0.45:
            tags.append("Type_B_Entry_Lag_Or_Weak")
            notes.append(f"开仓后出现有利浮盈比例仅 {mfe_mae['entry_favorable_rate']*100:.1f}%，入场信号滞后或逆势")

    if counterfactual is not None:
        if counterfactual.get("missed_gain_pnl", 0.0) > abs(counterfactual.get("avoided_loss_pnl", 0.0)) and counterfactual.get("net_filter_value", 0.0) < 0:
            tags.append("Type_B_Counterfactual_Miss")
            notes.append(f"过滤器错过盈利 ({counterfactual['missed_gain_pnl']:.0f}) 大于避免亏损 ({abs(counterfactual['avoided_loss_pnl']):.0f})")

    low_er_pnl = (regime_attr.get("HighVol_LowER", {}).get("pnl", 0.0) or 0.0) + (regime_attr.get("LowVol_LowER", {}).get("pnl", 0.0) or 0.0)
    high_er_pnl = (regime_attr.get("HighVol_HighER", {}).get("pnl", 0.0) or 0.0) + (regime_attr.get("LowVol_HighER", {}).get("pnl", 0.0) or 0.0)
    if high_er_pnl > 0 and low_er_pnl < -0.5 * high_er_pnl:
        tags.append("Type_D_Regime_Mismatch")
        notes.append("高效率趋势象限盈利，但低效率震荡象限大幅反手回吐")

    top3_sh = tail.get("top3_share_of_total_pnl")
    if net_pnl > 0 and top3_sh is not None and top3_sh > 0.65:
        tags.append("Type_F_Tail_Dependence")
        notes.append(f"Top-3 交易贡献 {top3_sh*100:.1f}% 总盈利，高度依赖少数极端行情")

    tpy = overall.get("trades_per_year")
    mgap = overall.get("max_flat_gap_days")
    if (tpy is not None and tpy < 8.0) or (mgap is not None and mgap > 120):
        tags.append("Type_G_Sparse_Signals")
        notes.append(f"交易过于稀疏 (年均={tpy}笔, 最长空仓={mgap}天)，实盘可交易性差")

    if not tags:
        tags.append("Healthy_Pass")
        notes.append("信号路径质量、状态分布与尾部分散度整体健康")

    return tags, "；".join(notes)


def diagnose_python_strategy(
    pos: np.ndarray,
    ts_df: pd.DataFrame,
    start_idx: int,
    end_idx: int,
    ann_factor: float,
    timeframe: str = "1day",
    multiplier: Optional[float] = None,
    cost_per_side: Optional[float] = None,
    base_pos_a: Optional[np.ndarray] = None,
    *,
    variety: Optional[str] = None,
    cost_fixed_per_side: Optional[float] = None,
    close_today_cost_per_side: Optional[float] = None,
    close_today_fixed_per_side: Optional[float] = None,
    close_today_includes_open: Optional[bool] = None,
    fee_multiplier: float = 1.0,
    slippage_bps: float = 0.0,
) -> dict:
    """对 Python 单一或门控策略在指定区间执行全维度病理诊断与失败归因。"""
    dt_s = ts_df["datetime"].astype(str).to_numpy()
    o = ts_df["open"].to_numpy(dtype=float)
    h = ts_df["high"].to_numpy(dtype=float)
    l = ts_df["low"].to_numpy(dtype=float)
    c = ts_df["close"].to_numpy(dtype=float)
    nw = 5 if ann_factor < 400 else 8

    if variety is not None:
        exec_cfg = resolve_variety_execution_config(
            variety,
            multiplier=multiplier,
            cost_per_side=cost_per_side,
            cost_fixed_per_side=cost_fixed_per_side,
            close_today_cost_per_side=close_today_cost_per_side,
            close_today_fixed_per_side=close_today_fixed_per_side,
            close_today_includes_open=close_today_includes_open,
            fee_multiplier=fee_multiplier,
            slippage_per_side=slippage_bps * 1e-4,
        )
    else:
        exec_cfg = resolve_variety_execution_config(
            None,
            multiplier=1.0 if multiplier is None else multiplier,
            cost_per_side=0.0003 if cost_per_side is None else cost_per_side,
            cost_fixed_per_side=cost_fixed_per_side,
            close_today_cost_per_side=close_today_cost_per_side,
            close_today_fixed_per_side=close_today_fixed_per_side,
            close_today_includes_open=close_today_includes_open,
            fee_multiplier=fee_multiplier,
            slippage_per_side=slippage_bps * 1e-4,
        )
    eff_mult = float(exec_cfg["multiplier"])
    c_rate = float(exec_cfg["cost_per_side"])
    ledger_kw = {
        "cost_fixed_per_side": float(exec_cfg["cost_fixed_per_side"]),
        "close_today_cost_per_side": float(exec_cfg["close_today_cost_per_side"]),
        "close_today_fixed_per_side": float(exec_cfg["close_today_fixed_per_side"]),
        "close_today_includes_open": bool(exec_cfg["close_today_includes_open"]),
        "slippage_per_side": float(exec_cfg["slippage_per_side"]),
    }

    eq, tr, _ = simulate_1lot_ledger(pos, dt_s, o, c, start_idx, end_idx, ann_factor, INIT_CAPITAL, eff_mult, c_rate, 0, **ledger_kw)
    eq0, tr0, _ = simulate_1lot_ledger(pos, dt_s, o, c, start_idx, end_idx, ann_factor, INIT_CAPITAL, eff_mult, 0.0, 0)
    st_net = calc_bar_trade_stats(eq, tr, ann_factor, nw, multiplier=eff_mult)
    st_gross = calc_bar_trade_stats(eq0, tr0, ann_factor, nw, multiplier=eff_mult)

    gross_pnl = float(st_gross["total_pnl"]) if np.isfinite(st_gross["total_pnl"]) else 0.0
    net_pnl = float(st_net["total_pnl"]) if np.isfinite(st_net["total_pnl"]) else 0.0
    cost_total = gross_pnl - net_pnl

    # 1. 逐笔交易 MFE / MAE 与持仓时长
    runs = _extract_runs(pos, start_idx, end_idx)
    trade_paths = []
    for i, (sb, eb, d) in enumerate(runs):
        ep = float(o[sb + 1])
        xp = float(o[eb + 1]) if eb + 1 < len(o) else float(c[-1])
        if ep <= 0 or not np.isfinite(ep):
            continue
        hi_w = float(np.max(h[sb + 1 : eb + 1]))
        lo_w = float(np.min(l[sb + 1 : eb + 1]))
        if d > 0:
            mfe_bps = max((hi_w - ep) / ep * 10000.0, 0.0)
            mae_bps = max((ep - lo_w) / ep * 10000.0, 0.0)
        else:
            mfe_bps = max((ep - lo_w) / ep * 10000.0, 0.0)
            mae_bps = max((hi_w - ep) / ep * 10000.0, 0.0)
        tpnl = float(tr["trade_pnl"].iloc[i]) if i < len(tr) else d * eff_mult * (xp - ep)
        ret_bps = (tpnl / max(eff_mult * ep, 1e-9)) * 10000.0
        cap = (ret_bps / mfe_bps) if mfe_bps > 1e-6 else np.nan
        trade_paths.append({
            "dir": d, "hold_bars": int(eb - sb), "pnl": tpnl,
            "ret_bps": ret_bps, "mfe_bps": mfe_bps, "mae_bps": mae_bps, "capture": cap,
        })

    tp_df = pd.DataFrame(trade_paths)
    if len(tp_df) > 0:
        wins = tp_df[tp_df["pnl"] > 0]
        losses = tp_df[tp_df["pnl"] <= 0]
        caps = tp_df.loc[tp_df["capture"].notna() & (tp_df["mfe_bps"] > 20.0), "capture"]
        mfe_mae = {
            "n_path_trades": int(len(tp_df)),
            "median_mfe_bps": round(float(tp_df["mfe_bps"].median()), 1),
            "median_mae_bps": round(float(tp_df["mae_bps"].median()), 1),
            "median_capture_ratio": round(float(caps.median()), 4) if len(caps) > 0 else None,
            "entry_favorable_rate": round(float((tp_df["mfe_bps"] >= 50.0).mean()), 4),
            "win_avg_hold_bars": round(float(wins["hold_bars"].mean()), 1) if len(wins) else 0.0,
            "loss_avg_hold_bars": round(float(losses["hold_bars"].mean()), 1) if len(losses) else 0.0,
        }
        sorted_pnls = np.sort(tp_df["pnl"].to_numpy(dtype=float))[::-1]
        top3_sum = float(np.sum(sorted_pnls[:3]))
        ex_top3_sum = net_pnl - top3_sum
        tail = {
            "top3_trades_pnl": round(top3_sum, 2),
            "top3_share_of_total_pnl": round(top3_sum / net_pnl, 4) if net_pnl > 1e-9 else None,
            "ex_top3_net_pnl": round(ex_top3_sum, 2),
        }
        dir_sess = {
            "long_trades": int((tp_df["dir"] > 0).sum()),
            "long_pnl": round(float(tp_df.loc[tp_df["dir"] > 0, "pnl"].sum()), 2),
            "short_trades": int((tp_df["dir"] < 0).sum()),
            "short_pnl": round(float(tp_df.loc[tp_df["dir"] < 0, "pnl"].sum()), 2),
        }
    else:
        mfe_mae = {"n_path_trades": 0}
        tail = {"top3_trades_pnl": 0.0, "top3_share_of_total_pnl": None, "ex_top3_net_pnl": 0.0}
        dir_sess = {"long_trades": 0, "long_pnl": 0.0, "short_trades": 0, "short_pnl": 0.0}

    # 隔夜 vs 日内 PnL 拆解
    n_seg = end_idx - start_idx - 1
    ov_pnl, in_pnl = 0.0, 0.0
    if n_seg >= 2:
        t_idx = np.arange(start_idx, end_idx - 1)
        p_cur = pos[t_idx].astype(float)
        p_prev = np.concatenate(([0.0], pos[t_idx[:-1]].astype(float)))
        ov_pnl = float(np.sum(eff_mult * p_prev * (o[t_idx + 1] - c[t_idx])))
        in_pnl = float(np.sum(eff_mult * p_cur * (c[t_idx + 1] - o[t_idx + 1])))
    dir_sess["overnight_gross_pnl"] = round(ov_pnl, 2)
    dir_sess["intraday_gross_pnl"] = round(in_pnl, 2)

    # 2. 因果 2x2 市场状态象限归因
    regimes = build_causal_regime_labels(ts_df, timeframe=timeframe)
    reg_w = regimes[start_idx + 1 : end_idx] if len(eq) == (end_idx - start_idx - 1) else np.array([], dtype=object)
    regime_attr = {}
    if len(eq) > 0 and len(reg_w) == len(eq):
        bpnl = eq["bar_pnl"].to_numpy(dtype=float)
        for qlbl in ("HighVol_HighER", "HighVol_LowER", "LowVol_HighER", "LowVol_LowER"):
            m = reg_w == qlbl
            cnt = int(np.sum(m))
            if cnt >= 2:
                sub_p = bpnl[m]
                sd = float(np.std(sub_p, ddof=1))
                q_sr = float((np.mean(sub_p) / sd) * np.sqrt(ann_factor)) if sd > 1e-12 else 0.0
                regime_attr[qlbl] = {"bars": cnt, "pnl": round(float(np.sum(sub_p)), 2), "sharpe": round(q_sr, 3)}
            else:
                regime_attr[qlbl] = {"bars": cnt, "pnl": 0.0, "sharpe": None}

    # 3. GATE 反事实诊断 (若提供基石策略 pos_a)
    counterfactual = None
    if base_pos_a is not None:
        runs_a = _extract_runs(base_pos_a, start_idx, end_idx)
        eq_a, tr_a, _ = simulate_1lot_ledger(base_pos_a, dt_s, o, c, start_idx, end_idx, ann_factor, INIT_CAPITAL, eff_mult, c_rate, 0, **ledger_kw)
        st_a = calc_bar_trade_stats(eq_a, tr_a, ann_factor, nw, multiplier=eff_mult)
        passed_imm, passed_del, blocked = 0, 0, 0
        avoided_losers, missed_winners = 0, 0
        avoided_loss_pnl, missed_gain_pnl = 0.0, 0.0
        for idx_r, (sb, eb, d) in enumerate(runs_a):
            seg_ab = pos[sb:eb]
            matched = np.where(seg_ab == d)[0]
            a_pnl = float(tr_a["trade_pnl"].iloc[idx_r]) if idx_r < len(tr_a) else 0.0
            if len(matched) == 0:
                blocked += 1
                if a_pnl > 0:
                    missed_winners += 1
                    missed_gain_pnl += a_pnl
                else:
                    avoided_losers += 1
                    avoided_loss_pnl += a_pnl
            elif matched[0] == 0:
                passed_imm += 1
            else:
                passed_del += 1
        counterfactual = {
            "base_a_trades": len(runs_a),
            "passed_immediate": passed_imm,
            "passed_delayed": passed_del,
            "blocked_filtered": blocked,
            "missed_winners": missed_winners,
            "avoided_losers": avoided_losers,
            "missed_gain_pnl": round(missed_gain_pnl, 2),
            "avoided_loss_pnl": round(avoided_loss_pnl, 2),
            "net_filter_value": round(net_pnl - float(st_a["total_pnl"]), 2),
        }

    span_years = max(float(end_idx - start_idx) / max(ann_factor if ann_factor < 400 else 252.0 * (len(ts_df) / max(len(ts_df), 1)), 1.0), 0.25)
    # 更精确计算日历跨度与最长空仓间隔
    dt_idx_all = _strip_tz(ts_df["datetime"])
    cal_years = max((dt_idx_all[end_idx - 1] - dt_idx_all[start_idx]).days / 365.25, 0.25)
    max_flat_gap_days = 0
    if len(runs) >= 2:
        gaps_d = [int((dt_idx_all[runs[k + 1][0]] - dt_idx_all[runs[k][1]]).days) for k in range(len(runs) - 1)]
        max_flat_gap_days = max(gaps_d) if gaps_d else 0

    overall_out = {
        "sharpe": round(float(st_net["sharpe"]), 4) if np.isfinite(st_net["sharpe"]) else None,
        "calmar": round(float(st_net["calmar"]), 4) if np.isfinite(st_net["calmar"]) else None,
        "total_pnl": round(net_pnl, 2),
        "max_dd_pct": round(float(st_net["max_dd_pct"]) * 100.0, 2),
        "n_trades": int(st_net["n_trades"]),
        "trades_per_year": round(int(st_net["n_trades"]) / cal_years, 2),
        "max_flat_gap_days": int(max_flat_gap_days),
        "win_rate": round(float(st_net["win_rate"]), 4) if np.isfinite(st_net["win_rate"]) else None,
    }
    cost_drag = {
        "gross_pnl": round(gross_pnl, 2),
        "cost_total": round(cost_total, 2),
        "cost_drag_ratio": round(cost_total / gross_pnl, 4) if gross_pnl > 1e-9 else (1.0 if cost_total > 0 else 0.0),
    }
    tags, summary = _classify_failure_tags(overall_out, mfe_mae, tail, regime_attr, cost_drag, counterfactual)
    return {
        "mode": "python_ledger",
        "overall": overall_out,
        "trade_path_mfe_mae": mfe_mae,
        "tail_dependence": tail,
        "regime_attribution": regime_attr,
        "direction_and_session": dir_sess,
        "cost_drag": cost_drag,
        "gate_counterfactual": counterfactual,
        "failure_tags": tags,
        "diagnosis_summary": summary,
    }


def diagnose_wt8_csv(
    wt8_csv_path: Path,
    ts_daily_df: pd.DataFrame | Path,
    multiplier: Optional[float] = None,
    init_capital: float = INIT_CAPITAL,
    end_date: Optional[str] = None,
    base_wt8_csv_path: Optional[Path] = None,
    *,
    contract_ohlc: Optional[pd.DataFrame] = None,
    variety: Optional[str] = None,
) -> dict:
    """
    基于 WT8 信号明细 CSV 与主连日线 OHLCV/状态，完成透视体检：
      - 支持 `end_date` 截断，严防在开发/迭代期偷看 Holdout
      - 还原每笔真实交易的 MFE/MAE（覆盖期 >= daily_ohlc 起始日）
      - 输出 Top-3 集中度、4象限状态 MTM 归因、多空分腿贡献与 GATE 反事实对比
    """
    if multiplier is None:
        multiplier = get_variety_spec(variety).multiplier if variety is not None else 60.0
    else:
        multiplier = float(multiplier)
    daily_df = pd.read_csv(ts_daily_df) if isinstance(ts_daily_df, (str, Path)) else ts_daily_df.copy()
    daily_df["trade_date"] = _strip_tz(daily_df["datetime"]).normalize()
    daily_df = daily_df.sort_values("trade_date").drop_duplicates("trade_date", keep="last").reset_index(drop=True)
    daily_df["regime"] = build_causal_regime_labels(daily_df, timeframe="1day")

    sig_df = st._parse_wt8_signal_rows(Path(wt8_csv_path), end_date=end_date)
    if end_date is not None:
        cutoff = pd.Timestamp(end_date).tz_localize(None).normalize()
        daily_df = daily_df[daily_df["trade_date"] <= cutoff].reset_index(drop=True)

    # 逐笔重建真实开平交易及持仓窗口
    sig_df["trade_date"] = _strip_tz(map_futures_trading_day(sig_df["datetime"])) if len(sig_df) else pd.DatetimeIndex([])
    date_to_idx = {d: i for i, d in enumerate(daily_df["trade_date"])}
    min_daily = daily_df["trade_date"].min()
    h_arr = daily_df["high"].to_numpy(dtype=float)
    l_arr = daily_df["low"].to_numpy(dtype=float)
    contract_paths = {}
    if contract_ohlc is not None:
        marks = contract_ohlc.assign(trade_date=_strip_tz(contract_ohlc["datetime"]).normalize())
        contract_paths = {contract: group.set_index("trade_date").sort_index()
                          for contract, group in marks.groupby("contract")}

    trades_out = []
    cur_pos = 0
    open_ev = None
    for _, ev in sig_df.iterrows():
        new_pos = st._target_pos_after_wt8_signal(cur_pos, ev["signal"])
        if cur_pos != 0 and new_pos != cur_pos and open_ev is not None:
            rpnl = ev.get("wt8_realized_pnl", np.nan)
            net_tr = float(rpnl) - float(open_ev["fee"]) - float(ev["fee"]) if np.isfinite(rpnl) else cur_pos * multiplier * (float(ev["price"]) - float(open_ev["price"])) - float(open_ev["fee"]) - float(ev["fee"])
            ep = float(open_ev["price"])
            ed, xd = open_ev["trade_date"], ev["trade_date"]
            hold_days = max(int((xd - ed).days), 1)
            mfe_bps, mae_bps, cap = np.nan, np.nan, np.nan
            hi_w, lo_w = np.nan, np.nan
            contract_path = contract_paths.get(open_ev["contract"])
            if contract_path is not None and ed in contract_path.index and xd in contract_path.index:
                # Exclude entry/exit-day ranges whose extremes may fall outside the fill interval.
                inside = contract_path[(contract_path.index > ed) & (contract_path.index < xd)]
                hi_w = max(ep, float(ev["price"]), inside["high"].max())
                lo_w = min(ep, float(ev["price"]), inside["low"].min())
            elif contract_ohlc is None and ed >= min_daily and xd in date_to_idx and ed in date_to_idx:
                i0, i1 = date_to_idx[ed], date_to_idx[xd]
                hi_w = float(np.max(h_arr[i0 : i1 + 1]))
                lo_w = float(np.min(l_arr[i0 : i1 + 1]))
            if ep > 0 and np.isfinite(hi_w) and np.isfinite(lo_w):
                up, down = (hi_w - ep) / ep * 10000.0, (ep - lo_w) / ep * 10000.0
                mfe_bps, mae_bps = (max(up, 0.0), max(down, 0.0)) if cur_pos > 0 else (max(down, 0.0), max(up, 0.0))
                ret_bps = (net_tr / (multiplier * ep)) * 10000.0
                cap = (ret_bps / mfe_bps) if mfe_bps > 1e-6 else np.nan
            trades_out.append({
                "entry_date": ed, "exit_date": xd, "dir": cur_pos, "hold_days": hold_days,
                "contract": open_ev["contract"], "entry_time": open_ev["datetime"], "exit_time": ev["datetime"],
                "entry_price": ep, "exit_price": float(ev["price"]), "exit_signal": ev["signal"],
                "pnl": net_tr, "fee": float(open_ev["fee"]) + float(ev["fee"]),
                "mfe_bps": mfe_bps, "mae_bps": mae_bps, "capture": cap,
            })
            open_ev = None
        if new_pos != 0 and new_pos != cur_pos:
            open_ev = ev.to_dict()
        cur_pos = new_pos

    # 逐日 MTM
    mtm_res = st.reconstruct_wt8_daily_mtm(
        wt8_csv_path, daily_df, multiplier=multiplier, init_capital=init_capital, end_date=end_date,
        contract_ohlc=contract_ohlc,
    )
    mtm_df = mtm_res["mtm_df"]
    mtm_sum = st._summarize_mtm_slice(mtm_df, init_capital) if len(mtm_df) >= 2 else {}

    tr_df = pd.DataFrame(trades_out)
    if len(tr_df) > 0:
        path_ok = tr_df[tr_df["mfe_bps"].notna()]
        wins = tr_df[tr_df["pnl"] > 0]
        losses = tr_df[tr_df["pnl"] <= 0]
        caps = path_ok.loc[path_ok["capture"].notna() & (path_ok["mfe_bps"] > 20.0), "capture"]
        mfe_mae = {
            "n_total_trades": int(len(tr_df)),
            "n_path_trades": int(len(path_ok)),
            "median_mfe_bps": round(float(path_ok["mfe_bps"].median()), 1) if len(path_ok) else None,
            "median_mae_bps": round(float(path_ok["mae_bps"].median()), 1) if len(path_ok) else None,
            "median_capture_ratio": round(float(caps.median()), 4) if len(caps) else None,
            "entry_favorable_rate": round(float((path_ok["mfe_bps"] >= 50.0).mean()), 4) if len(path_ok) else None,
            "win_avg_hold_days": round(float(wins["hold_days"].mean()), 1) if len(wins) else 0.0,
            "loss_avg_hold_days": round(float(losses["hold_days"].mean()), 1) if len(losses) else 0.0,
        }
        tot_real = float(tr_df["pnl"].sum())
        top3 = float(np.sum(np.sort(tr_df["pnl"].to_numpy(dtype=float))[::-1][:3]))
        tail = {
            "top3_trades_pnl": round(top3, 2),
            "top3_share_of_total_pnl": round(top3 / tot_real, 4) if tot_real > 1e-9 else None,
            "ex_top3_net_pnl": round(tot_real - top3, 2),
        }
        dir_sum = {
            "long_trades": int((tr_df["dir"] > 0).sum()),
            "long_pnl": round(float(tr_df.loc[tr_df["dir"] > 0, "pnl"].sum()), 2),
            "short_trades": int((tr_df["dir"] < 0).sum()),
            "short_pnl": round(float(tr_df.loc[tr_df["dir"] < 0, "pnl"].sum()), 2),
        }
        fee_sum = float(sig_df["fee"].sum())
    else:
        mfe_mae, tail, dir_sum, fee_sum = {"n_total_trades": 0, "n_path_trades": 0}, {}, {}, 0.0

    # 四象限归因 (按每日 MTM 合并日线 regime)
    regime_attr = {}
    if len(mtm_df) > 0:
        m_reg = mtm_df.merge(
            daily_df.assign(trade_date_str=daily_df["trade_date"].dt.strftime("%Y-%m-%d"))[["trade_date_str", "regime"]],
            left_on="trade_date", right_on="trade_date_str", how="inner",
        )
        for qlbl in ("HighVol_HighER", "HighVol_LowER", "LowVol_HighER", "LowVol_LowER"):
            sub = m_reg[m_reg["regime"] == qlbl]["daily_mtm_pnl"].to_numpy(dtype=float)
            if len(sub) >= 2:
                sd = float(np.std(sub, ddof=1))
                q_sr = float((np.mean(sub) / sd) * np.sqrt(252.0)) if sd > 1e-12 else 0.0
                regime_attr[qlbl] = {"days": int(len(sub)), "pnl": round(float(np.sum(sub)), 2), "sharpe": round(q_sr, 3)}
            else:
                regime_attr[qlbl] = {"days": int(len(sub)), "pnl": round(float(np.sum(sub)), 2) if len(sub) else 0.0, "sharpe": None}

    # 若提供基准基石 WT8 CSV，则做 GATE 反事实比较（匹配 +-2 天同向入场）
    counterfactual = None
    if base_wt8_csv_path is not None and len(tr_df) > 0:
        base_diag = diagnose_wt8_csv(base_wt8_csv_path, daily_df, multiplier=multiplier,
                                     init_capital=init_capital, end_date=end_date, contract_ohlc=contract_ohlc, variety=variety)
        b_trades = base_diag.get("_trades_df", pd.DataFrame())
        if len(b_trades) > 0:
            passed_cnt, blocked_cnt = 0, 0
            missed_w, avoided_l = 0, 0
            missed_g, avoided_l_pnl = 0.0, 0.0
            for _, bt in b_trades.iterrows():
                matched = tr_df[(tr_df["dir"] == bt["dir"]) & ((tr_df["entry_date"] - bt["entry_date"]).abs().dt.days <= 2)]
                if len(matched) > 0:
                    passed_cnt += 1
                else:
                    blocked_cnt += 1
                    if bt["pnl"] > 0:
                        missed_w += 1
                        missed_g += float(bt["pnl"])
                    else:
                        avoided_l += 1
                        avoided_l_pnl += float(bt["pnl"])
            counterfactual = {
                "base_trades": int(len(b_trades)),
                "matched_passed": passed_cnt,
                "blocked_filtered": blocked_cnt,
                "missed_winners": missed_w,
                "avoided_losers": avoided_l,
                "missed_gain_pnl": round(missed_g, 2),
                "avoided_loss_pnl": round(avoided_l_pnl, 2),
                "net_filter_value": round(float(mtm_sum.get("net_pnl", 0.0)) - float(base_diag["overall"].get("total_pnl", 0.0)), 2),
            }

    cal_years = max((sig_df["trade_date"].max() - sig_df["trade_date"].min()).days / 365.25, 0.25) if len(sig_df) >= 2 else 1.0
    if len(mtm_df) >= 2:
        cal_years = max((pd.to_datetime(mtm_df["trade_date"].iloc[-1]) - pd.to_datetime(mtm_df["trade_date"].iloc[0])).days / 365.25, 0.25)
    max_flat_gap_days = 0
    if len(tr_df) >= 2:
        gaps_w = (tr_df["entry_date"].iloc[1:].to_numpy() - tr_df["exit_date"].iloc[:-1].to_numpy()).astype("timedelta64[D]").astype(int)
        max_flat_gap_days = int(gaps_w.max())

    overall_out = {
        "sharpe": mtm_sum.get("daily_mtm_sharpe"),
        "calmar": mtm_sum.get("daily_mtm_calmar"),
        "total_pnl": mtm_sum.get("net_pnl"),
        "max_dd_pct": mtm_sum.get("max_dd_pct"),
        "n_trades": int(len(tr_df)),
        "trades_per_year": round(len(tr_df) / cal_years, 2),
        "max_flat_gap_days": int(max_flat_gap_days),
        "win_rate": round(float((tr_df["pnl"] > 0).mean()), 4) if len(tr_df) else None,
    }
    net_real_all = float(tr_df["pnl"].sum()) if len(tr_df) else 0.0
    gross_est = net_real_all + fee_sum
    cost_drag = {
        "gross_pnl": round(gross_est, 2),
        "cost_total": round(fee_sum, 2),
        "cost_drag_ratio": round(fee_sum / gross_est, 4) if gross_est > 1e-9 else (1.0 if fee_sum > 0 else 0.0),
    }
    tags, summary = _classify_failure_tags(overall_out, mfe_mae, tail, regime_attr, cost_drag, counterfactual)
    return {
        "mode": "wt8_csv",
        "overall": overall_out,
        "trade_path_mfe_mae": mfe_mae,
        "tail_dependence": tail,
        "regime_attribution": regime_attr,
        "direction_and_session": dir_sum,
        "cost_drag": cost_drag,
        "gate_counterfactual": counterfactual,
        "failure_tags": tags,
        "diagnosis_summary": summary,
        "_trades_df": tr_df,
    }
