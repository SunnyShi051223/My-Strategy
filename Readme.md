# My-Strategy：单 CSV 中国期货品种级择时策略发现与验证框架

本项目定位为一个**品种级择时策略发现与样本外验证框架**，围绕核心问题展开：**给定单一期货品种的一份日线（`1day`）或小时线（`1hour`）CSV 行情，能否依据其自身历史统计特征，稳定筛选出具备样本外择时优势与抗摩擦空间的技术指标策略？**

* **当前版本与策略池**：`3.1.0-curated`（`STRATEGY_REGISTRY` 共注册 **92** 个策略含 `_Rev` 反做与**单手区间网格择时 Single-position Grid Timing**，V3.1 核心实验采用正交精简池 **62** 个策略 × `LS / LongOnly / ShortOnly` = **186** 候选；实验产物按 `exp_id` 完全隔离在 `feature/experiments/V3_1_Curated/`）。
* **研究边界**：日线与小时线完全独立评估；仓位限定为**固定 1 手多头 / 空仓 / 1 手空头（不复利，50w 基准资金，`MULTIPLIER = 1.0`，Val 维持 `COST_PER_SIDE = 0.0` 且保留全部单边策略不以 `Buy&Hold` 淘汰）**；抗摩擦与流动性（`be_bps`、`dev_avg_volume`、`3 bps` 参考净值）在结果表中并列披露供实盘人工筛选。
* **数据范围**：覆盖 `data/` 下全部 **88 个**中国期货主连品种 × 双周期（`176` 份 CSV），行情数据截至 **`2026-10-29`**；短历史新品种（`<1.5` 年）自动启用 `ShortHistory_Exploratory` 缩短窗口探索。

---

## 一、整体研究流程（V3.1 隔离架构）

```mermaid
flowchart TD
    D["data/<品种>/{1day,1hour}.csv<br/>88 品种原始行情 (截至 2026-10-29)"] --> S1["Steps 1–4: 数据质检与不可变基础特征<br/>feature/<品种>/<tf>/ts_features.csv"]
    S1 --> SP["单 CSV 区间切分<br/>Standard_Holdout: 前 85% 开发 + 末尾 15% Holdout | ShortHistory: 缩短探索窗口"]
    SP --> WF["Stage A: V3.1 滚动 Walk-Forward (exp_dir 隔离)<br/>62 正交池×3方向 | 温和软先验(0.15) | 参数平台惩罚(0.25) | 冻结 strategy_spec"]
    STRAT["strategy/ 策略库 (92 注册 / 62 正交精简 V3.1)"] --> WF
    WF --> SB["Stage B: 开发期 5 组消融 + 交易日截面组合检验 + 0~5 bps 成本阶梯"]
    WF --> SC["Stage C: 纯开发期口径 Signal Response + 含流动性门控分级"]
    SB --> FH["Stage D: 历史 OOT 诊断验收 (Holdout via strategy_spec: Sharpe + Calmar)"]
    SC --> FH
```

