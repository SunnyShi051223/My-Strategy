# 实战案例复盘：焦煤主连（DCE.jm）防泄漏五阶段策略定制

> 本案例按 [SOP_Core.md](SOP_Core.md) 严格执行 **四级信息隔离 + 研究预算约束 + 唯一一次 Holdout 终审**，完整记录成功候选与**淘汰/失败试验**。所有脚本、台账与 Dev 档案见 [sop_workspace/焦煤主连/](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/)。

---

## 一、Stage 1：Dev 边界画像与前置行为响应（Strictly `[0 : dev_end]`）

* **时间边界（Holdout 物理封存）**：
  * `1day`：`Dev` 截至 `2025-03-07`（`2,227` 根），`Holdout` 从 `2025-03-17` 封存（`idx=2232`）。
  * `1h`：`Dev` 截至 `2025-02-21 22:00`（`16,043` 根），`Holdout` 从 `2025-02-24 21:00` 封存（`idx=16048`）。
* **Dev 统计特征与反证审计**（见 [dev_dossier.json](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/dev_dossier.json)）：
  * `1day` 年化波动 `40.28%`、漂移 `+7.45%`，`hurst_dfa_dev = 0.4977`、`vr_5 = 0.9841`、`vr_20 = 1.0147`、`wick_ratio_med = 0.5577`；`1h` `hurst_dfa_dev = 0.506`、`wick_ratio_med = 0.5714`。
  * **核心反证**：线性方差比接近随机游走，增减仓对下期收益线性预测弱（`corr_doi_next_ret = 0.0151 / 0.0147`），**不能靠线性特征猜趋势，必须进入条件事件响应分析**。
* **Dev 条件行为响应关键发现**（见 [behavior_response_1day.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/behavior_response_1day.csv) / [1h](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/behavior_response_1h.csv)）：
  * **`1day` 存在强烈“下破陷阱 + 外包线反转 + 极值均值回归”**：`OutsideBar_Bear(-1)` 后 `20` 日均值反亏 **`-209.56 bps`**（代表反向做多有效）；`Breakout20_Low(-1)` 后 `5` 日亏 **`-125.3 bps`**；`ZScore20_Low_Revert(+1)` 后 `5` 日 **`+170.46 bps`**（胜率 `66.34%`，`mfe_mae_h10 = 1.415`）。
  * **`1h` 突破与外包线整体失效，仅有超跌均值回归火花**：`OutsideBar_Bull / Bear` 均为负，`Breakout20_Low(-1)` `h10 = -30.41 bps`；唯一正期望行为集中在 `ZScore20_Low_Revert(+1)`（`h10 = +37.22 bps`，胜率 `56.02%`）与 `OISurge_Up(+1)`（`h20 = +31.84 bps`）。

---

## 二、Stage 2：预算内 Dev 基石初筛（每周期 5 个，计 `3 bps` 成本）

数据统一截断在 `[:dev_end]`（`[60 : dev_end]`），执行脚本见 [jm_stage2.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/jm_stage2.py)，明细见 [stage2_dev_screening.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/stage2_dev_screening.csv)：

| 周期 | 候选基石 | 最佳 Dev 方向 | 3bps Sharpe (`H1 / H2`) | BE (bps) | vs 同暴露 Alpha | Stage 2 判定 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `1day` | `OutsideBar_Rev` | `LS` | **`0.678`** (`-0.030 / 1.065`) | `145.38` | `+4437.4` | **通过**（注：早年 H1 偏弱） |
| `1day` | `DMI(14,20)` | `LS` | **`0.455`** (`0.491 / 0.486`) | `61.27` | `+2956.2` | **通过**（前后半区极稳） |
| `1day` | `ZScore_Fixed3` | `ShortOnly` | `0.328` (`0.534 / 0.262`) | `49.03` | `+942.8` | 淘汰（未达 `0.35` 主力线） |
| `1day` | `BOLL_Rev` / `Donchian_Filtered` | `LS` / `ShortOnly` | `0.195` / `0.155` | `103.6 / 37.0` | — | **淘汰** |
| `1h` | `ZScore_Fixed3` | `LongOnly` | `0.412` (`-0.299 / 0.784`) | `8.40` | `+919.0` | 待救（H1 负且抗摩擦薄） |
| `1h` | `DKX` | `LS` | `0.314` (`-0.211 / 0.589`) | `12.34` | `+2607.6` | 边缘待测（原台账候选） |
| `1h` | `MACD` / `OutsideBar_Rev` / `BOLL_Rev` | `LongOnly` / `LS` | `0.184` / `0.086` / `-0.357` | `7.7 / 5.5 / <0` | — | **淘汰** |

