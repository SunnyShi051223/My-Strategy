# 焦炭主连：Stage 1–3 Dev 研究记录

## 数据边界与结论

本轮只用焦炭和姊妹品种焦煤各自的 `[:dev_end]` 数据生成特征、候选持仓、门控、诊断和反事实结果；没有用 Holdout 做筛选或排序。焦炭 `1day` Dev 为 2,227 根、截至 2025-03-07；`1h` Dev 为 16,043 根、截至 2025-02-21 22:00。两个周期均为 `Standard_Holdout`，封存区未作分析。

研究结论：焦炭 `1h` 存在可供 WT8 全历史复核的粗尺度动量候选，当前首选裸 `DKX(20,10)@LS`；焦炭 `1day` 没有形成显著的正向 L3 高原，20 期 Donchian 只作为明确标注风险的探索对照。针对小时线基石测试的全部 A+B 门控在焦炭与焦煤 Dev 对照中均未通过验收，因此没有把过滤器并入交付源码。

## 假设卡 H001：小时线低频动量延续

**可证伪假设：** 焦炭小时线的中慢尺度方向动量在约 10–60 根回看尺度、10–20 根持有期仍为正；较强的条件响应集中在因果 `LowVol_HighER` 状态。`DKX(20,10)` 是低复杂度的趋势表达候选。

**支持证据：** Dev-only `behavior_matrix_1h.csv` 中，`Momentum(10,10)` 超额 +8.08bps、NW t=2.00；`Momentum(10,20)` +13.45bps、t=2.04；`Momentum(20,10)` +13.14bps、t=2.88；`Momentum(20,20)` +20.24bps、t=2.50；`Momentum(60,20)` +23.82bps、t=2.53。因果四象限中 `LowVol_HighER` 的 `mom20_h10` 为 +19.4bps、t=2.25，其余三个象限 t 分别为 0.44、1.15、0.00。

**反证与边界：** 动量格点收益幅度有限，命中率约 49%–54%；Ridge 和单层树桩均显示 `Weak_Linear_Tree_Ceiling`（OOS IC 分别 0.0141、0.0251，方向收益仅 +1.10 / +0.64bps）。同一矩阵还出现 `Breakout(10,5)` 超额 -12.17bps、t=-2.36，以及 `Deviation_Revert_Long(60,20)` -74.12bps、t=-2.12，说明并非所有结构都顺趋势。Dev 候选 `DKX(20,10)@LS` 在 3bps 下 Sharpe 0.635，H1/H2 分别 0.940/0.485，盈亏平衡单边费率 17.32bps，诊断为 `Type D`；姊妹焦煤同一候选 Dev Sharpe 0.318，H1 为 -0.222、H2 为 0.586，跨品种与前后半段稳定性仍不足。故这只是目标品种 Dev 候选，须等 WT8 全历史换月记录复核。

**证伪条件：** WT8 的 Early 或 Dev 逐日盯市转负、真实换月后趋势失配，或后续因果验证无法维持显著的连续尺度高原，即撤销该基石；任何过滤器还必须胜过基石和同暴露随机门控（`ab_beats_rand_prob >= 0.65`），且 GATE 反事实不能错过的盈利大于避免的亏损。

## 假设卡 H002：日线 20 期上破延续（探索假设，当前 Dev 已未通过）

**可证伪假设：** 日线 20 期上破可能有 10–20 日方向延续，先用 `Donchian(20)@LongOnly` 做一个 WT8 历史换月对照。

**有限支持：** Dev-only 事件响应 `Breakout20_High` 有 208 次事件，次根开盘到 h10/h20 的方向均值分别为 +230.51/+230.60bps，h10 命中率 62.0%。这是事件均值而非显著 L3 多尺度检验结果；h20 命中率为 49.0%。

**反证与当前裁定：** `behavior_matrix_1day.csv` 没有显著正向 L3 单元或连续正向高原；因果四象限动量 t 均不足 0.8；5-bar 可预测性天花板为 `Weak_Linear_Tree_Ceiling`（Ridge 方向收益 -16.98bps，树桩 +7.26bps）。唯一显著矩阵格点是 `Deviation_Revert_Short(60,1)` 超额 -33.12bps、t=-2.17，说明极端上偏后直接做空并未表现为可靠均值回归。3bps 候选筛选中，`Donchian(20)@LongOnly` Dev Sharpe -0.034、H1/H2 +0.237/-0.198、净 PnL -215；假设在当前 Dev 被否证。源码仅保留作全历史 WT8 对照，不作为 Alpha 或部署建议。

## Stage 2：低复杂度基石初筛

位置方向均以固定 1 手口径计算，扣除 3bps 单边成本。每周期只测试两个有事件或 L3 依据的基石，没有扫全策略库。

| 周期 | 候选与方向 | Dev H1 / H2 Sharpe | Dev Sharpe / 净 PnL | 盈亏平衡单边费率 | 诊断与裁定 |
| --- | --- | ---: | ---: | ---: | --- |
| 1day | Donchian(20) LongOnly | +0.237 / -0.198 | -0.034 / -215 | 未建立正值 | `Type A/C/D`；淘汰为 Alpha，保留历史换月探索源码 |
| 1day | OutsideBar_Rev LongOnly | -0.385 / +0.211 | +0.003 / +16 | 0.70bps | `Type A/E/D/F`；净效应近零且费率阈值低于实际测试成本，源码已归档 |
| 1h | MA_Cross(20,60) LS | +0.091 / +0.538 | +0.364 / +2,824 | 22.69bps | `Type D/F`；正收益但低于 DKX 候选 |
| 1h | **DKX(20,10) LS** | **+0.940 / +0.485** | **+0.635 / +4,924** | **17.32bps** | `Type D`；小时线 Dev 主候选，暂不加过滤 |

## Stage 3：小时线 A+B 反事实门控

以 `DKX(20,10)@LS` 为 A，在每周期预算内测试 3 个因果 B（`LowVol_HighER`、`HighVol_HighER`、`AnyHighER`）与 `state_gate / event_gate / hard_and / dual_latch` 四种语义，共 12 组；用同一规则在焦煤 Dev 做姊妹对照，再以 40 组同暴露随机门控对比并运行 `diagnose_python_strategy(..., base_pos_a=...)`。焦炭 12/12、焦煤 12/12 均未通过。

焦炭最佳随机胜率只有 0.525（低于 0.65）。`LowVol_HighER + state_gate` 虽把 Sharpe 提至 0.305，但低于 A 的 0.635；过滤反事实净值差为 -3,301，且 beats-random 仅 0.25。因此保留裸 DKX A，不将任何 B 门控写入 WT8。

## WT8 交付与下一步回传

`feature/焦炭主连/1day/wt8_test/` 提供 `DONCHIAN(20)@LongOnly_DevOnly_Explore.txt`；`feature/焦炭主连/1h/wt8_test/` 提供 `DKX(20,10)@LS.txt`。两者均采用 `DIRV` 锁存与 `AUTOFILTER;`；日线单向模式用 `BK/SP`，小时线全天候双向反手用 `BPK/SPK`，未使用 `BKPRICE/BARSBK`。日线明确标注 Dev 已未通过，小时线不加门控。

下一步请在 WT8 跑双周期全上市历史换月并把信号明细 CSV 放回相应 `wt8_test/`。回传后先用 `reveal_holdout=False` 和 `diagnose_wt8_csv(..., end_date=dev_end)` 检查 Early/Dev 与逐笔归因；本轮没有读取或验收 Holdout。
