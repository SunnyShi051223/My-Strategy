# -*- coding: utf-8 -*-
"""
基于现有 V3.1 统计画像与回测产物的 AI 品种画像流水线:
  - 不补充任何外部行情，直接读取:
      1) feature/<品种>/<1day|1h>/stat_profile.json (90+ 维统计画像)
      2) feature/experiments/V3_1_Curated/ (V3.1 WF、证据分级、Holdout 与 Top20 四大类表现)
      3) 期货88品种实盘与策略分类.md (已实盘 / 待实盘 / 待回测追踪台账)
  - 通过标准 OpenAI-compatible 接口 (base_url + api_key + model) 输出:
      - json/<品种>.json (严格校验的四大类适配与性格画像 JSON)
      - cards/<P0|P1|P2|P3>/<品种>.md (按推进优先级分目录归档的单品种可读画像卡)
      - ai_variety_portraits.csv (88 品种汇总总表)
      - ALL_VARIETIES_PORTRAIT.md (全市场汇总档案手册)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import requests

WORKDIR = Path(__file__).resolve().parent
if str(WORKDIR) not in sys.path:
    sys.path.insert(0, str(WORKDIR))

from strategy import STRATEGY_REGISTRY

DATA_DIR = WORKDIR / "data"
FEATURE_DIR = WORKDIR / "feature"
EXP_DIR = FEATURE_DIR / "experiments" / "V3_1_Curated"
PROMPT_FILE = WORKDIR / "prompts" / "variety_portrait_prompt.md"
TRACKING_MD = WORKDIR / "期货88品种实盘与策略分类.md"
OUT_ROOT = EXP_DIR / "ai_portraits"

BOOK_NAME_ALIAS: Dict[str, str] = {
    "油菜籽": "菜籽主连", "燃油": "燃油主连", "50股指": "上证主连",
    "棕榈油": "棕榈主连", "菜籽油": "菜油主连", "液化气": "LPG主连",
    "Br橡胶": "丁橡胶主连", "集运欧线": "欧线集运主连", "铁矿石": "铁矿主连",
    "十年债": "债十主连", "双胶纸": "胶版纸主连", "LU燃油": "低硫燃料油主连",
    "20号胶": "20号胶主连", "热轧卷板": "热卷主连", "天然橡胶": "橡胶主连",
    "聚乙烯": "聚乙烯主连", "聚丙烯": "PP主连", "沪深300股指": "沪深主连",
    "上证50股指": "上证主连", "中证500股指": "中证主连",
    "中证1000股指": "IM主连", "2年期国债": "债二主连",
    "5年期国债": "债五主连", "30年期国债": "债三十主连", "花生": "花生仁主连",
    "螺纹钢": "螺纹主连", "胶合板": "胶板主连", "纤维板": "纤板主连",
    "早籼稻": "早稻主连", "菜籽粕": "菜粕主连", "乙二醇": "甘醇主连",
    "锌": "沪锌主连", "铅": "沪铅主连", "镍": "沪镍主连", "锡": "沪锡主连",
}

STAT_PROFILE_KEYS: Tuple[str, ...] = (
    "n_bars", "start_time", "end_time", "zero_vol_ratio", "zero_ret_ratio",
    "jump_flag_count", "avg_volume", "avg_close_oi", "has_quality_alert",
    "ret_mean_ann", "ret_std_ann", "ret_skew", "tail_kurt_winsor",
    "hurst_rs", "hurst_dfa", "vr_5", "vr_5_p", "vr_20", "vr_20_p",
    "acf_1", "er_10_mean", "er_20_mean", "runs_z", "runs_p", "dev20_adf_p",
    "vol_yz_ann", "vol_intraday_ann", "vol_gap_ann", "overnight_var_ratio",
    "arch_lm5_p", "natr_14_med", "wick_ratio_med", "spec_ratio_med",
    "corr_ret_doi", "corr_doi_next_ret", "corr_vol_absret",
    "has_night_session", "night_cc_var_share", "night_open_gap_share",
)

CATEGORIES: Tuple[str, ...] = ("trend", "mean_reversion", "breakout", "volume_combo")


def _clean_val(v: Any, digits: int = 4) -> Any:
    if v is None:
        return None
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        f = float(v)
        if not np.isfinite(f):
            return None
        return round(f, digits)
    return str(v)


def load_system_prompt(prompt_path: Path = PROMPT_FILE) -> str:
    txt = prompt_path.read_text(encoding="utf-8")
    m = re.search(r"## System Prompt\s*\n(.*?)\n---\s*\n", txt, flags=re.S)
    schema_m = re.search(r"## 期望输出 JSON Schema\s*\n(.*)", txt, flags=re.S)
    sys_part = m.group(1).strip() if m else txt.strip()
    schema_part = schema_m.group(1).strip() if schema_m else ""
    if schema_part:
        return f"{sys_part}\n\n严格遵守以下输出 Schema：\n{schema_part}"
    return sys_part


def load_book_tracking_map(md_path: Path = TRACKING_MD, all_future_names: Optional[List[str]] = None) -> Dict[str, dict]:
    if not md_path.exists():
        return {}
    txt = md_path.read_text(encoding="utf-8")
    if "# 已实盘品种" not in txt or "# 待回测品种" not in txt:
        return {}

    sec_pending = txt.split("# 已实盘品种")[0]
    sec_live = txt.split("# 已实盘品种")[1].split("# 待回测品种")[0]
    sec_bt = txt.split("# 待回测品种")[1]

    known = set(all_future_names or [])
    result: Dict[str, dict] = {}
    for label, block in [("待实盘", sec_pending), ("已实盘", sec_live), ("待回测", sec_bt)]:
        cur_raw: Optional[str] = None
        cur_tf: Optional[str] = None
        entries: Dict[str, List[str]] = {}
        for line in block.splitlines():
            s = line.strip()
            if s.startswith("## "):
                if cur_raw is not None:
                    _assign_book_entry(result, cur_raw, label, entries, known)
                cur_raw = s[3:].strip()
                cur_tf = None
                entries = {}
            elif s.startswith("### ") and cur_raw is not None:
                cur_tf = s[4:].strip()
            elif s.startswith("- ") and cur_raw is not None:
                key_tf = cur_tf or "未分周期"
                entries.setdefault(key_tf, []).append(s[2:].strip())
        if cur_raw is not None:
            _assign_book_entry(result, cur_raw, label, entries, known)
    return result


def _assign_book_entry(
    out: Dict[str, dict], raw_name: str, status_label: str, entries: Dict[str, List[str]], known: set
) -> None:
    mapped = BOOK_NAME_ALIAS.get(raw_name)
    if mapped is None:
        cand = f"{raw_name}主连"
        if cand in known:
            mapped = cand
        else:
            hits = [k for k in known if raw_name in k]
            mapped = hits[0] if hits else cand
    out[mapped] = {
        "book_raw_name": raw_name,
        "status_category": status_label,
        "recorded_strategies": entries,
    }


def load_master_tables(exp_dir: Path = EXP_DIR) -> Dict[str, pd.DataFrame]:
    pb = pd.read_csv(exp_dir / "v31_playbook_all.csv")
    gr = pd.read_csv(exp_dir / "behavior" / "evidence_graded_playbook.csv")
    h1d = pd.read_csv(exp_dir / "holdout" / "holdout_full_market_1day.csv")
    h1h = pd.read_csv(exp_dir / "holdout" / "holdout_full_market_1h.csv")
    hold = pd.concat([h1d, h1h], ignore_index=True)
    return {"playbook": pb, "graded": gr, "holdout": hold}


def _summarize_stat_profile(sym: str, tf: str) -> dict:
    p = FEATURE_DIR / sym / tf / "stat_profile.json"
    if not p.exists():
        return {"missing": True}
    raw = json.loads(p.read_text(encoding="utf-8"))
    return {k: _clean_val(raw.get(k), 4) for k in STAT_PROFILE_KEYS if k in raw and raw.get(k) is not None}


def _summarize_categories_eval(sym: str, tf: str, exp_dir: Path) -> dict:
    ep = exp_dir / "walk_forward" / sym / tf / "all_strategies_eval.csv"
    if not ep.exists():
        return {"top20_by_category": {}, "buy_and_hold_oos": None}
    ae = pd.read_csv(ep)
    bh_sub = ae[ae["eval_mode"] == "Benchmark_BH"]
    bh_info = None
    if len(bh_sub) > 0:
        b0 = bh_sub.iloc[0]
        bh_info = {
            "sharpe": _clean_val(b0.get("sharpe"), 3),
            "calmar": _clean_val(b0.get("calmar"), 3),
            "total_pnl": _clean_val(b0.get("total_pnl"), 2),
        }

    top_sub = ae[ae["eval_mode"] == "V3Top20_OOS"].copy()
    by_cat: Dict[str, dict] = {}
    for cat in CATEGORIES:
        matches = []
        for _, r in top_sub.iterrows():
            bname = str(r.get("base_strategy", ""))
            strat = STRATEGY_REGISTRY.get(bname)
            if strat is not None and strat.category == cat:
                matches.append({
                    "strategy": str(r["strategy_name"]),
                    "dir_cn": str(r.get("dir_cn", "")),
                    "behavior": str(r.get("behavior_type", "")),
                    "sharpe": _clean_val(r.get("sharpe"), 3),
                    "calmar": _clean_val(r.get("calmar"), 3),
                    "n_trades": _clean_val(r.get("n_trades"), 0),
                    "win_rate": _clean_val(r.get("win_rate"), 3),
                    "be_bps": _clean_val(r.get("breakeven_bps_per_side"), 2),
                })
        by_cat[cat] = {
            "count_in_top20": len(matches),
            "top_examples": matches[:3],
        }
    return {"top20_by_category": by_cat, "buy_and_hold_oos": bh_info}


def build_variety_payload(
    sym: str, code: str, tables: Dict[str, pd.DataFrame], book_map: Dict[str, dict], exp_dir: Path = EXP_DIR
) -> dict:
    book_info = book_map.get(sym, {"book_raw_name": sym, "status_category": "未分类", "recorded_strategies": {}})
    pb, gr, hold = tables["playbook"], tables["graded"], tables["holdout"]

    tf_data: Dict[str, dict] = {}
    for tf in ("1day", "1h"):
        pb_r = pb[(pb["品种名称"] == sym) & (pb["timeframe"] == tf)]
        gr_r = gr[(gr["品种名称"] == sym) & (gr["timeframe"] == tf)]
        ho_r = hold[(hold["品种名称"] == sym) & (hold["timeframe"] == tf)]

        wf_summary = None
        if len(pb_r) > 0:
            r0 = pb_r.iloc[0]
            wf_fields = [
                "data_tier", "status", "test_validity", "test_dq_alert", "n_folds",
                "latest_train_direction", "primary_strategy_full", "primary_dir_cn",
                "primary_behavior", "latest_fold_strategy_full", "latest_fold_params",
                "non_cash_fold_ratio", "oos_sharpe", "oos_daily_sharpe", "oos_calmar",
                "oos_ann_ret_on_500k", "oos_max_dd_pct", "oos_hac_pval", "oos_n_trades",
                "oos_win_rate", "dev_med_close", "dev_avg_volume", "dev_be_bps",
                "dev_net_pnl_3bps", "top1_default_full", "top2_default_full", "top3_default_full",
            ]
            wf_summary = {k: _clean_val(r0.get(k), 4) for k in wf_fields if k in r0}
            if len(gr_r) > 0:
                wf_summary["evidence_grade"] = str(gr_r.iloc[0]["evidence_grade"])

        hold_summary = None
        if len(ho_r) > 0:
            h0 = ho_r.iloc[0]
            hold_fields = [
                "holdout_start_time", "holdout_end_time", "holdout_bars", "holdout_dq",
                "is_consistent_last_eq_mode", "dev_primary_strategy", "dev_last_strategy",
                "hold_last_sharpe", "hold_last_calmar", "hold_last_ann_ret_pct",
                "hold_last_max_dd_pct", "hold_last_trades", "hold_last_win_rate",
                "hold_last_be_bps", "hold_mode_sharpe", "hold_mode_calmar",
                "hold_mode_be_bps", "hold_bh_sharpe", "hold_bh_calmar",
            ]
            hold_summary = {k: _clean_val(h0.get(k), 4) for k in hold_fields if k in h0}

        tf_data[tf] = {
            "stat_profile": _summarize_stat_profile(sym, tf),
            "v31_walk_forward_and_grade": wf_summary,
            "holdout_to_2026_10_29": hold_summary,
            "v31_category_breakdown": _summarize_categories_eval(sym, tf, exp_dir),
        }

    payload = {
        "variety_name": sym,
        "main_contract": code,
        "book_tracking": book_info,
        "timeframes": tf_data,
    }
    dossier_path = exp_dir / "sop_workspace" / sym / "dev_dossier.json"
    if dossier_path.exists():
        try:
            d = json.loads(dossier_path.read_text(encoding="utf-8"))
            sop_tfs = {}
            for tf in ("1day", "1h"):
                tf_entry = d.get("timeframes", {}).get(tf)
                if not isinstance(tf_entry, dict):
                    continue
                beh_records = None
                beh_name = tf_entry.get("behavior_response_file")
                if beh_name:
                    beh_csv = dossier_path.parent / beh_name
                    if beh_csv.exists():
                        beh_records = pd.read_csv(beh_csv).to_dict(orient="records")
                rs_obj = None
                rs_name = tf_entry.get("regime_shock_file")
                if rs_name:
                    rs_json = dossier_path.parent / rs_name
                    if rs_json.exists():
                        rs_obj = json.loads(rs_json.read_text(encoding="utf-8"))
                sop_tfs[tf] = {
                    "stat_profile_dev": tf_entry.get("stat_profile_dev"),
                    "behavior_response": beh_records,
                    "top_multiscale_discoveries": tf_entry.get("top_multiscale_discoveries"),
                    "stat_learning_ceiling": tf_entry.get("stat_learning_ceiling"),
                    "regime_and_shocks": (rs_obj or {}).get("shock_and_quadrants"),
                }
            if sop_tfs:
                payload["sop_stage1_dev_dossier"] = {"timeframes": sop_tfs}
        except Exception:
            pass
    return payload


def build_user_prompt(payload: dict) -> str:
    payload_str = json.dumps(payload, ensure_ascii=False, indent=2)
    return (
        f"请根据以下单一期货品种（{payload['variety_name']} / {payload['main_contract']}）的完整量化统计画像与 V3.1 实证产物，"
        "生成严格符合 Schema 要求的纯 JSON 品种画像与四大类技术指标适配卡：\n\n"
        f"{payload_str}"
    )


def _normalize_chat_url(base_url: str) -> str:
    u = base_url.strip().rstrip("/")
    if u.endswith("/chat/completions"):
        return u
    if u.endswith("/v1"):
        return f"{u}/chat/completions"
    if "/v1/" in u:
        return f"{u}/chat/completions"
    return f"{u}/v1/chat/completions"


def _extract_json_object(raw_text: str) -> dict:
    txt = raw_text.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*\n?", "", txt)
        txt = re.sub(r"\n?```\s*$", "", txt)
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", txt, flags=re.S)
        if not m:
            raise
        return json.loads(m.group(0))


def validate_portrait_schema(obj: dict) -> dict:
    required_top = (
        "variety_name", "main_contract", "current_status_category",
        "personality_tags", "one_line_summary", "microstructure_analysis",
        "timeframe_profiles", "overall_action_advice",
    )
    for k in required_top:
        if k not in obj:
            raise ValueError(f"Missing required top-level key: {k}")

    if not isinstance(obj["personality_tags"], list) or len(obj["personality_tags"]) == 0:
        raise ValueError("personality_tags must be non-empty list")

    tfs = obj["timeframe_profiles"]
    for tf in ("1day", "1h"):
        if tf not in tfs:
            raise ValueError(f"Missing timeframe_profiles.{tf}")
        tp = tfs[tf]
        scores = tp.get("category_fit_scores")
        if not isinstance(scores, dict):
            raise ValueError(f"Missing category_fit_scores for {tf}")
        for cat in CATEGORIES:
            if cat not in scores:
                raise ValueError(f"Missing category score '{cat}' in {tf}")
            val = float(scores[cat])
            if not (0.0 <= val <= 100.0):
                raise ValueError(f"Score out of range [0, 100]: {tf}.{cat}={val}")

        for req_tf_key in (
            "data_tier_and_grade", "recommended_top_categories",
            "preferred_reverse_mode", "preferred_direction_mode",
            "rough_strategy_recommendation", "avoid_strategies",
        ):
            if req_tf_key not in tp:
                raise ValueError(f"Missing {tf}.{req_tf_key}")

    adv = obj["overall_action_advice"]
    for req_adv in ("priority_tier", "best_timeframe", "action_summary_for_book", "risk_warnings"):
        if req_adv not in adv:
            raise ValueError(f"Missing overall_action_advice.{req_adv}")
    if "evidence_audit" in obj and obj["evidence_audit"] is not None:
        ea = obj["evidence_audit"]
        if not isinstance(ea, dict):
            raise ValueError("evidence_audit must be an object")
        for req_ea in ("supporting_evidence", "contradicting_evidence", "hypothesis_confidence", "key_uncertainty_notes"):
            if req_ea not in ea:
                raise ValueError(f"Missing evidence_audit.{req_ea}")
    return obj


def call_llm_chat(
    endpoint: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.15,
    reasoning_effort: Optional[str] = None,
    timeout: int = 180,
    max_retries: int = 3,
    use_stream: bool = True,
) -> dict:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    base_body: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    last_err: Optional[Exception] = None
    use_json_mode = True
    use_temp = True
    use_effort = bool(reasoning_effort)
    for attempt in range(1, max_retries + 1):
        body = dict(base_body)
        if use_temp:
            body["temperature"] = temperature
        if use_effort and reasoning_effort:
            body["reasoning_effort"] = reasoning_effort
        if use_json_mode:
            body["response_format"] = {"type": "json_object"}
        if use_stream:
            body["stream"] = True
        try:
            resp = requests.post(endpoint, headers=headers, json=body, timeout=timeout, stream=use_stream)
            if resp.status_code == 400:
                err_txt = resp.text.lower()
                if use_json_mode and "response_format" in err_txt:
                    use_json_mode = False
                    continue
                if use_effort and "reasoning_effort" in err_txt:
                    use_effort = False
                    continue
                if use_temp and "temperature" in err_txt:
                    use_temp = False
                    continue
                raise RuntimeError(f"HTTP 400: {resp.text[:400]}")
            if resp.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
            resp.raise_for_status()
            resp.encoding = "utf-8"

            if use_stream:
                chunks: List[str] = []
                for raw_line in resp.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        if line.startswith("{"):
                            obj_full = json.loads(line)
                            c_full = obj_full.get("choices", [{}])[0].get("message", {}).get("content", "")
                            if c_full:
                                chunks.append(c_full)
                        continue
                    payload_s = line[5:].strip()
                    if payload_s == "[DONE]":
                        break
                    try:
                        ev = json.loads(payload_s)
                    except json.JSONDecodeError:
                        continue
                    delta = ev.get("choices", [{}])[0].get("delta", {})
                    if delta.get("content"):
                        chunks.append(delta["content"])
                content = "".join(chunks)
                if not content.strip():
                    raise ValueError("Empty streamed content from LLM endpoint")
            else:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]

            parsed = _extract_json_object(content)
            return validate_portrait_schema(parsed)
        except Exception as exc:
            last_err = exc
            print(f"    [retry {attempt}/{max_retries}] {type(exc).__name__}: {str(exc)[:180]}", flush=True)
            if attempt < max_retries:
                time.sleep(min(2.0 ** attempt, 8.0))
    raise RuntimeError(f"LLM API failed after {max_retries} attempts: {last_err}")


def render_variety_markdown(p: dict) -> str:
    tags = " · ".join(f"`{t}`" for t in p["personality_tags"])
    ms = p["microstructure_analysis"]
    adv = p["overall_action_advice"]
    lines = [
        f"# {p['variety_name']}（{p['main_contract']}）AI 定量画像与策略适配卡",
        "",
        f"- **台账状态**：`{p['current_status_category']}` ｜ **推进优先级**：`{adv['priority_tier']}` ｜ **优选周期**：`{adv['best_timeframe']}`",
        f"- **性格标签**：{tags}",
        f"- **一句话总结**：{p['one_line_summary']}",
        "",
        "## 一、微观统计画像归因",
        f"- **流动性与数据质量**：{ms.get('liquidity_and_quality', '')}",
        f"- **趋势持续性 vs 均值回归**：{ms.get('trend_vs_mean_reversion', '')}",
        f"- **波动、夜盘跳空与毛刺**：{ms.get('volatility_and_session', '')}",
        f"- **量仓博弈与投机度**：{ms.get('oi_and_volume_behavior', '')}",
        "",
        "## 二、分周期四大类策略适配与大致推荐",
    ]
    for tf_lbl, tf_key in [("日线 `1day`", "1day"), ("小时线 `1h`", "1h")]:
        tp = p["timeframe_profiles"][tf_key]
        sc = tp["category_fit_scores"]
        lines.extend([
            f"### {tf_lbl}（`{tp['data_tier_and_grade']}`）",
            f"- **四大类适配分 (0-100)**：`trend={sc['trend']}` ｜ `mean_reversion={sc['mean_reversion']}` ｜ `breakout={sc['breakout']}` ｜ `volume_combo={sc['volume_combo']}`",
            f"- **优先大类**：{', '.join(tp['recommended_top_categories'])} ｜ **正反向**：`{tp['preferred_reverse_mode']}` ｜ **方向模式**：`{tp['preferred_direction_mode']}`",
            f"- **大致推荐策略**：{tp['rough_strategy_recommendation']}",
            f"- **应避开类型**：{tp['avoid_strategies']}",
            "",
        ])
    lines.extend([
        "## 三、行动建议与风险提示",
        f"- **实盘台账建议**：{adv['action_summary_for_book']}",
    ])
    for rw in adv.get("risk_warnings", []):
        lines.append(f"- **风险提示**：{rw}")
    ea = p.get("evidence_audit")
    if isinstance(ea, dict):
        lines.extend([
            "",
            f"## 四、证据约束审计（假设置信度：`{ea.get('hypothesis_confidence', 'unknown')}`）",
        ])
        for item in ea.get("supporting_evidence", []):
            lines.append(f"- **支持证据**：{item}")
        for item in ea.get("contradicting_evidence", []):
            lines.append(f"- **反证 / 中性边界**：{item}")
        for item in ea.get("key_uncertainty_notes", []):
            lines.append(f"- **不确定性说明**：{item}")
    hcards = p.get("hypothesis_cards")
    if isinstance(hcards, list) and hcards:
        lines.extend(["", "## 五、可证伪市场机制假设卡（L3 行为研究待办）"])
        for hc in hcards:
            if not isinstance(hc, dict):
                continue
            lines.append(
                f"- **`{hc.get('hypothesis_id', 'H?')}`**（{hc.get('regime_condition', '')}）：{hc.get('market_behavior_basis', '')} "
                f"→ 候选：`{hc.get('candidate_expression', '')}` ｜ 证伪条件：{hc.get('falsification_rule', '')}"
            )
    return "\n".join(lines) + "\n"


def _get_priority_dir_name(priority_tier: str) -> str:
    m = re.match(r"^(P\d+)", str(priority_tier or "").strip(), flags=re.I)
    return m.group(1).upper() if m else "Other"


def _get_card_output_path(out_root: Path, sym: str, priority_tier: str) -> Path:
    return out_root / "cards" / _get_priority_dir_name(priority_tier) / f"{sym}.md"


def _save_card_by_priority(out_root: Path, sym: str, portrait: dict) -> Path:
    p_tier = portrait.get("overall_action_advice", {}).get("priority_tier", "")
    target = _get_card_output_path(out_root, sym, p_tier)
    cards_root = out_root / "cards"
    if cards_root.exists():
        root_old = cards_root / f"{sym}.md"
        if root_old.exists() and root_old != target:
            root_old.unlink(missing_ok=True)
        for sub_old in cards_root.glob(f"P*/{sym}.md"):
            if sub_old != target:
                sub_old.unlink(missing_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_variety_markdown(portrait), encoding="utf-8")
    return target


def export_consolidated_outputs(out_root: Path = OUT_ROOT) -> Tuple[Path, Path]:
    json_dir = out_root / "json"
    rows = []
    md_sections = ["# 全市场期货品种 AI 定量画像与四大类策略适配总览\n"]

    for jp in sorted(json_dir.glob("*.json")):
        p = json.loads(jp.read_text(encoding="utf-8"))
        adv = p["overall_action_advice"]
        t1d = p["timeframe_profiles"]["1day"]
        t1h = p["timeframe_profiles"]["1h"]
        s1d = t1d["category_fit_scores"]
        s1h = t1h["category_fit_scores"]
        p_dir = _get_priority_dir_name(adv["priority_tier"])
        rows.append({
            "品种名称": p["variety_name"],
            "主连代码": p["main_contract"],
            "台账分类": p["current_status_category"],
            "优先级": adv["priority_tier"],
            "卡片路径": f"cards/{p_dir}/{p['variety_name']}.md",
            "优选周期": adv["best_timeframe"],
            "性格标签": " | ".join(p["personality_tags"]),
            "一句话结论": p["one_line_summary"],
            "1d_tier_grade": t1d["data_tier_and_grade"],
            "1d_trend分": s1d["trend"], "1d_mr分": s1d["mean_reversion"],
            "1d_breakout分": s1d["breakout"], "1d_vol_combo分": s1d["volume_combo"],
            "1d_推荐大类": ",".join(t1d["recommended_top_categories"]),
            "1d_正反": t1d["preferred_reverse_mode"], "1d_方向": t1d["preferred_direction_mode"],
            "1d_大致策略": t1d["rough_strategy_recommendation"],
            "1h_tier_grade": t1h["data_tier_and_grade"],
            "1h_trend分": s1h["trend"], "1h_mr分": s1h["mean_reversion"],
            "1h_breakout分": s1h["breakout"], "1h_vol_combo分": s1h["volume_combo"],
            "1h_推荐大类": ",".join(t1h["recommended_top_categories"]),
            "1h_正反": t1h["preferred_reverse_mode"], "1h_方向": t1h["preferred_direction_mode"],
            "1h_大致策略": t1h["rough_strategy_recommendation"],
            "实盘行动建议": adv["action_summary_for_book"],
            "风险提示": " ; ".join(adv.get("risk_warnings", [])),
        })
        md_sections.append(render_variety_markdown(p))

    csv_path = out_root / "ai_variety_portraits.csv"
    pd.DataFrame(rows).to_csv(csv_path, index=False, encoding="utf-8-sig")
    md_path = out_root / "ALL_VARIETIES_PORTRAIT.md"
    md_path.write_text("\n---\n\n".join(md_sections), encoding="utf-8")
    return csv_path, md_path


def process_one(
    sym: str, code: str, tables: Dict[str, pd.DataFrame], book_map: Dict[str, dict],
    system_prompt: str, endpoint: Optional[str], api_key: Optional[str], model: str,
    out_root: Path, dry_run: bool, resume: bool, temperature: float,
    reasoning_effort: Optional[str] = None, timeout: int = 180,
) -> Tuple[str, str]:
    json_out = out_root / "json" / f"{sym}.json"
    payload_out = out_root / "payloads" / f"{sym}_payload.json"

    if resume and not dry_run and json_out.exists():
        try:
            existing = validate_portrait_schema(json.loads(json_out.read_text(encoding="utf-8")))
            card_path = _get_card_output_path(out_root, sym, existing["overall_action_advice"]["priority_tier"])
            if not card_path.exists():
                _save_card_by_priority(out_root, sym, existing)
            return sym, "SKIPPED_EXISTS"
        except Exception:
            pass

    payload = build_variety_payload(sym, code, tables, book_map, EXP_DIR)
    user_prompt = build_user_prompt(payload)
    if dry_run:
        payload_out.parent.mkdir(parents=True, exist_ok=True)
        payload_out.write_text(
            json.dumps({"system_prompt": system_prompt, "user_prompt_payload": payload}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return sym, f"DRY_RUN({len(user_prompt)} chars)"

    assert endpoint and api_key
    portrait = call_llm_chat(
        endpoint, api_key, model, system_prompt, user_prompt,
        temperature=temperature, reasoning_effort=reasoning_effort, timeout=timeout,
    )
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(portrait, ensure_ascii=False, indent=2), encoding="utf-8")
    _save_card_by_priority(out_root, sym, portrait)
    return sym, f"OK({portrait['overall_action_advice']['priority_tier']})"


def main():
    parser = argparse.ArgumentParser(description="AI 品种画像与四大类策略适配生成器")
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", ""), help="OpenAI-compatible API Base URL")
    parser.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", ""), help="API Key (默认读取环境变量 OPENAI_API_KEY)")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), help="模型名称")
    parser.add_argument("--reasoning-effort", default=os.environ.get("OPENAI_REASONING_EFFORT", None), help="推理强度 (low/medium/high)")
    parser.add_argument("--timeout", type=int, default=180, help="单请求超时秒数")
    parser.add_argument("--variety", nargs="*", default=None, help="指定单个或多个品种名称 (如: 烧碱主连 沪铜主连)")
    parser.add_argument("--limit", type=int, default=0, help="仅处理前 N 个品种 (0=全部)")
    parser.add_argument("--workers", type=int, default=4, help="并发请求线程数")
    parser.add_argument("--temperature", type=float, default=0.15, help="采样温度")
    parser.add_argument("--dry-run", action="store_true", help="仅组装并保存输入 Prompt Payload，不发起 API 调用")
    parser.add_argument("--no-resume", action="store_true", help="忽略已有 JSON 全部重新生成")
    args = parser.parse_args()

    if not args.dry_run and (not args.base_url or not args.api_key):
        raise SystemExit("缺少 API 配置: 请传入 --base-url 和 --api-key (或设置环境变量 OPENAI_BASE_URL / OPENAI_API_KEY)，或使用 --dry-run 先行检查输入。")

    endpoint = _normalize_chat_url(args.base_url) if args.base_url else None
    future_list = pd.read_csv(DATA_DIR / "future_list.csv")
    if args.variety:
        future_list = future_list[future_list["品种名称"].isin(args.variety)]
    if args.limit > 0:
        future_list = future_list.head(args.limit)

    tables = load_master_tables(EXP_DIR)
    book_map = load_book_tracking_map(TRACKING_MD, pd.read_csv(DATA_DIR / "future_list.csv")["品种名称"].tolist())
    system_prompt = load_system_prompt(PROMPT_FILE)

    items = [(r["品种名称"], r["主连代码"]) for _, r in future_list.iterrows()]
    print(f"准备处理 {len(items)} 个品种 (dry_run={args.dry_run}, model={args.model}, effort={args.reasoning_effort}, workers={args.workers})")

    t0 = time.time()
    errors = []
    if args.workers <= 1 or args.dry_run:
        for sym, code in items:
            try:
                _, status = process_one(
                    sym, code, tables, book_map, system_prompt, endpoint, args.api_key,
                    args.model, OUT_ROOT, args.dry_run, not args.no_resume, args.temperature,
                    args.reasoning_effort, args.timeout,
                )
                print(f"  {sym}: {status}", flush=True)
            except Exception as exc:
                errors.append((sym, str(exc)))
                print(f"  {sym}: ERROR -> {exc}", flush=True)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = {
                pool.submit(
                    process_one, sym, code, tables, book_map, system_prompt, endpoint,
                    args.api_key, args.model, OUT_ROOT, False, not args.no_resume, args.temperature,
                    args.reasoning_effort, args.timeout,
                ): sym
                for sym, code in items
            }
            for fut in concurrent.futures.as_completed(futs):
                sym = futs[fut]
                try:
                    _, status = fut.result()
                    print(f"  {sym}: {status}", flush=True)
                except Exception as exc:
                    errors.append((sym, str(exc)))
                    print(f"  {sym}: ERROR -> {exc}", flush=True)

    if not args.dry_run and (OUT_ROOT / "json").exists() and any((OUT_ROOT / "json").glob("*.json")):
        csv_p, md_p = export_consolidated_outputs(OUT_ROOT)
        print(f"汇总已导出 -> {csv_p} & {md_p}")
    print(f"全部完成! 耗时 {time.time() - t0:.1f}s, 成功 {len(items) - len(errors)}/{len(items)}, 失败 {len(errors)}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
