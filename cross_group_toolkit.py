# -*- coding: utf-8 -*-
"""
跨合约 / 关联品种组择时研究工具箱 (cross_group_toolkit.py):
  独立于单品种 sop_workspace，所有中间产出与台账收口至:
    feature/experiments/V3_1_Curated/cross_group_workspace/

  核心能力 (全流程严格锁定在目标品种 [:dev_end]，严防 Holdout 泄漏与跨交易所异步偷看):
    1. discover_market_groups: 基于 Dev 对数收益相关性与层次聚类，全市场自动识别自然关联品种组并评分排序
    2. align_group_to_target: 以目标品种时间轴为主轴，严格因果 As-Of 对齐辅助品种，生成无换月假跳空序列
    3. audit_variety_group: Stage 0 品种组统计体检 (对齐率/夜盘同步性/流动性/PCA共性与剪枝建议)
    4. compute_cross_group_l3_matrix: Stage 1 跨合约/组 L3 多尺度行为矩阵 (配对偏离/冲击溢出/板块共识/产业链差/特异残差)
    5. evaluate_cross_strategy_dev: Stage 2/3 增量策略检验 (vs单品种基准 + 同暴露随机门控 + Leave-One-Out + Group Placebo)
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from research_engine import (
    INIT_CAPITAL,
    PURGE_BARS,
    compute_dev_holdout_split,
    estimate_train_ann_factor,
    eval_fast_1lot_metrics_with_fees,
    resolve_variety_execution_config,
)
import sop_toolkit as st
import strategy_diagnostics as sd

WORKDIR = Path(__file__).resolve().parent
FEATURE_DIR = WORKDIR / "feature"
CROSS_WORKSPACE_DIR = FEATURE_DIR / "experiments" / "V3_1_Curated" / "cross_group_workspace"


def _tf_norm(timeframe: str) -> str:
    return "1h" if str(timeframe).lower() in ("1h", "1hour") else "1day"


def _load_variety_features(sym: str, timeframe: str, usecols: Optional[Sequence[str]] = None) -> pd.DataFrame:
    tf = _tf_norm(timeframe)
    p = FEATURE_DIR / sym / tf / "ts_features.csv"
    if not p.exists():
        raise FileNotFoundError(f"Missing ts_features.csv for {sym} ({tf}): {p}")
    df = pd.read_csv(p, usecols=usecols) if usecols is not None else pd.read_csv(p)
    df["dt_ns"] = pd.to_datetime(df["datetime"]).dt.tz_localize(None)
    df = df.sort_values("dt_ns").drop_duplicates("dt_ns", keep="last").reset_index(drop=True)
    return df


def _load_stat_profile(sym: str, timeframe: str) -> dict:
    tf = _tf_norm(timeframe)
    p = FEATURE_DIR / sym / tf / "stat_profile.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def _clean_log_ret(df: pd.DataFrame) -> np.ndarray:
    """用剔除换月 jump_flag 隔夜假跳空的日内收益替代换月 bar 收益，防止假价差回归。"""
    if "log_ret" in df.columns:
        lr = pd.to_numeric(df["log_ret"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
    else:
        c = np.maximum(df["close"].to_numpy(dtype=float), 1e-8)
        lr = np.concatenate(([0.0], np.diff(np.log(c))))
    if "jump_flag" in df.columns and "intraday_ret" in df.columns:
        jf = pd.to_numeric(df["jump_flag"], errors="coerce").fillna(0).to_numpy(dtype=int) == 1
        ir = pd.to_numeric(df["intraday_ret"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
        lr = np.where(jf, ir, lr)
    return lr


def _compute_pca(corr_mat: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    vals, vecs = np.linalg.eigh(corr_mat)
    idx = np.argsort(vals)[::-1]
    vals = np.maximum(vals[idx], 0.0)
    vecs = vecs[:, idx]
    if np.sum(vecs[:, 0]) < 0:
        vecs[:, 0] *= -1.0
    return vals, vecs


def discover_market_groups(
    timeframe: str = "1day",
    min_bars: int = 2000,
    corr_dist_threshold: float = 0.58,
    min_group_size: int = 2,
    out_dir: Optional[Path] = None,
) -> dict:
    """
    全市场 Dev-Only 自然关联品种组发现与评分:
      1) 过滤质量异常 (has_quality_alert) 与短历史品种 (n_bars < min_bars)
      2) 对各自 Dev 期末时间取公共 Dev 截止日 (绝不碰 Holdout)
      3) 基于 Dev 剔除换月跳空后的收益相关矩阵做层次聚类 (Average Linkage, d = 1 - corr)
      4) 按 PC1 解释方差、组内均相关、最大冗余度、流动性与时段同步性打分排序
    """
    tf = _tf_norm(timeframe)
    if tf == "1h" and min_bars == 2000:
        min_bars = 12000

    eligible: List[dict] = []
    series_map: Dict[str, pd.Series] = {}
    dev_cutoff_dates: List[pd.Timestamp] = []
    hours_map: Dict[str, set] = {}

    for vdir in sorted(FEATURE_DIR.iterdir()):
        if not vdir.is_dir() or not vdir.name.endswith("主连"):
            continue
        sym = vdir.name
        prof = _load_stat_profile(sym, tf)
        if not prof or prof.get("has_quality_alert", False):
            continue
        if int(prof.get("n_bars", 0)) < int(min_bars):
            continue
        df = _load_variety_features(sym, tf)
        sp = compute_dev_holdout_split(len(df), tf, allow_short_history=True)
        if not sp["sufficient"]:
            continue
        de = int(sp["dev_end"])
        dev_dt_end = df["dt_ns"].iloc[de - 1]
        dev_cutoff_dates.append(dev_dt_end)

        lr = _clean_log_ret(df)
        s = pd.Series(lr[:de], index=df["dt_ns"].iloc[:de], name=sym)
        series_map[sym] = s
        hours_map[sym] = set(df["dt_ns"].dt.hour.unique().tolist())
        eligible.append({
            "variety": sym,
            "code": prof.get("主连代码", ""),
            "n_bars": int(len(df)),
            "dev_end_dt": str(dev_dt_end),
            "avg_volume": float(prof.get("avg_volume", 0.0) or 0.0),
            "er_20_mean": float(prof.get("er_20_mean", 0.0) or 0.0),
        })

    if len(eligible) < 3:
        return {"timeframe": tf, "eligible_count": len(eligible), "groups": []}

    # 统一截断到最早的 Dev 截止日，确保全市场截面相关性完全不泄露任何成员的 Holdout
    global_dev_end = min(dev_cutoff_dates)
    panel = pd.DataFrame({k: s[s.index <= global_dev_end] for k, s in series_map.items()})
    panel = panel.sort_index()
    # pairwise correlation requiring at least 60% overlap of non-na bars
    min_p = max(int(len(panel) * 0.6), 150)
    corr_df = panel.corr(min_periods=min_p).fillna(0.0)
    syms = list(corr_df.columns)
    cmat = corr_df.to_numpy(dtype=float)
    np.fill_diagonal(cmat, 1.0)
    # Clip to [-1, 1] and distance = 1 - corr (negative corr -> dist > 1)
    dist_mat = np.clip(1.0 - cmat, 0.0, 2.0)
    np.fill_diagonal(dist_mat, 0.0)
    condensed = squareform(dist_mat, checks=False)
    z_link = linkage(condensed, method="average")
    labels = fcluster(z_link, t=float(corr_dist_threshold), criterion="distance")

    elig_map = {e["variety"]: e for e in eligible}
    clusters: Dict[int, List[str]] = {}
    for sym, cid in zip(syms, labels):
        clusters.setdefault(int(cid), []).append(sym)

    group_rows: List[dict] = []
    for cid, members in sorted(clusters.items()):
        if len(members) < min_group_size:
            continue
        sub_corr = corr_df.loc[members, members].to_numpy(dtype=float)
        n_m = len(members)
        triu_idx = np.triu_indices(n_m, k=1)
        pair_corrs = sub_corr[triu_idx]
        vals, vecs = _compute_pca(sub_corr)
        pc1_pct = float(vals[0] / max(np.sum(vals), 1e-12) * 100.0)
        pc2_pct = float(vals[1] / max(np.sum(vals), 1e-12) * 100.0) if n_m >= 2 else 0.0

        # 组内夜盘小时覆盖同步率
        union_hrs = set().union(*(hours_map[m] for m in members))
        inter_hrs = set.intersection(*(hours_map[m] for m in members))
        hr_sync = float(len(inter_hrs) / max(len(union_hrs), 1))

        # 冗余对检测 (corr >= 0.80)
        redundant_pairs = []
        for i in range(n_m):
            for j in range(i + 1, n_m):
                if sub_corr[i, j] >= 0.80:
                    redundant_pairs.append(f"{members[i]}↔{members[j]}({sub_corr[i, j]:.2f})")

        # 推荐代表 (在各自局部簇中成交量最高者)
        reps = _select_cluster_representatives(members, corr_df.loc[members, members], elig_map, rep_corr_thresh=0.82)
        min_vol = min(elig_map[m]["avg_volume"] for m in members)
        mean_corr = float(np.mean(pair_corrs))
        min_corr = float(np.min(pair_corrs))
        max_corr = float(np.max(pair_corrs))

        # 综合适宜度评分: 高组内平均相关 + 高 PC1 共识 + 高时段同步 + 充足流动性 - 冗余惩罚
        suit_score = (
            mean_corr * 50.0
            + (pc1_pct / 100.0) * 30.0
            + hr_sync * 15.0
            + (5.0 if min_vol >= (10000.0 if tf == "1day" else 2000.0) else 0.0)
            - 3.0 * len(redundant_pairs)
        )
        group_rows.append({
            "cluster_id": cid,
            "size": n_m,
            "members": " | ".join(members),
            "recommended_reps": " | ".join(reps),
            "mean_corr": round(mean_corr, 3),
            "min_corr": round(min_corr, 3),
            "max_corr": round(max_corr, 3),
            "pc1_var_pct": round(pc1_pct, 1),
            "pc2_var_pct": round(pc2_pct, 1),
            "hour_sync_ratio": round(hr_sync, 3),
            "min_avg_volume": round(min_vol, 1),
            "redundant_pairs": "; ".join(redundant_pairs) if redundant_pairs else "None",
            "suitability_score": round(suit_score, 2),
        })

    group_rows.sort(key=lambda r: r["suitability_score"], reverse=True)
    res = {
        "timeframe": tf,
        "global_dev_end": str(global_dev_end),
        "eligible_varieties_count": len(eligible),
        "corr_dist_threshold": float(corr_dist_threshold),
        "groups_found": len(group_rows),
        "groups": group_rows,
    }
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(group_rows).to_csv(out_dir / f"market_clusters_{tf}_dev.csv", index=False, encoding="utf-8-sig")
    return res


def _select_cluster_representatives(
    members: Sequence[str],
    sub_corr_df: pd.DataFrame,
    elig_map: Dict[str, dict],
    rep_corr_thresh: float = 0.82,
) -> List[str]:
    """组内若存在高度共线簇 (corr >= 0.82)，每簇保留均成交量最高者作为正交代表。"""
    if len(members) <= 1:
        return list(members)
    cmat = np.clip(sub_corr_df.to_numpy(dtype=float), -1.0, 1.0)
    dist = np.clip(1.0 - cmat, 0.0, 2.0)
    np.fill_diagonal(dist, 0.0)
    z = linkage(squareform(dist, checks=False), method="complete")
    sub_lbls = fcluster(z, t=1.0 - rep_corr_thresh, criterion="distance")
    by_lbl: Dict[int, List[str]] = {}
    for m, lb in zip(members, sub_lbls):
        by_lbl.setdefault(int(lb), []).append(m)
    reps = []
    for _, grp in sorted(by_lbl.items()):
        best = max(grp, key=lambda s: elig_map.get(s, {}).get("avg_volume", 0.0))
        reps.append(best)
    return reps


def align_group_to_target(
    target_sym: str,
    aux_syms: Sequence[str],
    timeframe: str = "1day",
    dev_only: bool = True,
) -> dict:
    """
    以 target_sym 时间轴为主轴对齐全部辅助品种:
      - dev_only=True 时严格按 target 的 compute_dev_holdout_split 截断 [:dev_end]
      - 对每个辅助品种用 merge_asof(..., direction='backward') 仅引用 <= target_dt 的已收盘 bar
        绝对禁止前视或丢失目标品种 K 线。
    """
    tf = _tf_norm(timeframe)
    t_df_full = _load_variety_features(target_sym, tf)
    sp = compute_dev_holdout_split(len(t_df_full), tf, allow_short_history=True)
    dev_end = int(sp["dev_end"])
    end_idx = dev_end if dev_only else len(t_df_full)
    t_df = t_df_full.iloc[:end_idx].copy().reset_index(drop=True)
    t_dt_max = t_df["dt_ns"].iloc[-1]

    all_syms = [target_sym] + [s for s in aux_syms if s != target_sym]
    clean_ret_df = pd.DataFrame({target_sym: _clean_log_ret(t_df)}, index=t_df.index)
    close_df = pd.DataFrame({target_sym: t_df["close"].to_numpy(dtype=float)}, index=t_df.index)
    er20_df = pd.DataFrame({target_sym: pd.to_numeric(t_df.get("er_20", np.nan), errors="coerce").to_numpy(dtype=float)}, index=t_df.index)
    natr_df = pd.DataFrame({target_sym: pd.to_numeric(t_df.get("natr_14", np.nan), errors="coerce").to_numpy(dtype=float)}, index=t_df.index)
    ov_df = pd.DataFrame({target_sym: pd.to_numeric(t_df.get("overnight_ret", 0.0), errors="coerce").fillna(0.0).to_numpy(dtype=float)}, index=t_df.index)

    align_stats: Dict[str, dict] = {}
    t_dts = t_df[["dt_ns"]].copy()
    t_set = set(t_df["dt_ns"])

    for aux in aux_syms:
        if aux == target_sym:
            continue
        adf = _load_variety_features(aux, tf)
        # 先在辅助品种自身切分出 <= target_dt_max 的严格因果段
        adf = adf[adf["dt_ns"] <= t_dt_max].copy().reset_index(drop=True)
        adf["clean_ret"] = _clean_log_ret(adf)
        adf["aux_dt"] = adf["dt_ns"]
        adf_set = set(adf["dt_ns"])
        exact_overlap = len(t_set & adf_set)

        keep_cols = ["dt_ns", "aux_dt", "close", "clean_ret"]
        for extra in ("er_20", "natr_14", "overnight_ret"):
            if extra not in adf.columns:
                adf[extra] = np.nan
            keep_cols.append(extra)

        tol = pd.Timedelta(days=1) if tf == "1day" else pd.Timedelta(hours=2)
        merged = pd.merge_asof(
            t_dts, adf[keep_cols], on="dt_ns", direction="backward", tolerance=tol,
        )
        asof_shifted = int((merged["aux_dt"].notna() & (merged["aux_dt"] != merged["dt_ns"])).sum())
        # Note: if aux bar wasn't updated at exact same bar (e.g. SHFE missing hour), clean_ret must be 0 on stale bar!
        stale_mask = merged["aux_dt"].isna() | (merged["aux_dt"] != merged["dt_ns"])
        cr = merged["clean_ret"].fillna(0.0).to_numpy(dtype=float)
        cr = np.where(stale_mask.to_numpy(dtype=bool), 0.0, cr)

        clean_ret_df[aux] = cr
        close_df[aux] = merged["close"].ffill().to_numpy(dtype=float)
        er20_df[aux] = pd.to_numeric(merged["er_20"], errors="coerce").ffill().to_numpy(dtype=float)
        natr_df[aux] = pd.to_numeric(merged["natr_14"], errors="coerce").ffill().to_numpy(dtype=float)
        ov_val = np.where(stale_mask.to_numpy(dtype=bool), 0.0, pd.to_numeric(merged["overnight_ret"], errors="coerce").fillna(0.0).to_numpy(dtype=float))
        ov_df[aux] = ov_val

        align_stats[aux] = {
            "target_bars": int(len(t_df)),
            "exact_overlap_bars": int(exact_overlap),
            "exact_overlap_ratio": round(float(exact_overlap / max(len(t_df), 1)), 4),
            "asof_fallback_bars": asof_shifted,
            "missing_beyond_tol_bars": int(merged["aux_dt"].isna().sum()),
        }

    return {
        "target_sym": target_sym,
        "aux_syms": [s for s in aux_syms if s != target_sym],
        "all_syms": all_syms,
        "timeframe": tf,
        "dev_only": bool(dev_only),
        "dev_end": dev_end,
        "split": sp,
        "target_df": t_df,
        "clean_ret_df": clean_ret_df,
        "close_df": close_df,
        "er20_df": er20_df,
        "natr_df": natr_df,
        "overnight_ret_df": ov_df,
        "align_stats": align_stats,
    }


def audit_variety_group(
    target_sym: str,
    aux_syms: Sequence[str],
    timeframe: str = "1day",
) -> dict:
    """Stage 0 关联品种组评估体检 (严格 Dev-Only)."""
    bundle = align_group_to_target(target_sym, aux_syms, timeframe=timeframe, dev_only=True)
    tf = bundle["timeframe"]
    syms = bundle["all_syms"]
    rets = bundle["clean_ret_df"]

    corr_df = rets.corr().round(4)
    cmat = corr_df.to_numpy(dtype=float)
    vals, vecs = _compute_pca(cmat)
    tot_v = max(float(np.sum(vals)), 1e-12)
    var_pct = [round(float(v / tot_v * 100.0), 2) for v in vals]

    elig_map = {}
    quality_alerts = []
    for s in syms:
        pr = _load_stat_profile(s, tf)
        elig_map[s] = {"avg_volume": float(pr.get("avg_volume", 0.0) or 0.0)}
        if pr.get("has_quality_alert", False):
            quality_alerts.append(s)

    reps = _select_cluster_representatives(syms, corr_df, elig_map, rep_corr_thresh=0.82)
    pc1_loadings = {syms[i]: round(float(vecs[i, 0]), 4) for i in range(len(syms))}
    pc2_loadings = {syms[i]: round(float(vecs[i, 1]), 4) for i in range(len(syms))} if len(syms) >= 2 else {}

    # 相对目标品种相关性排序 & 高冗余警告
    target_corrs = {s: round(float(corr_df.loc[target_sym, s]), 4) for s in syms if s != target_sym}
    redundant = []
    for i in range(len(syms)):
        for j in range(i + 1, len(syms)):
            if cmat[i, j] >= 0.80:
                redundant.append({"pair": f"{syms[i]}↔{syms[j]}", "corr": round(float(cmat[i, j]), 4)})

    return {
        "target_sym": target_sym,
        "group_syms": syms,
        "timeframe": tf,
        "dev_bars": int(len(bundle["target_df"])),
        "dev_as_of": str(bundle["target_df"]["dt_ns"].iloc[-1]),
        "quality_alerts": quality_alerts,
        "align_stats": bundle["align_stats"],
        "corr_with_target": target_corrs,
        "corr_matrix": corr_df.to_dict(),
        "pca_var_explained_pct": var_pct,
        "pc1_loadings": pc1_loadings,
        "pc2_loadings": pc2_loadings,
        "redundant_pairs_ge_080": redundant,
        "recommended_orthogonal_reps": reps,
    }


def _forward_exec_bps(target_df: pd.DataFrame, horizons: Tuple[int, ...]) -> Tuple[Dict[int, np.ndarray], Dict[int, float]]:
    """计算目标品种次根 Open -> 第 h 根 Close 前向执行收益 (bps) 与无条件漂移基线."""
    o = target_df["open"].to_numpy(dtype=float)
    c = target_df["close"].to_numpy(dtype=float)
    entry = np.concatenate((o[1:], [np.nan]))
    ok_e = np.isfinite(entry) & (entry > 0)
    fwd: Dict[int, np.ndarray] = {}
    drift: Dict[int, float] = {}
    for hz in horizons:
        ex = np.concatenate((c[hz:], np.full(hz, np.nan)))
        r = np.where(ok_e & np.isfinite(ex), (ex - entry) / np.maximum(entry, 1e-8) * 10000.0, np.nan)
        fwd[hz] = r
        drift[hz] = float(np.nanmean(r)) if np.isfinite(r).any() else 0.0
    return fwd, drift


def compute_cross_group_l3_matrix(
    target_sym: str,
    aux_syms: Sequence[str],
    timeframe: str = "1day",
    lookbacks: Tuple[int, ...] = (1, 3, 5, 10, 20),
    horizons: Tuple[int, ...] = (1, 3, 5, 10, 20),
) -> pd.DataFrame:
    """
    Stage 1 跨合约/跨组 L3 条件行为发现矩阵 (严格 Dev-Only):
      检验 4 大类跨品种原语在目标品种未来收益上是否存在显著高原 (与单品种 Momentum 对比):
        0. Single_Momentum_<target>            : 单品种基准动量 (作为参照标尺)
        1. Pair_RelDiv_Cont_<aux> / Revert     : 辅助强弱偏离 zRet_aux - zRet_tgt (±1.5σ)
        2. Pair_LeadShock_<aux>                : 辅助单Bar冲击 >=1.5σ 且目标滞后(|z|<1.0)
        3. Group_Consensus_Mom                 : 全体组员同向共识度 >= 75% 的顺势动量
        4. Group_Idio_Revert                   : 目标剥离板块β后特异残差极端偏离(±1.5σ)均值回归
        5. Group_ChainSpread_PC2               : 产业结构剪刀差 (PC2 正负组均值差异 ±1.5σ)
    """
    bundle = align_group_to_target(target_sym, aux_syms, timeframe=timeframe, dev_only=True)
    tf = bundle["timeframe"]
    t_df = bundle["target_df"]
    rets = bundle["clean_ret_df"]
    syms = bundle["all_syms"]
    aux_list = bundle["aux_syms"]
    n_len = len(t_df)

    max_lb = max(lookbacks)
    max_h = max(horizons)
    vol_win = 60 if tf == "1day" else 120
    warmup = max(max_lb + vol_win, 90)
    if n_len < warmup + max_h + 30:
        return pd.DataFrame()

    fwd_bps, drift_bps = _forward_exec_bps(t_df, horizons)
    valid_mask = (np.arange(n_len) >= warmup) & (np.arange(n_len) < n_len - max_h)

    # 预先计算各成员单Bar波动率(严格滞后 t-1)与滚动 n 期对数收益
    bar_sigma: Dict[str, np.ndarray] = {}
    roll_ret: Dict[Tuple[str, int], np.ndarray] = {}
    z_ret: Dict[Tuple[str, int], np.ndarray] = {}
    all_lbs = sorted(set(lookbacks) | {1})
    for s in syms:
        r_ser = rets[s]
        sig1 = r_ser.rolling(vol_win, min_periods=20).std(ddof=1).shift(1).to_numpy(dtype=float)
        bar_sigma[s] = sig1
        for lb in all_lbs:
            rr = r_ser.rolling(lb, min_periods=lb).sum().to_numpy(dtype=float)
            roll_ret[(s, lb)] = rr
            scale = np.where(np.isfinite(sig1) & (sig1 > 1e-12), sig1 * np.sqrt(float(lb)), np.nan)
            z_ret[(s, lb)] = np.where(np.isfinite(scale), rr / scale, np.nan)

    # PC2 加载方向 (仅在严格 Dev 窗口统计得到正负簇划分, 若全同号则不测 PC2)
    audit = audit_variety_group(target_sym, aux_syms, timeframe=tf)
    pos_cluster = [s for s, v in audit["pc2_loadings"].items() if v >= 0.15]
    neg_cluster = [s for s, v in audit["pc2_loadings"].items() if v <= -0.15]

    rows = []

    def _eval_sig(prim: str, scope: str, lb: int, sig_arr: np.ndarray):
        idxs = np.where(valid_mask & np.isfinite(sig_arr) & (sig_arr != 0))[0]
        if len(idxs) < 20:
            return
        for hz in horizons:
            r_raw = fwd_bps[hz][idxs]
            ok = np.isfinite(r_raw)
            if np.sum(ok) < 20:
                return
            s_ok = sig_arr[idxs][ok]
            r_ok = r_raw[ok]
            strat = s_ok * r_ok
            excess = s_ok * (r_ok - drift_bps[hz])
            t_val = st._nw_tstat(strat, max_lag=hz)
            rows.append({
                "timeframe": tf,
                "scope": scope,
                "primitive": prim,
                "lookback_n": int(lb),
                "horizon_h": int(hz),
                "n_obs": int(len(strat)),
                "mean_bps": round(float(np.mean(strat)), 2),
                "excess_vs_drift_bps": round(float(np.mean(excess)), 2),
                "hit_rate": round(float(np.mean(strat > 0)), 4),
                "nw_t_stat": round(t_val, 2),
                "is_sig_2t": bool(abs(t_val) >= 2.0),
            })

    # 0. 单品种自身 Momentum 参照基准
    for lb in lookbacks:
        rr_t = roll_ret[(target_sym, lb)]
        sig_self = np.where(rr_t > 0, 1.0, np.where(rr_t < 0, -1.0, 0.0))
        _eval_sig(f"Single_Mom_{target_sym}", "Single", lb, sig_self)

    # 1. 双品种相对强弱偏离 (z_aux - z_tgt) & 辅助领先冲击溢出
    for aux in aux_list:
        for lb in lookbacks:
            diff_z = z_ret[(aux, lb)] - z_ret[(target_sym, lb)]
            # 正偏离(aux强于tgt)做多追涨补涨 (+1), 或若均值回归则呈现显著负 mean_bps / nw_t
            sig_div = np.where(diff_z >= 1.25, 1.0, np.where(diff_z <= -1.25, -1.0, 0.0))
            _eval_sig(f"Pair_RelDiv_Catchup_{aux}", f"Pair({aux})", lb, sig_div)

        # 辅助品种单bar极端冲击溢出 (target 滞后未跟上)
        sh_aux = z_ret[(aux, 1)]
        sh_tgt = z_ret[(target_sym, 1)]
        sig_shock = np.where(
            (sh_aux >= 1.5) & (np.abs(sh_tgt) < 1.0), 1.0,
            np.where((sh_aux <= -1.5) & (np.abs(sh_tgt) < 1.0), -1.0, 0.0)
        )
        _eval_sig(f"Pair_LeadShock_{aux}", f"Pair({aux})", 1, sig_shock)

    # 2. 板块组多空共识投票 & 目标品种特异残差回归
    if len(aux_list) >= 1:
        n_mem = len(syms)
        need_votes = int(np.ceil(0.75 * n_mem))
        for lb in lookbacks:
            signs = np.column_stack([np.sign(roll_ret[(s, lb)]) for s in syms])
            up_cnt = np.sum(signs > 0, axis=1)
            dn_cnt = np.sum(signs < 0, axis=1)
            sig_cons = np.where(up_cnt >= need_votes, 1.0, np.where(dn_cnt >= need_votes, -1.0, 0.0))
            _eval_sig(f"Group_ConsensusMom({need_votes}/{n_mem})", f"Group(N={n_mem})", lb, sig_cons)

            # 剥离辅助组等权均值 (或自身组 Beta) 后的目标特异残差均值回归:
            # Idio = z_tgt - mean(z_aux) -> 极端正残差做空回归 (-1), 极端负残差做多回归 (+1)
            z_aux_mean = np.nanmean(np.column_stack([z_ret[(a, lb)] for a in aux_list]), axis=1)
            idio_z = z_ret[(target_sym, lb)] - z_aux_mean
            sig_idio_rev = np.where(idio_z <= -1.25, 1.0, np.where(idio_z >= 1.25, -1.0, 0.0))
            _eval_sig("Group_Idio_Revert", f"Group(N={n_mem})", lb, sig_idio_rev)

            # 3. 产业链结构剪刀差 PC2 (若有正负两簇)
            if pos_cluster and neg_cluster:
                z_pos = np.nanmean(np.column_stack([z_ret[(s, lb)] for s in pos_cluster]), axis=1)
                z_neg = np.nanmean(np.column_stack([z_ret[(s, lb)] for s in neg_cluster]), axis=1)
                spread_z = z_pos - z_neg
                # 若 target 在 pos_cluster，检验“炉料相对成材过强时”后续走势
                sgn = -1.0 if target_sym in pos_cluster else 1.0
                sig_pc2 = np.where(spread_z >= 1.25, sgn, np.where(spread_z <= -1.25, -sgn, 0.0))
                _eval_sig("Group_ChainSpread_PC2_Rev", f"Group(N={n_mem})", lb, sig_pc2)

    return pd.DataFrame(rows)


def evaluate_cross_strategy_dev(
    target_sym: str,
    aux_syms: Sequence[str],
    timeframe: str,
    base_name: str,
    base_pos_fn: Callable[[pd.DataFrame], np.ndarray],
    cross_gate_fn: Callable[[dict], Tuple[np.ndarray, np.ndarray]],
    gate_mode: str = "state_gate",
    placebo_aux_syms: Optional[Sequence[str]] = None,
    n_rand: int = 30,
    seed: int = 42,
) -> dict:
    """
    Stage 2/3 跨品种组策略增量验证 (严格 Dev-Only + 真实品种手续费 + 三重防伪):
      1) 单品种基准 PK: 对比 pure base_pos vs gated cross_pos
      2) 同暴露随机门控: evaluate_gate_with_exposure_control(..., random_method='exposure_shift')
      3) 留一法 (Leave-One-Out): 依次剔除一个 aux_sym 检查是否严重依赖单个偶然品种 (N>=2时)
      4) 组安慰剂检验 (Placebo Test): 替换为无关品种看是否仍能产生类似增益
    """
    bundle = align_group_to_target(target_sym, aux_syms, timeframe=timeframe, dev_only=True)
    tf = bundle["timeframe"]
    t_df = bundle["target_df"]
    dev_end = len(t_df)
    ann = estimate_train_ann_factor(t_df, dev_end, tf)
    start_idx = 90 if tf == "1day" else 150

    pos_base = np.asarray(base_pos_fn(t_df), dtype=np.int8)
    cond_l, cond_s = cross_gate_fn(bundle)

    ec = st.evaluate_gate_with_exposure_control(
        pos_base, cond_l, t_df, start_idx, dev_end, ann,
        cond_short_b=cond_s, gate_mode=gate_mode,
        variety=target_sym, random_method="exposure_shift", n_rand=n_rand, seed=seed,
    )
    pos_cross = st.apply_gate_structure(pos_base, cond_l, cond_s, mode=gate_mode)
    dg_base = sd.diagnose_python_strategy(
        pos_base, t_df, start_idx, dev_end, ann, timeframe=tf, variety=target_sym,
    )
    dg_cross = sd.diagnose_python_strategy(
        pos_cross, t_df, start_idx, dev_end, ann, timeframe=tf, variety=target_sym, base_pos_a=pos_base,
    )

    # Leave-One-Out 留一法检验
    loo_results = {}
    if len(bundle["aux_syms"]) >= 2:
        for drop_s in bundle["aux_syms"]:
            sub_aux = [a for a in bundle["aux_syms"] if a != drop_s]
            sub_b = align_group_to_target(target_sym, sub_aux, timeframe=tf, dev_only=True)
            sl, ss = cross_gate_fn(sub_b)
            sub_pos = st.apply_gate_structure(pos_base, sl, ss, mode=gate_mode)
            sub_dg = sd.diagnose_python_strategy(
                sub_pos, t_df, start_idx, dev_end, ann, timeframe=tf, variety=target_sym,
            )
            loo_results[f"drop_{drop_s}"] = sub_dg["overall"]["sharpe"]

    # Group Placebo Test (替换为无关品种组)
    placebo_res = None
    if placebo_aux_syms:
        pb = align_group_to_target(target_sym, placebo_aux_syms, timeframe=tf, dev_only=True)
        pl, ps = cross_gate_fn(pb)
        p_ec = st.evaluate_gate_with_exposure_control(
            pos_base, pl, t_df, start_idx, dev_end, ann,
            cond_short_b=ps, gate_mode=gate_mode,
            variety=target_sym, random_method="exposure_shift", n_rand=min(n_rand, 15), seed=seed + 1,
        )
        placebo_res = {
            "placebo_syms": list(placebo_aux_syms),
            "placebo_sharpe": p_ec["gated_ab"]["sharpe"],
            "placebo_calmar": p_ec["gated_ab"]["calmar"],
            "placebo_beats_rand": p_ec["random_gate_control"]["ab_beats_rand_prob"],
        }

    base_sr = ec["base_a"]["sharpe"] or 0.0
    cross_sr = ec["gated_ab"]["sharpe"] or 0.0
    beats_rand = ec["random_gate_control"].get("ab_beats_rand_prob") or 0.0
    uplift_beats_rand = ec["random_gate_control"].get("ab_uplift_beats_rand_prob")
    plac_sr = placebo_res["placebo_sharpe"] if placebo_res and placebo_res["placebo_sharpe"] is not None else -99.0

    passed_hurdle = (
        cross_sr > base_sr + 0.05
        and beats_rand >= 0.65
        and (placebo_res is None or cross_sr > plac_sr + 0.03)
        and "Type_G_Sparse_Signals" not in dg_cross["failure_tags"]
    )

    exp_hold_pnl = float(ec["benchmarks"].get("exposure_matched_hold_pnl") or 0.0)
    return {
        "target_sym": target_sym,
        "aux_syms": list(bundle["aux_syms"]),
        "timeframe": tf,
        "base_name": base_name,
        "gate_mode": gate_mode,
        "base_overall": dg_base["overall"],
        "base_tags": dg_base["failure_tags"],
        "cross_overall": dg_cross["overall"],
        "cross_tags": dg_cross["failure_tags"],
        "counterfactual": dg_cross["gate_counterfactual"],
        "beats_rand_prob": beats_rand,
        "uplift_beats_rand_prob": uplift_beats_rand,
        "rand_mean_sharpe": ec["random_gate_control"]["rand_mean_sharpe"],
        "alpha_vs_exp_base": round((ec["base_a"]["total_pnl"] or 0.0) - exp_hold_pnl, 1),
        "alpha_vs_exp_cross": round(float(ec["benchmarks"].get("timing_alpha_pnl_vs_exp_hold") or 0.0), 1),
        "leave_one_out_sharpes": loo_results,
        "placebo": placebo_res,
        "passed_dev_hurdle": bool(passed_hurdle),
    }


def log_cross_trial(
    group_label: str,
    target_sym: str,
    timeframe: str,
    stage: str,
    candidate_name: str,
    status: str,
    dev_sharpe: Optional[float] = None,
    base_sharpe: Optional[float] = None,
    beats_rand: Optional[float] = None,
    placebo_sharpe: Optional[float] = None,
    reason: str = "",
    out_dir: Path = CROSS_WORKSPACE_DIR,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "cross_research_trials.csv"
    header = [
        "timestamp_utc", "group_label", "target_sym", "timeframe", "stage",
        "candidate_name", "status", "dev_sharpe", "base_sharpe", "beats_rand", "placebo_sharpe", "reason",
    ]
    write_hdr = not log_path.exists()
    with log_path.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if write_hdr:
            w.writerow(header)
        w.writerow([
            datetime.now(timezone.utc).isoformat(),
            group_label, target_sym, timeframe, stage, candidate_name, status,
            "" if dev_sharpe is None else round(float(dev_sharpe), 4),
            "" if base_sharpe is None else round(float(base_sharpe), 4),
            "" if beats_rand is None else round(float(beats_rand), 4),
            "" if placebo_sharpe is None else round(float(placebo_sharpe), 4),
            reason,
        ])
    return log_path


def build_per_variety_group_table(
    timeframe: str = "1day",
    min_corr: float = 0.42,
    weak_corr_floor: float = 0.35,
    redundant_corr_thresh: float = 0.86,
    max_aux: int = 4,
    min_overlap_ratio: float = 0.85,
    min_hour_sync: float = 0.85,
    min_aux_avg_vol: Optional[float] = None,
    out_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """
    面向全市场 88 个单品种生成“目标品种 -> 专属关联品种组”记录表 (严格 Dev-Only):
      - 对每个目标品种 T，仅在其自身 [:dev_end_T] 窗口内评估辅助候选 A
      - 过滤条件: 无质量告警 + 辅助流动性达标 + 在 T 的 Dev 窗内对齐覆盖率 >= 85% (+ 1h 时段同步率 >= 85%)
      - 正交贪心去冗余: 若候选 A 与已选成员相关 >= 0.86 (如热卷↔螺纹 0.93)，则跳过克隆品并记录在 raw 池中，保留最多 max_aux 个正交锚
      - 即使孤立品种 (max_corr < 0.35) 或异常品种也如实记录在 88 行总表中，绝不遗漏。
    """
    tf = _tf_norm(timeframe)
    if min_aux_avg_vol is None:
        min_aux_avg_vol = 5000.0 if tf == "1day" else 1000.0
    min_dev_bars = 150 if tf == "1day" else 800

    # 1. 一次性加载全市场 88 品种的基础 Dev 切片与统计画像
    v_dirs = sorted(d for d in FEATURE_DIR.iterdir() if d.is_dir() and d.name.endswith("主连"))
    loaded: Dict[str, dict] = {}
    for d in v_dirs:
        sym = d.name
        prof = _load_stat_profile(sym, tf)
        df = _load_variety_features(sym, tf, usecols=["datetime", "volume", "log_ret", "intraday_ret", "jump_flag"])
        sp = compute_dev_holdout_split(len(df), tf, allow_short_history=True)
        de = int(sp["dev_end"])
        lr = _clean_log_ret(df)
        ser_full = pd.Series(lr, index=df["dt_ns"])
        tail_w = 250 if tf == "1day" else 1000
        dev_vol_all = pd.to_numeric(df["volume"].iloc[:de], errors="coerce").fillna(0.0)
        dev_vol_slice = dev_vol_all.iloc[max(0, len(dev_vol_all) - tail_w) :]
        dev_avg_vol = float(dev_vol_all.mean()) if len(dev_vol_all) > 0 else 0.0
        dev_zero_vol = float((dev_vol_all <= 0).mean()) if len(dev_vol_all) > 0 else 1.0
        dev_tail_vol = float(dev_vol_slice.mean()) if len(dev_vol_slice) > 0 else 0.0
        dev_tail_zero_vol = float((dev_vol_slice <= 0).mean()) if len(dev_vol_slice) > 0 else 1.0
        loaded[sym] = {
            "sym": sym,
            "code": prof.get("主连代码", ""),
            "n_bars": int(len(df)),
            "dev_bars": de,
            "dev_end_dt": df["dt_ns"].iloc[de - 1] if de > 0 else df["dt_ns"].iloc[-1],
            "has_alert": bool(prof.get("has_quality_alert", False)),
            "avg_vol": dev_avg_vol,
            "dev_tail_vol": dev_tail_vol,
            "dev_tail_zero_vol": dev_tail_zero_vol,
            "zero_vol_ratio": dev_zero_vol,
            "ser_full": ser_full,
            "dt_set_full": set(df["dt_ns"]),
            "hours": set(df["dt_ns"].dt.hour.unique().tolist()),
        }

    # 构建公共对齐时间索引用于快速相关计算 (每个目标仅截取 <= dev_end_T; 剔除停盘/僵尸合约如郑煤)
    all_syms = sorted(loaded.keys())
    valid_aux_pool = [
        s for s in all_syms
        if (not loaded[s]["has_alert"])
        and (loaded[s]["avg_vol"] >= float(min_aux_avg_vol))
        and (loaded[s]["dev_tail_vol"] >= float(min_aux_avg_vol))
        and (loaded[s]["dev_tail_zero_vol"] <= 0.15)
        and (loaded[s]["zero_vol_ratio"] <= 0.10)
    ]
    master_panel = pd.DataFrame({s: loaded[s]["ser_full"] for s in all_syms}).sort_index()

    rows: List[dict] = []
    for tgt in all_syms:
        t_info = loaded[tgt]
        base_row = {
            "target_variety": tgt,
            "code": t_info["code"],
            "timeframe": tf,
            "n_bars_total": t_info["n_bars"],
            "dev_bars": t_info["dev_bars"],
            "dev_as_of": str(t_info["dev_end_dt"]),
            "target_avg_vol": round(t_info["avg_vol"], 1),
        }
        if t_info["has_alert"]:
            rows.append({
                **base_row,
                "group_tier": "Excluded_Quality_Alert",
                "orthogonal_group_size": 0,
                "orthogonal_aux_group": "",
                "raw_high_corr_pool": "",
                "max_corr": None,
                "mean_group_corr": None,
                "pc1_var_pct": None,
                "redundant_skipped": "",
                "notes": "目标品种存在停盘/零成交质量告警 (has_quality_alert=True)",
            })
            continue
        if t_info["dev_bars"] < min_dev_bars:
            rows.append({
                **base_row,
                "group_tier": "Insufficient_Dev_History",
                "orthogonal_group_size": 0,
                "orthogonal_aux_group": "",
                "raw_high_corr_pool": "",
                "max_corr": None,
                "mean_group_corr": None,
                "pc1_var_pct": None,
                "redundant_skipped": "",
                "notes": f"Dev 样本不足 ({t_info['dev_bars']} < {min_dev_bars})",
            })
            continue

        t_ser = t_info["ser_full"].iloc[: t_info["dev_bars"]]
        n_t = len(t_ser)
        t_hrs = t_info["hours"]
        aux_cands_all = [a for a in valid_aux_pool if a != tgt]
        if tf == "1h":
            aux_cands_all = [
                a for a in aux_cands_all
                if len(t_hrs & loaded[a]["hours"]) / max(len(t_hrs | loaded[a]["hours"]), 1) >= min_hour_sync
            ]

        # 仅取 <= dev_end_T 的切片, 绝不读取任何 Holdout 未来行
        panel = master_panel.loc[t_ser.index, [tgt] + aux_cands_all]
        ov_ratios = panel[aux_cands_all].notna().mean() if aux_cands_all else pd.Series(dtype=float)
        elig_aux = [a for a in aux_cands_all if float(ov_ratios.get(a, 0.0)) >= min_overlap_ratio]

        if not elig_aux:
            rows.append({
                **base_row,
                "group_tier": "Independent_No_Candidate",
                "orthogonal_group_size": 0,
                "orthogonal_aux_group": "",
                "raw_high_corr_pool": "",
                "max_corr": None,
                "mean_group_corr": None,
                "pc1_var_pct": None,
                "redundant_skipped": "",
                "notes": "无满足对齐覆盖与流动性门槛的辅助候选",
            })
            continue

        min_ov_p = max(int(n_t * 0.7), 80)
        corrs_t = panel[elig_aux].corrwith(panel[tgt]).dropna().sort_values(ascending=False)
        valid_counts = panel[list(corrs_t.index)].notna().sum()
        corrs_t = corrs_t[valid_counts >= min_ov_p]

        strong_cands = corrs_t[corrs_t >= min_corr]
        active_cands = (strong_cands if len(strong_cands) > 0 else corrs_t[corrs_t >= weak_corr_floor]).iloc[:12]

        # 只对进入候选池的 Top 12 计算小规模辅助品种间相关矩阵用于去冗余与 PCA
        top_names = list(active_cands.index)
        corr_df = panel[[tgt] + top_names].corr(min_periods=min_ov_p).fillna(0.0) if top_names else pd.DataFrame({tgt: [1.0]}, index=[tgt])

        # 正交贪心选择: 按相关度从高到低依次纳入, 与已选成员相关 >= redundant_corr_thresh 则判为同簇克隆跳过
        chosen: List[str] = []
        skipped: List[str] = []
        for aux_s, r_val in active_cands.items():
            if len(chosen) >= max_aux:
                break
            is_red = any(float(corr_df.loc[aux_s, c_s]) >= redundant_corr_thresh for c_s in chosen)
            if is_red:
                # 找出最相近的已选克隆母体
                parent = max(chosen, key=lambda c_s: float(corr_df.loc[aux_s, c_s]))
                skipped.append(f"{aux_s}(≈{parent} {float(corr_df.loc[aux_s, parent]):.2f})")
            else:
                chosen.append(aux_s)

        raw_pool_str = " | ".join(f"{s}({float(v):.2f})" for s, v in active_cands.head(6).items())
        max_r = float(corrs_t.iloc[0]) if len(corrs_t) > 0 else 0.0

        if not chosen:
            top1_name = str(corrs_t.index[0]) if len(corrs_t) > 0 else ""
            rows.append({
                **base_row,
                "group_tier": "Independent_No_Group",
                "orthogonal_group_size": 0,
                "orthogonal_aux_group": "",
                "raw_high_corr_pool": "",
                "max_corr": round(max_r, 3),
                "mean_group_corr": None,
                "pc1_var_pct": None,
                "redundant_skipped": "",
                "notes": f"最高相关仅 {top1_name}({max_r:.2f}) < {weak_corr_floor}，建议纯单品种独立研究",
            })
            continue

        group_syms = [tgt] + chosen
        sub_cmat = corr_df.loc[group_syms, group_syms].to_numpy(dtype=float)
        vals, _ = _compute_pca(sub_cmat)
        pc1_pct = float(vals[0] / max(np.sum(vals), 1e-12) * 100.0)
        mean_r_tgt = float(np.mean([float(corr_df.loc[tgt, s]) for s in chosen]))

        if len(chosen) >= 2 and mean_r_tgt >= 0.50:
            tier = "Strong_Sector_Group"
        elif max_r >= min_corr:
            tier = "Moderate_Pair_Or_Group"
        else:
            tier = "Weak_Pair_Observe"

        rows.append({
            **base_row,
            "group_tier": tier,
            "orthogonal_group_size": int(len(chosen)),
            "orthogonal_aux_group": " | ".join(chosen),
            "raw_high_corr_pool": raw_pool_str,
            "max_corr": round(max_r, 3),
            "mean_group_corr": round(mean_r_tgt, 3),
            "pc1_var_pct": round(pc1_pct, 1),
            "redundant_skipped": "; ".join(skipped) if skipped else "None",
            "notes": f"覆盖率≥{int(min_overlap_ratio*100)}%, 候选={len(elig_aux)}个",
        })

    out_df = pd.DataFrame(rows)
    tier_order = {
        "Strong_Sector_Group": 0,
        "Moderate_Pair_Or_Group": 1,
        "Weak_Pair_Observe": 2,
        "Independent_No_Group": 3,
        "Independent_No_Candidate": 4,
        "Insufficient_Dev_History": 5,
        "Excluded_Quality_Alert": 6,
    }
    out_df["_ord"] = out_df["group_tier"].map(lambda x: tier_order.get(x, 9))
    out_df = out_df.sort_values(["_ord", "max_corr", "target_variety"], ascending=[True, False, True]).drop(columns=["_ord"]).reset_index(drop=True)

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_df.to_csv(out_dir / f"per_variety_groups_{tf}_dev.csv", index=False, encoding="utf-8-sig")
    return out_df
