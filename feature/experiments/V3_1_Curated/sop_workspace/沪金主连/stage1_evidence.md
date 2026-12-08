# 沪金主连（KQ.m@SHFE.au）Stage 1 Dev-only 行为发现档案

## 1. 数据与信息隔离边界

本档案由 `sop_toolkit.build_dev_stage1_dossier("沪金主连")` 严格在开发区间 `[0 : dev_end]` 上生成，Holdout 区间物理封存未读取：

| 周期 | Dev 根数 | Dev 截止时间 | Purge | 封存 Holdout 起始 | 数据等级 |
| --- | ---: | --- | --- | --- | --- |
| `1day` | 2,227 | `2025-03-07 00:00:00+0800` | 5 根 | `2025-03-17`（`idx=2232`） | `Standard_Holdout` |
| `1h` | 23,867 | `2025-03-21 00:00:00+0800` | 5 根 | `2025-03-21 13:00`（`idx=23872`） | `Standard_Holdout` |

---

## 2. L1 描述画像与画像卡微结构线索验证（Dev-only）

1. **强偏多历史漂移 vs 接近随机游走 / 弱回归微结构**：
   - `1day`: 年化平均收益 `+12.25%`、年化波动 `12.74%`，但 `hurst_dfa_dev = 0.4561`、`vr_5_dev = 0.9769`、`vr_20_dev = 0.8337`、`acf_1_dev = 0.0016`、`er_20_med_dev = 0.1882`。
   - `1h`: 年化平均收益 `+12.24%`、年化波动 `12.56%`，`hurst_dfa_dev = 0.4739`、`vr_5_dev = 0.9899`、`vr_20_dev = 1.0063`、`acf_1_dev = -0.0088`、`er_20_med_dev = 0.2391`。
   - **矛盾自检**：两周期均存在显著长期正向漂移，但线性相关性/DFA 接近甚至略低于 0.5（日线 `vr_20=0.8337` 偏回归）。因此**后续任何策略必须对比同暴露基准（`Exposure-Matched Hold`）拆解择时 Alpha 与长期多头漂移 Beta**。
2. **量仓线索证伪**：
   - `corr_doi_next_ret_dev` 在日线为 `-0.0017`、小时线为 `-0.0063`，增减仓对下期收益的线性领先预测几乎为零 → **不盲目添加单因子 OI 过滤**；`corr_vol_absret_dev` 分别为 `0.4035` 与 `0.6007`，成交量主要表征波动放大。
3. **影线毛刺与隔夜方差高企**：
   - `wick_ratio_med_dev` 在日线为 `0.5600`、小时为 `0.5714`；`overnight_var_ratio_dev` 在日线为 `0.3648`、小时为 `0.4658`。提示日线与小时线均易受影线和隔夜跳空扫损，日线须避免窄止损（可检验 `Chandelier` 或定长持仓退出），小时线须严防高频换手摩擦。
4. **统计学习天花板（`stat_learning_ceiling`）**：
   - `1day` 5-bar Ridge OOS IC = `0.0275`（`+18.7 bps`）、Stump IC = `-0.0726`；`1h` Ridge IC = `-0.0092`（`+2.44 bps`）、Stump IC = `-0.0072`。两周期均为 `Weak_Linear_Tree_Ceiling`，线性回归与单阈值树均无显著普适预测力，必须依靠条件事件与非对称行为响应构建逻辑。

---

## 3. L3 多尺度行为矩阵与条件响应发现（`behavior_matrix` / `behavior_response` / `regime_shock`）

### `1day`（77 个矩阵单元中有 14 个满足 `|nw_t| >= 2.0`）
1. **超跌均值回归做多跨全尺度连续高原（最强特征）**：
   - `Deviation_Revert_Long`（`z < -2.0` 做多）在 `n ∈ {10, 20, 40, 60}` × `h ∈ {5, 10, 20}` 形成大面积显著正超额高原（扣漂移超额收益 `+15.93 ~ +125.42 bps`，`nw_t = 2.06 ~ 6.22`，命中率 `63.8% ~ 83.1%`）。其中 `n=20, h=10/20` 超额 `+72.76 / +121.30 bps`（`nw_t = 2.75 / 3.71`）；`n=60, h=20` 达 `+125.42 bps`（`nw_t = 6.22`）。
   - `behavior_response_1day.csv` 中 `ZScore20_Low_Revert(+1)`（`n=85`）的 `h10 = +121.55 bps`（命中 `77.65%`、`mfe_mae_h10 = 2.042`）、`h20 = +215.39 bps`。
   - 相反，`Deviation_Revert_Short`（超涨做空）全尺度均值负收益（`n=20, h=10` 为 `-61.39 bps, nw_t = -2.26`），反证逆势做空极易被长牛漂移击穿。
2. **急跌冲击反转与下破陷阱（与回归高原共振）**：
   - `Breakout20_Low(-1)`（跌破 20 日新低做空）`h10 = -113.31 bps`（命中率 `24.29%`）、`h20 = -206.23 bps`（命中率 `21.43%`, `mfe_mae=0.516`）。
   - `ShockDown_2Sigma_Cont(-1)`（大跌追空）`h10 = -93.07 bps`、`h20 = -141.35 bps`；`ShockDown_2_3s` / `Down_gt3s` 均在 `h10/h20` 大幅反抽。
   - `OutsideBar_Bear(-1)` `h20 = -82.51 bps`（反向做多有效）；`OutsideBar_Bull_HighER(+1)` `h20 = +143.63 bps`（`mfe_mae=1.311`）。
