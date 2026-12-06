# 单品种策略定制标准范式（可复用执行手册）

> 本手册提炼自 `沪铜主连`（WT8 30 年基准）与 `焦煤主连`（四级隔离 + 研究预算首跑实战）两轮完整实践，作为后续任意品种（如 `烧碱主连`、`锰硅主连`、`工业硅主连`、`纯碱主连` 等）一键复用单品种 SOP 的标准作战清单。

---

## 一、标准目录与产物规范

每启动一个新品种 `<SYM>`，所有过程文件统一收口在两个隔离位置，不污染 `ts_features.csv` 与 `88 品种初筛库`：

1. **过程研发区**：`feature/experiments/V3_1_Curated/sop_workspace/<SYM>/`
   * `dev_dossier.json`、`behavior_response_{1day,1h}.csv`、`behavior_matrix_{1day,1h}.csv` & `regime_shock_{1day,1h}.json`（Stage 1 Dev-only 行为发现档案）
   * `stage2_dev_screening.csv` & `diagnostics_*.json`（Stage 2 基石与 `strategy_diagnostics.py` 体检表）
   * `stage3_dev_gate_screening.csv`（Stage 3 `A+B` 门控、反事实与随机对照表）
   * `stage4_frozen_holdout_results.csv`（Stage 4 冻结后唯一一次 Holdout 终审表）
   * `research_trials.csv`（全流程成功+失败试验台账）
2. **WT8 实盘与迭代源码区**：`feature/<SYM>/<1day|1h>/wt8_test/`
   * **`1day` 与 `1h` 必须各自输出对应的纯状态机 `.txt` 源码**（哪怕某一周期标为探索/对照组，也须交付源码供 WT8 全历史回测与信号 CSV 回传）；被多轮迭代淘汰的历史版本移入 `wt8_test/archived/`。

---

## 二、五步可复用人机闭环清单（Python + WT8 信号回传迭代）

### Step 0（立项与定向导航）：先读 AI 品种画像卡（`ai_portraits`）
* 读取 `feature/experiments/V3_1_Curated/ai_portraits/ai_variety_portraits.csv` 与对应 `cards/<P1|P2|P3>/<品种名>.md`，明确 3 件事：
  1. **选品优先级**：优先推进 `P1 (25)` / `P2 (20)` 品种；若推进 `P3`，须提前预判“可能全周期或某周期无可靠 Alpha”。
  2. **微结构线索定向假设**：提取卡片中的**夜盘跳空占比（如焦炭 `night_open_gap_share=0.76` 定向提示测 `gap_signal`）**、**影线毛刺（`wick_ratio_med` 提示防窄止损/测 `Chandelier`）**、**量仓相关性与负尾偏度**，形成初步行为假设方向。
  3. **老指标排雷与边界隔离**：避开卡片中 V3.1 已证伪的失效模式；**严禁依据卡片里的 V3.1 Holdout 数值去挑策略或调参数**（后续筛选仍以 Step 1 严格 `[:dev_end]` 的 `dev_dossier` 为准）。

### Step 1：封存 Holdout，用 Dev-only L3 行为矩阵验证 Step 0 线索
```powershell
D:\Anaconda3\envs\TqSDK\python.exe -c "import sop_toolkit as st; st.build_dev_stage1_dossier('<品种名>')"
```
* **输出必查（行为发现先于指标）**：
  1. 看 `dev_dossier.json` 中的 `evidence_contradictions` 与 `stat_learning_ceiling`（确认基础量价是否存在线性/阈值可提取信息）；
  2. 看 `behavior_matrix_{1day,1h}.csv`（`[5,10,20,40,60] × [1,3,5,10,20]` 动量/偏离/突破超额收益与 Newey-West `t` 值）及 `regime_shock_{1day,1h}.json`（极端冲击与 `Vol × ER` 四象限），**先识别哪个尺度与象限存在稳定行为高原，再构造策略表达**。

