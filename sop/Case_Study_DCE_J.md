# 实战案例复盘：焦炭主连（DCE.j）行为原语与独立退出模块实证

> 本案例验证全新扩充的 **行为原语与独立退出模块（[strategy/custom_primitives.py](../strategy/custom_primitives.py)）**，核心解决传统 92 指标库中“缺乏时间序列动量、缺乏量仓突破、缺乏隔夜跳空、且退出全靠信号反转导致 `Type_C_Exit_Giveback`”的结构盲区。全流程脚本与台账见 [sop_workspace/焦炭主连/](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/)。

---

## 一、Stage 1：L3 行为发现先于指标（Strict Dev-Only，`[:dev_end]`）

* **边界**：`1day` Dev 截至 `2025-03-07`（`2,227` 根），`1h` Dev 截至 `2025-02-21 22:00`（`16,043` 根）。
* **核心 L3 行为证据**（`hurst_dfa = 0.4835 / 0.5002` 看似随机，但条件响应极其明确）：
  1. **`1day` 放量增仓与通道突破具有“先爆冲、后衰减”特征**：`VolSpike2x_Up(+1)` 在 `h=5/10` 飙升至 **`+457 / +650 bps`**（`hit=88.9% / 77.8%`），到 `h=20` 迅速回吐至 `+57.2 bps`；`Breakout20_High(+1)` 在 `h=10` 达 `+230.5 bps`（`mfe_mae=1.504`）；`OISurge_Up(+1)` 在 `h=20` 达 `+254.0 bps`。
  2. **`1h` 存在全尺度连续正动量高原 + 隔夜跳空延续**：`Momentum` 矩阵在 `n=10, 20, 60 × h=5, 10, 20` 呈一片显著正高原（`n=20` 上 `nw_t = 2.95 / 2.88 / 2.50`）；`GapUp_gt1.5s` 在 `h=10` 均收益 **`+33.9 bps`**（`n=689`）。

---

## 二、Stage 2 & 3：仅替换 Exit 与新原语 A/B 消融（Dev `3 bps`）

见 [j_stage2_3_primitives_pilot.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/j_stage2_3_primitives_pilot.py) 与 [stage2_3_primitives_ablation.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/stage2_3_primitives_ablation.csv)：

* **单变量退出消融突破（入场一字不改，只换 Exit）**：
  * `1day Base_Donchian(20)@LongOnly`：原版等反转平仓 **`Dev SR=-0.004`**（`cap_ratio=-0.054`，`Type_C_Exit_Giveback`）；仅改为 **`TimeExit(10)`** 后跃升至 **`Dev SR=+0.450`（WR `60.3%`, DD `0.23%`, `cap_ratio=+0.392`, Alpha `+1330.2`）**；改为 `Chandelier(14,2.5)` 升至 `+0.395`。
  * `1day Prim_OIVolBO(20,1.2)@LongOnly`（新 `OI+VOL` 突破原语）：原版 `-0.020`，加 `TimeExit(10)` 跃升至 **`+0.438`（WR `81.8%`, `cap_ratio=0.855`, `Healthy_Pass`, 焦煤 `+0.280`, 铁矿 `+0.268`）**；加 `Chandelier(14,2.5)` 达 **`+0.509`（Cal `0.389`, DD `0.08%`）**。
* **纯信号原语对比老指标**：
  * `1day Prim_TSMOM(10) + Chandelier(14,3.0)@LS`：**Dev `SR=+0.388`（H1 `0.434` / H2 `0.372`, `焦煤 +0.347`）**，远胜 `Base_DMI@LS`（`-0.008`）。
  * `1h Prim_GapCont(1.5s, h10)@LS`（新跳空延续原语）：**Dev `SR=+0.441`（746 笔, `H1=0.650 / H2=0.343`, `焦煤 +0.184`, `铁矿 +0.311`, `Healthy_Pass`）**。
  * `1h Base_DKX(20,10) + Chandelier(14,3.5)@LS`：Dev `SR` 由 `0.640` 微升至 `0.660`（`Cal 0.425 -> 0.463`, `焦煤 +0.278`, `铁矿 +0.533`）。

---

## 三、Stage 4：冻结后唯一一次 Blind Holdout 终审（`2025-03 ~ 2026-10-29`, `3bps`）

见 [j_stage4_freeze_holdout_and_wt8.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/j_stage4_freeze_holdout_and_wt8.py) 与 [stage4_frozen_holdout_results.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/stage4_frozen_holdout_results.csv)：

