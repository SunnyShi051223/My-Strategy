# -*- coding: utf-8 -*-
"""SOP 防泄漏与验证工具箱自动化单测。"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import research_engine as re_eng
import sop_toolkit as st
import llm_variety_profiler as lvp


def test_dev_stage1_dossier_holdout_isolation():
    """破坏 Holdout 区间数据后，Dev-only 画像与行为事件响应必须完全不变。"""
    sym = "烧碱主连"
    orig_df = pd.read_csv(ROOT / "feature" / sym / "1day" / "ts_features.csv")
    split = re_eng.compute_dev_holdout_split(len(orig_df), "1day", allow_short_history=True)
    assert split["sufficient"]
    dev_end = int(split["dev_end"])
    holdout_start = int(split["holdout_start"])

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        feat_orig = tmp_path / "feat_orig" / sym / "1day"
        feat_corrupt = tmp_path / "feat_corrupt" / sym / "1day"
        feat_orig.mkdir(parents=True)
        feat_corrupt.mkdir(parents=True)

        orig_df.to_csv(feat_orig / "ts_features.csv", index=False)
        corrupt_df = orig_df.copy()
        for col in ("open", "high", "low", "close"):
            corrupt_df.loc[holdout_start:, col] = corrupt_df.loc[holdout_start:, col] * 5.0
        corrupt_df.to_csv(feat_corrupt / "ts_features.csv", index=False)

        out_a = tmp_path / "out_a"
        out_b = tmp_path / "out_b"
        dos_a = st.build_dev_stage1_dossier(sym, feature_dir=tmp_path / "feat_orig", out_root=out_a)
        dos_b = st.build_dev_stage1_dossier(sym, feature_dir=tmp_path / "feat_corrupt", out_root=out_b)

        p_a = dos_a["timeframes"]["1day"]["stat_profile_dev"]
        p_b = dos_b["timeframes"]["1day"]["stat_profile_dev"]
        assert p_a["dev_bars"] == dev_end
        assert p_a["as_of_date"] == p_b["as_of_date"]
        assert p_a["hurst_dfa_dev"] == p_b["hurst_dfa_dev"]
        assert p_a["vr_5_dev"] == p_b["vr_5_dev"]
        assert p_a["ret_mean_ann_dev"] == p_b["ret_mean_ann_dev"]

        beh_a = (out_a / sym / "behavior_response_1day.csv").read_text(encoding="utf-8-sig")
        beh_b = (out_b / sym / "behavior_response_1day.csv").read_text(encoding="utf-8-sig")
        assert beh_a == beh_b, "Holdout corruption leaked into Dev behavior response"


def test_gate_modes_and_exposure_control():
    """验证 4 种 GATE 组合语义无未来函数，以及同暴露/随机对照拆解输出。"""
    n = 160
    dates = pd.date_range("2024-01-01", periods=n, freq="B").strftime("%Y-%m-%d")
    close = 100.0 + np.cumsum(np.full(n, 0.25) + np.sin(np.arange(n) / 5.0) * 0.1)
    open_px = close - 0.1
    df = pd.DataFrame({"datetime": dates, "open": open_px, "close": close})

    pos_a = np.zeros(n, dtype=np.int8)
    pos_a[10:60] = 1
    pos_a[70:120] = -1
    pos_a[130:155] = 1
    cond_l = np.zeros(n, dtype=bool)
    cond_l[20:45] = True
    cond_l[130:150] = True
    cond_s = np.zeros(n, dtype=bool)
    cond_s[85:115] = True

    p_state = st.apply_gate_structure(pos_a, cond_l, cond_s, mode="state_gate")
    p_event = st.apply_gate_structure(pos_a, cond_l, cond_s, mode="event_gate")
    p_hard = st.apply_gate_structure(pos_a, cond_l, cond_s, mode="hard_and")
    p_latch = st.apply_gate_structure(pos_a, cond_l, cond_s, mode="dual_latch")

    assert p_state[15] == 0 and p_state[20] == 1 and p_state[50] == 1 and p_state[60] == 0
    assert p_event[20] == 0 and p_event[130] == 1
    assert p_hard[50] == 0 and p_hard[25] == 1
    assert p_latch[65] == 1 and p_latch[85] == -1 and p_latch[125] == -1

    res = st.evaluate_gate_with_exposure_control(
        pos_a, cond_l, df, start_idx=5, end_idx=n - 1, ann_factor=252.0,
        cond_short_b=cond_s, gate_mode="state_gate", n_rand=10, seed=7,
    )
    assert "exposure_matched_hold_sharpe" in res["benchmarks"]
    assert "timing_alpha_pnl_vs_exp_hold" in res["benchmarks"]
    assert res["random_gate_control"]["n_rand"] == 10
    assert res["gate_diagnostics"]["bars_held_after_a_flip"] >= 0


def test_wt8_daily_mtm_reconstruction_gbk_and_rollover():
    """验证 GBK + `手数(平,开)` 逗号错位 + `全清` 移仓行与持仓浮亏逐日盯市还原。"""
    daily_df = pd.DataFrame({
        "datetime": ["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05", "2024-01-08"],
        "close": [102.0, 90.0, 105.0, 110.0, 112.0],
    })
    # WT8 典型带千分/内置逗号的手数(平,开)格式（未加引号 -> 多出一列）
    csv_lines = [
        "交易时间,合约,信号,成交价,手数(平,开),手续费",
        "2024-01-02 09:05:00,cu2403,买开,100.0,0,1,2.0",
        "2024-01-04 14:55:00,cu2403,全清,105.0,1,0,2.0",
        "2024-01-05 09:05:00,cu2405,卖开,110.0,0,1,2.0",
        "2024-01-08 14:55:00,cu2405,反手买开,112.0,1,1,4.0",
    ]
    with tempfile.TemporaryDirectory() as tmp:
        wt8_path = Path(tmp) / "wt8_signals.csv"
        wt8_path.write_bytes("\n".join(csv_lines).encode("gb18030"))
        res = st.reconstruct_wt8_daily_mtm(wt8_path, daily_df, multiplier=10.0, init_capital=100_000.0)

    mtm = res["mtm_df"]
    assert len(mtm) == 5
    # Day 2 (2024-01-03) close=90 vs entry=100, mult=10, fee=-2 -> unrealized=-100 -> equity=99898
    assert abs(float(mtm.loc[1, "unrealized_pnl"]) - (-100.0)) < 1e-6
    assert float(res["summary"]["max_dd_rmb"]) >= 120.0
    # Day 5 flipped from short (-1 @110) to long (+1 @112) at close=112 -> eod_pos==1
    assert int(mtm.loc[4, "eod_pos"]) == 1

    # 验证分时代汇总默认不暴露 Holdout (Stage 2~3 人机 WT8 迭代防泄漏)
    with tempfile.TemporaryDirectory() as tmp:
        wt8_path = Path(tmp) / "wt8_eras.csv"
        wt8_path.write_bytes("\n".join(csv_lines).encode("gb18030"))
        e_dev = st.evaluate_wt8_csv_by_eras(wt8_path, daily_df, dev_end_date="2024-01-05", early_cutoff_date="2024-01-03", multiplier=10.0, init_capital=100_000.0, reveal_holdout=False)
        assert "holdout_once" not in e_dev["eras"]
        assert len(e_dev["mtm_df"]) == 4
        e_full = st.evaluate_wt8_csv_by_eras(wt8_path, daily_df, dev_end_date="2024-01-05", early_cutoff_date="2024-01-03", multiplier=10.0, init_capital=100_000.0, reveal_holdout=True)
        assert "holdout_once" in e_full["eras"]
        assert len(e_full["mtm_df"]) == 5


def test_research_trial_budget_and_portrait_compatibility():
    """验证试验台账/预算检查，以及旧版88画像与新版evidence_audit画像双向兼容。"""
    with tempfile.TemporaryDirectory() as tmp:
        out_root = Path(tmp)
        for idx in range(5):
            st.log_research_trial("测试品种", "1h", "Stage1", f"Base_{idx}", "none", "LS", "kept", out_root=out_root)
        b1 = st.check_research_budget("测试品种", "1h", out_root=out_root)
        assert b1["stage1_bases"] == 5 and b1["within_budget"] is True
        st.log_research_trial("测试品种", "1h", "Stage1", "Base_6", "none", "LS", "rejected", out_root=out_root)
        b2 = st.check_research_budget("测试品种", "1h", out_root=out_root)
        assert b2["within_budget"] is False

    # 旧版 JSON 仍能通过 schema 校验
    for legacy_name in ("沪铜主连.json", "烧碱主连.json"):
        p = ROOT / "feature" / "experiments" / "V3_1_Curated" / "ai_portraits" / "json" / legacy_name
        if p.exists():
            obj = json.loads(p.read_text(encoding="utf-8"))
            lvp.validate_portrait_schema(obj)
            md = lvp.render_variety_markdown(obj)
            assert "## 三、行动建议与风险提示" in md

    # 新版含 evidence_audit 的 JSON 校验与渲染
    sample = json.loads(
        (ROOT / "feature" / "experiments" / "V3_1_Curated" / "ai_portraits" / "json" / "沪铜主连.json").read_text(encoding="utf-8")
    )
    sample["evidence_audit"] = {
        "supporting_evidence": ["hurst_rs=0.6012"],
        "contradicting_evidence": ["hurst_dfa=0.5038", "vr_20_p=0.9947"],
        "hypothesis_confidence": "weak",
        "key_uncertainty_notes": ["dev20_adf_p受滚窗去趋势影响，需条件收益检验"],
    }
    lvp.validate_portrait_schema(sample)
    md_new = lvp.render_variety_markdown(sample)
    assert "## 四、证据约束审计（假设置信度：`weak`）" in md_new
    assert "hurst_dfa=0.5038" in md_new


if __name__ == "__main__":
    test_dev_stage1_dossier_holdout_isolation()
    test_gate_modes_and_exposure_control()
    test_wt8_daily_mtm_reconstruction_gbk_and_rollover()
    test_research_trial_budget_and_portrait_compatibility()
    print("ALL SOP TOOLKIT TESTS PASSED")
