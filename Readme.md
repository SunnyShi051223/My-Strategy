# My-Strategy：中国期货品种定量画像、策略初筛与定制研究框架

本项目围绕 **88 个中国期货主连品种 × 双周期（`1day` / `1h`，行情截至 `2026-10-29`）**，打通了一条从**底层微结构特征 → V3.1 样本外策略初筛 → AI 品种定量画像建档 → 单品种策略深度定制**的完整投研工作流。

* **当前版本与策略库**：`3.1.0-curated`（[strategy/](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/strategy/__init__.py) 共注册 **92** 个策略含 `_Rev` 反做与单手区间网格择时；V3.1 实证核心池为 **62** 个正交精简策略 × `LS / LongOnly / ShortOnly` = **186** 候选）。
* **初筛研究边界**：日线与小时线独立评估；固定 **1 手**不复利 50w 基准（`MULTIPLIER = 1.0`、`Val COST_PER_SIDE = 0.0`），完整保留单边策略不以 `Buy&Hold` 淘汰；抗摩擦空间（`be_bps`、`3 bps` 参考净值）与流动性（`dev_avg_volume`）作为独立参考并列披露。
* **当前里程碑**：已完成 **88 品种 × 双周期 V3.1 隔离回测与 Holdout 验收**，并完成全部 **88 / 88 品种 AI 画像卡建档**（按推进优先级归档为 `P1: 25` / `P2: 20` / `P3: 43`）；**下一步**已具备直接切入单品种深度定制与 WT8 真实换月验证的条件（工作流规范见 [单品种策略研究方法流_SOP.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/%E5%8D%95%E5%93%81%E7%A7%8D%E7%AD%96%E7%95%A5%E7%A0%94%E7%A9%B6%E6%96%B9%E6%B3%95%E6%B5%81_SOP.md)）。

---

## 一、整体投研流水线

```mermaid
flowchart TD
    D["data/<品种>/{1day,1hour}.csv<br/>88 品种原始行情 (截至 2026-10-29)"] --> S1["1. 行情质检与 90+ 维统计画像<br/>ts_features.csv · stat_profile.json · profile_summary"]
    S1 --> WF["2. V3.1 隔离滚动回测 (experiments/V3_1_Curated/)<br/>62 正交池×3方向 | 软先验(0.15) | 参数平台惩罚(0.25) | strategy_spec"]
    STRAT["strategy/ 策略库 (92 注册 / 62 正交池)"] --> WF
    WF --> BC["3. 开发期消融与分级 + Holdout 诊断验收<br/>ablation/ · behavior/ · holdout/ · 三类收益曲线图"]
    S1 --> AI["4. AI 定量画像与四大类适配建档<br/>llm_variety_profiler.py + variety_portrait_prompt.md"]
    BC --> AI
    AI --> CARDS["ai_portraits/cards/{P1,P2,P3}/<品种>.md<br/>88 品种画像卡与四大类策略优先级"]
    CARDS --> SOP["5. 下一步：单品种防泄漏深度定制与实盘装配<br/>sop_toolkit.py + sop/SOP_Core.md (Dev-only档案 · 研究预算 · GATE对照 · WT8逐日MTM)"]
```

### 各模块职责与信息边界
1. **底层特征与统计画像（不可变底座）**：逐 Bar 计算 `ts_features.csv`（夜盘映射、跳空标记、效率比 `er_10/er_20`、波动率、`delta_oi`、投机度 `spec_ratio` 等 25 维特征）与 `stat_profile.json`（流动性、尾部肥厚、Hurst/VR/ADF 持续性、夜盘/开盘跳空占比、量仓相关性等 90+ 项指标）。
2. **V3.1 隔离回测与 Holdout 验收（[research_engine.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/research_engine.py)）**：
   * **完全实验隔离**：所有开发期折表、账本、消融、分级与 Holdout 结果统一保存在 `feature/experiments/V3_1_Curated/`（配合 `feature/latest.json` 指针），不覆盖原始特征且不与旧版结果混用。
   * **冻结 `strategy_spec`**：记录完整 `strategy_id`、`dir_mode`（`LS / LongOnly / ShortOnly`）、参数字典与 `train_end_idx`，Holdout 严格反序列化执行并禁止静默退回默认参数。
   * **交易日与口径修复**：`1h` 夜盘（`>=20:00`）统一归入下一交易日聚合；Step C 均价、成交量与 `be_bps` 仅基于开发期 `[0:dev_end]` 计算，并在高评级门槛中直接写入流动性条件。