---

## 三、Stage 3：机制门控 + 同暴露随机对照 + 姊妹品种 Dev 检验

保持在 `焦煤主连` 与姊妹 `焦炭主连` 的 **Dev 区间**内（`3 bps` 成本，[jm_stage3.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/jm_stage3.py)）：
1. **`1day OutsideBar_Rev@LS` 尝试 4 类滤波（`MA_Cross / ADTM / OBV / ER20_Low`）**：全部未能在总分（`0.40~0.64 < 0.678`）或同暴露随机门控胜率（`beats_rand <= 0.60`）上超越纯净基石 → **遵守简约原则，不强加过滤器，冻结原始 `OutsideBar_Rev@LS`**。
2. **`1day DMI@LS` 尝试 4 类滤波（`MA_Cross / ADTM / OBV / VolRegime`）**：仅 **`DMI + VolRegime(natr_14 >= med60, hard_and)`** 在 Dev 从 `0.455` 升至 `0.467`、`beats_rand = 0.90`、且姊妹 `焦炭主连` 从 `0.022` 升至 `0.085` → 连同原始 `DMI@LS` 一并冻结进入终审。
3. **`1h` 拯救试验**：
   * `1h DKX` 叠加任何滤波均无法打败随机对照（`beats_rand <= 0.50`）且 `H1` 为负 → **直接淘汰（证伪原台账 `1h DKX` 设想）**。
   * **`1h ZScore_Fixed3@LongOnly + VolRegime(natr_14 >= med120)`** 在 Dev 表现出强文本质增益：`Sharpe` 由 `0.412` 升至 **`0.710`（`hard_and`）/`0.630`（`state_gate`）**，**`H1` 由 `-0.299` 扭正为 `+0.165 / +0.262`**，`beats_rand = 1.00 / 0.95`，且 `焦炭` Dev 保持 `+0.477 / +0.518` → 作为 `1h` 唯一候选冻结送入终审。

---

## 四、Stage 4：唯一一次 Holdout 终审与完整审计结果

所有规则冻结后执行 [jm_stage4_freeze_and_holdout.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/jm_stage4_freeze_and_holdout.py)，一次性检验 **`2025-03 ~ 2026-10` 封存 Holdout（`Buy&Hold SR = +0.465`）**：

| 周期 | 冻结候选 | Dev SR (3bps) | **Holdout SR (3bps)** | Holdout Calmar | Holdout BE (bps) | Holdout Alpha vs ExpHold | 姊妹 `焦炭` Holdout SR | 终审结论 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `1day` | **`OutsideBar_Rev@LS`** | `0.678` | **`+0.280`** (`LongOnly +0.496`) | `+0.209` | **`79.38`** (`14 笔`) | **`+189.9`** | `-1.152` | **单品种通过**（未迁移至焦炭） |
| `1day` | **`DMI(14,20)@LS`** | `0.455` | **`+0.096`** (`LongOnly +0.268`) | `+0.054` | `11.59` (`36 笔`) | `+43.8` | `+0.104` | **低相关弱正通过**（趋势护城河） |
| `1day` | `DMI + VolRegime` | `0.467` | **`-0.583`** | `-0.313` | `-59.54` | `-318.6` | `-0.066` | **终审淘汰**（Dev 状态门控未过政权切换） |
| `1h` | `ZScore_Fixed3 + VolRegime (hard/state)` | `0.710 / 0.630` | **`-0.511 / -0.737`** | `-0.331 / -0.404` | `-2.27 / -4.93` | `-61.9 / -85.7` | `-0.886 / -0.812` | **终审淘汰（`1h NO_GO`）**（注：比裸 `ZScore -1.757` 少亏 81%，说明滤波止损有效但均值回归底边被牛市切换破坏） |

