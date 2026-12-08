# 沪金主连 WT8 Round 2 实测复核与 Round 3 `SAR` 负号修正（`reveal_holdout=False`）

> 仍严格截断于 `2025-03-07`，Holdout 全程封存；明细见 [wt8_r2_dev_diagnostics.json](wt8_r2_dev_diagnostics.json)。

---

## 一、`1day` Round 2 定型结果（已稳定，无需再改）

1. **`DONCHIAN_REV(10)_L_SHV(14,120)@LS` 修正效果极其显著**：
   - **Dev (`2016–2025.03.07`)**：MTM 净利从 `+171,980` 跃升至 **`+253,980 元`**，**`MTM_SR` 从 `0.5046` 跳升至 `0.6928`**（`Cal = 0.4324`, `MaxDD = 13.29%`），Dev 最长 EOD 空仓由 `113 天` 降至 **`82.0 天`**（`110` 笔 / `~12.0 笔/年`）；`Early` 空仓由 `319 天` 压半至 `151 天`（注：2008–2015 Early 整体仍亏 `-120,280`，故与无滤波对照均留待 Stage 4 唯一终审考察）。
   - **反事实对比无滤波 `DONCHIAN_REV(10)@LS`**：`net_filter_value = +130,490 元`（`avoided_loss = -620,330` 远大于 `missed_gain = +474,230`），空头腿净亏损由 `-173,190 元` 几乎归零至 `-880 元`！
2. **Dev 组合协同表现**：
   - `Dual_1day_Half`（`TSMOM(60)` + `DONCHIAN_REV(10)_L_SHV`，相关 `-0.3653`）：**`Dev SR = 0.8517`、`Cal = 0.6351`、`MaxDD = 6.80%`**。
   - `Tri_1d2+1hKDJ_Third`（再加 `1h KDJ(21,5,5)+MA_TREND(120,480)`）：**`Dev SR = 1.0049`、`Cal = 0.9044`、`MaxDD = 5.19%`**。

---

## 二、`1h SAR` 定位真实根因与 Round 3 修复

- **Round 2 排查结论**：无论是 `SAR(4,0.02,0.20)` 还是 `SAR(4,2,20)`，WT8 导出的 `Short` 交易笔数仍精确为 **`0`**（47 笔全为换月重启 `BK`）。
- **数学与函数机制确认**：文华 WT8 的内置函数 **`SAR(N, STEP, MAX)` 空头时返回负价格（`-price`），多头时返回正价格（`+price`）**。此前代码写 `CLOSE > SARV` 与 `CLOSE < SARV`，导致空头时正收盘价 `CLOSE` 恒大于负的 `SARV`，从而 17 年从未翻空！
- **Round 3 最终修正**：恢复标准步长 `(4, 0.02, 0.20)`，将方向判定改为 **`SARV > 0`（多）与 `SARV < 0`（空）**，导出：
  - [SAR(4,0.02,0.20)_R3@LS.txt](../../../../../沪金主连/1h/wt8_test/SAR(4,0.02,0.20)_R3@LS.txt)
  - [SAR(4,0.02,0.20) + MA_TREND(120,480)_R3@LS.txt](../../../../../沪金主连/1h/wt8_test/SAR(4,0.02,0.20)%20+%20MA_TREND(120,480)_R3@LS.txt)
  - 旧版 `SAR(4,2,20)*` 已移入 `1h/wt8_test/archived/`。
