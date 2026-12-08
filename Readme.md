# My-Strategy：中国期货品种定量画像、行为原语研究与定制策略框架

本项目围绕 **88 个中国期货主连品种 × 双周期（`1day` / `1h`，行情截至 `2026-10-29`）**，构建了一套从 **底层微结构特征 → V3.1 样本外策略初筛 → AI 定量画像建档 → L3 行为原语发现与防泄漏 WT8 实盘闭环** 的完整投研工程体系。

* **当前版本与策略库**：`3.1.0-curated`（[strategy/](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/strategy/__init__.py) 共注册 **92** 个初筛策略，V3.1 核心正交池 **62** 个 × 3 方向 = **186** 候选；同时独立建有行为原语与退出积木模块 [custom_primitives.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/strategy/custom_primitives.py)，彻底摆脱固定指标库限制）。
* **初筛研究边界**：日线与小时线独立评估；固定 **1 手**不复利 50w 基准（`MULTIPLIER = 1.0`、`Val COST_PER_SIDE = 0.0`），保留单边策略；抗摩擦空间（`be_bps`、`3 bps` 参考净值）与流动性（`dev_avg_volume`）并列披露。
* **当前里程碑**：
  1. 已完成 **88 品种 × 双周期 V3.1 隔离回测与 Holdout 验收**，以及 **88 / 88 品种 AI 画像卡建档**（`P1: 25` / `P2: 20` / `P3: 43`）；
  2. 已完成 **焦煤 (`DCE.jm`)、烧碱 (`CZCE.sh`)、焦炭 (`DCE.j`)、沪铜 (`SHFE.cu`)** 四个品种的单品种定制实战与 WT8 真实换月验证；
  3. 已在全流程落地 **L3 行为矩阵前置、入场/退出解耦、`Type A~G` 失败归因与交易活跃度硬门槛**。
* **新智能体接手总入口**：如需将本仓库移交全新零上下文 Agent，请直接复制 [单品种策略研究方法流_SOP.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/%E5%8D%95%E5%93%81%E7%A7%8D%E7%AD%96%E7%95%A5%E7%A0%94%E7%A9%B6%E6%96%B9%E6%B3%95%E6%B5%81_SOP.md) 中的一键移交提示词。

---

## 一、整体投研流水线

```mermaid
flowchart TD
    D["data/<品种>/{1day,1hour}.csv<br/>88 品种原始行情 (截至 2026-10-29)"] --> S1["1. 行情质检与 90+ 维统计画像<br/>ts_features.csv · stat_profile.json · profile_summary"]
    S1 --> WF["2. V3.1 隔离滚动回测 (experiments/V3_1_Curated/)<br/>62 正交池×3方向 | 软先验(0.15) | 参数平台惩罚(0.25) | strategy_spec"]
    STRAT["strategy/ 初筛库 (92 注册) + custom_primitives.py (4原语×3退出)"] --> WF
    WF --> BC["3. 开发期消融与分级 + Holdout 诊断验收<br/>ablation/ · behavior/ · holdout/ · 三类收益曲线图"]
    S1 --> AI["4. AI 定量画像与四大类适配建档<br/>llm_variety_profiler.py + variety_portrait_prompt.md"]
    BC --> AI
    AI --> CARDS["ai_portraits/cards/{P1,P2,P3}/<品种>.md<br/>88 品种画像卡与四大类策略优先级"]
    CARDS --> SOP["5. 单品种防泄漏 5 阶段定制闭环 (SOP_Core.md)<br/>L3行为矩阵 → 解耦原语 → 双周期WT8纯表达式 → Type A~G诊断 → Holdout终审"]
```

