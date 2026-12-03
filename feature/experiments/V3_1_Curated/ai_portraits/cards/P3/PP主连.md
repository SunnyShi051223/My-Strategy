# PP主连（KQ.m@DCE.pp）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`数据质量干净但实证无优势` · `日线持续性与均值回归信号均偏弱` · `小时线短周期反转迹象` · `夜间跳空贡献不可忽视` · `量价相关性强于量仓领先性`
- **一句话总结**：PP流动性与样本质量尚可，但日线和小时线均为D级无优势且Holdout显著亏损；静态候选中的反做与均值回归信号暂不足以支持实盘推进。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量413277.28、平均收盘持仓量349193.55；小时线均成交量65460.29、平均收盘持仓量360900.34。两个周期zero_vol_ratio分别为0.0和0.0001，has_quality_alert均为false，Holdout数据均为Clean，未见输入所示停盘或零成交质量告警；但策略实证并不因此具备优势。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4552，vr_5为1.0217、vr_20为1.0516且对应p值为0.7227和0.706，er_20_mean为0.2309、runs_z为0.6542，未显示显著趋势或强均值回归。小时线hurst_dfa为0.4772，vr_5为0.9514（p=0.0472）、vr_20为0.9296（p=0.2158），er_20_mean为0.2495、runs_z为1.8122（p=0.07）；呈现有限的短周期反转迹象，但不足以单独构成稳定优势。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2248，overnight_var_ratio为0.2455，wick_ratio_med为0.5601；小时线vol_yz_ann为0.2254，overnight_var_ratio为0.3008，night_open_gap_share为0.3102，wick_ratio_med为0.5506。小时线夜间开盘跳空占比不可忽视；两个周期arch_lm5_p均为0.0，显示波动聚集检验显著。日线jump_flag_count为49，小时线为63。
- **量仓博弈与投机度**：日线spec_ratio_med为1.0162，corr_ret_doi为-0.0497，corr_doi_next_ret为0.0344，corr_vol_absret为0.2866；小时线spec_ratio_med为0.1459，corr_ret_doi为-0.0583，corr_doi_next_ret为0.0054，corr_vol_absret为0.4453。量仓与收益的相关性整体偏弱，持仓变化对下一期收益的相关性尤其有限；成交量与绝对收益在小时线上相关性更高。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak，数据质量Clean`）
- **四大类适配分 (0-100)**：`trend=28` ｜ `mean_reversion=34` ｜ `breakout=24` ｜ `volume_combo=25`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：不建议当前提拔策略。开发期主策略SAR_EMA120_Rev@ShortOnly的OOS Sharpe为-0.3042、Calmar为-0.1018，Holdout Sharpe为-0.7418、Calmar为-0.544、年化收益为-0.3143，方向与实证均不支持。静态候选中GUPPYMA_Rev@LS开发期Sharpe为1.197、SAR_EMA120_Rev@LS为1.048，但这不足以抵消主策略Holdout亏损，宜仅列入后续独立复测。
- **应避开类型**：避免将SAR_EMA120_Rev@ShortOnly作为首选或据静态候选直接实盘化：开发期与Holdout均为负，且Holdout最大回撤为0.5778。日线top20虽含GUPPYMA_Rev、VWAP_Revert、BOLL及SAR_EMA120_Rev等正收益候选，但缺少相应候选的独立Holdout证据，不能据此认定类别已验证。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak，数据质量Clean`）
- **四大类适配分 (0-100)**：`trend=28` ｜ `mean_reversion=36` ｜ `breakout=30` ｜ `volume_combo=10`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议实盘采用。开发期主策略OutsideBar@LS的OOS Sharpe为-0.0538、Calmar为-0.0261；Holdout Sharpe为-0.9669、Calmar为-0.5123、年化收益为-0.4617，且Holdout交易131笔、胜率0.4275。静态候选中ATR_Breakout_Rev@LS开发期Sharpe为1.01、VWAP_Revert@LS为0.898、TRIX_Rev@LS为1.00，但与主策略Holdout结果不一致，需重新做独立验证。
- **应避开类型**：避免直接采用OutsideBar@LS及据开发期静态排名追逐ATR_Breakout_Rev、TRIX_Rev等候选；主策略Holdout大幅亏损，存在开发期筛选与样本外表现不一致的风险。volume_combo在top20中count为0，暂不优先配置。静态候选ADTM_Rev@LS的be_bps为2.05、DMA_Rev@LS为5.98，低于6 bps，仅适合低手续费/极低滑点账户；这些候选值不代表策略已通过Holdout验证。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，且当前没有记录策略。建议维持待回测，不提拔实盘；对日线均值回归/反做候选及小时线均值回归、突破候选做重新分段和独立Holdout验证，并计入真实交易摩擦后再决定是否入选。当前两个周期的开发期主策略与Holdout均未形成可接受证据。
- **风险提示**：日线证据等级为D_No_Edge：开发期OOS Sharpe为-0.3042，Holdout Sharpe为-0.7418、年化收益为-0.3143、最大回撤为0.5778。
- **风险提示**：小时线证据等级为D_No_Edge：开发期OOS Sharpe为-0.0538，Holdout Sharpe为-0.9669、年化收益为-0.4617、最大回撤为0.9012。
- **风险提示**：两个周期主策略的dev_be_bps与hold_last_be_bps均报告为0.0；结合净表现为负，不能将该数值解读为已证明的低摩擦优势。按输入报告的低于6 bps数值口径，此类信号仅适合低手续费/极低滑点账户。
- **风险提示**：小时线night_open_gap_share为0.3102、overnight_var_ratio为0.3008，夜间开盘跳空对波动有实质贡献，回测与执行应重点检验跳空风险。
- **风险提示**：日线与小时线静态候选中的较高Sharpe属于开发期候选表现；主策略Holdout显著转弱或亏损，存在候选筛选过拟合和样本外失效风险。
