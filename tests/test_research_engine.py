# -*- coding: utf-8 -*-
"""Step A 自动化单测: 策略库口径、因果性、非零成本账本一致、Train年化独立性、Holdout隔离与DQ检测。"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from strategy import STRATEGY_REGISTRY, STRATEGY_REGISTRY_VERSION, get_core_strategies, get_curated_strategies
import research_engine as re_eng


def test_registry_and_core_pool():
    core = get_core_strategies(include_reverse=True)
    curated = get_curated_strategies(include_reverse=True)
    assert STRATEGY_REGISTRY_VERSION == "3.1.0-curated"
    assert len(STRATEGY_REGISTRY) == 92, f"Expected 92 total strategies, got {len(STRATEGY_REGISTRY)}"
    assert len(core) == 66, f"Expected 66 core strategies, got {len(core)}"
    assert len(curated) == 62, f"Expected 62 curated strategies, got {len(curated)}"


def test_prefix_causality_and_rev_symmetry():
    df = pd.read_csv(ROOT / "feature" / "原油主连" / "1day" / "ts_features.csv").iloc[:600].copy()
    full_map = re_eng.FULL_BY_NAME
    cutoffs = [180, 320, 480]
    for name, strat in full_map.items():
        full_pos = strat.generate_positions(df, strat.default_params)
        for end in cutoffs:
            pref_pos = strat.generate_positions(df.iloc[:end].copy(), strat.default_params)
            np.testing.assert_array_equal(full_pos[:end], pref_pos, err_msg=f"Causality fail: {name} at {end}")
        if name.endswith("_Rev"):
            base_pos = full_map[name[:-4]].generate_positions(df, strat.default_params)
            np.testing.assert_array_equal(full_pos, -base_pos, err_msg=f"Rev symmetry fail: {name}")


def test_ledger_short_and_nonzero_cost_parity():
    # 1) 空头 100 -> 110 精确亏 10 点
    o = np.array([100.0, 100.0, 105.0, 110.0, 110.0, 110.0])
    c = np.array([100.0, 102.0, 108.0, 110.0, 110.0, 110.0])
    dt = np.array(["t0", "t1", "t2", "t3", "t4", "t5"])
    pos = np.array([-1, -1, 0, 0, 0, 0], dtype=np.int8)
    eq, tr, sm = re_eng.simulate_1lot_ledger(pos, dt, o, c, 0, 6, 252.0, 500_000.0, 1.0, 0.0)
    assert abs(sm["total_pnl"] - (-10.0)) < 1e-9
    assert abs(tr["trade_pnl"].iloc[0] - (-10.0)) < 1e-9
    assert sm["reconcile_err"] < 1e-9

    # 2) 非零成本下 eval_fast_1lot_metrics 与 simulate_1lot_ledger (含期末强平未平仓) 完全一致
    rng = np.random.default_rng(7)
    n = 120
    o2 = 3000.0 + np.cumsum(rng.normal(0, 10, n))
    c2 = o2 + rng.normal(0, 5, n)
    dt2 = np.array([f"2024-01-{i+1:02d}" if i < 28 else f"d_{i}" for i in range(n)])
    pos2 = rng.choice([-1, 0, 1], size=n).astype(np.int8)
    pos2[-1] = 1  # 故意让期末强平触发

    cost_rate = 0.0005
    pnl_f, sh_f, dd_f, _ = re_eng.eval_fast_1lot_metrics(pos2, o2, c2, 10, 110, 252.0, 1.0, cost_rate)
    _, _, sm2 = re_eng.simulate_1lot_ledger(pos2, dt2, o2, c2, 10, 110, 252.0, 500_000.0, 1.0, cost_rate)
    assert abs(pnl_f - sm2["total_pnl"]) < 1e-7, f"pnl diff: {pnl_f} vs {sm2['total_pnl']}"
    assert abs(sh_f - sm2["sharpe"]) < 1e-7, f"sharpe diff: {sh_f} vs {sm2['sharpe']}"
    assert abs(dd_f - sm2["max_dd_rmb"]) < 1e-7, f"dd diff: {dd_f} vs {sm2['max_dd_rmb']}"
    assert sm2["reconcile_err"] < 1e-6


def test_train_only_ann_factor_and_dq():
    df_1h = pd.read_csv(ROOT / "feature" / "原油主连" / "1h" / "ts_features.csv").iloc[:1500].copy()
    ann1 = re_eng.estimate_train_ann_factor(df_1h, 800, "1h")
    df_mut = df_1h.copy()
    df_mut.loc[800:, "close"] = 99999.0
    ann2 = re_eng.estimate_train_ann_factor(df_mut, 800, "1h")
    assert ann1 == ann2 and 252.0 < ann1 < 4032.0

    p1 = re_eng.classify_train_behavior_and_anchor(df_1h, 800)
    p2 = re_eng.classify_train_behavior_and_anchor(df_mut, 800)
    assert p1 == p2

    df_bad = df_1h.iloc[:100].copy()
    df_bad.loc[:40, "volume"] = 0.0
    assert re_eng.window_dq_check(df_bad)["dq_severity"] == "Severe"


def test_holdout_strict_isolation():
    src_csv = ROOT / "feature" / "原油主连" / "1day" / "ts_features.csv"
    df_orig = pd.read_csv(src_csv)
    split = re_eng.compute_dev_holdout_split(len(df_orig), "1day")
    assert split["sufficient"]
    h_start = split["holdout_start"]

    df_corrupt = df_orig.copy()
    # 极端破坏 Holdout 区域价格与成交量，验证研究流程 100% 不受影响
    df_corrupt.loc[h_start:, ["open", "high", "low", "close"]] *= 5.0
    df_corrupt.loc[h_start:, "volume"] = 0.0

    with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
        for tmp_dir, df_use in [(tmp1, df_orig), (tmp2, df_corrupt)]:
            sub = Path(tmp_dir) / "原油主连" / "1day"
            sub.mkdir(parents=True)
            df_use.to_csv(sub / "ts_features.csv", index=False)

        s1, m1 = re_eng.run_single_csv_walkforward("原油主连", "KQ.m@INE.sc", "1day", Path(tmp1), run_multi_eval=True)
        s2, m2 = re_eng.run_single_csv_walkforward("原油主连", "KQ.m@INE.sc", "1day", Path(tmp2), run_multi_eval=True)

        assert s1["primary_strategy"] == s2["primary_strategy"]
        assert abs(s1["oos_total_pnl"] - s2["oos_total_pnl"]) < 1e-9
        assert abs(s1["oos_sharpe"] - s2["oos_sharpe"]) < 1e-9
        assert s1["holdout_status"] == "Sealed_Untouched"
        exp_len = len(re_eng.CORE_STRATEGIES) + 2
        assert len(m1) == exp_len and len(m2) == exp_len
        assert abs(m1[1]["total_pnl"] - m2[1]["total_pnl"]) < 1e-9


def test_step_b_ablation_parity():
    src_csv = ROOT / "feature" / "低硫燃料油主连" / "1h" / "ts_features.csv"
    with tempfile.TemporaryDirectory() as tmp:
        sub = Path(tmp) / "低硫燃料油主连" / "1h"
        sub.mkdir(parents=True)
        pd.read_csv(src_csv).to_csv(sub / "ts_features.csv", index=False)

        s_prior, _ = re_eng.run_single_csv_walkforward("低硫燃料油主连", "KQ.m@INE.lu", "1h", Path(tmp), prior_mode="train_direction", run_multi_eval=False)
        s_open, _ = re_eng.run_single_csv_walkforward("低硫燃料油主连", "KQ.m@INE.lu", "1h", Path(tmp), prior_mode="open_all", run_multi_eval=False)
        ab = re_eng.run_csv_ablation_and_cost_sweep("低硫燃料油主连", "KQ.m@INE.lu", "1h", Path(tmp), n_random_seeds=3, cost_bps_list=(0.0, 3.0))
        assert ab is not None and ab["is_clean_test"]
        pr = ab["paired_row"]
        assert abs(pr["prior_sharpe"] - s_prior["oos_sharpe"]) < 1e-9
        assert abs(pr["prior_pnl"] - s_prior["oos_total_pnl"]) < 1e-9
        assert abs(pr["open_sharpe"] - s_open["oos_sharpe"]) < 1e-9
        assert abs(pr["open_pnl"] - s_open["oos_total_pnl"]) < 1e-9
        c0 = [r for r in ab["wf_cost_rows"] if r["arm"] == "prior_dir" and r["cost_bps_per_side"] == 0.0][0]
        c3 = [r for r in ab["wf_cost_rows"] if r["arm"] == "prior_dir" and r["cost_bps_per_side"] == 3.0][0]
        assert abs(c0["total_pnl"] - pr["prior_pnl"]) < 1e-9
        assert c3["total_pnl"] < c0["total_pnl"]


def test_step_c_signal_response_holdout_isolation():
    src_csv = ROOT / "feature" / "低硫燃料油主连" / "1day" / "ts_features.csv"
    df_orig = pd.read_csv(src_csv)
    split = re_eng.compute_dev_holdout_split(len(df_orig), "1day")
    h_start = split["holdout_start"]
    df_corrupt = df_orig.copy()
    df_corrupt.loc[h_start:, ["open", "high", "low", "close"]] *= 4.0

    with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
        for td, df_u in [(t1, df_orig), (t2, df_corrupt)]:
            sub = Path(td) / "低硫燃料油主连" / "1day"
            sub.mkdir(parents=True)
            df_u.to_csv(sub / "ts_features.csv", index=False)
        ev1 = re_eng.compute_signal_response_for_csv("低硫燃料油主连", "1day", Path(t1))
        ev2 = re_eng.compute_signal_response_for_csv("低硫燃料油主连", "1day", Path(t2))
        assert len(ev1) > 20 and len(ev1) == len(ev2)
        assert abs(ev1[0]["ret_bps_h5"] - ev2[0]["ret_bps_h5"]) < 1e-12
        assert abs(ev1[-1]["mfe_bps_h20"] - ev2[-1]["mfe_bps_h20"]) < 1e-12


def test_holdout_evaluator_parity():
    src_csv = ROOT / "feature" / "低硫燃料油主连" / "1h" / "ts_features.csv"
    with tempfile.TemporaryDirectory() as tmp:
        sub = Path(tmp) / "低硫燃料油主连" / "1h"
        sub.mkdir(parents=True)
        pd.read_csv(src_csv).to_csv(sub / "ts_features.csv", index=False)

        # 1) 验证 V2 Step A 路径的 Holdout 还原
        re_eng.run_single_csv_walkforward("低硫燃料油主连", "KQ.m@INE.lu", "1h", Path(tmp), run_multi_eval=False)
        res = re_eng.evaluate_holdout_for_csv("低硫燃料油主连", "1h", Path(tmp))
        assert res is not None
        r = res["row"]
        assert r["holdout_dq"] == "Clean"
        assert r["hold_last_reconcile"] < 1e-6 and r["hold_mode_reconcile"] < 1e-6
        assert r["hold_last_trades"] >= 0 and len(res["eq_last"]) == r["holdout_bars"] - 1

        # 2) 验证 V3.1 隔离路径 (exp_dir + strategy_spec) 的 Holdout 还原
        exp_dir = Path(tmp) / "experiments" / "V3_1_Curated"
        re_eng.run_v31_single_csv_walkforward("低硫燃料油主连", "KQ.m@INE.lu", "1h", Path(tmp), exp_dir=exp_dir, save_artifacts=True)
        res31 = re_eng.evaluate_holdout_for_csv("低硫燃料油主连", "1h", Path(tmp), exp_dir=exp_dir)
        assert res31 is not None and res31["row"]["hold_last_reconcile"] < 1e-6 and res31["row"]["hold_mode_reconcile"] < 1e-6


def test_v3_single_side_grid_and_short_history():
    # 1) 单边方向切片与中文标签
    arr = np.array([-1, 0, 1, -1], dtype=np.int8)
    np.testing.assert_array_equal(re_eng.apply_direction_mode(arr, "LongOnly"), np.array([0, 0, 1, 0], dtype=np.int8))
    np.testing.assert_array_equal(re_eng.apply_direction_mode(arr, "ShortOnly"), np.array([-1, 0, 0, -1], dtype=np.int8))
    assert re_eng.format_cn_direction("MACD_Rev", "LongOnly") == "反多头"
    assert re_eng.format_cn_direction("DKX", "ShortOnly") == "正空头"

    # 2) 短历史新品种 (<1.5年) 缩短版 Walk-Forward 验证
    res_1d = re_eng.run_v3_single_csv_walkforward("纯苯主连", "KQ.m@DCE.bz", "1day", ROOT / "feature")
    s1 = res_1d["summary"]
    assert s1["data_tier"] == "ShortHistory_Exploratory" and s1["status"] == "Completed" and s1["n_folds"] >= 1
    assert s1["reconcile_diff"] < 1e-6

    res_1h = re_eng.run_v3_single_csv_walkforward("钯主连", "KQ.m@GFEX.pd", "1h", ROOT / "feature")
    s2 = res_1h["summary"]
    assert s2["data_tier"] == "ShortHistory_Exploratory" and s2["status"] == "Completed" and s2["n_folds"] >= 1
    assert s2["reconcile_diff"] < 1e-6


def test_trading_day_night_session_mapping():
    dts = pd.Series([
        "2025-01-03 21:00:00", "2025-01-04 02:00:00", "2025-01-06 10:00:00",
        "2025-01-06 21:00:00", "2025-01-07 02:00:00", "2025-01-07 14:00:00",
    ])
    mapped = re_eng.map_futures_trading_day(dts)
    assert mapped.strftime("%Y-%m-%d").tolist() == ["2025-01-06"] * 3 + ["2025-01-07"] * 3


def test_v31_isolation_strategy_spec_and_no_leak():
    src_csv = ROOT / "feature" / "原油主连" / "1day" / "ts_features.csv"
    df_orig = pd.read_csv(src_csv)
    split = re_eng.compute_dev_holdout_split(len(df_orig), "1day")
    h_start = split["holdout_start"]
    df_corrupt = df_orig.copy()
    df_corrupt.loc[h_start:, ["open", "high", "low", "close"]] *= 4.0
    df_corrupt.loc[h_start:, "volume"] = 0.0

    with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
        for td, df_u in [(t1, df_orig), (t2, df_corrupt)]:
            base_sub = Path(td) / "原油主连" / "1day"
            base_sub.mkdir(parents=True)
            df_u.to_csv(base_sub / "ts_features.csv", index=False)

        exp1 = Path(t1) / "experiments" / "V3_1_Curated"
        exp2 = Path(t2) / "experiments" / "V3_1_Curated"
        r1 = re_eng.run_v31_single_csv_walkforward("原油主连", "KQ.m@INE.sc", "1day", Path(t1), exp_dir=exp1, save_artifacts=True)
        r2 = re_eng.run_v31_single_csv_walkforward("原油主连", "KQ.m@INE.sc", "1day", Path(t2), exp_dir=exp2, save_artifacts=True)

        # 1) 隔离性: 共享特征目录中不得生成 wf_folds.csv
        assert not (Path(t1) / "原油主连" / "1day" / "wf_folds.csv").exists()
        assert (exp1 / "walk_forward" / "原油主连" / "1day" / "strategy_summary.json").exists()

        # 2) 开发期 dev_med_close / dev_avg_volume / dev_be_bps 不受 Holdout 污染
        s1, s2 = r1["summary"], r2["summary"]
        assert s1["dev_med_close"] == s2["dev_med_close"]
        assert s1["dev_avg_volume"] == s2["dev_avg_volume"]
        assert s1["dev_be_bps"] == s2["dev_be_bps"]
        assert s1["oos_total_pnl"] == s2["oos_total_pnl"]
        assert isinstance(s1["latest_fold_spec"], dict) and isinstance(s1["primary_spec"], dict)

        # 3) Holdout 评估器通过 exp_dir 严格还原 strategy_spec (含单边方向与非默认参数)
        h1 = re_eng.evaluate_holdout_for_csv("原油主连", "1day", Path(t1), exp_dir=exp1)
        assert h1 is not None and h1["row"]["hold_last_reconcile"] < 1e-6 and h1["row"]["hold_mode_reconcile"] < 1e-6

        # 4) 验证 LongOnly/ShortOnly specification 精确还原，且禁用未知策略/非法参数静默退回
        spec_short = re_eng.build_strategy_spec("MACD", "ShortOnly", re_eng.FULL_BY_NAME["MACD"].default_params, 300, "1day")
        pos_s = re_eng.resolve_strategy_spec(spec_short, df_orig)
        assert np.all(np.isin(pos_s, [-1, 0])) and (pos_s < 0).any()
        bad_spec = {"strategy_id": "MACD", "dir_mode": "LS", "params": "not_a_dict"}
        try:
            re_eng.resolve_strategy_spec(bad_spec, df_orig)
            assert False, "Expected ValueError on non-dict params"
        except ValueError:
            pass


def test_unified_exchange_fees_and_ledger_reconciliation():
    import variety_specs as vs

    # 1) 验证 88 个活跃品种全部在 variety_specs 中精准注册
    portraits = pd.read_csv(ROOT / "feature" / "experiments" / "V3_1_Curated" / "ai_portraits" / "ai_variety_portraits.csv")
    assert len(portraits) == 88
    for sym in portraits["品种名称"]:
        sp = vs.get_variety_spec(sym)
        assert sp.multiplier > 0

    au = vs.get_variety_spec("沪金主连")
    assert (au.multiplier, au.fee_type, au.open_close_fee, au.close_today_fee) == (1000.0, "fixed", 10.0, 0.0)
    rb = vs.get_variety_spec("螺纹钢主连")
    assert rb.multiplier == 10.0 and rb.fee_type == "rate"
    assert abs(rb.open_close_fee - 0.2e-4) < 1e-12 and abs(rb.close_today_fee - 0.2e-4) < 1e-12
    if_sp = vs.get_variety_spec("沪深主连")
    assert if_sp.multiplier == 300.0 and if_sp.fee_type == "rate" and not if_sp.close_today_includes_open
    assert abs(if_sp.open_close_fee - 0.23e-4) < 1e-12 and abs(if_sp.close_today_fee - 2.3e-4) < 1e-12
    j_sp = vs.get_variety_spec("焦炭主连")
    assert j_sp.multiplier == 100.0 and j_sp.fee_type == "rate" and j_sp.close_today_includes_open
    assert abs(j_sp.open_close_fee - 1.0e-4) < 1e-12 and abs(j_sp.close_today_fee - 1.4e-4) < 1e-12
    lh_sp = vs.get_variety_spec("生猪主连")
    assert lh_sp.multiplier == 16.0 and lh_sp.fee_type == "rate" and lh_sp.close_today_includes_open
    assert abs(lh_sp.open_close_fee - 1.0e-4) < 1e-12 and abs(lh_sp.close_today_fee - 2.0e-4) < 1e-12

    # 2) 验证日内平今与跨日平仓账本扣费一致性 (以 1h K线跨夜盘交易日为例)
    dt = np.array([
        "2025-01-02 09:00:00",  # bar 0 (start_idx=1 prev)
        "2025-01-02 10:00:00",  # bar 1 -> next open is bar 2 (day 01-02)
        "2025-01-02 11:00:00",  # bar 2 (same day 01-02)
        "2025-01-02 14:00:00",  # bar 3 -> next open is bar 4 (day 01-02)
        "2025-01-02 21:00:00",  # bar 4 (夜盘 21:00 -> next trading day 01-03!)
        "2025-01-03 10:00:00",  # bar 5 (day 01-03)
        "2025-01-03 14:00:00",  # bar 6
    ])
    o = np.full(len(dt), 500.0)
    c = np.full(len(dt), 500.0)

    # Intraday trade: signal at bar 1 -> entry at bar 2 open (01-02 11:00), exit signal at bar 2 -> exit at bar 3 open (01-02 14:00)
    pos_intra = np.array([0, 1, 0, 0, 0, 0, 0], dtype=np.int8)
    # Overnight trade: signal at bar 3 -> entry at bar 4 open (21:00 => td 01-03), wait bar 4 signal 1 -> bar 5 exit at bar 6 (01-03)?
    # Better: bar 1 signal=1 (entry bar 2 = 01-02), bar 4 signal=0 (exit bar 5 = 01-03)
    pos_over = np.array([0, 1, 1, 1, 0, 0, 0], dtype=np.int8)

    # au: fixed 10 open, 0 close_today -> intra fee=10, overnight fee=20
    eq_au_i, tr_au_i, sm_au_i = re_eng.simulate_1lot_ledger(pos_intra, dt, o, c, 1, len(dt), 1000.0, variety="沪金主连")
    eq_au_o, tr_au_o, sm_au_o = re_eng.simulate_1lot_ledger(pos_over, dt, o, c, 1, len(dt), 1000.0, variety="沪金主连")
    assert abs(float(tr_au_i["trade_cost"].iloc[0]) - 10.0) < 1e-9
    assert abs(float(tr_au_o["trade_cost"].iloc[0]) - 20.0) < 1e-9
    assert sm_au_i["reconcile_err"] < 1e-9 and sm_au_o["reconcile_err"] < 1e-9

    # IF: 0.23bps open, 2.3bps close_today, mult=300, px=500 -> notional=150,000
    # intraday cost = 150000 * (0.23 + 2.3) * 1e-4 = 37.95; overnight = 150000 * (0.23 + 0.23) * 1e-4 = 6.90
    _, tr_if_i, sm_if_i = re_eng.simulate_1lot_ledger(pos_intra, dt, o, c, 1, len(dt), 1000.0, variety="IF")
    _, tr_if_o, sm_if_o = re_eng.simulate_1lot_ledger(pos_over, dt, o, c, 1, len(dt), 1000.0, variety="IF")
    assert abs(float(tr_if_i["trade_cost"].iloc[0]) - 37.95) < 1e-6
    assert abs(float(tr_if_o["trade_cost"].iloc[0]) - 6.90) < 1e-6
    assert sm_if_i["reconcile_err"] < 1e-9 and sm_if_o["reconcile_err"] < 1e-9

    # j: close_today_includes_open=True, 1.0bps open, 1.4bps close_today, mult=100, px=500 -> notional=50,000
    # intraday cost = 50000 * (1.4 + 1.4) * 1e-4 = 14.0; overnight = 50000 * (1.0 + 1.0) * 1e-4 = 10.0
    eq_j_i, tr_j_i, sm_j_i = re_eng.simulate_1lot_ledger(pos_intra, dt, o, c, 1, len(dt), 1000.0, variety="焦炭主连")
    _, tr_j_o, sm_j_o = re_eng.simulate_1lot_ledger(pos_over, dt, o, c, 1, len(dt), 1000.0, variety="焦炭主连")
    assert abs(float(tr_j_i["trade_cost"].iloc[0]) - 14.0) < 1e-6
    assert abs(float(tr_j_o["trade_cost"].iloc[0]) - 10.0) < 1e-6
    assert sm_j_i["reconcile_err"] < 1e-9 and sm_j_o["reconcile_err"] < 1e-9

    # fast evaluator parity vs simulate_1lot_ledger
    fpnl, fsr, fdd, fntr = re_eng.eval_fast_1lot_metrics_with_fees(
        pos_intra, dt, o, c, 1, len(dt), 1000.0, variety="焦炭主连",
    )
    assert abs(fpnl - float(eq_j_i["bar_pnl"].sum())) < 1e-9
    assert fntr == 1


if __name__ == "__main__":
    test_registry_and_core_pool()
    test_prefix_causality_and_rev_symmetry()
    test_ledger_short_and_nonzero_cost_parity()
    test_train_only_ann_factor_and_dq()
    test_holdout_strict_isolation()
    test_step_b_ablation_parity()
    test_step_c_signal_response_holdout_isolation()
    test_holdout_evaluator_parity()
    test_v3_single_side_grid_and_short_history()
    test_trading_day_night_session_mapping()
    test_v31_isolation_strategy_spec_and_no_leak()
    test_unified_exchange_fees_and_ledger_reconciliation()
    print("ALL STEP A + B + C + HOLDOUT + V3 + V3.1 TESTS PASSED!")