### 各核心模块职责与防泄漏红线
1. **底层特征与统计画像（不可变底座）**：逐 Bar 计算 `ts_features.csv`（夜盘映射、跳空标记、效率比 `er_10/er_20`、波动率、`delta_oi`、投机度等 25 维特征）与 `stat_profile.json`（90+ 项市场特征）。
2. **V3.1 隔离回测与 Holdout 验收（[research_engine.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/research_engine.py)）**：全市场实验产物隔离保存在 `feature/experiments/V3_1_Curated/`；严格冻结 `strategy_spec`，`1h` 夜盘（`>=20:00`）归入下一交易日，开发期与 Holdout 彻底物理隔离。
3. **AI 品种画像建档（[llm_variety_profiler.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/llm_variety_profiler.py)）**：结合双周期统计画像与 `V3_1_Curated` 四大类实证生成可审计 JSON（`evidence_audit`）并分级归档 `P1/P2/P3`；在单品种定制中作为 **Stage 0 立项筛选、微结构线索（夜盘跳空/影线毛刺/量仓博弈）与老指标排雷导航**，再交由 Stage 1 严格 `[:dev_end]` 的 L3 行为矩阵定量证实/证伪。
4. **单品种 L3 行为研究与解耦构建（[sop_toolkit.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop_toolkit.py) + [custom_primitives.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/strategy/custom_primitives.py)）**：
   * 仅基于 `[0 : dev_end]` 计算 `behavior_matrix`（多尺度动量/偏离/突破超额收益）、`behavior_response`、`regime_shock`（极端冲击、隔夜跳空、因果 2×2 象限前瞻）及 `Ridge/决策树` 线性天花板；
   * 4 类入场原语（`tsmom` / `shock` / `gap` / `oi_vol_breakout`）与 3 类退出积木（`chandelier` / `time_decay` / `vol_exhaustion`）自由解耦；
   * `evaluate_gate_with_exposure_control` 通过 **Exposure-Matched Random Gate** 剥离低活跃度伪增益。
5. **策略病理诊断与活跃度硬门槛（[strategy_diagnostics.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/strategy_diagnostics.py) + [SOP_Core.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/SOP_Core.md)）**：
   * 自动输出逐笔 MFE/MAE 捕获率、Top-3 尾部集中度、因果 4 象限归因、GATE 反事实比较与 **`Type A~G` 确定性失败标签**；
   * **交易活跃度红线 (`Type_G_Sparse_Signals`)**：日线 Dev 期须 `>= 10` 笔/年且最长空仓 `<= 120` 天；小时线须 `>= 25` 笔/年且最长空仓 `<= 45` 天；
   * **WT8 麦语言语法红线**：统一 `AUTOFILTER;` 纯状态机 / 无循环表达式（`DIRV + VALUEWHEN` / `BARSLAST(FRESH)+1` 配合 `HHV/LLV`），严禁混用 `VARIABLE:`、`IF...THEN BEGIN...END` 及 `BKPRICE/BARSBK`。

---

## 二、V3.1 全市场结论与重点品种实战复盘

### 1. 全市场 V3.1 初筛规律（`n=72` 洁净 `Standard_Holdout`）
* **过拟合修复**：`1day` Holdout 末折平均 Sharpe 从 V3 的 `-0.097` 回升至 **`+0.041`**（开发期众数策略均值 `+0.138`）；`1h` 从 `+0.137` 提升至 **`+0.180`**。
* **单边与低摩擦优势**：`1h` 上 `ShortOnly`（`n=17`）Holdout 正收益占比 `70.6%`（均 `SR=+0.551`）；经过万 3 摩擦与流动性 `A/B` 筛选的 `12` 个 `1h` 标的中 **`11/12`（`91.7%`）在 Holdout 取得正收益**。

### 2. 已落地单品种定制案例索引