3. **中长周期动量与上跳空延续线索（趋势对照核）**：
   - `Momentum` 在短尺度 `n=5, 10, 20` 超漂移接近零或为负，仅在中长尺度 `n=40, h=20` 呈显著正向（`mean = +52.20 bps`, `excess = +26.36 bps`, `nw_t = 2.36`），`n=60, h=20` 为 `+43.73 bps`（`excess = +12.41 bps`, `nw_t = 1.88`）。
   - `GapUp_1p5Sigma_Cont(+1)` (`n=123`) `h5/h10/h20` 分别为 `+40.67 / +57.77 / +96.38 bps`（`mfe_mae=1.36`）；而 `GapDown_1p5Sigma_Cont(-1)` 为负收益（回补）。
4. **事前 2x2 状态象限（`regime_shock_1day.json`）**：
   - 仅 `LowVol_LowER` 象限下的 `mom20_h10` 为 `+23.1 bps`（`t=2.05`），而 `HighVol_HighER` 反为 `-17.3 bps`（`t=-0.61`），暂不支持简单的“高波动高效率顺势”事前门控。

### `1h`（77 个矩阵单元仅 3 个显著，整体微弱且费率极敏感）
1. **短周期动量微弱高原**：仅 `Momentum(n=5, h=3)`（`mean=+0.73 bps`, `excess=+0.66 bps`, `nw_t=2.23`）与 `Momentum(n=5, h=5)`（`mean=+1.30 bps`, `excess=+1.17 bps`, `nw_t=2.51`）显著；`n=10, 20, 40, 60` 全不显著。绝对收益仅 ~`1.3 bps`，在 `3 bps`（甚至 `1 bps`）双边成本下极可能被吞噬。
2. **画像卡跳空线索被 Dev L3 证伪**：尽管小时夜盘方差与跳空占比高，但 `GapUp_1p5Sigma_Cont(+1)` 在 `h1/h5/h10` 仅 `-1.56 / -0.12 / +2.30 bps`，`GapDown_1p5Sigma_Cont(-1)` 为 `-0.36 / +1.60 / -0.55 bps`，幅度过薄不足以直接建仓。
3. **事件响应微弱亮点**：`OISurge_Up(+1)`（`n=2893`）`h10 = +7.28 bps`、`h20 = +11.01 bps`（`mfe_mae = 1.191`）。`regime_quadrants` 四个象限均无显著 `mom20_h10` 或 `z20_rev_h5` 优势。

---

## 4. 可证伪研究假设与 Stage 2 基石预算（每周期 `<= 5` 家族）

### `1day`（5 个基石家族，检验 `3 bps` Dev 表现、Alpha vs ExpHold 及活跃度门槛：`>=10 笔/年` 且 `最长空仓<=120 天`）
1. **`ZScore_Revert / ZScore_Fixed`（粗尺度 `w=10, 20, 40`, `z_entry=1.5/2.0`）**：验证 L3 `Deviation_Revert_Long` 高原能否在满足活跃度红线前提下产生稳定扣费净 Alpha。
2. **`Prim_ShockRevert`（`shock_signal`, `k_sigma=1.5/2.0, hold=10, mode='revert'`）**：验证日线急跌/冲击反转原语（`LongOnly` / `LS`）的收益与活跃度。
3. **`Donchian_Filtered_Rev`（粗尺度 `n=10, 20, 40` + `None / TimeExit(10)`）**：验证 `Breakout20_Low` 下破陷阱反转的策略化表现。
4. **`OutsideBar_Rev`（`None / TimeExit(10)`）**：验证 `OutsideBar_Bear` 反转及日线高影线微观结构的策略收益。
5. **`Prim_TSMOM`（粗尺度 `n=10, 20, 40, 60` + `None / Chandelier(14,3.0)`）**：验证 `Momentum(40,20)` 顺势核在剥离黄金长期多头 Beta 后是否具备独立择时 Alpha。

### `1h`（5 个基石家族，检验 `3 bps` & `1 bps` Dev 表现及活跃度门槛：`>=25 笔/年` 且 `最长空仓<=45 天`）
1. **`Prim_TSMOM`（粗尺度 `n=5, 10, 20, 40` + `None / TimeExit(5/10)`）**：直接检验 `1h` L3 唯一显著单元 `Momentum(5, 5)` 能否跨过交易成本门槛。
2. **`Base_SAR`（`af_step=0.02, af_max=0.2`）**：**同口径审计当前实盘台账策略（小时 SAR 多空）**在 Dev 期的净收益、盈亏平衡费率与 Alpha。
3. **`Base_KDJ`（粗尺度 `(9,3,3), (14,3,3), (21,5,5)`）**：复核画像卡推荐的 `trend_like` 动量交叉候选及真实抗摩擦能力。
4. **`Base_HULLMA`（粗尺度 `(10,20,4), (20,40,6)`）**：检验中短期平滑趋势在 `1h` 的费用拖累与多空分化。
5. **`Prim_OIVolBO`（粗尺度 `n=10, 20, 40, k_vol=1.2` + `None / TimeExit(10)`）**：检验 `behavior_response_1h` 中唯一的正向事件 `OISurge_Up(+1)` 协同量能突破的实操效果。
