# IM主连（KQ.m@CFFEX.IM）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`日线与小时线持续性弱、近随机` · `LongOnly候选占优但开发期无稳定边际` · `日线反向长多与均值回归候选偏强` · `小时线趋势与突破候选相对占优` · `隔夜波动与波动聚集不可忽视`
- **一句话总结**：IM的DFA Hurst约0.49、VR不显著且开发期两周期均为D_No_Edge，虽然2026-10-29前Holdout的LongOnly或LS策略转正，但更适合作为低费率条件下的待回测观察品种，而非直接提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量100730.31、均收盘持仓量128046.22，小时线均成交量20153.86、均收盘持仓量121500.92；两个周期zero_vol_ratio均为0.0，zero_ret_ratio分别为0.001和0.0025，holdout_dq均为Clean，未见停盘或零成交质量警报，整体流动性尚可，日线成交承载能力明显高于小时线。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4887，vr_5为1.0438且p值0.7153，vr_20为1.0511且p值0.8192，er_20_mean为0.2396，runs_z为0.887且p值0.3751；小时线hurst_dfa为0.4946，vr_5为1.0157且p值0.8075，vr_20为1.1029且p值0.4369，er_20_mean为0.2510，runs_z为1.2345且p值0.217，两个周期均未形成显著持续性，低效率和弱回归特征并存。日线hurst_rs为0.6004、小时线为0.5763，但DFA Hurst接近0.5且VR检验不显著，因此不能仅凭hurst_rs认定存在稳定趋势。静态候选上，日线Supertrend_Rev、DKX_Rev、GUPPYMA_Rev及CCI、WR多为mr_like；小时线AROON、MACD、GUPPYMA以及KDJ、DPO为trend_like，说明KDJ、DPO等经典交叉版本不能简单按纯均值回归理解。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2628，vol_intraday_ann为0.2406，vol_gap_ann为0.1177，overnight_var_ratio为0.1932，natr_14_med为0.0207，wick_ratio_med为0.5298，jump_flag_count为20；小时线对应vol_yz_ann为0.2571、vol_intraday_ann为0.2298、vol_gap_ann为0.1184、overnight_var_ratio为0.2097、natr_14_med为0.0082、wick_ratio_med为0.531，jump_flag_count为24。两个周期arch_lm5_p均为0.0，表明波动聚集显著；小时线has_night_session为false，night_cc_var_share和night_open_gap_share均为0.0，因此不应描述为夜盘交易主导，但隔夜方差占比约19.32%至20.97%且跳变和较高影线比例仍需纳入风控。
- **量仓博弈与投机度**：日线spec_ratio_med为0.753，corr_ret_doi为-0.1344，corr_doi_next_ret为0.0144，corr_vol_absret为0.3108；小时线spec_ratio_med为0.157，corr_ret_doi为-0.0742，corr_doi_next_ret为0.0144，corr_vol_absret为0.362。收益与持仓变化呈弱负相关，但持仓变化对下一期收益的相关性几乎为零，说明持仓变化缺乏稳定的方向预测力；成交量与绝对收益为正相关，小时线0.362高于日线0.3108，量能更适合作为波动确认而非单独的方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=56` ｜ `breakout=50` ｜ `volume_combo=22`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：日线静态Top20中trend占10个、mean_reversion占7个、breakout占3个、volume_combo为0个，较有代表性的候选为OutsideBar_Rev@LongOnly（Sharpe 1.648、Calmar 2.795）、Supertrend_Rev@LongOnly（Sharpe 1.646、Calmar 1.993）和CCI@LongOnly（Sharpe 1.519、Calmar 1.304），但这些主要是开发期表现，不能直接视为稳健边际。开发期主策略RSI@LongOnly的OOS Sharpe为-0.3019、OOS Calmar为-0.252、OOS HAC p值为0.7376；截至2026-10-29的Holdout Sharpe为0.7145、Calmar为0.9167、盈亏平衡单边费率为25.9575 bps，但仅14笔交易且胜率0.3571，且低于同期Buy_and_Hold的Sharpe 0.821和Calmar 1.107。建议仅将LongOnly的反向均值回归及突破候选列为二次回测对象，dev_be_bps为0.0低于6 bps时，按摩擦口径仅适合低手续费/极低滑点账户；该数值伴随dev_net_pnl_3bps为-505.45，不能解读为成本优势。
- **应避开类型**：避免直接采用开发期高Sharpe的OutsideBar_Rev、Supertrend_Rev和DKX_Rev等单一策略，也应回避volume_combo，因为其Top20计数为0。RSI@LongOnly虽然Holdout转正，但开发期OOS为负且Holdout仅14笔交易，不能据此直接提拔；同时不要把RSI经典交叉版本机械归入纯均值回归，其输入behavior_type为trend_like。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=56` ｜ `mean_reversion=51` ｜ `breakout=54` ｜ `volume_combo=35`
- **优先大类**：trend, breakout ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线静态Top20中trend占9个、mean_reversion占7个、breakout占3个、volume_combo占1个，趋势和突破候选相对集中，代表性策略包括AROON@LongOnly（Sharpe 1.806、Calmar 2.854）、MACD@LongOnly（Sharpe 1.626、Calmar 2.526）、ATR_Breakout@LongOnly（Sharpe 1.567、Calmar 2.245）和Donchian_Filtered@LongOnly（Sharpe 1.330、Calmar 1.654）。开发期主策略AMA@LS的OOS Sharpe为-0.3841、OOS Calmar为-0.3942、OOS HAC p值为0.6598、dev_net_pnl_3bps为-1688.49；但截至2026-10-29的Holdout中，与dev_last_strategy AMA@LS一致的last-equity口径Sharpe为0.9155、Calmar为1.1528、年化收益率为0.3946，hold_mode口径Sharpe为0.6311、Calmar为1.0828。建议优先对AMA@LS及LongOnly趋势/突破候选做成本敏感和滚动复核，hold_mode盈亏平衡单边费率仅5.604 bps，低于6 bps，按摩擦口径仅适合低手续费/极低滑点账户；hold_last口径为8.7264 bps，仍需防止成交成本侵蚀。
- **应避开类型**：避免把AROON、MACD、GUPPYMA、ATR_Breakout等开发期静态高Sharpe候选直接实盘化，因为小时线整体开发期证据仍为D_No_Edge且主策略OOS Sharpe为-0.3841；谨慎使用volume_combo，OBV虽进入Top20但仅1个候选。mean_reversion中的KDJ和DPO输入behavior_type均为trend_like，不应按纯反转策略解释或与反做模式混用；BOLL_Rev虽为反向候选，也只有开发期证据。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，不能按已实盘或待实盘替换指标处理。建议将1h AMA@LS作为首个待回测提拔候选，并并行复核AROON、MACD、Donchian_Filtered等LongOnly趋势/突破策略；将1day的OutsideBar_Rev、Supertrend_Rev、CCI作为次级候选。由于两个周期均为Standard_Holdout但证据等级为D_No_Edge、仅2个Walk-Forward folds且开发期OOS均为负，当前应执行追加滚动回测、手续费滑点敏感性测试和模拟跟踪，达到稳定成本后再考虑提拔；若实际单边摩擦接近或超过小时线hold_mode的5.604 bps，应直接降低优先级或淘汰。
- **风险提示**：两个周期的evidence_grade均为D_No_Edge，test_validity均为Valid_OOS_Weak，n_folds均仅为2；日线开发期OOS Sharpe为-0.3019、小时线为-0.3841，不能用静态候选Sharpe替代真实开发期验证。
- **风险提示**：日线Holdout Sharpe为0.7145、Calmar为0.9167，低于同期Buy_and_Hold的Sharpe 0.821和Calmar 1.107；小时线Holdout last-equity Sharpe为0.9155、hold_mode Sharpe为0.6311，均低于Buy_and_Hold的Sharpe 1.436，Holdout盈利不等于已证明存在独立Alpha。
- **风险提示**：日线开发期主策略RSI@LongOnly由OOS Sharpe -0.3019转为Holdout Sharpe 0.7145，且Holdout仅14笔交易、胜率0.3571；小时线由OOS Sharpe -0.3841转为Holdout last-equity Sharpe 0.9155，存在明显样本期或状态切换风险。
- **风险提示**：小时线hold_mode盈亏平衡单边费率为5.604 bps，低于6 bps，策略仅适合低手续费/极低滑点账户；日线dev_be_bps为0.0、小时线dev_be_bps为0.0，但两者开发期净收益在3 bps成本下分别为-505.45和-1688.49，不能将开发期0.0 bps解读为抗摩擦能力。
- **风险提示**：日线jump_flag_count为20、小时线为24，wick_ratio_med分别为0.5298和0.531，overnight_var_ratio分别为0.1932和0.2097，且两个周期arch_lm5_p均为0.0，应防范跳变、影线噪声和波动聚集造成的止损滑移与回测外损失。
