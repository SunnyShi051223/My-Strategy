# 单品种期货策略研究方法流 SOP（总入口与移交提示词）

> **重要说明**：通用防泄漏方法论、实操清单与单品种实战案例均已按职责模块化拆分：
> 1. **通用研究规范与防泄漏红线（必读）**：[sop/SOP_Core.md](sop/SOP_Core.md)（L1/L2/L3 行为发现先于指标 + 粗尺度高原 + `Type A~G` 诊断迭代与活跃度红线）
> 2. **双周期可复用实战清单**：[sop/Single_Variety_SOP_Template.md](sop/Single_Variety_SOP_Template.md)
> 3. **四大实战参考案例**：[sop/Case_Study_DCE_J.md](sop/Case_Study_DCE_J.md)（焦炭原语解耦、WT8 终审与衰减轻仓分析）、[sop/Case_Study_DCE_JM.md](sop/Case_Study_DCE_JM.md)（焦煤全流程双核/三剑客）、[sop/Case_Study_CZCE_SH.md](sop/Case_Study_CZCE_SH.md)（烧碱 L3 慢动量）、[sop/Case_Study_SHFE_CU.md](sop/Case_Study_SHFE_CU.md)（沪铜 30 年实证）
> 4. **核心工程模块**：[sop_toolkit.py](sop_toolkit.py)（L3 多尺度行为发现矩阵 / 冲击 / 4象限 / 暴露对照 / WT8 MTM）、[strategy_diagnostics.py](strategy_diagnostics.py)（逐笔 MFE/MAE / GATE 反事实 / 尾部依赖 / `Type A~G` 诊断）与 [strategy/custom_primitives.py](strategy/custom_primitives.py)（入场行为原语与独立退出积木）

---

## 一、五阶段流水线速览（严格执行四级信息隔离）

```text
Stage 0: 读 AI 品种画像卡 (ai_portraits/cards/{P1,P2,P3}/) → 定向立项、提炼微结构线索与老指标排雷
   ↓  (严禁直接照抄 AI 卡 V3.1 Holdout 数值挑策略，仅作行为方向导航)
Stage 1: Dev-only L3 行为原语发现 (sop_toolkit.build_dev_stage1_dossier) → 用数据证实/证伪 Stage 0 线索
   ↓  (严禁触碰 Holdout)
Stage 2: 双周期 (1day + 1h) 纯表达式 WT8 导出 → 用户 WT8 回测 → Type A~G 诊断 & 活跃度门禁
   ↓  (仅基于 Early+Dev 与关联品种 Dev 迭代，最多 2~3 轮；严禁同期象限错觉式过滤)
Stage 3: 预算内 A+B 结构共振动因检验 + 同暴露随机对照 → 更新双周期 WT8 .txt 复测
   ↓  (全部规则冻结后，仅对 Holdout 做一次性盲测验收)
Stage 4: 多空分离 Alpha/Beta 归因 + 唯一一次 Holdout 最终验收 (`reveal_holdout=True`)
   ↓
Stage 5: WT8 逐日盯市重建 (Daily MTM) + 整数手数跨品种装配 + 归档收口
```

---

## 二、零上下文全新 Agent 一键移交完整提示词

> 当你需要把整个研究项目移交给一个全新的、没有历史对话上下文的智能体时，直接复制以下完整提示词并填入末尾目标品种/任务即可：