### Step 2：物理截断 `[:dev_end]` 筛出最多 5 个基石（含粗粒度尺度），导出双周期 WT8 `.txt`
* 根据 Step 1 发现的行为高原，每周期只选 **`<= 5`** 个候选（支持粗粒度时间尺度高原检验，禁止孤立单点微调）。
* **活跃度准入红线**：日线年均交易 `< 10` 笔或最长空仓 `> 120` 天（`Type_G_Sparse_Signals`）、小时线年均 `< 25` 笔或空仓 `> 45` 天，直接淘汰，禁止拿一年不开一单的极稀疏策略凑数。
* 同步评估 `LS / LongOnly / ShortOnly` × `3bps` × `Dev_H1 / Dev_H2` + `Alpha vs Exposure-Matched Hold`，并跑 `strategy_diagnostics.diagnose_python_strategy()` 标注 `Type A~G` 初步病因。
* **必须为 `1day` 与 `1h` 各自导出 `1~3` 份纯状态机 WT8 `.txt`**（交付你直接在文华 WT8 跑全上市历史换月回测）。

### Step 3：WT8 信号回传与 `strategy_diagnostics` 失败归因迭代（`2~3` 轮闭环）
* 你在 WT8 跑完双周期回测后，导出信号明细 `.csv` 放回 `wt8_test/`；Agent 用 `sop_toolkit.evaluate_wt8_csv_by_eras(..., reveal_holdout=False)` 与 **`strategy_diagnostics.diagnose_wt8_csv(..., end_date=dev_end)`** 输出分时代 MTM、MFE/MAE 捕获率、Top-3 集中度与 `Type A~F` 死因。
* 每轮改代码前必须明确 **“当前死因 (`Type A~F`) → 数据证据 → 单变量修正 → 预期改善 → 副作用 → 撤销条件”**；
* **参考姊妹配对**：`焦煤↔焦炭`、`沪铜↔国际铜`、`烧碱↔纯碱/PVC`、`工业硅↔多晶硅`、`锰硅↔硅铁`、`热卷↔螺纹`。
* 使用 `evaluate_gate_with_exposure_control()` + **`diagnose_python_strategy(..., base_pos_a=...)` 反事实过滤检验**，证明 `A+B` 既击败同暴露随机门控（`>= 0.65`），又未因错杀关键盈利波段制造“高胜率假象”。
* **若全部滤波均不优于原始 `A`，立刻保留原始 `A`；每轮迭代后更新双周期 WT8 `.txt` 再交由你跑 WT8 验证，最多迭代 `2~3` 轮后锁定冻结名单。**

### Step 4：冻结候选后，执行唯一一次 Holdout + 多空归因终审
* 冻结每周期 `1~3` 个候选，一次性跑通 Holdout（`evaluate` 一次并写入 `research_trials.csv`）：
  * **严禁条款**：若某复合策略（如焦煤实战中的 `1h ZScore+VolRegime` 或 `1day DMI+VolRegime`）在 Holdout 失效，**必须当场判定 `FAILED / NO_GO` 并归档**，禁止看到 Holdout 后再增加第 5 个指标或调参数“补考”。
  * **双核互补检验**：对齐真实期货交易日（`map_futures_trading_day`），核对 `Holdout` 与 `Dev` 收益相关性是否低于 `0.30`。

### Step 5：导出纯状态机 WT8 源码 + Daily MTM 验算
* 按 `DIRV + AUTOFILTER;` 状态锁存模板写出 `.txt` 放入 `wt8_test/`（确保无 `BKPRICE/BARSBK`，且含空仓状态 `0` 的策略显式写全 `BK/SK/SP/BP`）。
* 在文华 WT8 跑全上市历史换月回测后，用 `reconstruct_wt8_daily_mtm()` 导入日线收盘价校验真实持仓期浮亏 MaxDD，通过后进入 **4–8 周实盘/模拟盲测（Blind Forward）**，全程不做修改。

---

## 三、两个典型反面教材与止损判断（范式经验沉淀）

| 实战教训（来自 `沪铜` 与 `焦煤`） | 正确处置标准 |
| :--- | :--- |
| **`Dev` 击败随机门控（`beats_rand=1.0`）且姊妹有效，但 Holdout 仍挂（如焦煤 `1h ZScore+VolRegime`）** | 这正是微观结构切换带来的样本外政权风险；滤波虽减少了 80% 亏损，仍必须诚实判定该周期 `NO_GO`，不强制上实盘。 |
| **策略仅在目标品种有效、姊妹品种无效（如焦煤 `OutsideBar_Rev` 对焦炭）** | 允许作为“单品种专属机械统计规律”进入 WT8 更长历史+未来盲测，但必须降低组合配置权重且禁止将其当作板块通用策略。 |
| **原台账预设热门策略未通过（如焦煤 `1h DKX`）** | 以 Stage 2/3 客观证伪结果为准，修正台账预期，把研究时间聚焦到通过了终审的 `1day` 双核引擎。 |
