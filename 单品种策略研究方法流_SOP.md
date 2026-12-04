# 单品种期货策略研究方法流 SOP（总入口与移交提示词）

> **重要说明**：为避免将单个品种经验固化为全市场模板，原 SOP 已拆分为两份文件：
> 1. **通用研究规范与防泄漏红线（必读）**：[sop/SOP_Core.md](sop/SOP_Core.md)（L1/L2/L3 行为发现先于指标 + 粗尺度高原 + `Type A~F` 诊断迭代）
> 2. **双周期可复用实战清单**：[sop/Single_Variety_SOP_Template.md](sop/Single_Variety_SOP_Template.md)
> 3. **实战参考案例**：[sop/Case_Study_SHFE_CU.md](sop/Case_Study_SHFE_CU.md)（沪铜）、[sop/Case_Study_DCE_JM.md](sop/Case_Study_DCE_JM.md)（焦煤）
> 4. **双引擎 Python 工具**：[sop_toolkit.py](sop_toolkit.py)（L3 多尺度行为发现矩阵 / 冲击 / 4象限 / 暴露对照 / WT8 MTM）与 [strategy_diagnostics.py](strategy_diagnostics.py)（逐笔 MFE/MAE / GATE 反事实 / 尾部依赖 / `Type A~F` 诊断）

---

## 一、五阶段流水线速览（严格执行四级信息隔离）

```text
Stage 1: Dev-only 统计画像 + 行为响应前置 (sop_toolkit) + 研究预算锁定
   ↓  (严禁触碰 Holdout)
Stage 2: 双周期 (1day + 1h) 纯状态型 WT8 导出 → 用户 WT8 回测 → 信号明细 CSV 逐日 MTM 诊断
   ↓  (仅基于 Early+Dev 与关联品种 Dev 迭代，最多 2~3 轮)
Stage 3: 预算内 A+B 结构共振动因检验 + 同暴露随机对照 → 更新双周期 WT8 .txt 复测
   ↓  (全部规则冻结后，仅对 Holdout 做一次性盲测验收)
Stage 4: 多空分离 Alpha/Beta 归因 + 唯一一次 Holdout 最终验收 (`reveal_holdout=True`)
   ↓
Stage 5: WT8 逐日盯市重建 (Daily MTM) + 跨时代相关性与实盘手数装配
```

---

## 二、分阶段标准移交提示词（直接复制使用）

### Stage 1 提示词（Dev 边界画像 + 行为响应 + 首批纯状态 WT8 代码）
```text
请先完整阅读 `sop/SOP_Core.md`（参考 `sop/Case_Study_SHFE_CU.md`，但不得将沪铜机制套用为默认模板），严格按 SOP 对新目标品种【品种名】执行 Stage 1：
1. 调用 `sop_toolkit.build_dev_stage1_dossier("【品种名】")` 生成严格仅含开发期 `[0 : dev_end]` 的统计画像与 7 类条件行为响应表（`behavior_response_{1day,1h}.csv`）。严禁读取或偷看 Holdout 区间。
2. 结合开发期统计画像与条件收益差异，显式列出【支持证据】与【冲突反证】（警惕 Hurst R/S vs DFA 分歧与滚动去趋势 ADF 伪平稳），锁定研究预算并记录入 `research_trials.csv`。
3. 圈定每周期 <= 5 个有行为依据的标准默认参数基石，**为 `1day` 与 `1h` 各自生成至少 1~3 个纯状态型 WT8 `.txt` 代码**（事件触发必须锁存为 DIRV + AUTOFILTER;，严禁参数微调），交由我跑 WT8 全历史换月回测。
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