| 品种 | 案例文档 | 核心发现与 WT8 终审关键结论 |
| :--- | :--- | :--- |
| **焦炭主连 (`DCE.j`)** | [Case_Study_DCE_J.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Case_Study_DCE_J.md) | 行为原语+退出解耦闭环标杆：`1h GAP_CONT(1.5s, h10)@LS` WT8 15.5年 **`+501,350` 元 (`SR=0.722`)** 且是 Holdout（`2025.02~2026.12`）唯一显著正收益主力（**`+30,700`, `SR=0.495`, `DD=9.17%`, 胜率 `54.5%`**）；`1day TSMOM(10)+CHANDELIER(14,3.0)@LongOnly` 修复编译与稀疏空仓后 Dev `SR=0.761`、Holdout 几乎打平（`-2,600`、`Healthy_Pass`）；同步通过 `63` 组实验证伪 `ER` 事前门控，并揭示焦炭 2024–2026 低效震荡下需降权 `1h DKX` 并依靠多品种分散。 |
| **焦煤主连 (`DCE.jm`)** | [Case_Study_DCE_JM.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Case_Study_DCE_JM.md) | 防泄漏 5 阶段 SOP 全流程实战、双核/三剑客逐日盯市装配与 Holdout 终审。 |
| **烧碱主连 (`CZCE.sh`)** | [Case_Study_CZCE_SH.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Case_Study_CZCE_SH.md) | Stage 1 L3 行为矩阵发现 `1h` 慢动量高原，跨姊妹品种检验后一次性盲测验收。 |
| **沪铜主连 (`SHFE.cu`)** | [Case_Study_SHFE_CU.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Case_Study_SHFE_CU.md) | 30 年长历史实证案例与早期低胜率/高尾部依赖避坑教训总结。 |

---

## 三、项目目录结构（已清理归档版）

```text
My Strategy/
├── Readme.md                          # 本文档：项目总览、规范索引与命令速查
├── 单品种策略研究方法流_SOP.md        # 单品种定制统一入口 + 零上下文 Agent 一键移交提示词
├── 择时指标库.md                      # 指标原理与策略注册清单说明
├── 期货88品种实盘与策略分类.md        # 个人实盘 / 待实盘 / 待回测追踪台账 (gitignored)
├── sop/
│   ├── SOP_Core.md                    # 通用防泄漏 5 阶段研究规范 (四级隔离 / 研究预算 / Type A~G / MTM)
│   ├── Single_Variety_SOP_Template.md # 双周期单品种定制可复用实战清单
│   ├── Case_Study_DCE_J.md            # 焦炭定制原语、WT8 终审与衰减轻仓分析
│   ├── Case_Study_DCE_JM.md           # 焦煤防泄漏 5 阶段全流程实战与双核/三剑客 WT8 沉淀
│   ├── Case_Study_CZCE_SH.md          # 烧碱主连 L3 慢动量高原首战盲测验收
│   └── Case_Study_SHFE_CU.md          # 沪铜 30 年实证案例汇编
├── research_engine.py                 # 核心回测引擎 (WF / 账本 / 消融 / 交易日对齐 / Holdout)
├── variety_specs.py                   # 88 品种统一合约乘数与交易所标准手续费表
├── sop_toolkit.py                     # 单品种 SOP 工具箱 (L3 行为矩阵 / 暴露对照 / WT8 逐日 MTM / 预算台账)
├── cross_group_toolkit.py             # 跨合约/关联品种组引擎 (Dev聚类发现 / 因果As-Of对齐 / 组L3 / Placebo&LOO)
├── strategy_diagnostics.py            # 确定性策略失败归因引擎 (MFE/MAE / GATE 反事实 / Type A~G 标签)
├── llm_variety_profiler.py            # AI 品种画像与四大类适配批量生成脚本
├── notebook.ipynb                     # Step 1~6 全市场特征与 Walk-Forward 批处理笔记本
├── prompts/
│   └── variety_portrait_prompt.md     # AI 品种画像提示词规范 (含 evidence_audit Schema)
├── data/                              # 88 品种原始行情 ({1day,1hour}.csv) 与 future_list.csv
├── strategy/                          # 92 初筛策略 + custom_primitives.py (行为原语与独立退出积木)
├── tests/
│   ├── test_research_engine.py        # 因果性、非零成本账本、隔离性、strategy_spec 与交易日单测
│   ├── test_sop_toolkit.py            # Dev-only 防泄漏、GATE 对照、WT8 MTM、Type_G 活跃度与预算单测
│   └── test_cross_group_toolkit.py    # 跨品种组 Holdout 防泄漏、异步 As-Of 对齐、聚类与 Placebo/LOO 单测
└── feature/
    ├── latest.json                    # 指向权威实验 (experiments/V3_1_Curated/manifest.json)
    ├── data_quality_report.csv        # 全市场数据质量审计
    ├── profile_summary_{1day,1h}.csv  # 全市场 88 品种统计画像汇总表
    ├── profile_overview.png           # 全市场统计画像总览图
    ├── <品种名>主连/<1day|1h>/       # 不可变基础特征、V3.1 曲线图与 WT8 回测目录
    │   ├── ts_features.csv            # Bar 级特征与微结构序列
    │   ├── stat_profile.json          # 单品种 90+ 维统计画像
    │   └── wt8_test/                  # 双周期精锐麦语言 .txt、WT8 回传 .csv 及 archived/ 淘汰归档
    └── experiments/V3_1_Curated/      # V3.1 权威实验产物 (与历史版本彻底隔离)
        ├── manifest.json              # 实验快照 (策略池 / 软先验 / Git Commit / 数据哈希)
        ├── v31_playbook_*.csv         # 88 品种 × 双周期开发期主结果总表
        ├── walk_forward/              # 单品种折表、oos 净值、交易明细与图表
        ├── ablation/ · behavior/ · holdout/  # Stage B/C/D 消融、分级与 Holdout 总表
        ├── sop_workspace/<品种>/      # 单品种 Dev dossier / 行为矩阵 / 试错脚本 / research_trials.csv
        ├── cross_group_workspace/     # 跨品种组 Dev 聚类发现与板块实证 (如 black_sector_jm/)
        └── ai_portraits/              # 88 品种 AI 画像最终档案 (csv / ALL_VARIETIES_PORTRAIT.md / cards/{P1,P2,P3})
```

