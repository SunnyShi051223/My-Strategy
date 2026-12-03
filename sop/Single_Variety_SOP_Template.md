# 单品种策略定制标准范式（可复用执行手册）

> 本手册提炼自 `沪铜主连`（WT8 30 年基准）与 `焦煤主连`（四级隔离 + 研究预算首跑实战）两轮完整实践，作为后续任意品种（如 `烧碱主连`、`锰硅主连`、`工业硅主连`、`纯碱主连` 等）一键复用单品种 SOP 的标准作战清单。

---

## 一、标准目录与产物规范

每启动一个新品种 `<SYM>`，所有过程文件统一收口在两个隔离位置，不污染 `ts_features.csv` 与 `88 品种初筛库`：

1. **过程研发区**：`feature/experiments/V3_1_Curated/sop_workspace/<SYM>/`
   * `dev_dossier.json` & `behavior_response_{1day,1h}.csv`（Stage 1 Dev-only 产物）
   * `stage2_dev_screening.csv`（Stage 2 基石初筛表）
   * `stage3_dev_gate_screening.csv`（Stage 3 `A+B` 门控与随机对照表）
   * `stage4_frozen_holdout_results.csv`（Stage 4 冻结后唯一一次 Holdout 终审表）
   * `research_trials.csv`（全流程成功+失败试验台账）
2. **WT8 实盘与迭代源码区**：`feature/<SYM>/<1day|1h>/wt8_test/`
   * **`1day` 与 `1h` 必须各自输出对应的纯状态机 `.txt` 源码**（哪怕某一周期标为探索/对照组，也须交付源码供 WT8 全历史回测与信号 CSV 回传）；被多轮迭代淘汰的历史版本移入 `wt8_test/archived/`。

---

## 二、五步可复用人机闭环清单（Python + WT8 信号回传迭代）

### Step 1：先封存 Holdout，生成 Dev-only 档案
```powershell
D:\Anaconda3\envs\TqSDK\python.exe -c "import sop_toolkit as st; st.build_dev_stage1_dossier('<品种名>')"
```
* **输出必查**：
  1. 看 `dev_dossier.json` 中的 `evidence_contradictions`（避免被 `hurst_rs` / `dev20_adf_p` 幻觉误导）；
  2. 看 `behavior_response_{1day,1h}.csv` 判断该品种究竟偏**追高延续**、**下破陷阱反转**、**高波动放量回归**还是**毫无行为优势（直接跳过）**。

### Step 2：物理截断 `[:dev_end]` 筛出最多 5 个标准基石，并导出双周期首批 WT8 `.txt`
* 根据 Step 1 的行为假设，每周期只选 **`<= 5`** 个标准默认参数策略（严禁全库盲扫后再“假装假设”）。
* 同步评估 `LS / LongOnly / ShortOnly` × `0bps / 3bps` × `Dev_H1 / Dev_H2` 半程稳定性 + `Alpha vs Exposure-Matched Hold`。
* **必须为 `1day` 与 `1h` 各自导出 `1~3` 份纯状态机 WT8 `.txt`**（交付你直接在文华 WT8 跑全上市历史换月回测），并告知各策略在 Python Dev 中的预期定位（主力 / 探索 / 观察对照）。

### Step 3：WT8 信号回传诊断 × `3~5` 个有机制理由的 `B` 滤波（`2~3` 轮闭环迭代）
* 你在 WT8 跑完双周期回测后，导出信号明细 `.csv` 放回 `wt8_test/`；Agent 用 `sop_toolkit.evaluate_wt8_csv_by_eras(..., reveal_holdout=False)` 分时代核算 **Early (<2016) + Dev** 逐日盯市 MTM 与真实换月损耗（严禁偷看末尾 Holdout），诊断“早年是否存活、日内是否过密磨损、浮亏回撤有多大”。
* **参考姊妹配对**：`焦煤↔焦炭`、`沪铜↔国际铜`、`烧碱↔纯碱/PVC`、`工业硅↔多晶硅`、`锰硅↔硅铁`、`热卷↔螺纹`。
* 使用 `sop_toolkit.evaluate_gate_with_exposure_control()` 检验 `A+B` 必须同时满足：
  1. 实质性提升原基石 `A` 或显著修复 `Dev_H1/H2` 薄弱半区；
  2. `ab_beats_rand_prob >= 0.65`（真正击败**同暴露随机门控**，而非单纯缩仓位）；
  3. 在姊妹品种对应 Dev 期至少不造成结构性恶化（或明确记录是否可跨品种迁移）。
* **若全部滤波均不优于原始 `A`，立刻保留原始 `A`（如焦煤 `OutsideBar_Rev`）；每轮迭代后更新双周期 WT8 `.txt` 再交由你跑 WT8 验证，最多迭代 `2~3` 轮后锁定冻结名单。**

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
