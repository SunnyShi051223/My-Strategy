# My-Strategy：单 CSV 中国期货品种级择时策略发现与验证框架

本项目定位为一个**品种级择时策略发现与样本外验证框架**，围绕核心问题展开：**给定单一期货品种的一份日线（`1day`）或小时线（`1hour`）CSV 行情，能否依据其自身历史统计特征，稳定筛选出具备样本外择时优势与抗摩擦空间的技术指标策略？**

* **研究边界**：日线与小时线完全独立评估；仓位限定为**固定 1 手多头 / 空仓 / 1 手空头（不复利，50w 基准资金，`MULTIPLIER = 1.0`）**；暂不包含组合投资与主连换月管理。
* **数据范围**：覆盖 `data/` 下全部 **88 个**中国期货主连品种 × 双周期（`176` 份 CSV），行情数据截至 **`2026-10-29`**。

---

## 一、整体研究流程

```mermaid
flowchart TD
    D["data/<品种>/{1day,1hour}.csv<br/>88 品种原始行情 (截至 2026-10-29)"] --> S1["Steps 1–4: 数据质检与统计画像<br/>Hurst · VR · ACF · ER · 波动率"]
    S1 --> SP["单 CSV 区间切分<br/>前 85% 开发研究区 [0:dev_end] | 末尾 15% Final Holdout 封存"]
    SP --> WF["Step 5a–5c (Step A): 滚动 Walk-Forward<br/>Train 方向画像 -> Val 稳定性择优 -> Test 账本"]
    STRAT["strategy/ 策略库 (59 注册 / 35 核心池)"] --> WF
    WF --> S6["Step 6: 命名双图表与 88 品种适配清单"]
    WF --> SB["Step 5d (Step B): 同池四组消融 + 0~5 bps 成本压测"]
    WF --> SC["Step 5e (Step C): 13.6万次 Signal Response + A/B/C/D/U 分级"]
    SB --> FH["Step 5f (Final Holdout): 截止 2026-10-29 一次性盲测验收 (Sharpe + Calmar)"]
    SC --> FH
```

### 各阶段实施细节与信息边界
1. **Steps 1–4（行情清洗与五维统计画像）**：逐 Bar 计算 `ts_features.csv`（涵盖交易时段映射、波动率、效率比 `ER`、分位统计等）与 `stat_profile.json`，识别跳空、零成交及断档异常。
2. **Step A（单 CSV 核心池 Walk-Forward 与 P0 工程加固）**：
   * **完全单 CSV 独立**：不采用任何全市场横向排名、中位数或跨品种 FDR。
   * **信息时点严密隔离**：每份 CSV 末尾 **15%**（不少于日线 120 根 / 小时线 600 根，前设 `PURGE_BARS = 5`）封存为 **Final Holdout**；`1h` 年化因子严格仅从当前折 Train 起止时间推算。
   * **Train 画像过滤 + Val 强化门槛**：在每折 `[0 : train_end]` 判定 `trend` / `mr` / `neutral`，过滤匹配 `behavior_type` 的候选；Val 要求自适应最低交易数（日线 `>= max(6, round(val_len/40))`、小时线 `>= max(15, round(val_len/60))`）、`val_sharpe > 0.15`、邻域均值 `> 0` 且回撤收益比 `>= 0.25`，不达标自动退回 `Cash_NoStrategy`。
   * **统一精确账本与质检隔离**：本根收盘信号、次根开盘成交、折末强平结算，逐笔交易盈亏与逐 Bar 盈亏对账误差 `< 1e-6`（实际最大 `4.55e-13`）；测试折 `zero_vol_ratio > 0.30` 等严重异常标为 `Test_Quality_Alert` 并从全市场均值中隔离（日线拦截 7 个、小时线拦截 8 个僵尸合约）。
3. **Step 6（可视化与品种总览）**：为全部 `159` 组完成回测的 `(品种, 周期)` 输出策略命名曲线图 `equity_curve_<策略名>.png` 与多策略同框对比图 `multi_strategy_curves.png`。
4. **Step B（同池配对消融与费率阶梯压力测试）**：在 `72` 个洁净开发期品种上同池对比 `prior_dir`（Train 方向过滤）、`open_all`（35 池全开放）、`anti_dir`（反向先验）与 `rand_equal_10x`（10 组等规模随机子集），并叠加 `0 / 1.5 / 3.0 / 5.0 bps` 单边费率账本回放。
5. **Step C（Signal Response 行为发现与 A/B/C/D/U 证据分级）**：提取 `136,646` 条开发期 OOS 次根开盘入场事件，评估 `h = 1, 3, 5, 10, 20` 根前向收益（bps）、衰减与 `ER_20` 状态分化，结合显著性、流动性与万 3 存活能力生成五级研究证据档案。
6. **Final Holdout（至 `2026-10-29` 一次性盲测验收）**：在开发期冻结规则后，对封存的末尾 15% 行情跑路线 1（精选候选）与路线 2（全市场分级检验），同步评估 **Sharpe** 与 **Calmar（卡玛率 = 年化收益率 / 最大回撤率）**。