```markdown
你正在接手我的期货量化研究项目（工作区：`d:\HuaweiMoveData\Users\32874\Desktop\My Strategy`，Python 环境：`D:\Anaconda3\envs\TqSDK\python.exe`）。

### 第一步：先阅读项目核心规范、已有品种画像与实战案例（不要跳过）
请先按顺序读取以下文件，建立完整上下文后再开始任何分析或改码：
1. 核心研究纪律与五阶段 SOP：`sop/SOP_Core.md`
2. 单品种标准化执行清单：`sop/Single_Variety_SOP_Template.md`
3. 行为原语库与多周期实证标杆案例：`sop/Case_Study_DCE_J.md`、`sop/Case_Study_DCE_JM.md`
4. **88 品种 AI 定量画像资产（Stage 0 导航必备）**：
   - 全市场优先级总表：`feature/experiments/V3_1_Curated/ai_portraits/ai_variety_portraits.csv`（`P1:25` / `P2:20` / `P3:43`）
   - 目标品种画像卡：`feature/experiments/V3_1_Curated/ai_portraits/cards/<P1|P2|P3>/<品种名>.md`
5. 核心代码模块职责概览（按需查阅对应函数）：
   - Stage 1 行为矩阵 & WT8 逐日 MTM 重建 & 暴露控制校验：`sop_toolkit.py`
   - Type A~G 策略病理诊断与 GATE 反事实引擎：`strategy_diagnostics.py`
   - 行为原语与独立退出解耦模块：`strategy/custom_primitives.py`
   - 回测与划分底座：`research_engine.py`

### 第二步：如何正确使用「AI 品种画像卡」（Stage 0 -> Stage 1 分工，严防泄漏）
AI 品种画像卡**必须用上，但不能用错**：
1. **用它来定立项与风险预期**：优先在 `P1 / P2` 中选品种推进；若研究 `P3` 品种，先通过卡片看清它是否属于低持续震荡硬骨头。
2. **用它的“微观统计画像归因”指导 L3 研究假设**：提取卡片中已经提炼好的微结构线索（如 `night_open_gap_share` 夜盘跳空占比高 → 定向检查 `gap_signal`；`wick_ratio_med` 影线重 → 防窄止损、考虑 `Chandelier`；`corr_doi_next_ret` 弱 → 不盲目加量仓过滤；`ret_skew` 负偏尾部风险 → 警惕空头/尾部依赖），并在 Stage 1 调用 `sop_toolkit.build_dev_stage1_dossier("<品种名>")` 在严格 `[:dev_end]` 上用 **L3 行为矩阵定量证实或证伪**这些线索。
3. **用它做“老指标排雷”，但严禁用来偷看 Holdout 调参**：避开卡片里已记录失效的老 92 指标路径；卡片中含 V3.1 时期的全样本统计与 Holdout 记录，**绝对禁止**据此反向挑选策略参数，后续所有参数与方向检验必须严格限定在 `dev_dossier` 的 `[:dev_end]` 与 WT8 `reveal_holdout=False`。

### 第三步：必须严格遵守的 7 条工程与统计红线
1. **严禁 Holdout 泄漏**：Stage 1~3 的画像、原语筛选、A/B 消融与 WT8 人机迭代期一律严格限定在 `[:dev_end]`，调用 WT8 评估必须传 `reveal_holdout=False`。仅当规则完全冻结后，才允许执行**唯一一次** `reveal_holdout=True` 终审。
2. **行为发现先于指标，不被策略库限制**：优先依据 Stage 1 `behavior_matrix / behavior_response / regime_shock` 发现交易优势再设计逻辑；合理调用或扩展 `strategy/custom_primitives.py`（入场原语 + 独立退出解耦），禁止拿传统 92 指标全库盲目暴力扫描。
3. **活跃度硬门槛（严禁一年不开仓策略）**：
   - `1day` Dev 期须满足 **年均 >= 10 笔且最长连续空仓 <= 120 天**；
   - `1h` Dev 期须满足 **年均 >= 25 笔且最长连续空仓 <= 45 天**；
   触发 `Type_G_Sparse_Signals` 的候选直接淘汰。
4. **防“事前因果门控错觉”**：`diagnose_wt8_csv` 的四象限归因统计的是当根收益与状态的**同期共现**，加任何状态过滤 `B` 前，必须先核查 Stage 1 `regime_shock_*.json` 的事前前瞻证据，并通过 `evaluate_gate_with_exposure_control`（跑赢同暴露随机门控）及姊妹品种交叉检验。
5. **双周期标配与人机闭环**：对任何品种做策略研发时，须同时产出 **`1day` 与 `1h` 两个周期**的 WT8 麦语言 `.txt` 源码（放于 `feature/<品种>/<周期>/wt8_test/`），交由我跑 WT8 全历史换月回测并回传 `.csv` 后再迭代。
6. **文华 WT8 麦语言语法规范**：必须使用 `AUTOFILTER;` 纯状态机模式（`DIRV` + `VALUEWHEN` / 向量 `IF` 递推 / `BARSLAST(FRESH)+1` 配合 `HHV/LLV` 并用 `ISNULL` 保护），**严禁在 `AUTOFILTER` 脚本中混用 `VARIABLE:` 与 `IF ... THEN BEGIN ... END` 逐 K 控制块**，严禁使用 `BKPRICE`、`BARSBK`。
7. **强制试验留痕与回归测试**：所有试验（含失败证伪）均调用 `sop_toolkit.log_research_trial` 记入对应品种的 `research_trials.csv`，被淘汰的 `.txt` 移入 `wt8_test/archived/`；修改任何代码后须跑通 `tests/test_sop_toolkit.py` 与 `tests/test_research_engine.py`。

### 本次任务目标
请确认已读取上述文档后，按 SOP 开始推进：**【在这里填写目标品种或任务，如：按 SOP 推进 铁矿主连 Stage 1~2 并输出双周期 WT8 测试源码】**。
```

---

## 三、分阶段拆解提示词（进阶微调按需取用）

