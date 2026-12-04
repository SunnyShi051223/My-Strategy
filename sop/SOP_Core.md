# 单品种定制策略通用方法流（SOP Core）

> 本规范沉淀自项目第一至第三轮审阅与实战经验，定义**适用于任意期货品种**的防过拟合研究纪律、信息隔离边界与验证标准。可复用执行清单见 [Single_Variety_SOP_Template.md](Single_Variety_SOP_Template.md)；具体品种实战案例见 [Case_Study_SHFE_CU.md](Case_Study_SHFE_CU.md) 与 [Case_Study_DCE_JM.md](Case_Study_DCE_JM.md)。

---

## 一、核心研究纪律（不可突破的红线）

### 1. 四级信息隔离（严禁 Holdout 泄漏）
| 阶段分区 | 区间定义（默认） | 允许用途 | 禁止用途 |
| :--- | :--- | :--- | :--- |
| **Discovery & Dev（研发区）** | 前 `85%` 开发区间 `[0 : dev_end]`（含 `PURGE_BARS=5`） | 统计画像、行为响应分析、基石初选、`A+B` 结构探索、方向对比 | 不适用 |
| **Historical Challenge（长历史挑战）** | WT8 更早期独立历史段（如 `2016` 年前）与**同板块/跨板块对照** | 验证冻结后的结构是否跨牛熊时代存活 | 不得据此回头新增 10 个新指标反复魔改 |
| **Holdout（封存验收区）** | 末尾 `15%`（`[holdout_start : n]`） | **策略规则与候选完全冻结后，仅做一次性验收** | **严禁在 Stage 1~3 用 Holdout 筛 `A+B` 过滤器或排序** |
| **Blind Forward（未来盲测）** | 上线后未来行情 / 4–8 周模拟盘记录 | 若某品种已多次查看历史 Holdout（标记为`已揭盲挑战区`），以此作最终裁判 | 禁止事后修改 |

* **画像时点约束**：Stage 1 读取的统计画像与行为响应必须严格基于 **`[0 : dev_end]`**（`sop_toolkit.build_dev_stage1_dossier`），不得使用包含 Holdout 的全样本 `stat_profile.json` 来提出研发假设。

### 2. 研究预算（Research Budget）、粗尺度原则与完整试验台账
禁止无经济意义的单点参数微调（如把 `14` 改成 `13/15`），但**允许粗粒度时间尺度高原检验**（如 `n ∈ [5, 10, 20, 40, 60]`：仅当相邻尺度形成连续正期望高原时采纳，孤立单点盈利一律拒收）。同时严控结构空间过拟合：
* **每周期基石候选**：最多 `5` 个（须先通过 Stage 1 多尺度条件收益矩阵发现行为优势，再构造策略表达）；
* **活跃度与可交易性硬门槛（严禁一年不开仓的极稀疏策略）**：日线策略 Dev 期须满足 **年均交易 `>= 10` 笔且最长连续空仓间隔 `<= 120` 天**（`Type_G_Sparse_Signals` 触发即默认淘汰）；小时线须满足 **年均 `>= 25` 笔且最长空仓 `<= 45` 天**；
* **每个基石的结构过滤 `B`**：最多针对性测试 **`3 ~ 5` 种**异类机制（严禁全库几十个指标无脑扫一遍）；
* **诊断驱动迭代（最多 `2~3` 轮）**：每轮迭代必须先跑 `strategy_diagnostics.py` 明确 `Type A~F` 失败归因（无 Alpha / 入场滞后 / 退出回吐 / 状态错配 / 成本吞噬 / 尾部集中），再写明单变量修改假设、预期改善指标与撤销条件；
* **最终冻结候选**：每周期 `1 ~ 3` 个，**Holdout 仅看一次**（允许合理结论为“当前信息边界内某周期无可靠 Alpha”）；
* **试验记录强制留痕**：所有成功与**失败**试验统一记入 `feature/experiments/V3_1_Curated/sop_workspace/<品种>/research_trials.csv`；**被淘汰的 WT8 `.txt` 源码一律移入 `wt8_test/archived/`，严禁物理删除**，确保历史 CSV 随时可复现逻辑。

### 3. 纯状态机与换月安全（Target Position Semantics）
* WT8 在主连换月时会强制 `全清` 再按信号重开。交易执行层必须采用 `DIRV` 状态锁存 + `AUTOFILTER;`（即 `Signal Event -> Target Position -> Execution State`），确保换月清仓后下一根 Bar 仍能自动恢复目标持仓。
* 禁止在信号中混入依赖开仓价格/持仓历时的脆弱语句（如 `BKPRICE`、`BARSBK`）。

### 4. 双周期 WT8 标配交付与人机迭代闭环（Dual-Timeframe WT8 Loop）
* **日线 + 小时线双周期必交**：每次对单品种完成 Stage 2/3 Python `Dev` 验证后，**`1day` 与 `1h` 均须分别生成 `1~3` 份纯状态型 WT8 麦语言 `.txt` 源码**（放于 `feature/<品种>/1day/wt8_test/` 与 `1h/wt8_test/`），不得仅输出单一周期。即便某周期在 Python 短历史/高摩擦下处于边缘观察或已触发预警，仍应提供其最具代表性的基石或过滤探索版 `.txt` 并标注风险定位，以便研究者在文华 WT8 中检验**更早上市历史与真实主力换月**是否给出不同结论。
* **人机迭代放在 Stage 4 终审之前**：
  1. 研究者在 WT8 跑通 `1day` 与 `1h` 的全历史换月回测，并将导出信号明细 `.csv` 放回各自 `wt8_test/` 目录；
  2. Agent 调用 `sop_toolkit.evaluate_wt8_csv_by_eras(..., reveal_holdout=False)`，在**迭代期物理屏蔽末尾 `Holdout`**的前提下，计算 WT8 `Early (<2016)` 与 `Dev` 分时代逐日盯市（Daily MTM）Sharpe、MaxDD 与移仓磨损，识别下一轮结构改进点（最多 `2~3` 轮研究预算）；
  3. 仅当双周期规则均稳定并冻结后，才将 `reveal_holdout=True` 执行唯一一次 Stage 4 `Holdout` 终审。