| 周期 | 冻结候选 | Dev SR (`3bps`) | **Holdout SR (`3bps`)** | Holdout Calmar / DD% | Holdout Alpha vs ExpHold | 姊妹 `焦煤` Holdout SR | 终审裁定 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`1day`** | **`Donchian(20) + TimeExit(10)@LongOnly`** | `0.450` | **`+0.447`** | `+0.313` / `0.07%` | **`+111.8`**（`9` 笔） | `-0.434` | **通过（日线主力；原版 `-0.079`）** |
| **`1day`** | **`TSMOM(10) + Chandelier(14,3.0)@LS`** | `0.388` | **`+0.182`** (`Long +0.350`) | `+0.154` / `0.13%` | **`+177.1`**（`37` 笔） | **`+0.130`** | **通过（双向 LS 互补核）** |
| `1day` | `Prim_OIVolBO(20,1.2) + TimeExit(10)` | `0.438` | `-0.143`（仅 `2` 笔） | `-0.165` / `0.02%` | `-42.0` | **`+1.155`**（`3` 笔） | **进 WT8 测 `2011+` 大样本** |
| **`1h`** | **`Prim_GapCont(1.5s, h10)@LS`** | `0.441` | **`+0.072`**（WR `52.9%`） | `+0.053` / `0.10%` | **`+31.8`**（`136` 笔） | `-0.483` | **通过（唯一保正 1h 新原语，低相关）** |
| `1h` | `DKX(20,10)@LS` | `0.640` | `-0.203`（3bps） | `-0.185` / `0.12%` | `-164.9` | **`+1.092`** | **进 WT8 核查 `2011+` 与 `1bps` 换月** |
| `1h` | `DKX(20,10) + Chandelier(14,3.5)@LS` | `0.660` | **`-0.463`** | `-0.343` / `0.15%` | `-384.2` | `+0.904` | **淘汰**（高频毛刺反被吊灯多止损） |
| `1h` | `TSMOM(20)@LS` | `0.500` | **`-0.408`** | `-0.229` / `0.20%` | `-347.6` | `+0.406` | **淘汰** |

* **重要规律对比**：`Chandelier ATR 吊灯止盈` 在 **`1day` 粗波段（`TSMOM(10)` 与 `OIVolBO`）**显著稳健，但在 **`1h` 高频信号（`DKX`）**上反而比裸版本在 Holdout 多亏一倍——印证了“高频震荡毛刺多，吊灯止损仅适用日线或更慢周期”的工程边界。

---

## 四、WT8 真实信号反馈与活跃度硬门槛（Round 2 交付）

基于你回传的 WT8 信号明细（`100` 吨/手，50 万基准，严格 `reveal_holdout=False` 截止 `2025-02/03`），暴露了两项关键工程规律：
1. **`1h` 双核表现极其亮眼且活跃（完全无需一年不开仓）**：
   * `1h DKX(20,10)@LS.csv`：`14` 年累计 `920` 笔（最长空仓 **`7` 天**），`Early 2011–2015 +111,950 元 (SR=1.451)` + `Dev +507,550 元 (SR=0.645)`，14 年 **`+619,500 元 / SR=0.715` (`Healthy_Pass`)**。
   * `1h GAP_CONT(1.5S, H10)@LS.csv`：`14` 年累计 `991` 笔（最长空仓 **`25` 天**），`Dev +480,100 元 (SR=0.884)`，14 年 **`+470,650 元 / SR=0.751` (`Healthy_Pass`)**。
   * **二者 WT8 14 年相关性仅 `0.189`**：等权折算 **`1h_Dual_Half` 净利 `+545,075 元`、`SR = 0.885`、`Calmar = 0.624`、`MaxDD = 15.08%`**（两手并行总净利 `+1,090,150 元`）。
2. **`1day` 极稀疏策略被实证否决 + `Type_G_Sparse_Signals` 规则落地**：
   * `1day OIVOL_BO(20,1.2)+TIMEEXIT(10)` 最长空仓 **`904` 天**（`14` 笔/`-5,100 元`）、`DONCHIAN(20)+TIMEEXIT(10)` 最长空仓 **`617` 天**（`32` 笔/`-24,350 元`），已统一归档至 `1day/wt8_test/archived/`，并在 [strategy_diagnostics.py](../strategy_diagnostics.py) 与 [SOP_Core.md](SOP_Core.md) 新增活跃度红线（日线 `>=10 笔/年` 且最长空仓 `<=120 天`）。
3. **Round 2 最新无循环表达式 WT8 源码（已修复编译错并全部满足高活跃度）**：
   * **`1day`（Round 2 无循环纯表达式源码，保留于 `1day/wt8_test/`）**：
     * [TSMOM(10) + CHANDELIER(14,3.0)@LongOnly.txt](../feature/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/1day/wt8_test/TSMOM%2810%29%20%2B%20CHANDELIER%2814%2C3.0%29%40LongOnly.txt)（`237` 笔 / 年均 `15.36` 笔，最长空仓 `84` 天，`Healthy_Pass`）
     * [TSMOM(10)@LS.txt](../feature/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/1day/wt8_test/TSMOM%2810%29%40LS.txt)（5 行双向反手全天候，年均 `30.35` 笔、最长空仓 `38` 天，作无过滤双向锚点）
     * `TSMOM(10) + CHANDELIER(14,3.0)@ShortOnly.txt` 因 9 年 Dev 仅赚 `+38,150` 元（`SR=0.0755`）、Holdout `-250` 元，已移入 `1day/wt8_test/archived/`。
   * **`1h`（保留于 `1h/wt8_test/`）**：
     * [GAP_CONT(1.5s, h10)@LS.txt](../feature/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/1h/wt8_test/GAP_CONT%281.5s%2C%20h10%29%40LS.txt)
     * [DKX(20,10)@LS.txt](../feature/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/1h/wt8_test/DKX%2820%2C10%29%40LS.txt)