3. **AI 品种画像与四大类策略适配（[llm_variety_profiler.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/llm_variety_profiler.py)）**：
   * 在不引入额外外部数据的前提下，将各品种双周期 `stat_profile.json`（及可选的 `sop_workspace/<品种>/dev_dossier.json`）、`V3_1_Curated` 四大类表现、Holdout 实测与台账状态喂给大模型，按严格 JSON Schema（含证据约束审计 `evidence_audit` 与统计防误读红线）生成画像与卡片，并自动按 `P0/P1/P2/P3` 归档。
4. **单品种防泄漏深度定制 SOP（[单品种策略研究方法流_SOP.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/%E5%8D%95%E5%93%81%E7%A7%8D%E7%AD%96%E7%95%A5%E7%A0%94%E7%A9%B6%E6%96%B9%E6%B3%95%E6%B5%81_SOP.md) + [sop_toolkit.py](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop_toolkit.py)）**：
   * 拆分为通用方法规范 [sop/SOP_Core.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/SOP_Core.md)、可复用模板 [sop/Single_Variety_SOP_Template.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Single_Variety_SOP_Template.md) 与沪铜/焦煤案例（[Case_Study_SHFE_CU.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Case_Study_SHFE_CU.md) / [Case_Study_DCE_JM.md](file:///d:/HuaweiMoveData/Users/32874/Desktop/My%20Strategy/sop/Case_Study_DCE_JM.md)）；约定 **`1day` 与 `1h` 双周期均须输出纯状态 WT8 `.txt` 源码**，支持用户回传 WT8 信号明细 CSV 后以 `evaluate_wt8_csv_by_eras()` 在不泄漏 Holdout 下分时代逐日盯市迭代。

---

## 二、V3.1 与 AI 画像关键实证结论

* **V3.1 显著修复 V3 过拟合滑坡（`n=72` 洁净 `Standard_Holdout`）**：
  * `1day` Holdout 末折平均 Sharpe 从 V3 的 `-0.097` 回升至 **`+0.041`**，开发期众数策略均值达 **`+0.138`**。
  * `1h` Holdout 末折平均 Sharpe 从 V3 的 `+0.137` 提升至 **`+0.180`**。
* **单边策略明显优于双向对称**：`1h` 上 `ShortOnly`（`n=17`）Holdout 正收益占比 **`70.6%`**、均 Sharpe **`+0.551`** / 均 Calmar **`+1.176`**；`LongOnly`（`n=14`）众数版均 Sharpe **`+0.377`**（`1day` 上 `ShortOnly` 均 Sharpe **`+0.243`**、`LongOnly` 众数 **`+0.396`**）。
* **方向先验与周期可靠性**：`1h` 经过 `A/B`（抗万 3 摩擦+流动性）分级筛选的 `12` 个标的中 **`11/12`（`91.7%`）在 Holdout 取得正收益**；而 `1day` 存在较强均值回归，方向先验在全市场层面仍属弱启发式偏置。
* **88 品种 AI 画像优先级分布**（截至 `V3_1_Curated`）：
  * **`P1 稳健观察`（25 个）**：如 `烧碱主连`、`工业硅主连`、`花生仁主连`、`碳酸锂主连`、`沪铜主连`、`锰硅主连`、`硅铁主连`、`欧线集运主连`、`尿素主连`、`纯苯主连`、`多晶硅主连`、`钯主连` 等（存放于 `ai_portraits/cards/P1/`）。
  * **`P2 低费率备选`（20 个）**：如 `低硫燃料油主连`、`沪银主连`、`不锈钢主连`、`对二甲苯主连`、`甲醇主连`、`债五主连`、`债十主连` 等（存放于 `ai_portraits/cards/P2/`）。
  * **`P3 暂缓/避雷`（43 个）**：包含僵尸/停盘合约及开发期高分但 Holdout 显著失效品种（存放于 `ai_portraits/cards/P3/`）。

---

## 三、项目目录结构（已清理归档版）

```text
My Strategy/
├── Readme.md                          # 本文档：项目总览、流程规范与目录导航
├── 单品种策略研究方法流_SOP.md        # 下一阶段：单品种定制统一入口与 5 阶段 Agent Handover 提示词
├── sop/
│   ├── SOP_Core.md                    # 通用防泄漏 5 阶段研究方法规范 (四级隔离/研究预算/MTM/GATE)
│   ├── Single_Variety_SOP_Template.md # 单品种定制可复用五步范式与作战清单
│   ├── Case_Study_SHFE_CU.md          # 沪铜 30 年实证案例汇编 (含路径索引与避坑提示)
│   ├── Case_Study_DCE_JM.md           # 焦煤防泄漏 5 阶段定制全流程实战与双核/三剑客 WT8 沉淀
│   ├── Case_Study_DCE_J.md            # 焦炭定制原语 (TSMOM/Gap/OIVol) 与独立退出模块(TimeExit/吊灯)消融案例
│   └── Case_Study_CZCE_SH.md          # 烧碱主连 L3 行为发现首战盲测验收 (1h 慢动量高原双品种通过)
├── 择时指标库.md                      # 指标原理与策略注册清单说明
├── 期货88品种实盘与策略分类.md        # 已实盘 / 待实盘 / 待回测个人追踪台账
├── research_engine.py                 # 核心回测引擎 (WF / 账本 / 消融 / 交易日对齐 / Holdout)
├── sop_toolkit.py                     # 单品种 SOP 工具箱 (L3 多尺度行为矩阵/冲击/4象限/GATE对照/WT8逐日MTM/预算台账)
├── strategy_diagnostics.py            # 确定性策略失败归因引擎 (MFE/MAE捕获率/GATE反事实/尾部依赖/Type A~F标签)
├── llm_variety_profiler.py            # AI 品种画像与四大类适配批量生成脚本 (支持 P0~P3 分目录)
├── notebook.ipynb                     # 研究开发笔记本
├── prompts/
│   └── variety_portrait_prompt.md     # AI 品种画像提示词规范 (含防误读红线与 evidence_audit Schema)
├── data/                              # 88 品种原始行情 ({1day,1hour}.csv) 与 future_list.csv
├── strategy/                          # 92 个初筛策略 + custom_primitives.py (4类行为原语与3类独立退出积木)
├── tests/
│   ├── test_research_engine.py        # 因果性、非零成本账本、隔离性、strategy_spec 与交易日单测
│   └── test_sop_toolkit.py            # Dev-only防泄漏、GATE对照、WT8逐日MTM、预算与画像兼容单测
└── feature/
    ├── latest.json                    # 指向当前权威实验 (experiments/V3_1_Curated/manifest.json)
    ├── data_quality_report.csv        # 全市场数据质量审计
    ├── profile_summary_{1day,1h}.csv  # 全市场 88 品种统计画像汇总表
    ├── profile_overview.png           # 全市场统计画像总览图
    ├── <品种名>主连/<1day|1h>/       # 不可变基础特征与最新 V3.1 三类图表镜像
    │   ├── ts_features.csv            # Bar 级特征与微结构序列
    │   ├── stat_profile.json          # 单品种 90+ 维统计画像
    │   ├── equity_curve_<胜出策略>_<方向>.png  # 开发期 OOS 收益与回撤曲线
    │   ├── multi_strategy_curves.png          # WF 胜出 + Top 3 默认静态 + Buy&Hold 对比图
    │   └── holdout_curve_<末折策略>_<方向>.png # Dev OOS -> 至 2026-10-29 Holdout 全接力图
    ├── experiments/
    │   └── V3_1_Curated/              # V3.1 权威实验产物 (与历史版本彻底隔离)
    │       ├── manifest.json          # 实验快照 (策略池 / 软先验参数 / Git Commit / 数据哈希)
    │       ├── v31_playbook_{1day,1h,all}.csv # 88 品种 × 双周期开发期主结果总表
    │       ├── walk_forward/<品种>/<tf>/     # 单品种 wf_folds / oos_equity / oos_trades / all_strategies_eval / summary / 图表
    │       ├── ablation/              # Stage B: 5 组消融、交易日截面检验、成本阶梯及总图
    │       ├── behavior/              # Stage C: 信号前向衰减与含流动性门控分级表
    │       ├── holdout/               # Stage D: Holdout 全市场明细、按分级/方向汇总与验收总图
    │       ├── sop_workspace/         # 单品种定制研究档案 (dev_dossier / behavior_matrix / regime_shock / research_trials.csv)
    │       └── ai_portraits/          # 88 品种 AI 画像最终档案
    │           ├── ai_variety_portraits.csv   # 88 品种四大类评分、大致策略与卡片路径总表
    │           ├── ALL_VARIETIES_PORTRAIT.md  # 全市场画像手册汇总
    │           ├── json/<品种>.json           # 严格 Schema 校验后的结构化画像
    │           └── cards/<P1|P2|P3>/<品种>.md # 按推进优先级分目录归档的阅读卡片
    └── _archive_v2_v3/                # 已归档的历史 V2 / V3 旧版产物快照 (供追溯，不参与新流程)
```

---

## 四、常用命令速查

1. **运行全套自动化单测**（策略引擎 + SOP 防泄漏与工具箱）：
   ```powershell
   D:\Anaconda3\envs\TqSDK\python.exe tests/test_research_engine.py
   D:\Anaconda3\envs\TqSDK\python.exe tests/test_sop_toolkit.py
   ```
2. **生成单个重点品种的 Stage 1 L3 行为发现与 Dev-only 档案**（自动产出多尺度矩阵 + 冲击/四象限 + Ridge/决策树天花板）：
   ```powershell
   D:\Anaconda3\envs\TqSDK\python.exe -c "import sop_toolkit as st; st.build_dev_stage1_dossier('烧碱主连')"
   ```
3. **对 WT8 信号明细执行透视病理诊断**（含 MFE/MAE、4象限、尾部占比与 `Type A~F` 标签）：
   ```powershell
   D:\Anaconda3\envs\TqSDK\python.exe -c "import strategy_diagnostics as sd; print(sd.diagnose_wt8_csv('feature/焦煤主连/1day/wt8_test/OUTSIDEBAR_REV@LS.csv', 'feature/焦煤主连/1day/ts_features.csv', multiplier=60.0)['diagnosis_summary'])"
   ```
3. **重跑或增量生成 AI 品种画像卡**（自动按 `P0/P1/P2/P3` 归档，支持断点续跑）：
   ```powershell
   $env:OPENAI_BASE_URL = "https://your-api-endpoint/v1"
   $env:OPENAI_API_KEY  = "your-api-key"
   D:\Anaconda3\envs\TqSDK\python.exe -u llm_variety_profiler.py --model gpt-6.1-sol --reasoning-effort high --workers 1
   ```
3. **直接调用策略库**：
   ```python
   import pandas as pd
   from strategy import get_strategy, list_strategies

   bars = pd.read_csv("data/硅铁主连/1hour.csv")
   mr_candidates = list_strategies(behavior_type="mr_like")
   positions = get_strategy("OutsideBar_Rev").generate_positions(bars)
   ```