---

## 二、五阶段标准执行流程

### Stage 1：行为发现先于指标（`sop_toolkit.build_dev_stage1_dossier`）
1. 划分 `Dev / Holdout` 边界，仅在 `[0 : dev_end]` 严格区分三层统计产物（**L1 描述 → L2 状态 → L3 条件预测**）：
   * **L1 描述画像**：`stat_profile_dev`（波动率、流动性、DFA、VR、量仓关系与矛盾自检）。
   * **L3 多尺度行为矩阵与冲击/四象限**（`behavior_matrix_{1day,1h}.csv`、`behavior_response_{1day,1h}.csv`、`regime_shock_{1day,1h}.json`）：检验 `Momentum / Deviation_Revert / Breakout` 在 `[5,10,20,40,60] × [1,3,5,10,20]` 的扣漂移超额收益（含 Newey-West `t` 检验）、`Shock_t = r_t/sigma` 极端冲击、隔夜跳空及因果 `2x2` 状态象限表现，并跑通 `Ridge / 单层决策树` OOS 线性与阈值可预测性天花板验证。
2. **输出可证伪假设卡（不凭 L1 直接猜指标）**：必须基于 L3 显著高原与 4 象限差异列出支持/反证，并形成待检验假设后再选出每周期 `<= 5` 个基石候选。

### Stage 2：双周期 WT8 麦语言导出与策略失败诊断（`strategy_diagnostics.py`）
1. 为 **`1day` 与 `1h` 分别输出 `1~3` 份纯状态型 WT8 `.txt` 源码** 交由研究者跑通文华 WT8 全上市历史换月回测并回传信号明细 `.csv`。
2. 用 `sop_toolkit.evaluate_wt8_csv_by_eras(..., reveal_holdout=False)` 与 **`strategy_diagnostics.diagnose_wt8_csv(..., end_date=dev_end)`** 解析全部 WT8 信号，在不泄露 Holdout 的前提下输出：**逐笔 MFE/MAE 浮盈捕获率、Top-3 尾部集中度、4 象限归因、以及 `Type A~F` 失败归因标签**。
3. 若诊断为 `Type E` 成本吞噬或 `Type D` 状态错配，仅允许切换**粗粒度大尺度**或状态门控（先定位死因再单变量修改，不得无假设微调）。

### Stage 3：预算约束下的 `A + B` 结构共振动因、反事实与暴露对照
1. 根据 Stage 2 诊断出的 `Type B/C/D` 病因，挑选 `3~5` 个有机制理由的异类标准指标 `B` 并在 `Dev` + 姊妹品种 `Dev` 上对比 `State Gate` / `Event Gate` / `Hard AND` / `Dual Latch`。
2. **双重强制校验（同暴露随机 + GATE 反事实）**：
   * 使用 `sop_toolkit.evaluate_gate_with_exposure_control` 证明跑赢 **原基石 `A`** 与 **同暴露随机门控（`ab_beats_rand_prob >= 0.65`）**；
   * 使用 `strategy_diagnostics.diagnose_python_strategy(..., base_pos_a=pos_a)`（或 `diagnose_wt8_csv(..., base_wt8_csv_path=...)`）核查 **被过滤阻断交易的事后盈亏（`missed_gain_pnl` vs `avoided_loss_pnl`）**，确认没有因过滤掉少数趋势主升浪而制造“高胜率假象”。

### Stage 4：多空分离、Alpha/Beta 拆解与 Holdout 终审
1. 对比 `LS`、`LongOnly`、`ShortOnly` 并结合 **同暴露基准（`Buy&Hold` / `Sell&Hold` / `Exposure-Matched Hold`）**，明确收益中多少来自品种长期漂移 Beta、多少来自信号协方差 Alpha；同时保留空头腿在危机熊市中的独立护城河评价。
2. 所有规则、参数与方向模式**冻结后**，对封存 `Holdout` 执行**唯一一次**最终验收并记入 `research_trials.csv`。

### Stage 5：WT8 逐日盯市重建与跨波互补装配
1. **盯市口径纠偏**：WT8 信号明细仅在开平/换月更新已实现权益，单凭已实现权益会低估持仓浮亏回撤。组合评估前必须优先导出 WT8 每日权益，或用 `sop_toolkit.reconstruct_wt8_daily_mtm` 结合日线收盘价重建**逐日盯市（Daily MTM）净值**后再算 Sharpe、Calmar、MaxDD 与相关性（若仅用事件重采样需明确注明为近似估计）。
2. **两阶段分离**：单策略验证用固定 1 手；组合装配时明确**账户资金预算、整数手数、保证金与多空净额抵消规则**，切勿直接将多份 50w 一手净值简单平均当作真实可交易仓位。
3. **沉淀归档**：保留每周期精锐策略 `.txt` 在 `wt8_test/`，被淘汰策略移入 `wt8_test/archived/`，保留全部历史 `.csv` 与 `research_trials.csv`。
