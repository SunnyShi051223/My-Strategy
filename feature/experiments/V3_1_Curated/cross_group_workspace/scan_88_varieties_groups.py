# -*- coding: utf-8 -*-
"""
全市场 88 品种专属关联组扫描脚本 (严格 Dev-Only):
  产出固定保存在 feature/experiments/V3_1_Curated/cross_group_workspace/:
    - per_variety_groups_1day_dev.csv
    - per_variety_groups_1h_dev.csv
    - per_variety_groups_88_summary.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

import cross_group_toolkit as cg


def main():
    out_dir = cg.CROSS_WORKSPACE_DIR
    df_1d = cg.build_per_variety_group_table(timeframe="1day", out_dir=out_dir)
    df_1h = cg.build_per_variety_group_table(timeframe="1h", out_dir=out_dir)

    print(f"1day total rows: {len(df_1d)}")
    print("1day tiers:", df_1d["group_tier"].value_counts().to_dict())
    print(f"\n1h total rows: {len(df_1h)}")
    print("1h tiers:", df_1h["group_tier"].value_counts().to_dict())

    # 合并生成统一 88 品种双周期查阅手册 Markdown
    m = df_1d.merge(
        df_1h[["target_variety", "group_tier", "orthogonal_aux_group", "raw_high_corr_pool", "max_corr", "pc1_var_pct"]],
        on="target_variety",
        how="outer",
        suffixes=("_1d", "_1h"),
    )

    lines = [
        "# 全市场 88 品种专属关联品种组记录表（严格 Dev-Only）",
        "",
        "> **生成方式**：基于各自目标品种 Dev 窗口 `[:dev_end]` 内剔除换月跳空后的收益相关性、`>=85%` 区间覆盖、`1h >=85%` 时段同步、流动性过滤及 `corr >= 0.86` 正交贪心去冗余生成。绝不触碰 Holdout。",
        "",
        "## 一、 分级汇总统计",
        "",
        f"* **日线 (`1day`, 共 `{len(df_1d)}` 品种)**：" + " ｜ ".join(f"`{k}`: {v}" for k, v in df_1d["group_tier"].value_counts().items()),
        f"* **小时线 (`1h`, 共 `{len(df_1h)}` 品种)**：" + " ｜ ".join(f"`{k}`: {v}" for k, v in df_1h["group_tier"].value_counts().items()),
        "",
        "## 二、 88 品种逐一匹配明细表",
        "",
        "| # | 目标品种 | 代码 | 日线层级 | `1day` 推荐正交辅助组（去冗余 ≤4） | `1day` 原始高相关池 | 日线最大相关 / PC1 | `1h` 层级 | `1h` 推荐正交辅助组（含时段同步校验） |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for i, r in m.iterrows():
        mx = r["max_corr_1d"]
        pc = r["pc1_var_pct_1d"]
        c1d = f"{mx} / {pc}%" if (pd.notna(mx) and pd.notna(pc)) else (f"{mx} / —" if pd.notna(mx) else "—")
        grp_1d = str(r["orthogonal_aux_group_1d"]).replace(" | ", "、") if pd.notna(r["orthogonal_aux_group_1d"]) and r["orthogonal_aux_group_1d"] else "（无 / 独立）"
        raw_1d = str(r["raw_high_corr_pool_1d"]).replace(" | ", "、") if pd.notna(r["raw_high_corr_pool_1d"]) and r["raw_high_corr_pool_1d"] else "—"
        grp_1h = str(r["orthogonal_aux_group_1h"]).replace(" | ", "、") if pd.notna(r["orthogonal_aux_group_1h"]) and r["orthogonal_aux_group_1h"] else "（无 / 独立）"
        lines.append(
            f"| {i+1} | **{r['target_variety']}** | `{r['code']}` | `{r['group_tier_1d']}` | {grp_1d} | {raw_1d} | {c1d} | `{r['group_tier_1h']}` | {grp_1h} |"
        )

    md_path = out_dir / "per_variety_groups_88_summary.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print("\nSaved summary MD to:", md_path)

    print("\n=== 示例核心品种预览 (1day + 1h) ===")
    sample_syms = ["焦煤主连", "焦炭主连", "铁矿主连", "螺纹主连", "热卷主连", "烧碱主连", "纯碱主连", "沪铜主连", "沪金主连", "豆粕主连", "生猪主连"]
    sub = m[m["target_variety"].isin(sample_syms)]
    for _, r in sub.iterrows():
        print(f"  {r['target_variety']:8s} | 1d [{r['group_tier_1d']}]: {r['orthogonal_aux_group_1d']} (pool: {r['raw_high_corr_pool_1d']}) | 1h: {r['orthogonal_aux_group_1h']}")


if __name__ == "__main__":
    main()
