# 实战案例复盘：烧碱主连（CZCE.SH）行为发现驱动首战盲测验收

> 本案例为**全新升级范式（L3 行为发现先于指标 + 粗尺度高原 + `strategy_diagnostics.py` 病理/反事实诊断 + 唯一一次未揭盲 Holdout 终审）**在先前从未人工调优过的 `P1` 品种 **烧碱主连（`KQ.m@CZCE.SH`）** 上的完整首次盲测检验。全流程脚本与台账见 [sop_workspace/烧碱主连/](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/)。

---

## 一、Stage 1：L3 多尺度行为发现（Strict Dev-Only，`as_of` 物理截断）

* **边界**：`1day` Dev 截至 `2026-04-23`（`627` 根），`1h` Dev 截至 `2026-05-13 22:00`（`4,430` 根）。
* **Dev 行为矩阵核心发现**（[behavior_matrix_1day.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/behavior_matrix_1day.csv) / [1h](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/behavior_matrix_1h.csv) / [regime_shock_1h.json](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/regime_shock_1h.json)）：
  1. **`1day` 慢尺度（`n=40~60`, `h=20`）显著反趋势/反突破**：`Breakout(60, 20)` 均亏 **`-432.8 bps`**（`nw_t = -3.24`），`Momentum(60, 20)` 均亏 **`-328.0 bps`**（`nw_t = -2.61`），而 `Deviation_Revert_Long(40~60, 20)` 高达 **`+535 ~ +693 bps`**（`nw_t = +2.81 ~ +3.55`）。
  2. **`1h` 存在清晰的中慢尺度顺势动量高原**：`Momentum` 在 `h=20` 上从 `n=10 (+4.0)` → `n=20 (+12.9)` → **`n=40 (+29.5 bps, nw_t=+2.15)`** → **`n=60 (+30.2 bps)`** 形成连续高原；同时 `HighVol_LowER` 象限存在短程低吸回归（`z20_rev_h5 = +59.3 bps`）。
  3. **可预测性天花板检查（`h=5` Ridge/树桩）**：双周期均属 `Weak_Linear_Tree_Ceiling`，提示短期 5-bar 线性预测极弱，必须把策略持有尺度拉长到 **`n=40` / 慢均线级别**（日内或跨周）。

---

## 二、Stage 2 & 3：粗尺度候选诊断与反事实对照（Strictly Dev + 姊妹 `纯碱主连`）

运行 [sh_stage2_3_dev_pilot.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/sh_stage2_3_dev_pilot.py) 后，`strategy_diagnostics.py` 给出关键归因：
* **`1h DKX(40,10)@LS` + `OBV(60) state_gate`**：将 Dev Sharpe 由 `0.226` 抬至 **`0.485`**（`beats_rand = 95%`），**反事实检验显示被阻断的 `18` 笔交易中 `missed_winners = 0`、`avoided_losers = 18`（100% 躲开亏损，`net_filter_value = +440.2`）**，且在姊妹 `纯碱` Dev 同步由 `0.343` 提升至 `0.429`。
* **`1h MA_Cross(20,60)@ShortOnly / LS`**：`ShortOnly` 在 `烧碱` Dev 获 **`0.668`**、姊妹 `纯碱` 获 **`0.644`**；`LS` 在双品种均获 **`0.598 / 0.774`**。
* **`1h ZScore_Fixed3(10,3) + HighVol_LowER`**：Dev 仅命中高波动震荡象限，由 `0.371 -> 1.009`（`beats_rand = 100%`），但姊妹 `纯碱` 为 `-0.299`。
* **`1day Donchian_Rev(40)@LS`**：`烧碱` Dev 达 `0.786`（加 `HighVol` 门控达 `1.164`、`Healthy_Pass`），但**姊妹 `纯碱` Dev 为 `-0.091`**（事前已被跨品种对照预警为单品种脆弱）。

---

## 三、Stage 4：冻结候选后唯一一次 Blind Holdout 盲测终审（`2026-05 ~ 2026-10-29`，3bps）

运行 [sh_stage4_freeze_and_holdout.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/sh_stage4_freeze_and_holdout.py)（Holdout 期 `Buy&Hold SR = -2.601 / -2.956` 大跌市）：

| 周期 | 冻结候选 | 烧碱 Dev SR | **烧碱 Holdout SR / Cal / DD%** | 姊妹 `纯碱` Dev → Holdout SR | 终审裁定 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`1h`** | **`MA_Cross(20,60)@ShortOnly`** | `0.668` | **`+1.967` / `3.217` / `0.05%`** | `0.644` → **`+0.987`** | **双品种盲测高分通过（主力）** |
| **`1h`** | **`MA_Cross(20,60)@LS`** | `0.598` | **`+0.924` / `1.009` / `0.09%`** | `0.774` → **`+0.464`** | **双品种双向稳健通过（主力）** |
| **`1h`** | **`DKX(40,10)+OBV(60)_Gate@LS`** | `0.485` | **`+1.545` / `2.309` / `0.07%`** | `0.429` → **`+0.220`** | **双品种双向稳健通过（主力）** |
| `1h` | `ZScore_Fixed3(10,3)+HV_LowER@LongOnly` | `1.009` | `+0.219`（仅 `1` 笔交易） | `-0.299` → `-0.092` | 副线观望（大跌中成功空仓保命） |
| `1day` | `Donchian_Rev(40)@LS` | `0.786` | **`-0.388`**（空 `+2.457` / 多 `-1.395`） | `-0.091` → `+0.012` | **未过 Holdout（验证姊妹预警准确）** |

---

## 四、已导出双周期 WT8 麦语言源码（准备 WT8 实盘换月复测）

* **`1h` 主力（已通过双品种 Blind Holdout）**：
  * [MA_CROSS(20,60)@LS.txt](../feature/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/1h/wt8_test/MA_CROSS%2820%2C60%29%40LS.txt)
  * [MA_CROSS(20,60)@ShortOnly.txt](../feature/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/1h/wt8_test/MA_CROSS%2820%2C60%29%40ShortOnly.txt)
  * [DKX(40,10)@LS.txt](../feature/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/1h/wt8_test/DKX%2840%2C10%29%40LS.txt)
* **`1day` 探索对照（按双周期规范提供 WT8 源码用于换月对照，暂不部署）**：
  * [DONCHIAN_REV(40)@LS.txt](../feature/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/1day/wt8_test/DONCHIAN_REV%2840%29%40LS.txt)
* **全量试验记录**：[research_trials.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%83%A7%E7%A2%B1%E4%B8%BB%E8%BF%9E/research_trials.csv)。
