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
import strategy_diagnostics as sd
import llm_variety_profiler as lvp
from strategy import custom_primitives as cp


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

        mat_a = (out_a / sym / "behavior_matrix_1day.csv").read_text(encoding="utf-8-sig")
        mat_b = (out_b / sym / "behavior_matrix_1day.csv").read_text(encoding="utf-8-sig")
        assert mat_a == mat_b and len(mat_a) > 100, "Holdout corruption leaked into L3 multiscale behavior_matrix"

        rs_a = json.loads((out_a / sym / "regime_shock_1day.json").read_text(encoding="utf-8"))
        rs_b = json.loads((out_b / sym / "regime_shock_1day.json").read_text(encoding="utf-8"))
        assert rs_a["shock_and_quadrants"] == rs_b["shock_and_quadrants"]
        assert rs_a["stat_learning_ceiling"] == rs_b["stat_learning_ceiling"]

        # A malformed sealed suffix must never reach CSV decoding via the locked path.
        sealed_csv = feat_corrupt / "ts_features.csv"
        dev_lines = sealed_csv.read_bytes().splitlines(keepends=True)[: dev_end + 1]
        sealed_csv.write_bytes(b"".join(dev_lines) + b"\xff\xfe\n")
        dos_sealed = st.build_dev_stage1_dossier(
            sym, feature_dir=tmp_path / "feat_corrupt", out_root=out_b,
            sealed_dev_ends={"1day": dev_end},
        )
        sealed_profile = dos_sealed["timeframes"]["1day"]["stat_profile_dev"]
        assert sealed_profile["holdout_start_time_sealed"] is None
        assert sealed_profile["as_of_date"] == p_a["as_of_date"]
        assert (out_b / sym / "behavior_response_1day.csv").read_text(encoding="utf-8-sig") == beh_a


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
    shifted = st.evaluate_gate_with_exposure_control(
        pos_a, cond_l, df, start_idx=5, end_idx=n - 1, ann_factor=252.0,
        cond_short_b=cond_s, gate_mode="dual_latch", n_rand=10, seed=7,
        random_method="exposure_shift",
    )["random_gate_control"]
    assert 0 < shifted["n_rand"] <= 10
    assert 0 <= shifted["ab_beats_rand_prob"] <= 1
    assert 0 <= shifted["ab_uplift_beats_rand_prob"] <= 1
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
        parsed = st._parse_wt8_signal_rows(wt8_path)
        assert parsed["lots"].tolist() == ["0,1", "1,0", "0,1", "1,1"]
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
        sealed_start = st.evaluate_wt8_csv_by_eras(
            st._parse_wt8_signal_rows(wt8_path), daily_df, dev_end_date="2024-01-03",
            holdout_start_date="2024-01-05", evaluation_end_date="2024-01-08",
            multiplier=10.0, init_capital=100_000.0, reveal_holdout=True,
        )
        assert sealed_start["eras"]["holdout_once"]["start"] == "2024-01-05"
        assert sealed_start["eras"]["holdout_once"]["n_days"] == 2
        assert sealed_start["mtm_df"].loc[2, "eod_pos"] == 0

        # A bad byte in the first sealed row must not reach the decoder.
        sealed = csv_lines[:3] + ["2024-01-05 21:00:00,cu2405,卖开,110.0,0,1,2.0"]
        wt8_path.write_bytes("\n".join(sealed).encode("gbk") + b"\xff\n")
        contract_marks = pd.DataFrame({
            "datetime": ["2024-01-02", "2024-01-03", "2024-01-04"],
            "contract": ["cu2403"] * 3,
            "close": [100.0, 85.0, 105.0],
        })
        result = st.evaluate_wt8_csv_by_eras(
            wt8_path, daily_df, dev_end_date="2024-01-05", multiplier=10.0,
            init_capital=100_000.0, reveal_holdout=False, contract_ohlc=contract_marks,
        )
        sealed_mtm = result["mtm_df"]
        assert sealed_mtm["trade_date"].iloc[-1] == "2024-01-05"
        assert sealed_mtm["eod_pos"].iloc[-1] == 0
        assert sealed_mtm.loc[1, "mark_source"] == "contract_close"
        assert sealed_mtm.loc[1, "unrealized_pnl"] == -150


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


