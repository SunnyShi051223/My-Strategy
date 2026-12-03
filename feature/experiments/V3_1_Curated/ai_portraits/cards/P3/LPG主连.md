# LPG主连（KQ.m@DCE.pg）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线近随机效率` · `小时线反转候选` · `夜盘开盘跳空贡献高` · `量仓相关性偏弱` · `开发期与Holdout表现断裂`
- **一句话总结**：日线与小时线开发期均有反转类候选且小时线开发期表现较强，但两周期Holdout均显著转负，当前更适合模拟观察和策略重验，不宜据开发期结果直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量125493.23、均收盘持仓量62641.4；小时线均成交量18145.24、均收盘持仓量63863.87。两周期zero_vol_ratio分别为0.0和0.0002，has_quality_alert均为false，Holdout DQ均为Clean，输入未显示停盘或零成交质量告警；小时线成交量低于日线，但仅凭这些汇总量不能进一步断言可承载的实际资金规模。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4943，vr_5为0.9941、vr_20为1.0719，er_20_mean为0.2532，runs_z为1.1861且runs_p为0.2356，整体更接近持续性不强、方向效率偏低的结构。小时线hurst_dfa为0.4868，vr_5为0.9598、vr_20为0.9527，er_20_mean为0.2592；runs_z为3.3871、runs_p为0.0007，显示游程统计显著偏离随机，但不能单独据此判定趋势策略占优。开发期候选中虽有不少被归入trend大类的策略，具体Rev版本的behavior_type多为mr_like，实际表现应按反转行为理解，而不能只按指标家族名称判为趋势跟踪。
- **波动、夜盘跳空与毛刺**：年化Yang-Zhang波动率日线为0.368、小时线为0.3758；日线vol_intraday_ann为0.3007、vol_gap_ann为0.1986、overnight_var_ratio为0.3037。小时线vol_intraday_ann为0.2824、vol_gap_ann为0.2313、overnight_var_ratio为0.4015；有夜盘，night_cc_var_share为0.4687，night_open_gap_share为0.6471，说明小时线夜盘及开盘跳空贡献值得重点关注。wick_ratio_med日线为0.5623、小时线为0.5789，且jump_flag_count分别为45和112，需考虑影线与跳变对信号执行的影响。
- **量仓博弈与投机度**：spec_ratio_med日线为1.8537、小时线为0.2144（按输入画像口径）；corr_ret_doi分别为0.0098和0.0205，corr_doi_next_ret分别为-0.011和0.002，均显示价格收益与持仓变化及持仓变化对下一期收益的线性相关较弱。corr_vol_absret日线为0.2818、小时线为0.4299，小时线成交量与绝对收益的相关性更高，量能更可能体现波动活跃程度，不能据此直接推断方向。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps；Holdout表现转负`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=62` ｜ `breakout=40` ｜ `volume_combo=30`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期主策略ATRBandGrid@LS，Walk-Forward OOS Sharpe为0.1491、Calmar为0.1255、16笔交易，dev_be_bps为25.04且dev_net_pnl_3bps为322.15；但Holdout中该策略Sharpe为-1.156、Calmar为-0.9141、年化收益字段值为-0.4614、最大回撤字段值为0.5048，10笔交易胜率0.3。虽然日线开发期top20中mean_reversion有6个、trend有8个，当前不足以据此推荐方向或策略实盘，宜先重验ATRBandGrid及反转类候选。
- **应避开类型**：暂不把ATRBandGrid@LS作为实盘首选：其开发期表现为正而Holdout显著转负，存在开发期与盲测不一致及过拟合风险。对ATR_Breakout_Rev等开发期高Sharpe候选也不宜仅据静态排名提拔；其类别样本数和开发期结果不能替代独立Holdout验证。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps；Holdout表现转负`）
- **四大类适配分 (0-100)**：`trend=58` ｜ `mean_reversion=65` ｜ `breakout=25` ｜ `volume_combo=15`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期主策略DKX_Rev@ShortOnly，latest fold为GUPPYMA_Rev@LS；Walk-Forward OOS Sharpe为0.7035、Calmar为0.706、179笔交易胜率0.7263，dev_be_bps为10.48、dev_net_pnl_3bps为1227.81。但Holdout中last策略Sharpe为-1.4183、Calmar为-0.8819、年化收益字段值为-0.781、最大回撤字段值为0.8856，65笔交易胜率仍为0.6923；当前应只将反转类作为模拟重验方向，不建议直接实盘。trend大类虽有11个候选进入top20，但SAR_Rev、HULLMA_Rev等候选的behavior_type为mr_like，需按反转行为而非经典趋势行为解读。
- **应避开类型**：避免直接提拔DKX_Rev@ShortOnly或latest fold的GUPPYMA_Rev@LS：开发期为正、Holdout大幅为负，且dev_primary_strategy与dev_last_strategy不一致，存在泛化失败和过拟合风险。突破类top20仅1个候选、volume_combo为0个候选，暂不优先配置。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待实盘，小时已有“反RSI多空”记录。两周期虽有Standard_Holdout数据且质量检查为Clean，但开发期表现与Holdout明显背离；建议暂不推进实盘，先模拟跟踪，并对台账策略单独核对其对应的开发期与Holdout证据，再决定回测提拔或淘汰。
- **风险提示**：日线ATRBandGrid@LS开发期OOS Sharpe为0.1491，Holdout Sharpe降至-1.156；Holdout仅239根bar、10笔交易，胜率为0.3，需警惕样本有限且盲测表现恶化。
- **风险提示**：小时线开发期OOS Sharpe为0.7035、179笔交易，但Holdout Sharpe为-1.4183、65笔交易；Holdout最大回撤字段值为0.8856，开发期胜率与盲测收益方向不一致。
- **风险提示**：小时线Holdout last与mode的be_bps均为0.0，低于6 bps；仅适合低手续费/极低滑点账户这一成本提示不能被理解为策略可用，因为对应Holdout收益为负。小时线dev_be_bps为10.48，日线为25.04。
- **风险提示**：日线与小时线Holdout的Buy-and-Hold Sharpe分别为1.3392和1.2229，而对应last策略Holdout Sharpe分别为-1.156和-1.4183；策略落后于同期基准，不能以开发期排名替代Holdout判断。
- **风险提示**：小时线night_open_gap_share为0.6471、overnight_var_ratio为0.4015，且wick_ratio_med为0.5789；需在模拟和再回测中重点检查夜盘开盘跳空、影线及交易成本对策略的影响。
