# -*- coding: utf-8 -*-
"""跨合约 / 关联品种组研究工具箱自动化单测 (防泄漏、异步对齐、聚类与防伪检验)."""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cross_group_toolkit as cg
import research_engine as re_eng
from strategy import custom_primitives as cp


def test_cross_group_holdout_isolation():
    """破坏目标与辅助品种 Holdout 区间数据后，Dev 对齐、组审计与 L3 矩阵必须完全一致。"""
    tgt = "焦煤主连"
    aux = ["焦炭主连", "铁矿主连"]

    base_audit = cg.audit_variety_group(tgt, aux, timeframe="1day")
    base_l3 = cg.compute_cross_group_l3_matrix(tgt, aux, timeframe="1day", lookbacks=(5, 10), horizons=(1, 5))

    orig_feat = cg.FEATURE_DIR
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_feat = Path(tmp) / "feature"
            for s in [tgt] + aux:
                src_dir = orig_feat / s / "1day"
                dst_dir = tmp_feat / s / "1day"
                dst_dir.mkdir(parents=True, exist_ok=True)
                df = pd.read_csv(src_dir / "ts_features.csv")
                sp = re_eng.compute_dev_holdout_split(len(df), "1day", allow_short_history=True)
                hs = int(sp["holdout_start"])
                for col in ("open", "high", "low", "close", "log_ret", "intraday_ret", "overnight_ret"):
                    if col in df.columns:
                        df.loc[hs:, col] = df.loc[hs:, col] * 9.0 + 1.5
                df.to_csv(dst_dir / "ts_features.csv", index=False)
                (dst_dir / "stat_profile.json").write_text((src_dir / "stat_profile.json").read_text(encoding="utf-8"), encoding="utf-8")

            cg.FEATURE_DIR = tmp_feat
            corrupt_audit = cg.audit_variety_group(tgt, aux, timeframe="1day")
            corrupt_l3 = cg.compute_cross_group_l3_matrix(tgt, aux, timeframe="1day", lookbacks=(5, 10), horizons=(1, 5))

        assert base_audit["corr_matrix"] == corrupt_audit["corr_matrix"]
        assert base_audit["pca_var_explained_pct"] == corrupt_audit["pca_var_explained_pct"]
        assert base_l3.equals(corrupt_l3)
    finally:
        cg.FEATURE_DIR = orig_feat


def test_asof_causal_alignment_1h_async():
    """跨交易所 1h 异步对齐不得丢失目标品种 K 线，且缺失 Bar 的收益必须置 0。"""
    b = cg.align_group_to_target("焦煤主连", ["焦炭主连", "螺纹主连"], timeframe="1h", dev_only=True)
    assert len(b["target_df"]) == b["dev_end"]
    assert len(b["clean_ret_df"]) == b["dev_end"]
    assert b["align_stats"]["焦炭主连"]["exact_overlap_ratio"] == 1.0
    assert b["align_stats"]["螺纹主连"]["exact_overlap_ratio"] < 1.0
    assert not b["clean_ret_df"].isna().any().any()


def test_discover_market_groups_black_cluster():
    """全市场 Dev 聚类必须能识别出含焦煤/焦炭或螺纹/热卷的自然板块群。"""
    res = cg.discover_market_groups(timeframe="1day", min_bars=2000, corr_dist_threshold=0.58, min_group_size=2)
    assert res["eligible_varieties_count"] >= 30
    assert res["groups_found"] >= 3
    all_members = " || ".join(g["members"] for g in res["groups"])
    assert "焦煤主连" in all_members and "焦炭主连" in all_members
    assert "螺纹主连" in all_members and "热卷主连" in all_members


def test_evaluate_cross_strategy_dev_and_logging():
    """验证跨组增量策略检验、LOO、Placebo 与试验台账落盘正常。"""
    def _gate(bundle):
        rets = bundle["clean_ret_df"]
        aux = bundle["aux_syms"]
        signs = np.column_stack([np.sign(rets[a].rolling(10, min_periods=10).sum().to_numpy(float)) for a in aux])
        need = int(np.ceil(0.66 * len(aux)))
        return np.sum(signs > 0, axis=1) >= need, np.sum(signs < 0, axis=1) >= need

    ev = cg.evaluate_cross_strategy_dev(
        "焦煤主连", ["焦炭主连", "铁矿主连"], "1day",
        "TSMOM(10)@LS", lambda df: cp.tsmom_signal(df, 10),
        _gate, gate_mode="state_gate", placebo_aux_syms=["沪铜主连", "玉米主连"], n_rand=10, seed=7,
    )
    assert "drop_焦炭主连" in ev["leave_one_out_sharpes"]
    assert "drop_铁矿主连" in ev["leave_one_out_sharpes"]
    assert ev["placebo"] is not None and ev["placebo"]["placebo_sharpe"] is not None

    with tempfile.TemporaryDirectory() as tmp:
        p = cg.log_cross_trial(
            "TestGroup", "焦煤主连", "1day", "Stage2", "TSMOM+Gate", "TEST",
            dev_sharpe=ev["cross_overall"]["sharpe"], base_sharpe=ev["base_overall"]["sharpe"],
            beats_rand=ev["beats_rand_prob"], placebo_sharpe=ev["placebo"]["placebo_sharpe"],
            out_dir=Path(tmp),
        )
        assert p.exists()
        df_log = pd.read_csv(p)
        assert len(df_log) == 1


def test_per_variety_group_table_all_88():
    """验证 88 品种逐一专属分组表覆盖全部 88 个品种，且强麦/低流动僵尸合约不会污染辅助组。"""
    df = cg.build_per_variety_group_table(timeframe="1day")
    assert len(df) == 88
    assert set(df["group_tier"]) >= {"Strong_Sector_Group", "Independent_No_Group", "Excluded_Quality_Alert"}
    jm_row = df[df["target_variety"] == "焦煤主连"].iloc[0]
    assert "焦炭主连" in jm_row["orthogonal_aux_group"]
    assert "郑煤主连" not in jm_row["orthogonal_aux_group"]
    assert "强麦主连" not in jm_row["orthogonal_aux_group"]


if __name__ == "__main__":
    test_cross_group_holdout_isolation()
    test_asof_causal_alignment_1h_async()
    test_discover_market_groups_black_cluster()
    test_evaluate_cross_strategy_dev_and_logging()
    test_per_variety_group_table_all_88()
    print("ALL CROSS GROUP TOOLKIT TESTS PASSED!")