### V3.1 关键工程与研究改进
1. **实验版本彻底隔离与 `strategy_spec` 序列化**：所有 Walk-Forward 折表、账本、消融、分级与 Holdout 验收结果按实验 ID 归档于 `feature/experiments/V3_1_Curated/`（配合 `feature/latest.json` 指针），不再覆盖共享特征目录或混用 V2/V3 产物；每折与 Holdout 均冻结完整 `strategy_spec`（`strategy_id`、`dir_mode`、`params` 字典、`train_end_idx`），彻底支持 `LS / LongOnly / ShortOnly` 并禁止静默退回默认参数。
2. **修复历史口径泄漏与时间切分一致性**：统一所有流程向 `classify_train_behavior_and_anchor(..., timeframe=timeframe)` 显式传参；Step C 均价、成交量与盈亏平衡 `be_bps` 严格仅由开发期 `[0 : dev_end]` 成交额计算，流动性过滤直接写入 `A_Strong_3bps_Liq` 布尔门槛；小时线 `daily_sharpe` 与组合检验按中国期货交易日（夜盘 `>=20:00` 归入次交易日）聚合。
3. **控制选择偏差而不牺牲单边机会**：V3（`92×3=276` 全池硬过滤）曾在 `1day` Holdout 跌至 `-0.097`。V3.1 改为 **62 正交精简池 + 参数平台惩罚**（要求邻域中位数 Sharpe `> 0` 并对参数方差惩罚 `0.25*std`）+ **温和软先验（`-0.15`）**，在维持 `Val` `0` 成本和完整保留单边策略的前提下显著缓解过拟合。
4. **检验口径说明**：由于同一 2025–2026-10 Holdout 已跨 V2/V3/V3.1 多轮检验，该区间应客观定位为**历史外推诊断基准（Diagnostic OOT）**，真正的新样本外盲测以 2026-12 起的实盘/模拟前瞻跟踪为准。

---

## 二、V3.1 核心研究结论（客观实证）

* **V3.1 显著扭转了 V3 的过拟合滑坡（`n=72` 洁净 `Standard_Holdout`）**：
  * `1day`：Holdout 末折平均 Sharpe 从 V3 的 `-0.097` 回升至 **`+0.041`**，开发期众数策略均值达 **`+0.138`**。
  * `1h`：Holdout 末折平均 Sharpe 从 V3 的 `+0.137` 提升至 **`+0.180`**（亦高于 V2 的 `+0.174`）。
* **单边策略（`ShortOnly` / `LongOnly`）表现大幅领先双向（`LS`）**：
  * `1h` Holdout：`ShortOnly`（`n=17`）正收益占比 **`70.6%`**、平均 Sharpe **`+0.551`**、平均 Calmar **`+1.176`**；`LongOnly`（`n=14`）众数版平均 Sharpe **`+0.377`**；同期 `LS`（`n=39`）末折均值为 `+0.130`。
  * `1day` Holdout：`ShortOnly`（`n=17`）正收益占比 **`64.7%`**、平均 Sharpe **`+0.243`**、平均 Calmar **`+0.856`**。
* **方向先验的统计界限（诚实结论）**：Stage B 配对消融与交易日截面组合检验均表明，`soft_prior` / `hard_prior` 在全市场开发期尚未以统计显著性稳定战胜 `open_all`（尤其日线全组别组合 Sharpe 仍负，小时线 `hard_prior` 均 Sharpe `0.100` 高于 `anti_dir` `-0.061` 但组间差值 `p > 0.10`）；因此方向先验目前仅作**弱启发式偏置**，选品仍需依赖成本空间、回撤比与流动性综合复核。
* **小时线分级有效性显著优于日线**：在 `1h` 上，通过开发期 `B_Survive_3bps` + `A_Strong_3bps_Liq`（共 `n=12`）的标的在 Holdout 上 **`11/12`（`91.7%`）取得正收益**（`B` 组均值 Sharpe `+0.777` / Calmar `+1.528`）；而 `1day` 高夏普开发期名单在 Holdout 上仍存在明显均值回归，单品种挑选时日线切忌只看历史极值 Sharpe。
* **双期一致（Dev + Holdout 均正且抗摩擦、高流动性）重点实盘参考名单（`0` 成本，`MULTIPLIER=1.0`）**：
  * **首推一致性主力（众数策略 == 末折策略）**：`烧碱主连 1h`（`KDJ_Rev@ShortOnly`，Holdout Sharpe **`4.22`** / Calmar **`7.62`** / `be_bps=24.6` / 均量 `4.1万`）、`花生仁主连 1h`（`BOLL@ShortOnly`，Holdout Sharpe **`0.86`** / Calmar **`1.05`** / `be_bps=17.3`）、`工业硅主连 1h`（`MACD_Rev@ShortOnly`，Holdout Sharpe **`0.86`** / Calmar **`1.24`** / `dev_be_bps=12.3` / `hold_be_bps=7.0`）。
  * **待实盘对照高匹配标的**：`沪铜主连 1day`（`ADTM@LongOnly`，`B_Survive_3bps`，Holdout Sharpe **`0.87`** / Calmar **`0.78`** / `be_bps=36.3`）、`烧碱主连 1day`（`A_Strong_3bps_Liq`，`KDJ@LS` `0.70` / `DMA@LS` `1.97`）、`低硫燃料油主连 1h`（`A_Strong_3bps_Liq`，`Supertrend_Rev@ShortOnly` `0.37` / `BOLL@LS` `0.52` / `be_bps=25~39`）、`沪银主连 1h`（`RSI@LongOnly` `1.04` / `KDJ@LS` `0.90`）。