---

## 二、目前已完成的成果与核心研究结论

* **策略库与工程化**：构建了涵盖趋势、均值回归、突破、量价共振四大类的独立 `strategy/` 包（共 **59** 个策略，`get_core_strategies()` 返回 `classic` 11 + `archive_highfreq` 24 = **35** 个核心策略，版本 `2.1.0-core35`），抽离核心引擎至 `research_engine.py`，并通过 `tests/test_research_engine.py` 自动化验证了因果性、非零成本账本一致性与 Holdout 隔离性。
* **方法论验证（Step B 消融结论）**：
  * **小时线 `1h`**：画像先验真实有效（`prior_dir` 均 Sharpe `0.174` > `open_all` `0.120` > 等规模随机 `0.110` > 反向 `anti_dir` `-0.006`，显著胜过反向组 `p=0.032`、边缘胜过等规模随机 `p=0.089`）。
  * **日线 `1day`**：`trend` 方向标签有效（`0.272` vs `0.215`），但当前负自相关 `mr` 标签在日线上存在错配，仍需结合效率状态细分。
* **成本与行为规律（Step B + C 结论）**：
  * 纯价格 0 成本下表现亮眼的高频小时线指标（如 `BBI_Rev` 单边毛利仅 `0.14 点`、`RSI_Rev` `0.07 点`）多数属于 **Grade C 伪优势**，加 `3.0 bps/边` 摩擦后全市场均值转负；
  * 真正跨越双边 `6 bps` 摩擦门槛的机制集中在**日线中低频过冲反转**（如 `Turtle_Rev` 持有 5~20 天均毛收益达 `+21.5 ~ +22.7 bps`、`SAR_EMA120_Rev` 万 3 下仍维持 `66.7%` 跨品种胜率）与**中效启动段趋势突破**（`Mid_ER` 下的 `Donchian_Filtered`、`MACD`）。
* **双期一致通过 Final Holdout 盲测的推荐关注标的（0 成本、`MULTIPLIER=1.0`、Sharpe & Calmar 双优）**：
  * **长盲测稳健主力（1.1~1.7 年 Holdout，策略前后一致）**：`硅铁主连 1h`（`OutsideBar_Rev`, Holdout Sharpe `0.57` / Calmar `0.73`）、`不锈钢主连 1day`（`DPO_Rev`, Holdout Sharpe `0.56` / Calmar `0.57`；默认版 `0.79 / 0.92`）、`甲醇主连 1h`（`BOLL`, Holdout Sharpe `0.45` / Calmar `0.35`，小时成交 13.7 万手）。
  * **短周期高弹性观察池（5~6 个月 Holdout）**：`碳酸锂主连 1h`（`DPO`, Holdout Sharpe `1.50` / Calmar `3.02`，唯一双期纯趋势赢家）、`对二甲苯主连 1h`（`ZScore_Revert / Fixed3`, Holdout Sharpe `0.82~1.51` / Calmar `1.45~3.73`）、`烧碱主连 1h`（`KDJ_Rev`, Holdout Sharpe `2.76` / Calmar `6.07`）以及改用默认参数的 `低硫燃料油主连 1h`（`Turtle_Rev(20,10)` Holdout Sharpe `0.65` / Calmar `0.71`）。

---

## 三、项目目录结构与产物路径说明