### Stage 1 提示词（Dev 边界画像 + 行为响应 + 首批纯状态 WT8 代码）
```text
请先完整阅读 `sop/SOP_Core.md`（参考 `sop/Case_Study_SHFE_CU.md`，但不得将沪铜机制套用为默认模板），严格按 SOP 对新目标品种【品种名】执行 Stage 1：
1. 调用 `sop_toolkit.build_dev_stage1_dossier("【品种名】")` 生成严格仅含开发期 `[0 : dev_end]` 的统计画像与 7 类条件行为响应表（`behavior_response_{1day,1h}.csv`）。严禁读取或偷看 Holdout 区间。
2. 结合开发期统计画像与条件收益差异，显式列出【支持证据】与【冲突反证】（警惕 Hurst R/S vs DFA 分歧与滚动去趋势 ADF 伪平稳），锁定研究预算并记录入 `research_trials.csv`。
3. 圈定每周期 <= 5 个有行为依据的标准默认参数基石，**为 `1day` 与 `1h` 各自生成至少 2~5 个纯状态型 WT8 `.txt` 代码**（事件触发必须锁存为 DIRV + AUTOFILTER;，严禁参数微调），交由我跑 WT8 全历史换月回测。
```

### Stage 2 提示词（双周期 WT8 信号明细回传 + Early/Dev MTM 诊断）
```text
我已在 WT8 跑完【品种名】`1day` 与 `1h` 策略的全历史信号明细，CSV 已保存在 `feature/<品种名>/1day/wt8_test/` 和 `1h/wt8_test/`。请按 `sop/SOP_Core.md` Stage 2 执行：
1. 使用 `sop_toolkit.evaluate_wt8_csv_by_eras(..., reveal_holdout=False)` 读取全部 `1day / 1h` WT8 CSV（兼容 GBK、`手数(平,开)` 内置逗号及 `全清` 换月行），重算逐日盯市权益并核对真实浮亏最大回撤。
2. 在**不揭盲 Holdout** 的前提下，分拆早期历史（如 2016 年前）与 `Dev` 区间对比表现。
3. 诊断 `1day` 与 `1h` 的爆仓段、回撤过大或换月过密磨损原因，只做方向纠偏或成体系大尺度切换（不调参数），将淘汰策略移入 `archived/`，在 `research_trials.csv` 记录原因，并输出下一轮双周期 WT8 `.txt`。
```

### Stage 3 提示词（预算内 A + B 结构探索 + 暴露匹配对照）
```text
WT8 修正版已跑完，现在严格在 `Dev` 区间内执行 `sop/SOP_Core.md` Stage 3（严禁在筛选 `B` 指标时查看 Holdout）：
1. 以每周期最强基石 `A` 为底座，依据 Stage 1 行为响应差异，仅挑选 3~5 个有明确经济/微结构理由的异类标准参数指标 `B`（不盲扫全库）。
2. 在本地 `Dev` 及姊妹品种【姊妹品种名】`Dev` 上，用 `sop_toolkit.evaluate_gate_with_exposure_control` 对比 `State Gate` / `Event Gate` / `Hard AND` / `Dual Latch`，并与 `Exposure-Matched Random Gate` 比较以剥离持仓时间缩减带来的伪增益。
3. 挑出不超过 3 组真正胜过同暴露随机门控的 `A + B` 策略，记录 `research_trials.csv` 并生成纯状态 WT8 代码供长历史复测。
```

### Stage 4 提示词（多空 Alpha/Beta 分解 + 冻结后一次性 Holdout 终审）
```text
我已跑完 `A + B` 的 WT8 全历史信号明细。现在执行 `sop/SOP_Core.md` Stage 4：
1. 对比 `LS`、`LongOnly`、`ShortOnly` 并结合 `Buy&Hold` / `Exposure-Matched Hold` 剥离品种长期漂移 Beta 与真实择时 Alpha；对 WT8 `@LS` 按开仓腿拆分多空腿与熊市保护贡献。
2. 全部候选规则、方向与逻辑在开发期完全冻结后，对封存的 `Holdout` 执行**唯一一次**最终独立验收，把淘汰与通过结果完整写入 `research_trials.csv`。
```

### Stage 5 提示词（逐日盯市装配 + 跨时代相关性 + 归档收口）
```text
全部冻结候选的 WT8 明细已就绪，请按 `sop/SOP_Core.md` Stage 5 完成装配：
1. 必须基于逐日盯市权益（Daily MTM，严禁仅用成交事件已实现权益下结论）拆解宏观牛熊时代与 24 个月滚动相关性，检验 `A + C > A + B` 的真实互补性。
2. 在独立组合层明确资金预算、整数手数、保证金与多空净额规则，评估双核与三剑客组合的风险收益比。
3. 精简主目录 `.txt` 至每周期 Top 3~5，其余被淘汰 `.txt` 统一归档至 `wt8_test/archived/`（保留全部 `.csv` 与 `research_trials.csv`），输出最终可实盘配置报告。
```