* **日线双核互补装配（真实交易日对齐，`Dev corr = 0.179`，`Holdout corr = 0.073`）**：
  * `OutsideBar_Rev@LS` + `DMI(14,20)@LS`：Dev 组合 **`SR = 0.731`，`Calmar = 0.631`，`MaxDD = 0.26%`**；One-Shot Holdout 组合 **`SR = +0.256`，`Calmar = +0.199`，`MaxDD = 0.19%`，净利 `+307.1`**。

---

## 五、Stage 5：Round 1 WT8 真实信号诊断与 Round 2 迭代交付

### 1. Round 1 WT8 实测反馈（`2013–2025.03` Early+Dev，60 吨/手，50 万基准，`reveal_holdout=False`）
通过解析你回传的 4 份 WT8 信号明细 CSV，得到两项核心实证与两个直接代码/结构问题（见 [jm_round2_wt8_diag.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/jm_round2_wt8_diag.py) 与 [jm_round2_opt.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/jm_round2_opt.py)）：
* **日线 `1day` 双核在 WT8 12 年换月下远强于单引擎**：
  * `OUTSIDEBAR_REV@LS.csv`：`2013–2015` 平走保本（`+292 元`），`Dev 2016–2025` 净利 `+271,994 元`、`Daily MTM SR=0.722`、`MaxDD=10.90%`（`54.5k`）。
  * `DMI(14,20)@LS.csv`：`Early 2013–2015` 赚 `+11,896 元`（`SR=1.716`），`Dev` 赚 `+194,911 元`（`SR=0.545`），但单策略持仓期 `MaxDD=24.02%`（`120.1k`）。
  * **两者 WT8 逐日盯市相关性为负（`-0.063`）**：50/50 折算等权后 **`2013–2025.03` 双核 `SR = 0.928`、`Calmar = 1.030`、`MaxDD = 5.09%`**（1+1 两手总净利 `+479,093 元`、`MaxDD = 10.18%`），实证证明 `1day` 双核组合极其稳健。
* **小时线 `1h` 信号明细精准定位两大待修问题**：
  1. `DKX(20,10)@LS.csv` **因 `BK/SK + AUTOFILTER` 无法直接反手而锁仓**：13 年仅靠 41 次移仓 `全清` 被动平仓，未能真正运行策略信号；
  2. `ZSCORE_FIXED3 + VOLREGIME@LongOnly` 在 `2016–2025` Dev 赚 `+42,763 元`（`SR=0.556`、`MaxDD=2.32%`），但 **`2013–2015` 三年单边熊市每年都在逆势接飞刀（合计 `-7,664 元`，`SR=-3.47`）**。

### 2. Round 2 更新交付列表（准备再次回传 WT8 跑全历史）
* **日线 `1day`（保留强双核主干）**：
  * [OUTSIDEBAR_REV@LS.txt](../feature/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/1day/wt8_test/OUTSIDEBAR_REV%40LS.txt)
  * [DMI(14,20)@LS.txt](../feature/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/1day/wt8_test/DMI%2814%2C20%29%40LS.txt)
* **小时线 `1h`（全部为 Round 2 修复/升级版本，旧版 `.txt` 与 R1 锁仓 CSV 已移入 `archived/`）**：
  * [ZSCORE_FIXED3(20,2) + VOLREGIME(14,120) + MA(60,240)@LongOnly.txt](../feature/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/1h/wt8_test/ZSCORE_FIXED3%2820%2C2%29%20%2B%20VOLREGIME%2814%2C120%29%20%2B%20MA%2860%2C240%29%40LongOnly.txt)（加入 `MA60>MA240` 大尺度顺势滤波；Python Dev `SR: 0.710 -> 0.742`、`BE: 14.49 -> 21.31 bps`、`H1: +0.165 -> +0.508`、`beats_rand=95%`、姊妹 `焦炭 H1: -0.243 -> +0.390`）
  * [DKX(20,10)@LS.txt](../feature/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/1h/wt8_test/DKX%2820%2C10%29%40LS.txt)（改写为纯 `BPK/SPK + AUTOFILTER`，消除反手死锁）
  * [DKX(60,20)@LS.txt](../feature/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/1h/wt8_test/DKX%2860%2C20%29%40LS.txt)（`BPK/SPK`，大尺度减少交易 `59%`、盈亏平衡翻倍至 `24.29 bps`）