```text
My Strategy/
├── Readme.md                          # 本文档：研究流程、结论与产物路径总览
├── research_engine.py                 # 单 CSV 核心引擎 (WF 选模 / 账本 / 消融 / 信号响应 / Holdout)
├── notebook.ipynb                     # 主研究笔记本 (Cells 0–16: 画像 -> Step A/6/B/C -> Holdout)
├── 择时指标库.md                      # 指标原理与策略注册清单说明
├── data/                              # 88 品种原始行情 ({1day,1hour}.csv) 与 future_list.csv
├── strategy/                          # 59 个模块化择时策略源码与注册表 (classic/archive_highfreq/archive)
│   ├── __init__.py                    # STRATEGY_REGISTRY_VERSION = "2.1.0-core35"
│   ├── base.py                        # BaseStrategy 基类与 Numba 通用算子
│   ├── trend/                         # 趋势类 (SAR, Supertrend, MACD, AMA, BBI, DKX, TRIX...)
│   ├── mean_reversion/                # 均值回归/震荡类 (ZScore, RobustZ, KDJ, DPO, RSI, BOLL...)
│   ├── breakout/                      # 突破类 (Donchian, Turtle, OutsideBar, HCL...)
│   └── volume_combo/                  # 量价/共振类 (BOLL_RSI, SAR_EMA120, OBV)
├── tests/
│   └── test_research_engine.py        # Step A/B/C/Holdout 全套自动化单测
└── feature/                           # 全部结构化实验产出
    ├── data_quality_report.csv        # 全市场数据质量审计报告
    ├── profile_summary_{1day,1h}.csv  # 全市场 88 品种统计画像汇总表
    ├── profile_overview.png           # 全市场统计画像总览图
    ├── experiment_manifest.json       # Step A 实验配置、Git Commit 与数据哈希快照
    ├── single_csv_strategy_{1day,1h}.csv     # 88 品种 Walk-Forward 开发期主结果表
    ├── all_strategies_results_{1day,1h}.csv  # 同一 OOS 区间内全部 35 核心策略对比长表
    ├── strategy_benchmark_summary.csv        # 隔离异常品种后 35 策略跨品种均值榜单
    ├── strategy_playbook.csv                 # 88 品种 × 双周期 Walk-Forward 适配总清单
    ├── single_csv_validation.png             # Step A Walk-Forward 与核心策略汇总图
    ├── ablation_step_b/               # Step B 同池消融与成本压测专题产出
    │   ├── ablation_summary.csv              # 4 实验组 (prior/open/rand10x/anti) 总体均值对比
    │   ├── ablation_paired_tests.csv         # 配对 t 检验 / Wilcoxon / HAC 显著性结果
    │   ├── ablation_paired_{1day,1h}.csv     # 72 洁净品种逐品种配对明细
    │   ├── wf_cost_ladder_summary.csv        # WF 在 0 / 1.5 / 3.0 / 5.0 bps 下的存活统计
    │   ├── core35_cost_ladder_summary.csv    # 35 核心策略各费率档跨品种表现
    │   └── step_b_ablation_and_cost.png      # Step B 四组消融与费率阶梯图
    ├── behavior_step_c/               # Step C 信号响应与分级档案专题产出
    │   ├── signal_response_by_horizon.csv    # h=1,3,5,10,20 条件收益(bps)、MFE/MAE 与衰减
    │   ├── signal_response_by_regime.csv     # 按 ER_20 效率与 Train 方向拆解的条件收益
    │   ├── evidence_graded_playbook.csv      # 融合开发期/成本/流动性的 A/B/C/D/U 证据分级表
    │   └── step_c_signal_response.png        # Step C 信号衰减、状态分化与分级分布图
    ├── holdout_final/                 # Step 5f Final Holdout (至 2026-10-29) 盲测产出
    │   ├── holdout_full_market_{1day,1h}.csv # 全市场 Holdout 评估明细 (含 Sharpe 与 Calmar)
    │   ├── holdout_by_grade_summary.csv      # Grade A/B/C/D 在 Holdout 上的检验汇总
    │   ├── holdout_top_recommendations.csv   # 双期一致通过的 Sharpe+Calmar 优选榜单
    │   └── holdout_acceptance_report.png     # Holdout 验收散点与 Top 品种净值曲线图
    └── <品种名>主连/<1day|1h>/       # 各品种单周期独立工作目录
        ├── ts_features.csv                   # 特征时间序列
        ├── stat_profile.json                 # 单品种统计画像指标
        ├── wf_folds.csv                      # Walk-Forward 逐折选模与测试明细
        ├── oos_equity.csv                    # 样本外逐 Bar 盯市盈亏与回撤
        ├── oos_trades.csv                    # 样本外逐笔交易账本
        ├── all_strategies_eval.csv           # 同区间 35 个体策略 + WF + Buy&Hold 对比表
        ├── strategy_summary.json             # 单 CSV 策略汇总与 Holdout 边界元数据
        ├── equity_curve_<胜出策略名>.png     # 带策略命名的单策略收益与回撤曲线
        └── multi_strategy_curves.png         # WF 胜出策略 + Top 3 个体 + Buy&Hold 同框对比图
```

---

## 四、快速验证与调用

```python
import pandas as pd
from strategy import get_strategy, list_strategies

bars = pd.read_csv("data/硅铁主连/1hour.csv")
mr_candidates = list_strategies(behavior_type="mr_like")
positions = get_strategy("OutsideBar_Rev").generate_positions(bars)
```

运行全套自动化单测（因果性、账本对账、Train 年化边界、Holdout 封存及评估器校验）：

```bash
python tests/test_research_engine.py
```