---

## 四、常用命令速查

1. **运行全套自动化单测**（策略引擎 + SOP 防泄漏与工具箱）：
   ```powershell
   D:\Anaconda3\envs\TqSDK\python.exe tests/test_research_engine.py
   D:\Anaconda3\envs\TqSDK\python.exe tests/test_sop_toolkit.py
   ```
2. **生成单个重点品种的 Stage 1 L3 行为发现与 Dev-only 档案**（多尺度矩阵 + 冲击/四象限 + 线性树天花板）：
   ```powershell
   D:\Anaconda3\envs\TqSDK\python.exe -c "import sop_toolkit as st; st.build_dev_stage1_dossier('铁矿主连')"
   ```
3. **按迭代期防泄漏模式诊断 WT8 信号明细（`reveal_holdout=False`）**：
   ```powershell
   D:\Anaconda3\envs\TqSDK\python.exe -c "import sop_toolkit as st, strategy_diagnostics as sd; print(st.evaluate_wt8_csv_by_eras('feature/焦炭主连/1h/wt8_test/GAP_CONT(1.5S, H10)@LS.csv', 'feature/焦炭主连/1day/ts_features.csv', '2025-02-21', multiplier=100.0, reveal_holdout=False)['eras']); print(sd.diagnose_wt8_csv('feature/焦炭主连/1h/wt8_test/GAP_CONT(1.5S, H10)@LS.csv', 'feature/焦炭主连/1day/ts_features.csv', multiplier=100.0, end_date='2025-02-21')['failure_tags'])"
   ```
4. **重跑或增量生成 AI 品种画像卡**（自动按 `P0/P1/P2/P3` 归档，支持断点续跑）：
   ```powershell
   $env:OPENAI_BASE_URL = "https://your-api-endpoint/v1"
   $env:OPENAI_API_KEY  = "your-api-key"
   D:\Anaconda3\envs\TqSDK\python.exe -u llm_variety_profiler.py --model gpt-6.1-sol --reasoning-effort high --workers 1
   ```
5. **直接调用初筛策略库或行为原语**：
   ```python
   import pandas as pd
   from strategy import get_strategy, custom_primitives as cp

   bars = pd.read_csv("data/焦炭主连/1day.csv")
   pos_entry = cp.tsmom_signal(bars, n=10)
   pos_exit = cp.compose_custom_strategy(bars, pos_entry, exit_mode="chandelier", exit_params={"atr_n": 14, "atr_mult": 3.0})
   ```