def test_strategy_diagnostics_mfe_mae_counterfactual_and_causality():
    """验证 strategy_diagnostics 的精确 MFE/MAE 捕获率、GATE 反事实、失败标签与因果状态切分。"""
    n = 180
    dates = pd.date_range("2024-01-01", periods=n, freq="B").strftime("%Y-%m-%d")
    close = np.full(n, 100.0)
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    open_px = np.full(n, 100.0)
    # 构造一笔精确多头交易 [entry=150 -> 最高165(+10% MFE) -> 平仓153(+2% real, 捕获率=20%)]
    open_px[151] = 100.0
    high[151:160] = 110.0
    low[151:160] = 99.0
    open_px[160] = 102.0
    close[151:160] = 102.0
    open_px[137] = 95.0
    df = pd.DataFrame({"datetime": dates, "open": open_px, "high": high, "low": low, "close": close})

    # 基石 A 有 2 笔：第1笔[130:136]亏(-5)，第2笔[150:159]小赢(+2)但盘中曾大赚回吐；AB 过滤掉第1笔
    pos_a = np.zeros(n, dtype=np.int8)
    pos_a[130:136] = 1
    pos_a[150:159] = 1
    pos_ab = np.zeros(n, dtype=np.int8)
    pos_ab[150:159] = 1

    diag = sd.diagnose_python_strategy(pos_ab, df, start_idx=120, end_idx=n - 1, ann_factor=252.0, cost_per_side=0.0, base_pos_a=pos_a)
    mfe_mae = diag["trade_path_mfe_mae"]
    assert mfe_mae["n_path_trades"] == 1
    assert abs(mfe_mae["median_mfe_bps"] - 1000.0) < 1e-6  # (110-100)/100 = 1000bps
    assert abs(mfe_mae["median_capture_ratio"] - 0.2) < 1e-6  # 200bps / 1000bps = 0.20
    assert "Type_C_Exit_Giveback" in diag["failure_tags"]
    assert "Type_G_Sparse_Signals" in diag["failure_tags"]  # 180天仅1笔交易必定触发稀疏告警
    assert diag["overall"]["trades_per_year"] < 8.0

    cf = diag["gate_counterfactual"]
    assert cf["blocked_filtered"] == 1
    assert cf["avoided_losers"] == 1
    assert cf["avoided_loss_pnl"] < 0

    # 验证因果 2x2 状态标签无未来函数（篡改后半段不改变前半段标签）
    reg_orig = sd.build_causal_regime_labels(df, "1day")
    df_bad = df.copy()
    df_bad.loc[150:, ["open", "high", "low", "close"]] *= 4.0
    reg_bad = sd.build_causal_regime_labels(df_bad, "1day")
    assert list(reg_orig[:149]) == list(reg_bad[:149])


def test_custom_primitives_causality_and_exits():
    """验证新增信号原语与独立退出模块的前缀因果性，以及吊灯止损不立刻当波重入语义。"""
    df = pd.read_csv(ROOT / "feature" / "焦炭主连" / "1day" / "ts_features.csv").iloc[:350].copy()
    cut = 200
    df_pref = df.iloc[:cut].copy()

    for name, fn in (
        ("tsmom", lambda d: cp.tsmom_signal(d, n=20)),
        ("shock", lambda d: cp.shock_signal(d, k_sigma=1.5, n_vol=20, hold_bars=5, mode="cont")),
        ("gap", lambda d: cp.gap_signal(d, k_sigma=1.2, n_vol=40, hold_bars=5, mode="cont")),
        ("oi_bo", lambda d: cp.oi_vol_breakout_signal(d, n=20, k_vol=1.1, oi_lb=1)),
    ):
        p_full = fn(df)
        p_pref = fn(df_pref)
        np.testing.assert_array_equal(p_full[:cut], p_pref, err_msg=f"Causality fail: {name}")

    base = cp.tsmom_signal(df, n=20)
    for emode, ep in (("chandelier", {"atr_n": 14, "atr_mult": 2.5}), ("time_decay", {"hold_bars": 10}), ("vol_exhaustion", {"k_sigma": 2.0})):
        pf = cp.compose_custom_strategy(df, base, exit_mode=emode, exit_params=ep)
        pp = cp.compose_custom_strategy(df_pref, cp.tsmom_signal(df_pref, n=20), exit_mode=emode, exit_params=ep)
        np.testing.assert_array_equal(pf[:cut], pp, err_msg=f"Exit causality fail: {emode}")

    # 验证吊灯止盈平仓后同一持续多头波段内不会立刻重入
    n_s = 40
    ds = pd.DataFrame({
        "datetime": pd.date_range("2024-01-01", periods=n_s, freq="B").strftime("%Y-%m-%d"),
        "open": np.full(n_s, 100.0), "high": np.full(n_s, 102.0),
        "low": np.full(n_s, 99.0), "close": np.full(n_s, 101.0),
    })
    ds.loc[20:25, ["high", "close"]] = [120.0, 119.0]
    ds.loc[26:, ["open", "high", "low", "close"]] = 100.0  # 跌破吊灯止盈线
    sustained_entry = np.zeros(n_s, dtype=np.int8)
    sustained_entry[16:] = 1  # 入场信号一直持续为 1
    out_ch = cp.apply_chandelier_trailing_exit(sustained_entry, ds, atr_n=5, atr_mult=1.5)
    assert out_ch[22] == 1 and out_ch[28] == 0 and out_ch[35] == 0