---

## 五、Round 3 `ER` 门控证伪、WT8 唯一一次 Holdout 终审与最终推荐（Stage 4–5）

1. **Round 3 `ER` 效率过滤证伪（Strict Dev-Only，冻结前门控检验）**：
   * 在 `TSMOM(10)@LS`（`SR=0.353`）、`TSMOM(10)+Chand(14,3)@LS`（`0.408`）、`@Long`（`0.368`）上交叉检验 `7` 组纯因果 `ER` 阈值 × `3` 种门控语义（共 `63` 组），**`0 / 63` 改善**：所有 `ER` 门控均把 Sharpe 压低至 `-0.429 ~ +0.180`，并在 `@Long` 上引发 `112~773` 天稀疏空仓。
   * **底层机理（Stage 1 L3 验证）**：[regime_shock_1day.json](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/regime_shock_1day.json) 显示 `HighVol_HighER` 象限**之后**的 `mom20_h10_bps = -58.0 bps`（非正向）；回测归因中的 `HighER` 暴利属于当根大行情拉高 `ER` 的**同期共现**，事前拦截开仓只会错过起涨点并追在高位。
2. **WT8 唯一一次盲测 Holdout 终审（`2025-02/03 ~ 2026-12-04`，`100` 吨/手，50 万单策略基准）**：

| 周期 | 策略 | Dev (`2016~2025.02/03`) | **Holdout (`2025.02/03~2026.12.04`)** | 全周期 (`2011~2026.12`, ~15.5Y) | 活跃度 / 标签 | 终审定位 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`1h`** | **`GAP_CONT(1.5S, H10)@LS`** | `+480,100` (`SR=0.8835`) | **`+30,700` (`SR=0.4951`, `DD=9.17%`, `145` 笔, 胜率 `54.48%`)** | **`+501,350` (`SR=0.7219`)** | `72.73` 笔/年, 空仓 `25d`, `Healthy_Pass` | **小时频首推主力核** |
| `1h` | `DKX(20,10)@LS` | `+507,550` (`SR=0.6450`) | `-66,650` (`SR=-0.7766`, `DD=20.51%`, `128` 笔) | `+552,850` (`SR=0.5740`) | `66.71` 笔/年, 空仓 `7d`, `Healthy_Pass` | **小时频低相关趋势配角**（Holdout 与 GAP 相关 `0.0116`） |
| **`1day`** | **`TSMOM(10)+CHANDELIER(14,3.0)@LONGONLY`** | **`+431,950` (`SR=0.7605`, `DD=25.96%`)** | **`-2,600` (`SR=-0.0411`, `DD=11.76%`, `24` 笔)** | **`+372,800` (`SR=0.5600`)** | `15.36` 笔/年, 空仓 `84d`, `Healthy_Pass` | **日频首推主力核** |
| `1day` | `TSMOM(10)@LS` | `+460,250` (`SR=0.5843`, `DD=34.97%`) | `-1,300` (`SR=-0.0146`, `DD=17.08%`, `47` 笔) | `+554,300` (`SR=0.5861`, `DD=41.55%`) | `30.35` 笔/年, 空仓 `38d`, `Type_D` | **日频无过滤全天候对照组** |

3. **Stage 5 整数手数跨周期实盘装配建议**（焦炭 2025–2026 价格 `1,299~2,241.5` 元/吨，12% 保证金约 `2.0~2.6 万`/手）：
   * **方案一（稳健双核 · 推荐 `50~100 万` 账户）**：`1 手 1h GAP_CONT(1.5s, h10)@LS` + `1 手 1day TSMOM(10)+CHANDELIER(14,3.0)@LongOnly`。连续行情期（`2016-01 ~ 2026-10-29`, 100 万资金）：`Dev SR=1.1440 (DD 14.09%)`，`Holdout` 保持正收益 `+9,200`（`DD 8.70%`），11 年全周期 **`+921,700` 元 / `SR=1.0296` / `MaxDD=15.07%`**。
   * **方案二（传统趋势增强三核 · 建议 `100~150 万` 账户）**：再加 `1 手 1h DKX(20,10)@LS`。11 年全周期净利 **`+1,354,500` 元 / `SR=0.9596`**（`100 万` 下 `DD=21.71%`，`150 万` 下 `DD=14.48%`），`Dev SR=1.1232 / Calmar=1.2032`。
* **试验台账**：[research_trials.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%82%AD%E4%B8%BB%E8%BF%9E/research_trials.csv)。