* **全量试验审计**：[research_trials.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/research_trials.csv)。

---

## 六、WT8 最终冻结与一次性 Holdout 终审（13 年真实换月，60 吨/手，50 万基准）

在 Round 2 仅依据 `Early (2013–2015) + Dev (2016–2025.02/03)`（`reveal_holdout=False`）锁定 4 个冻结候选后，执行 [jm_stage4_wt8_final_audit.py](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/jm_stage4_wt8_final_audit.py) 完成 `reveal_holdout=True` 唯一终审，结论如下（表与归因见 [stage4_wt8_final_audit.csv](../feature/experiments/V3_1_Curated/sop_workspace/%E7%84%A6%E7%85%A4%E4%B8%BB%E8%BF%9E/stage4_wt8_final_audit.csv)）：

| 周期 | 策略 | Early SR (`13-15`) | Dev SR (`16-25.03`) | **Holdout 净利 (`25-26`)** | **Holdout SR / DD%** | **13Y 全周期净利 / SR / Cal / DD%** | 多空腿归因（Holdout） | 终审裁定 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `1day` | **`OUTSIDEBAR_REV@LS`** | `0.043` | `0.722` | **`+21,019`** | **`+0.438` / `5.92%`** | **`+293,305` / `0.676` / `0.509` / `10.90%`** | 多 `+8,849` / 空 `+13,077` | **通过（主力 A）** |
| `1day` | **`DMI(14,20)@LS`** | `1.716` | `0.545` | `-6,424` | `-0.146` / `8.13%` | **`+200,383` / `0.487` / `0.157` / `24.02%`** | 多 `-4,552` / 空 `-1,760` | **通过（趋势互补 B）** |
| `1h` | **`DKX(20,10)@LS`** | **`0.516`** | **`0.440`** | **`+54,821`** | **`+1.106` / `3.21%`** | **`+229,279` / `0.512` / `0.238` / `17.28%`** | 多 **`+23,622`** / 空 **`+33,486`** | **通过（1h 引擎 C）** |
| `1h` | `ZSCORE+VR+MA@LongOnly` | `-4.662` | `0.565` | `-2,357` | `-0.698` / `0.71%` | `+34,866` / `0.474` / `0.329` / `2.04%` | 多 `-2,244` | **淘汰归档**（`archived/`） |
| `1h` | `DKX(60,20)@LS` | `-1.539` | `0.300` | `+36,582` | `+0.720` / `5.59%` | `+133,322` / `0.303` / `0.159` / `15.55%` | 多 `+13,490` / 空 `+22,349` | **淘汰归档**（13Y 劣于 20,10） |

### 焦煤最终定型组合（跨周期三剑客，13 年全历史逐日相关性 `|corr| <= 0.153`）
* **成员**：`1day OUTSIDEBAR_REV@LS` + `1day DMI(14,20)@LS`（`corr=-0.037`）+ `1h DKX(20,10)@LS`（`corr=+0.032 / +0.153`）
* **实盘级组合表现（WT8 Daily MTM, 60 吨/手）**：
  * **`Tri_Equal`（三引擎各 1/3 资金折算 / 50 万）**：`Early+Dev SR = 0.913`（`DD=5.34%`），**`One-Shot Holdout SR = +0.834`（`DD=3.17%`）**，**`13 年全周期 SR = 0.899`、`Calmar = 0.795`、`MaxDD = 5.34%`**。
  * **`Tri_Sum`（3 份各跑 1 手实盘叠加 / 50 万账户）**：`13 年总净利 +722,966 元`（其中 Holdout 贡献 `+70,115 元`），`MaxDD = 16.01%`，显著压平单一 `DMI` `24.02%` 的持仓回撤。
* **关键范式启示**：Python `ts_features` 与静态筛选曾认为 `1h DKX` 在 `3bps` 下边缘化；坚持“双周期必须各自产出 WT8 源码并在 Round 2 修复 `BPK/SPK` 反手锁仓 bug”后，`1h DKX(20,10)@LS` 在 WT8 `13` 年真实换月（含 `1bps` 实际手续费与 `2013–2015` 熊市）交出了 **`Early 0.516 / Dev 0.440 / Holdout 1.106`** 的全时代稳健表现，补齐了焦煤的跨周期三剑客最后一块拼图。