def test_unified_variety_fee_integration():
    """验证品种统一手续费与合约乘数在 dossier / gate / diagnostics / WT8 MTM 的联动精度。"""
    n = 160
    dts = pd.date_range("2025-01-01", periods=n, freq="B").strftime("%Y-%m-%d").tolist()
    close_arr = np.full(n, 500.0)
    close_arr[135:141] = np.array([502.0, 505.0, 507.0, 508.0, 510.0, 510.0])
    df = pd.DataFrame({
        "datetime": dts,
        "open": np.roll(close_arr, 1),
        "high": close_arr + 1.0,
        "low": close_arr - 1.0,
        "close": close_arr,
        "volume": np.full(n, 10000.0),
    })
    df.loc[0, "open"] = close_arr[0]
    pos_a = np.zeros(n, dtype=np.int8)
    pos_a[134:140] = 1
    cond_b = np.ones(n, dtype=bool)

    gate_au = st.evaluate_gate_with_exposure_control(
        pos_a, cond_b, df, start_idx=120, end_idx=n - 1, ann_factor=252.0,
        variety="沪金主连", n_rand=5, seed=7,
    )
    diag_au = sd.diagnose_python_strategy(
        pos_a, df, start_idx=120, end_idx=n - 1, ann_factor=252.0,
        variety="沪金主连",
    )
    # 1 笔跨日黄金交易：开仓 10 元 + 平昨 10 元 = 20 元手续费，乘数 1000
    assert abs(diag_au["cost_drag"]["cost_total"] - 20.0) < 1e-6
    assert abs(gate_au["gated_ab"]["total_pnl"] - diag_au["overall"]["total_pnl"]) < 1e-6
    assert abs(gate_au["gated_ab"]["total_pnl"] - (1000.0 * (510.0 - 500.0) - 20.0)) < 1e-6

    # WT8 MTM 自动识别沪金乘数 = 1000
    sig_df = pd.DataFrame([
        {"datetime": "2025-07-07 09:00:00", "contract": "au2508", "signal": "买开", "price": 500.0, "lots": 1, "fee": 10.0, "wt8_realized_pnl": np.nan, "trade_date_raw": "2025/07/07"},
        {"datetime": "2025-07-08 14:00:00", "contract": "au2508", "signal": "卖平", "price": 510.0, "lots": 1, "fee": 10.0, "wt8_realized_pnl": 10000.0, "trade_date_raw": "2025/07/08"},
    ])
    daily_wt8 = pd.DataFrame({
        "datetime": ["2025-07-07", "2025-07-08"],
        "open": [500.0, 505.0],
        "high": [506.0, 511.0],
        "low": [499.0, 504.0],
        "close": [505.0, 510.0],
    })
    mtm_res = st.reconstruct_wt8_daily_mtm(sig_df, daily_wt8, variety="沪金主连")
    assert abs(mtm_res["summary"]["net_pnl"] - 9980.0) < 1e-6


if __name__ == "__main__":
    test_dev_stage1_dossier_holdout_isolation()
    test_gate_modes_and_exposure_control()
    test_wt8_daily_mtm_reconstruction_gbk_and_rollover()
    test_research_trial_budget_and_portrait_compatibility()
    test_strategy_diagnostics_mfe_mae_counterfactual_and_causality()
    test_custom_primitives_causality_and_exits()
    test_unified_variety_fee_integration()
    print("ALL SOP TOOLKIT TESTS PASSED")