---

## 三、项目目录结构与产物路径说明

```text
My Strategy/
├── Readme.md                          # 本文档：V3.1 研究流程、客观结论与产物路径总览
├── research_engine.py                 # 核心引擎 (V3.1 正交WF / strategy_spec / 账本 / 交易日对齐 / Holdout)
├── notebook.ipynb                     # 主研究笔记本
├── 择时指标库.md                      # 指标原理与策略注册清单说明
├── 期货88品种实盘与策略分类.md        # 已实盘 / 待实盘 / 待回测品种追踪清单
├── data/                              # 88 品种原始行情 ({1day,1hour}.csv) 与 future_list.csv
├── strategy/                          # 92 个模块化择时策略源码与注册表 (V3.1 含 62 正交精简子集)
│   ├── __init__.py                    # STRATEGY_REGISTRY_VERSION = "3.1.0-curated"
│   ├── base.py                        # BaseStrategy / ReversedStrategy / Numba 算子
│   ├── trend/                         # 趋势类 (SAR, Supertrend, MACD, AMA, BBI, DKX, TRIX...)
│   ├── mean_reversion/                # 均值回归与单手区间网格择时 (ZScore, KDJ, BOLL, ATRBandGrid...)
│   ├── breakout/                      # 突破类 (Donchian_Filtered, Turtle, OutsideBar, HCL...)
│   └── volume_combo/                  # 量价/共振类 (BOLL_RSI, SAR_EMA120, RSI_ADX, OBV)
├── tests/
│   └── test_research_engine.py        # 因果性、非零成本账本、隔离性、strategy_spec与夜盘日对齐全套单测
└── feature/
    ├── latest.json                    # 指向当前最新权威实验 (experiments/V3_1_Curated)
    ├── <品种名>主连/<1day|1h>/       # 不可变 ts_features.csv / stat_profile.json 及最新 V3.1 三类图表镜像
    │   ├── equity_curve_<胜出策略>_<方向>.png  # 开发期 OOS 收益与回撤曲线
    │   ├── multi_strategy_curves.png          # WF 胜出 + Top 3 默认静态 + Buy&Hold 对比图
    │   └── holdout_curve_<末折策略>_<方向>.png # Dev OOS -> 至 2026-10-29 Holdout 全接力及放大图
    └── experiments/
        └── V3_1_Curated/              # V3.1 完全隔离实验产物根目录
            ├── manifest.json          # 策略池、软先验/平台参数、Git Commit 与数据哈希快照
            ├── v31_playbook_{1day,1h,all}.csv
            ├── walk_forward/<品种>/<tf>/     # 单品种 wf_folds.csv / oos_equity.csv / oos_trades.csv / strategy_summary.json / 三类图表
            ├── ablation/              # Stage B: 5组配对消融 + 交易日截面组合检验 + 成本阶梯 + step_b_ablation_and_cost.png
            ├── behavior/              # Stage C: 纯开发期口径信号衰减 + 含流动性门控分级表
            └── holdout/               # Stage D: Holdout 全市场明细、汇总推荐表 + holdout_acceptance_report.png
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
