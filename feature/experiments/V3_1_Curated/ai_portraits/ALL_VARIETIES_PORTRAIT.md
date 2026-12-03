# 全市场期货品种 AI 定量画像与四大类策略适配总览

---

# 20号胶主连（KQ.m@INE.nr）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`低效率均值回归` · `小时反向共振占优` · `多头候选证据较强` · `夜盘风险不可忽视` · `滚动择优稳定性不足`
- **一句话总结**：20号胶日线与小时线均偏低效率回归，小时SAR_EMA120_Rev@LongOnly的静态开发表现与独立Holdout方向一致，是已实盘策略优化的优先验证对象，但两周期滚动WF均为D_No_Edge，不宜将单一候选的亮眼表现外推为全策略池有效。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1748根、小时线12013根，平均成交量分别为49301.81和7173.86，平均收盘持仓量分别为43322.68和44104.04；开发期平均成交量分别为44650.43和6535.33，具备持续交易基础，但这些汇总数据不能替代盘口深度与实盘冲击成本检验。日线和小时零成交比例分别为0.0和0.0003，has_quality_alert均为false，开发与Holdout数据质量均为Clean；Valid_OOS_Weak表示策略证据偏弱，并非停盘或零成交质量警报。
- **趋势持续性 vs 均值回归**：日线hurst_dfa=0.446、vr_5=0.9028且p=0.1459、vr_20=0.7016且p=0.0304，说明中期回归证据强于短期；er_20_mean=0.1975，方向效率偏低，runs_z=0.5544且p=0.5793，涨跌游程未显著偏离随机。小时hurst_dfa=0.4607、vr_5=0.9223且p=0.0013、vr_20=0.8398且p=0.0034，多个尺度均支持反持续性；er_20_mean=0.2294仍低，runs_z=4.8328且p=0.0提示符号切换较频繁。两周期hurst_rs分别为0.5292和0.5227，与DFA判断并不完全一致，不宜概括为强单边趋势品种。
- **波动、夜盘跳空与毛刺**：日线与小时vol_yz_ann分别为0.2819和0.2866，overnight_var_ratio分别为0.1501和0.1643；小时存在夜盘，night_cc_var_share=0.3644、night_open_gap_share=0.3347，夜盘收益方差占比与夜盘开盘跳空指标均不可忽视，但不能解读为全部风险由夜盘主导。日线和小时wick_ratio_med分别为0.5789和0.5625，影线占比较高，追涨杀跌易受往返波动干扰；两周期arch_lm5_p均为0.0，提示波动聚集。小时tail_kurt_winsor=1.8726，也要求关注尾部行情下反向策略的止损与仓位约束。
- **量仓博弈与投机度**：日线与小时spec_ratio_med分别为0.9029和0.1103，属于不同采样周期的量仓周转画像，不能直接据此判定某一周期投机性更强。corr_ret_doi分别为0.0508和0.0759，增仓与当期收益仅弱正相关；corr_doi_next_ret分别为-0.0031和-0.008，几乎不提供下一期方向预测依据。corr_vol_absret日线为0.0602、小时为0.2523，小时成交量与波动幅度的联系更明显，但不代表成交量能够稳定预测涨跌；量价组合仍须依据具体策略样本外表现筛选。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=42` ｜ `mean_reversion=49` ｜ `breakout=54` ｜ `volume_combo=25`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：仅作为观察候选，不建议新增日线实盘。优先跟踪breakout库中的反向多头Donchian_Filtered_Rev@LongOnly，其实际行为为mr_like，而非顺势追突破：静态开发Sharpe=0.907、15笔交易、盈亏平衡单边费率81.79bps；作为末折冻结策略，Holdout Sharpe=1.2598、Calmar=3.0414、盈亏平衡单边费率112.3275bps，但仅5笔交易。Turtle_Rev@LongOnly静态Sharpe=1.065但仅8笔，可作为同类研究备选；mean_reversion库的ADTM@LongOnly静态Sharpe=0.858、49笔，可作对照。上述候选不能掩盖滚动WF Sharpe=-0.1、HAC p=0.872的整体弱证据。评分为策略库适配的研究判断，不代表收益概率。
- **应避开类型**：避免将日线顺势突破或正向趋势跟踪作为默认方案，较好候选主要是反向、mr_like行为。避免继续以BOLL_RSI@LS作为实盘首选：它是开发期主策略，但Holdout主策略模式Sharpe=-0.0969、盈亏平衡单边费率0.0bps。不要因Turtle_Rev或ZScore_Revert的小样本高Sharpe、高胜率直接放大仓位；也不要把Donchian末折的5笔Holdout交易视为稳定优势已确立。量价共振类静态证据较弱，不宜优先扩展。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=49` ｜ `mean_reversion=62` ｜ `breakout=54` ｜ `volume_combo=78`
- **优先大类**：volume_combo, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：优先将SAR_EMA120_Rev@LongOnly列为已实盘体系的限额验证对象：静态开发Sharpe=1.361、Calmar=0.825、78笔交易、盈亏平衡单边费率33.64bps；末折冻结策略在1802根小时Holdout中Sharpe=2.5437、Calmar=4.1148、37笔交易、胜率0.8649、盈亏平衡单边费率45.7101bps，开发候选与Holdout方向一致，且行为为mr_like。现有SAR_EMA120_Rev@LS静态Sharpe=1.292、155笔、盈亏平衡单边费率26.11bps，可保留作对照，但输入未提供其对应Holdout。次选ATRBandGrid@LongOnly，静态Sharpe=1.066、77笔、盈亏平衡单边费率18.64bps，尚需独立验证。mean_reversion库虽有11个Top20席位，其中ADTM_Rev@LS实际为trend_like，不能将其Sharpe=1.253解释成纯回归优势。
- **应避开类型**：避免因静态候选亮眼而继续无差别扩展反向指标。滚动WF Sharpe仅0.1179、HAC p=0.8523，不能证明择优流程稳定有效。BollingerGrid@ShortOnly的Holdout主策略模式Sharpe=0.0504、盈亏平衡单边费率0.7704bps，不宜作为首选；问题在其绝对优势与抗摩擦不足，而不是ShortOnly方向或未跑赢Buy&Hold。ADTM_Rev@LS盈亏平衡单边费率5.83bps，仅适合低手续费/极低滑点账户，且缺少该候选独立Holdout。反BBI多空没有输入中的直接候选验证，OBV_Rev@LongOnly的证据也不能直接外推到台账中的反OBV多空。

## 三、行动建议与风险提示
- **实盘台账建议**：当前已实盘，建议优化既有小时指标而非直接扩品种或扩大总风险预算。将SAR_EMA120_Rev@LongOnly加入模拟或小规模受控实盘，与台账中的反SAR+EMA120多空并行比较方向贡献、滑点和回撤，再决定是否替换或调整方向权重；不将LongOnly优势机械等同于LS无效。对反BBI多空和反OBV多空补齐同口径冻结参数Holdout及实盘归因，暂不据缺失证据武断淘汰，也不据相近策略名称追加仓位。ATRBandGrid@LongOnly可作为第二研究候选，日线反向突破策略仅模拟跟踪。整体维持P1观察，不因小时单个冻结候选表现突出而升级为全面推荐。
- **风险提示**：两周期均为D_No_Edge：日线滚动WF Sharpe=-0.1、HAC p=0.872、13笔交易；小时滚动WF Sharpe=0.1179、HAC p=0.8523、304笔交易。当前没有充分证据证明滚动选择机制能够持续产生显著优势。
- **风险提示**：策略身份必须分开：两周期is_consistent_last_eq_mode均为false。小时SAR_EMA120_Rev@LongOnly的Holdout Sharpe=2.5437，并不属于开发主策略BollingerGrid@ShortOnly；后者Holdout主策略模式Sharpe仅0.0504。日线Donchian末折的Sharpe=1.2598也不能归给BOLL_RSI@LS。
- **风险提示**：警惕选择偏差与样本偶然性：日线Donchian末折Holdout仅5笔、胜率0.8；开发静态Turtle_Rev@LongOnly仅8笔。小时优选虽有37笔Holdout交易且静态开发表现同向，仍不足以消除参数筛选及行情阶段依赖风险。
- **风险提示**：摩擦红线：日线dev_be_bps=0.0，小时dev_be_bps=1.04，小时主策略Holdout模式盈亏平衡单边费率仅0.7704bps；这些低于6bps的配置仅适合低手续费/极低滑点账户，其中零费率下已无优势的配置并不能靠降费修复。开发期按3bps计，日线和小时净盈亏分别为-578.26和-1526.77。
- **风险提示**：小时ADTM_Rev@LS静态Sharpe=1.253，但盈亏平衡单边费率仅5.83bps，仅适合低手续费/极低滑点账户；不能将高交易频率下的毛收益直接视为可实现净收益。
- **风险提示**：小时night_cc_var_share=0.3644、night_open_gap_share=0.3347，且wick_ratio_med=0.5625；反向策略可能遭遇跳空和持续单边行情，需单独设置夜盘风险、止损和成交偏差监控。
- **风险提示**：台账中的反BBI多空、反OBV多空没有输入所示的对应独立Holdout证据；OBV_Rev@LongOnly静态Sharpe=1.104、盈亏平衡单边费率9.28bps，只能支持该具体方向的开发候选判断，不能证明多空版本已获得验证。

---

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

---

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

---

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

---

# PTA主连（KQ.m@CZCE.TA）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`弱持续性震荡` · `反向信号占优` · `小时空头回归待验证` · `夜盘跳空不可忽视` · `开发盲测分歧`
- **一句话总结**：PTA流动性较充裕、价格持续性偏弱，静态候选更偏反向与区间回归；小时线空头ZScore在Holdout表现突出，但双周期开发期WF均无稳定优势，宜优先模拟复核小时线而非直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线19047根，平均成交量分别为1035879.82和142816.21，平均持仓量分别为1021784.69和1013058.82，历史成交与持仓规模支持继续研究，但不能据此直接推定盘口深度或实际滑点。日线零成交比例0.0、小时线0.0004，两个周期has_quality_alert均为false，开发期及Holdout质量均为Clean，不属于数据质量避雷情形。两个周期均为Standard_Holdout，具备独立盲测数据。
- **趋势持续性 vs 均值回归**：日线与小时线hurst_dfa分别为0.4887、0.4868，接近0.5且略低，不能认定存在强趋势或强均值回归。日线VR_5/VR_20为0.9504/0.9655，对应p值0.3922/0.7814；小时线为0.9609/0.9341，对应p值0.0992/0.2194，均未在5%水平显著拒绝随机游走。ER_20均值分别为0.2342、0.2479，路径效率偏低。日线runs_z=1.0378、p=0.2994，方向切换证据不显著；小时线runs_z=5.5536、p=0.0，更支持频繁方向切换。静态候选中的SAR_Rev、KDJ_Rev、HULLMA_Rev及Turtle_Rev均标记为mr_like，实际适配更偏逆向回归，而非指标名称所暗示的正向追趋势。
- **波动、夜盘跳空与毛刺**：日线与小时线YZ年化波动率分别为0.2636、0.269，overnight_var_ratio分别为0.1994、0.3058，小时级隔段跳空风险不可忽视。小时线有夜盘，night_cc_var_share为0.3445，night_open_gap_share为0.3879；这些是不同统计口径，不能相加或等同于日线隔夜方差占比。日线与小时线影线比例中位数分别为0.5682、0.5714，提示追价突破容易承受回摆。两个周期arch_lm5_p均为0.0，存在波动聚集；小时线收益偏度为-0.6839、缩尾尾部峰度为2.4792，需关注下行尾部与网格持仓风险。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为0.9034、0.1074，受周期聚合口径影响，不宜直接据此判断哪个周期投机更强。corr_ret_doi分别为0.1168、0.0891，增仓与同期收益仅呈弱正相关；corr_doi_next_ret分别为-0.0022、-0.0042，持仓变化对下一期方向几乎没有线性预测力。corr_vol_absret分别为0.3698、0.4593，成交量更适合作为波动活跃度或执行风险辅助信息，而非直接充当方向信号。小时线BOLL_RSI候选较好，不代表OBV等所有量价策略均已获得验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=44` ｜ `breakout=29` ｜ `volume_combo=10`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：仅作为后续复核候选，优先研究KDJ_Rev@LS，其开发期静态Sharpe为1.002、Calmar为1.131、157笔交易、盈亏平衡单边费率30.71bps；其次为归属trend库但行为为mr_like的SAR_Rev@LS，静态Sharpe为0.804、89笔交易、盈亏平衡费率43.53bps。上述候选没有各自独立Holdout结果，不能视为已验证首选。实际3折WF主策略为AROON@LS，组合OOS Sharpe为-0.055、HAC p值0.9163，证据等级D_No_Edge。最后一折BollingerGrid@LS在394根Holdout中Sharpe仅0.0968、Calmar仅0.0708、15笔交易，虽盈亏平衡费率为12.2181bps，仍不足以支持实盘推进。评分表示保守研究优先级，而非盈利概率。
- **应避开类型**：暂避将AROON@LS正向趋势方案直接上实盘：开发期WF无优势，且Holdout众数策略口径Sharpe为-0.8657、Calmar为-0.4195，存在选模不稳定及过拟合风险。不要因BollingerGrid最后一折Holdout略正就认定网格有效，也不要将KDJ经典交叉版当作KDJ_Rev的等价回归策略。breakout中的HCL_Rev@LS虽有静态Sharpe 0.548，但行为为mr_like，不能据此推荐正向突破。volume_combo在Top20中为0席，仅能认定缺乏支持，不能认定全部失效。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=65` ｜ `breakout=50` ｜ `volume_combo=55`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：第一研究优先级为最后一折的ZScore_Fixed3@ShortOnly，参数w=25、ent=2.04、h=3；该策略不带_Rev，但属于均值回归。2857根Holdout中Sharpe为1.4484、Calmar为3.2296、年化收益字段为0.239%、最大回撤字段为0.074%、76笔交易、胜率0.5789，盈亏平衡单边费率22.9025bps。该结果支持保留空头回归方案，不应仅因方向单边而否定；但完整开发期WF Sharpe为-0.4939、日收益口径Sharpe为-0.4658、322笔交易，开发与盲测不一致，首选仅限模拟验证。第二梯队为静态候选ATRBandGrid@LongOnly与BOLL_RSI@LongOnly，Sharpe分别为0.812、0.774，盈亏平衡费率分别为14.43、35.73bps，均需补充逐策略独立验证。反向Turtle等可作为备选，不与正向突破混同。
- **应避开类型**：避免凭单段Holdout高Sharpe直接实盘部署ZScore_Fixed3@ShortOnly，开发期整体负收益提示阶段偶然性和模型选择风险；也不能用Holdout众数口径Sharpe 1.2074替代最后一折策略结果，两者并非同一口径。HULLMA_Rev@LS、BBI_Rev@LS、HULLMA_Rev@LongOnly的静态盈亏平衡费率分别仅4.96、2.45、5.81bps，仅适合低手续费/极低滑点账户，不宜因高胜率优先采用。breakout类Top20有7席，但展示的Turtle_Rev及Donchian_Filtered_Rev均为mr_like，不支持据此追逐正向突破；BBI_Rev等趋势库反向候选也不构成正向趋势有效的证据。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待回测，建议提拔为“小时线优先复核、模拟跟踪”，不直接转待实盘。冻结ZScore_Fixed3@ShortOnly现有参数，检查跨阶段稳定性、真实费用与滑点，并积累新增样本；ATRBandGrid@LongOnly、BOLL_RSI@LongOnly作为第二梯队补测，独立评价多空方向，不以Buy&Hold为单一淘汰标准。日线维持低优先级研究，仅保留KDJ_Rev及SAR_Rev候选，不配置实盘。双周期均为D_No_Edge，只有小时线形成值得继续验证的Holdout线索，尚不满足稳健推广条件。
- **风险提示**：双周期开发期WF均无稳定优势：日线Sharpe为-0.055、HAC p值0.9163，小时线Sharpe为-0.4939、HAC p值0.3386；开发期3bps净损益分别为-414.14、-3431.45，不能将静态最优候选直接等同于可交易优势。
- **风险提示**：小时线最后一折Holdout Sharpe为1.4484，但开发期完整WF为负；76笔盲测交易不足以消除阶段偶然性及选择偏差，需新增样本确认，不能据此将证据等级提升为已验证有效。
- **风险提示**：日线Holdout众数策略口径Sharpe为-0.8657、盈亏平衡费率0.0bps，而最后一折口径Sharpe为0.0968、仅15笔交易；主策略与末折选择不一致，选模稳定性及过拟合风险突出。
- **风险提示**：两个周期dev_be_bps均为0.0，日线Holdout众数口径亦为0.0；从摩擦门槛看仅适合低手续费/极低滑点账户，但这些口径本身没有正收益缓冲，即使极低成本也不构成可交易推荐。
- **风险提示**：小时线HULLMA_Rev@LS、BBI_Rev@LS、HULLMA_Rev@LongOnly的盈亏平衡单边费率仅4.96、2.45、5.81bps，仅适合低手续费/极低滑点账户；成交量较大不代表能够忽略滑点。
- **风险提示**：两个周期is_consistent_last_eq_mode均为false。小时线最后一折与众数口径盈亏平衡费率分别为22.9025、8.2893bps，不能混合引用为同一策略的统一证据。
- **风险提示**：小时线night_cc_var_share为0.3445、night_open_gap_share为0.3879，且收益偏度为-0.6839；回归与单手网格仍需约束隔夜敞口及尾部损失，不能以高胜率替代风险控制。
- **风险提示**：静态Top20只反映开发期候选排序：日线KDJ_Rev@LS的Sharpe 1.002、小时线BOLL_RSI@LongOnly的Sharpe 0.774均缺少对应候选的独立Holdout明细，不得移用其他策略的盲测成绩为其背书。

---

# PVC主连（KQ.m@DCE.v）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`低效率震荡夹趋势` · `开发期空头候选占优` · `小时反向信号偏回归` · `夜盘开盘跳空需防` · `周期与选模分化`
- **一句话总结**：PVC统计上接近弱记忆、低效率震荡，日线正向趋势行为策略的开发期与主模式Holdout证据相对较好，但最新SAR空头未延续；小时线虽有反向回归候选和OutsideBar盲测亮点，整体WF仍无稳定优势，不宜直接上线台账中的DKX多空。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线16579根，均为Standard_Holdout，has_quality_alert均为false，开发期与Holdout质量标记均为Clean。日线平均成交量542811.19、平均收盘持仓454770.74；小时线分别为85977.57和493979.87。开发期平均成交量分别为442392.14和71956.36，具备较好的成交基础，但均量不能替代具体时段盘口与滑点验证。日线零成交比例0.0，小时线0.0001；小时线零收益比例0.0572，仍须注意无价格变化时段的信号磨损。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4935，小时线为0.4969，均接近0.5，不支持强长期持续性。日线VR_5为1.0809、VR_20为1.1744，但p值分别为0.1731和0.2018，趋势倾向未获显著支持；小时线VR_5为0.9894、VR_20为1.0135，p值0.6304和0.7974，更接近随机游走。日线与小时线ER_20均值分别为0.2371和0.2476，路径效率偏低。日线runs_z为1.1443、p为0.2525，方向交替不显著；小时线runs_z为3.1999、p为0.0014，方向切换更频繁。两周期dev20_adf_p均为0.0，仅支持相应偏离序列的平稳性，不能直接推出所有均值回归策略可盈利。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2346和0.2348，overnight_var_ratio分别为0.156和0.1759，跳空风险不可忽视，但不宜描述为隔夜方差主导。小时线存在夜盘，night_cc_var_share为0.2688、night_open_gap_share为0.4087，夜盘开盘跳空是重要执行风险来源。日线与小时线wick_ratio_med分别为0.5551和0.56，影线结构要求突破信号重视过滤；jump_flag_count分别为41和45。两周期arch_lm5_p均为0.0，存在波动聚集，应避免固定风险敞口贯穿不同波动状态。
- **量仓博弈与投机度**：日线spec_ratio_med为1.0269，小时线为0.142，跨周期口径不宜直接等同解释为投机强弱变化。日线corr_ret_doi为-0.0142、corr_doi_next_ret为-0.0031；小时线分别为0.0017和-0.0045，持仓变化与同期、下一期收益的线性联系均很弱。corr_vol_absret日线为0.1709、小时线为0.2548，量能与波动幅度有一定正相关，但不能据此认定具有方向预测能力；量价共振类在日线前20仅占1席、小时线为0席，也缺少实证支持。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=77` ｜ `mean_reversion=60` ｜ `breakout=18` ｜ `volume_combo=22`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先复核主模式KDJ@LS对应的正向趋势行为路线。KDJ在策略库归属mean_reversion，但本例primary_behavior为trend_like，不能按经典超买超卖回归解释。开发期3折WF Sharpe为0.6543、Calmar为0.5894、56笔交易，dev_be_bps为62.86，3bps净收益4366.17；Holdout主模式Sharpe为1.4734、Calmar为3.2966、盈亏平衡单边费率49.2067bps。该主模式与最新折SAR@ShortOnly不一致，应先核对冻结参数、模式口径及收益路径。静态候选中MACD@ShortOnly、HULLMA@ShortOnly的Sharpe分别为0.889和0.882，可作空头趋势备选，但缺少各自独立Holdout结果，不能直接替换上线。真正偏回归的ATRBandGrid@ShortOnly可作次级研究，静态Sharpe为0.834、仅19笔交易。
- **应避开类型**：不将最新折SAR@ShortOnly列为首选：其静态候选Sharpe为0.847，但最新折策略Holdout Sharpe为-0.0815、Calmar为-0.0703、盈亏平衡费率为0.0bps，存在样本外失效和选模过拟合风险。该费率低于6bps，执行层面仅适合低手续费/极低滑点账户，但当前负收益不能靠低成本自动修复。突破类前20无席位，不宜优先扩展；BOLL_RSI_Rev@ShortOnly虽静态Sharpe为0.596，但仅6笔交易，不能因326.85bps的高盈亏平衡费率就视为可靠。避免将KDJ@ShortOnly的trend_like表现误算为纯回归优势。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=44` ｜ `breakout=42` ｜ `volume_combo=10`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：本周期按P3暂缓/避雷管理，仅保留模拟研究。整体WF Sharpe为-0.7481、日频聚合Sharpe为-0.8076、Calmar为-0.2473，282笔交易，3bps净收益-4731.75，尚无稳定优势。主模式CCI_Rev@LS的Holdout模式Sharpe仍为-0.2425。最新折OutsideBar@LS的Holdout Sharpe为1.1675、Calmar为1.6524，134笔交易，盈亏平衡费率18.0267bps，值得冻结参数继续跟踪，但不能用其单段亮点覆盖整体WF亏损。静态研究优先比较StochRSI@ShortOnly与ATR_Breakout_Rev@ShortOnly，Sharpe分别为1.315和1.371，后者仅35笔交易；两者均表现为mr_like。MACD_Rev@ShortOnly虽归属trend类，实际为mr_like，静态Sharpe为1.24，不应据此推导正向趋势有效。
- **应避开类型**：暂不上线台账中的DKX多空：输入未提供该策略的独立WF及Holdout验证，不能由其他指标表现替代。避免直接部署CCI_Rev@LS，其作为开发期主模式对应的Holdout模式仍为负，且primary_behavior为trend_like，不能只凭_Rev后缀判定为回归。避免追逐OutsideBar@LS的单段Holdout高Sharpe而忽略整体开发期失效，其优势仍需验证是否具有样本偶然性。开发期dev_be_bps为0.0，按成本门槛仅适合低手续费/极低滑点账户，但这不代表已有可交易正收益。量价共振类前20无席位，暂不扩展。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待实盘，已记录小时DKX多空。建议暂缓该条目直接转实盘，先补做DKX自身的滚动样本外、冻结参数Holdout及真实成本检验。研究优先级转向日线KDJ@LS的正向趋势行为主模式，核清其与最新SAR空头的选模差异后先模拟跟踪，再决定是否替换台账指标；MACD/HULLMA空头仅作待验证备选。小时线维持P3暂缓/避雷，仅模拟观察OutsideBar@LS及回归行为候选，不因单段Holdout改善立即提拔。此处暂缓源于策略稳定性不足，而非数据质量异常。
- **风险提示**：日线主模式与最新折Holdout表现明显分化：hold_mode_sharpe为1.4734，hold_last_sharpe为-0.0815，is_consistent_last_eq_mode为false。不可把主模式的好结果归给最新SAR@ShortOnly，更不能直接沿用最新折策略。
- **风险提示**：SAR@ShortOnly静态候选Sharpe为0.847，而最新折策略Holdout Sharpe为-0.0815，提示参数、阶段或选模过拟合风险；其Holdout仅17笔交易，也不足以稳定估计长期表现。
- **风险提示**：小时线整体WF Sharpe为-0.7481，最新OutsideBar@LS的Holdout Sharpe却为1.1675；这不是同一固定策略前后表现的完整对照，不能据此证明长期反转有效，应警惕样本偶然性和事后挑选。
- **风险提示**：日线WF仅3折、56笔交易，oos_hac_pval为0.2474；小时线同为3折，oos_hac_pval为0.1551。当前证据不支持将策略收益视为已获强统计确认。
- **风险提示**：日线最新策略hold_last_be_bps和小时线整体dev_be_bps均为0.0，低于6bps；仅适合低手续费/极低滑点账户，且低成本不能修复原有负收益。小时ADTM_Rev@ShortOnly静态be_bps为6.03，也接近成本敏感边界。
- **风险提示**：静态高分不等于独立验证：日线ATRBandGrid@ShortOnly仅19笔、BOLL_RSI_Rev@ShortOnly仅6笔；小时ATR_Breakout_Rev@ShortOnly仅35笔。不得用高胜率或高盈亏平衡费率替代样本充分性检验。
- **风险提示**：日线趋势类和小时线回归行为候选均有ShortOnly优势，但这是开发期策略层面的方向证据，不代表永久看空；应独立评估空头策略收益与风险，不能仅凭是否跑赢Buy&Hold作取舍。
- **风险提示**：小时线night_open_gap_share为0.4087，wick_ratio_med为0.56，且corr_doi_next_ret仅为-0.0045；需重视夜盘跳空与影线触发风险，不宜依赖持仓变化作方向过滤。

---

# 丁橡胶主连（KQ.m@SHFE.br）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`日线弱趋势低效率` · `小时线短周期反转型` · `夜盘跳空敏感型` · `量仓方向弱相关` · `开发与Holdout分化型`
- **一句话总结**：日线仅呈现轻微持续性且开发期与Holdout均未形成稳定优势，1h的ADTM_Rev@ShortOnly在Holdout明显优于Buy&Hold但与开发期负绩效冲突，适合低仓位观察而非直接放量实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为134095.28、平均收盘持仓量为44442.35，1h平均成交量为19317.77、平均收盘持仓量为45429.12；两个周期zero_vol_ratio均为0.0，且has_quality_alert均为false，Holdout数据质量均为Clean，未见停盘或零成交异常。日线单周期成交量更充裕，1h每根K线成交量较低且zero_ret_ratio为0.0425，高于日线的0.0089，实盘执行仍需关注小时级流动性与成交冲击。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5587，vr_5为1.0609、vr_20为1.1956，但对应p值分别为0.5694和0.3660，er_20_mean仅为0.2550，runs_z为-0.3095且runs_p为0.7569，表现为长周期存在轻微持续性、但效率偏低且统计确认不足。1h的hurst_dfa为0.5139，vr_5为0.9207、vr_20为0.9328，er_20_mean降至0.2337，acf_1为-0.0542，短周期更接近随机并带有反向依赖；runs_z为4.2298、runs_p为0.0，说明收益序列存在显著非随机交替特征，均值回归和反做类策略的适配度高于日线。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3189，vol_intraday_ann为0.2798，vol_gap_ann为0.1073，overnight_var_ratio为0.1282，wick_ratio_med为0.5680，期间jump_flag_count为14，整体为中高波动但隔夜方差占比较低。1h的vol_yz_ann为0.3263、vol_intraday_ann为0.2819、vol_gap_ann为0.1436，overnight_var_ratio升至0.2061，wick_ratio_med为0.5714，jump_flag_count为27；同时night_cc_var_share为0.3971、night_open_gap_share为0.4777，说明小时线明显受夜盘波动和开盘跳空影响，毛刺与跳变风险高于日线。
- **量仓博弈与投机度**：日线spec_ratio_med为2.6253，1h为0.3104，两周期投机度或仓位结构画像差异明显。日线corr_ret_doi为0.0032、corr_doi_next_ret为0.0601，1h分别为0.0016和0.0107，量仓变化与当期及下一期收益方向的线性关联均较弱，不宜把持仓变化单独作为方向信号。corr_vol_absret日线为0.3702、1h为0.4461，成交量与绝对收益的关联强于与收益方向的关联，量能更适合用于波动过滤和风险状态识别。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=26` ｜ `breakout=36` ｜ `volume_combo=18`
- **优先大类**：breakout, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：不建议当前直接实盘。开发期类别榜单中OutsideBar@LS的Sharpe为1.837、Calmar为4.521，OutsideBar@LongOnly的Sharpe为1.620、Calmar为3.288，SAR@LongOnly的Sharpe为1.212、Calmar为2.416，突破与正多头方向是相对较好的研究候选；但整体WF主策略DMA@LS的OOS Sharpe为-0.9656、Calmar为-0.6363，最新TRIX_Rev@LS的OOS Sharpe为-0.9656，Holdout最后策略Sharpe为-0.8681、Calmar为-0.8187、年化收益为-0.8555%，仅3笔交易，且is_consistent_last_eq_mode为false。hold_mode的Sharpe为0.5359而hold_last为负，显示模式选择不稳定。建议继续模拟跟踪OutsideBar和SAR，不将其作为实盘首选；dev_avg_volume为121764.3。
- **应避开类型**：避开直接提拔DMA@LS、TRIX_Rev@LS以及仅凭开发期排名提拔OutsideBar@LS的做法，当前存在开发期候选表现与实际Holdout不一致及过拟合风险。KDJ@LongOnly虽被列在mean_reversion类别，但其behavior为trend_like，不应按均值回归反做逻辑解释。dev_be_bps和hold_last_be_bps均为0.0，低于6bps，相关结果仅适合低手续费/极低滑点账户。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=68` ｜ `mean_reversion=76` ｜ `breakout=57` ｜ `volume_combo=51`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：1h优先研究ADTM_Rev@ShortOnly（参数(23,8)(def)）。该策略同时为开发期主策略和最新折叠策略，Holdout至2026-10-29共79笔交易，Sharpe为0.9624、Calmar为2.1988、年化收益为0.675%、最大回撤为0.307%、胜率为0.6076，且优于同期Buy&Hold的Sharpe 0.4985和Calmar 0.5361。类别榜单中ATRBandGrid@LongOnly的Sharpe为1.264、ZScore_Revert@LongOnly为1.233，MACD_Rev@LongOnly为1.254，也支持反做与均值回归方向。但开发期OOS Sharpe为-0.6670、Calmar为-0.3715，dev_net_pnl_3bps为-3671.31，证据等级仍为D_No_Edge，因此建议先模拟或小规模观察，不宜直接按Holdout高绩效放量；dev_avg_volume为17838.57。
- **应避开类型**：避免把ADTM_Rev@ShortOnly的Holdout高绩效直接视为长期稳定优势，必须警惕开发期负绩效与Holdout正绩效之间的样本或市场状态差异。Keltner@LS虽有开发期Sharpe 1.352，但尚未获得与当前Holdout主策略相同的验证，不宜仅凭开发期排名提拔。小时线dev_be_bps为0.0，低于6bps，开发期结果仅适合低手续费/极低滑点账户；Holdout的hold_last_be_bps为7.3529，仍需计入夜盘跳空、较高波动和实际成交滑点。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘，已记录日线MACD多空。建议暂不扩展或直接启用日线指标，将日线MACD多空维持观察状态；优先把1h ADTM_Rev@ShortOnly列为待实盘候选，先进行模拟跟踪或小仓位验证，并持续检查其Holdout后的滚动表现、手续费敏感性和夜盘成交质量。只有在开发期负绩效与后续实盘样本不再持续分化后，才考虑替换或提拔正式指标。
- **风险提示**：日线WF主策略DMA@LS的OOS Sharpe为-0.9656、Calmar为-0.6363，Holdout最后策略TRIX_Rev@LS的Sharpe为-0.8681、Calmar为-0.8187、年化收益为-0.8555%，仅3笔交易且模式一致性为false，日线不存在可直接依赖的稳定边际。
- **风险提示**：日线开发期OutsideBar@LS的Sharpe为1.837，但其独立Holdout表现未在输入中单独给出，不能据此替代整体D_No_Edge结论，存在过拟合风险。
- **风险提示**：1h ADTM_Rev@ShortOnly的开发期OOS Sharpe为-0.6670而Holdout Sharpe为0.9624，开发期Calmar为-0.3715而Holdout Calmar为2.1988，正负表现分化明显，Holdout高绩效需要后续滚动样本确认，不能视为已证实的长期优势。
- **风险提示**：日线dev_be_bps和hold_last_be_bps均为0.0，1h dev_be_bps为0.0，均低于6bps，相关开发或最后策略结果仅适合低手续费/极低滑点账户；1h Holdout的hold_last_be_bps为7.3529，仍需验证实际成本后的净表现。
- **风险提示**：1h overnight_var_ratio为0.2061、night_cc_var_share为0.3971、night_open_gap_share为0.4777且jump_flag_count为27，夜盘和开盘跳空对小时策略影响较大，实盘需重点监控隔夜持仓和跳空滑点风险。
- **风险提示**：日线corr_doi_next_ret为0.0601、1h为0.0107，量仓变化对下一期收益方向的预测力弱；不应仅凭持仓变化或成交量放大信号扩大方向仓位。

---

# 上证主连（KQ.m@CFFEX.IH）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`弱持续性震荡` · `反向空头候选占优` · `无夜盘但有隔夜风险` · `影线磨损明显` · `滚动择策尚无优势`
- **一句话总结**：上证主连整体缺乏稳定趋势持续性，小时线反向空头SAR具有静态开发样本与Holdout同向的候选优势，但双周期滚动WF均为D_No_Edge，宜提拔至专项复验与模拟观察，不宜直接进入实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线13128根，平均成交量分别为28345.4和5669.94，平均持仓量分别为38648.28和36573.91；开发期平均成交量分别为27311.31和5465.02，具备持续成交基础，但仅凭均量不能认定大资金容量。日线与小时线零成交占比分别为0.0和0.0003，has_quality_alert均为false，开发与Holdout质量标记均为Clean。两周期均属Standard_Holdout，Valid_OOS_Weak反映样本外策略证据偏弱，并非数据质量警报。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4354，vr_5为0.9401、p值0.3644，vr_20为0.7525、p值0.0558，显示中期弱反持续倾向，但尚不能按常用5%阈值确认VR显著偏离随机游走；er_20_mean为0.2198，runs_z为0.6698、p值0.503，趋势效率偏低且游程证据不显著。小时线hurst_dfa为0.469，vr_5为1.0269、vr_20为0.9976，对应p值0.4187和0.9727，线性持续性接近中性；er_20_mean为0.239，runs_z为3.2311、p值0.0012，提示符号交替较多。两周期hurst_rs虽为0.5568和0.5563，但与DFA结论不完全一致，不宜据此认定强趋势。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.195和0.1928，overnight_var_ratio分别为0.2449和0.2658，隔夜跳空风险不可忽略。小时线明确无夜盘，night_cc_var_share与night_open_gap_share均为0.0，因此不能将隔夜方差解释为夜盘交易贡献。两周期wick_ratio_med分别为0.5505和0.557，影线结构不利于机械追价；arch_lm5_p均为0.0，提示波动聚集。两周期各记录39个跳跃标记，不应将其相加视作独立事件总数。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为0.7395和0.148，需结合不同bar聚合口径理解，不能直接据此推断小时市场更缺乏投机。corr_ret_doi分别为-0.0022和-0.021，corr_doi_next_ret分别为0.0356和0.0125，量仓变化对方向的线性解释力较弱。corr_vol_absret分别为0.1809和0.2883，成交量与波动幅度存在正相关，但不能由此推出成交量具有方向预测能力；量价类策略仍需独立检验。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=40` ｜ `mean_reversion=43` ｜ `breakout=46` ｜ `volume_combo=32`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：仅作为研究观察，优先复验归属breakout库、实际行为为mr_like的OutsideBar_Rev@ShortOnly：静态候选Sharpe为0.395、Calmar为0.238、34笔交易，最新折固定策略Holdout Sharpe为0.756、Calmar为0.8074、14笔交易、盈亏平衡单边费率41.027 bps。该候选的正向结果不能替代整体WF验证：滚动组合OOS Sharpe为-0.4662、HAC p值0.4092、61笔交易。开发主策略ATRBandGrid@LS对应hold_mode Sharpe为0.8316、Calmar为0.9953，可作均值回归对照组，但尚不能据此认定滚动流程有效。DPO虽归入mean_reversion库，输入中的DPO@ShortOnly与DPO@LS均为trend_like，不能将其成绩当作纯回归证据。
- **应避开类型**：暂不部署ATRBandGrid主导的现有滚动择策流程，其开发OOS无正优势，dev_be_bps为0.0，3 bps净收益为-744.56。避免因BOLL_RSI@ShortOnly静态Sharpe为1.082、Calmar为1.022就将其列为实盘首选，其仅7笔交易、胜率1.0，存在明显小样本选择偏差风险。Supertrend@ShortOnly静态Sharpe为0.611但仅10笔交易，缺少独立候选Holdout，不能据此推广为普遍正向趋势适配；也不宜把反向突破的收益归功于正向追突破。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=65` ｜ `mean_reversion=60` ｜ `breakout=40` ｜ `volume_combo=43`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先固定参数复验SAR_Rev@ShortOnly，参数step=0.02,max=0.20(def)。它在策略库归属trend，但实际behavior为mr_like：静态开发候选Sharpe为0.762、Calmar为0.309、198笔交易、盈亏平衡费率9.46 bps；最新折固定策略Holdout Sharpe为1.2041、Calmar为1.1454、89笔交易、胜率0.618、盈亏平衡费率11.9876 bps，候选层面具有方向一致性。第二研究方向为正向VWAP_Revert@ShortOnly，静态Sharpe为0.747、Calmar为0.315、56笔交易、盈亏平衡费率30.23 bps，但输入未提供该候选独立Holdout。整体滚动WF的OOS Sharpe仍为-0.0387、HAC p值0.9395，不能把SAR单候选的成功等同于择策流程成功；反向偏好主要针对SAR，并不要求VWAP_Revert再加_Rev。
- **应避开类型**：避免将开发主策略MACD@LS继续列为首选：其对应hold_mode Sharpe为-1.5706、Calmar为-0.5764、盈亏平衡费率0.0，与最新折SAR反向空头的Holdout表现明显分化，暴露主策略失效及选择不稳风险。避免泛化为所有正向趋势策略均有效，也避免仅凭SAR的Holdout高Sharpe追逐参数。OBV_Rev@LS静态盈亏平衡费率仅3.68 bps，仅适合低手续费/极低滑点账户；SAR_Rev@LS为6.05 bps、OBV_Rev@ShortOnly为6.11 bps，摩擦余量也偏紧，暂不优先于SAR反向空头。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待回测，建议提拔为小时线SAR_Rev@ShortOnly专项复验与模拟跟踪候选，而非直接提拔实盘。冻结已有参数与ShortOnly方向，核验真实手续费、滑点、逐笔成交及分段稳定性，并用后续新增样本验证；VWAP_Revert@ShortOnly作为对照候选补做独立检验。日线OutsideBar_Rev@ShortOnly保留低优先级观察，BOLL_RSI不因7笔全胜而提拔。两周期现有滚动择策流程均不进入实盘；只有候选优势在成本压力与新增样本中继续成立，才考虑小规模试运行。
- **风险提示**：两周期证据等级均为D_No_Edge：日线滚动OOS Sharpe为-0.4662、HAC p值0.4092，小时线为-0.0387、HAC p值0.9395；静态候选排名不能代替滚动样本外有效性。
- **风险提示**：双周期dev_be_bps均为0.0，3 bps开发净收益分别为-744.56和-561.27。按盈亏平衡费率低于6 bps的摩擦约束，仅适合低手续费/极低滑点账户；但零费率边际本身也不代表降低成本即可获得正收益。
- **风险提示**：小时线SAR_Rev@ShortOnly的静态开发Sharpe为0.762、Holdout为1.2041，确有候选层面一致性，但整体开发WF仍为负；不能以单一候选的较高Holdout结果倒推完整流程已经稳健，更不能使用同一Holdout继续反复调参。
- **风险提示**：小时线MACD主策略对应hold_mode Sharpe为-1.5706，而最新折SAR的hold_last Sharpe为1.2041；两周期is_consistent_last_eq_mode均为false，必须区分主策略、最新折固定策略与滚动组合，警惕模型选择不稳定及过拟合风险。
- **风险提示**：日线最新折OutsideBar反向空头Holdout仅14笔交易；BOLL_RSI静态候选仅7笔交易且胜率1.0。即使Sharpe为正，也不足以证明跨阶段稳定性。
- **风险提示**：OBV_Rev@LS静态盈亏平衡费率为3.68 bps，仅适合低手续费/极低滑点账户；小时线SAR反向空头的9.46 bps开发费率空间与11.9876 bps Holdout空间，也不能替代实际成交成本核验。
- **风险提示**：隔夜方差占比日线为0.2449、小时线为0.2658，影线中位占比分别为0.5505和0.557；无夜盘不等于无隔夜风险，反向空头应特别检验跳空和止损滑点。
- **风险提示**：ShortOnly是输入候选中反复出现的有效研究方向，不应仅因单边结构或与Buy&Hold的比较而否定；但其优势不能无检验地外推至LongOnly或LS。

---

# 不锈钢主连（KQ.m@SHFE.ss）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`低效率均值回归倾向` · `反向信号样本占优` · `空头策略相对突出` · `小时线夜盘开盘跳空显著` · `开发期与盲测表现分化`
- **一句话总结**：统计与开发期候选偏向均值回归及反向策略，但日线主策略在 Holdout 大幅回撤、小时线表现依赖策略模式切换，当前宜以小时线低成本验证为主，不宜直接提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为115157.63、平均收盘持仓量80836.97；小时线分别为13169.42和82495.44。两个周期均无质量警报，日线零成交占比为0.0%，小时线为0.0003%，数据质量整体干净。小时线开发期均成交量为12089.13，流动性证据可支持策略评估，但费后优势需谨慎。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4629，vr_5为0.9118、vr_20为0.7881，er_20_mean为0.2182，runs_z为1.4855；长周期方差比低于1且效率比偏低，整体偏均值回归/低效率。小时线hurst_dfa为0.4814，vr_5为1.0056、vr_20为1.0421，er_20_mean为0.2476，但runs_z为4.2166；统计特征并非强趋势，且开发期表现较好的 MACD_Rev、Donchian_Filtered_Rev 等标注为 mr_like，需按实际反向行为理解，而不能仅按指标名称归为趋势策略。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2288、overnight_var_ratio为0.1457、wick_ratio_med为0.5842；小时线vol_yz_ann为0.23、overnight_var_ratio为0.1557、wick_ratio_med为0.5789。小时线夜盘收益方差占比为0.4412，night_open_gap_share为0.7209，显示夜盘开盘跳空对夜盘波动贡献突出；两个周期的arch_lm5_p均为0.0，波动聚集显著，策略需防范跳空与波动状态变化。
- **量仓博弈与投机度**：日线spec_ratio_med为1.3445，corr_ret_doi为-0.0098、corr_doi_next_ret为0.0258、corr_vol_absret为0.1199；小时线spec_ratio_med为0.1227，三项相关性分别为-0.0122、0.0097和0.3129。量仓变化与当期/后续收益的线性相关均较弱，小时线成交量与绝对收益的相关性相对更明显，但不足以单独证明量价策略优势。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / A_Strong_3bps_Liq（开发期评级；Holdout未延续）`）
- **四大类适配分 (0-100)**：`trend=43` ｜ `mean_reversion=71` ｜ `breakout=59` ｜ `volume_combo=54`
- **优先大类**：均值回归与单手区间网格, 突破与波动（优先评估反向版本） ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：开发期 Walk-Forward 以 ATRBandGrid@LS 为主策略，Sharpe为1.4606、Calmar为1.4701、47笔交易，dev_be_bps为42.02；类别候选中 ATRBandGrid@ShortOnly 的Sharpe为1.571，ZScore_Fixed3@ShortOnly为1.131，反向 ATR_Breakout_Rev@LS为1.817。可是主策略 Holdout Sharpe为-0.3129、Calmar为-0.217、年化收益为-0.1098、最大回撤为0.506，且 Buy&Hold Holdout Sharpe为0.2742，因此这些开发期表现只能作为复测候选，不能据此直接提拔。
- **应避开类型**：避免将 ATRBandGrid@LS 作为当前首选或直接实盘：开发期 Sharpe 1.4606，但 Holdout Sharpe -0.3129、最大回撤0.506，开发期优势未能延续，存在明显样本外失效风险；对交易笔数较少的高 Sharpe 候选也应做稳健性复核。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps（开发期评级；Holdout模式不一致）`）
- **四大类适配分 (0-100)**：`trend=70` ｜ `mean_reversion=76` ｜ `breakout=60` ｜ `volume_combo=45`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪（优先检验反向版本） ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：开发期主策略 ATRBandGrid@ShortOnly 的 OOS Sharpe为1.3198、Calmar为2.0537、194笔交易，dev_be_bps为6.85；类别候选中 MACD_Rev@LS 的Sharpe为1.296、盈亏平衡单边费率4.79 bps，Donchian_Filtered_Rev@LS的Sharpe为0.944、盈亏平衡单边费率4.33 bps。Holdout的 hold_mode Sharpe为0.8059、Calmar为0.8716，但 hold_last Sharpe仅0.083，且 is_consistent_last_eq_mode 为false；因此可优先复测空头均值回归与反向信号，不应把开发期主策略表现视为已验证优势。盈亏平衡费率低于6 bps的候选仅适合低手续费/极低滑点账户。
- **应避开类型**：避免不加区分地采用正向趋势突破或量价共振作为首选；对应类别开发期 Top20 数量较少（breakout为2、volume_combo为2），且量仓收益相关较弱。对 MACD_Rev@LS、Donchian_Filtered_Rev@LS 等盈亏平衡费率低于6 bps的候选，若账户成本或滑点较高应避开；Holdout模式与最近策略表现不一致，也须防止只依据较好的 hold_mode 指标过度乐观。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议先围绕小时线开展独立复测与成本敏感性分析，重点考察 ATRBandGrid@ShortOnly、MACD_Rev及 Donchian_Filtered_Rev 的空头/反向版本；确认 Holdout 模式差异和跳空风险后再讨论提拔。日线 ATRBandGrid@LS 的 Holdout 明显转负，不宜直接纳入实盘候选。
- **风险提示**：日线主策略 ATRBandGrid@LS 的开发期 OOS Sharpe为1.4606，但 Holdout Sharpe为-0.3129、年化收益为-0.1098、最大回撤为0.506，开发期到盲测表现显著分化。
- **风险提示**：小时线 hold_mode Sharpe为0.8059，而 hold_last Sharpe为0.083；is_consistent_last_eq_mode 为false，Holdout结论对策略模式选择敏感。
- **风险提示**：小时线候选 MACD_Rev@LS 与 Donchian_Filtered_Rev@LS 的盈亏平衡单边费率分别为4.79和4.33 bps，均低于6 bps，仅适合低手续费/极低滑点账户。
- **风险提示**：小时线 night_open_gap_share为0.7209、night_cc_var_share为0.4412，夜盘开盘跳空贡献突出；需评估隔夜持仓与开盘执行风险。
- **风险提示**：日线 ATR_Breakout_Rev@LS 虽开发期 Sharpe为1.817，但仅9笔交易且盈亏平衡单边费率为309.68 bps，结果可能受少量交易影响，不应仅凭高 Sharpe 提拔。

---

# 丙烯主连（KQ.m@CZCE.PL）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线中期持续性偏强` · `小时线弱趋势与交替并存` · `夜盘开盘跳空敏感型` · `量价冲击强于持仓预测` · `短历史无盲测型`
- **一句话总结**：丙烯日线呈现一定中期趋势持续性且样本期偏多，小时线更偏弱趋势与交替波动，开发期趋势及反向趋势候选较强但两周期均仅有探索样本、尚无独立Holdout，不宜直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为29905.06、平均收盘持仓量为14682.83，小时线平均成交量为4312.15、平均收盘持仓量为14774.19；两周期zero_vol_ratio均为0，未见零成交异常，has_quality_alert均为false。日线zero_ret_ratio为0.0098、小时线为0.0211，存在少量不变价时段但未触发质量警报。整体统计可交易性尚可，但data_tier均为ShortHistory_Exploratory，且缺少盘口滑点与独立Holdout验证，暂不能据此确认实盘流动性。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.6608、vr_5为1.0439、vr_20为1.5213，er_20_mean为0.2844，runs_z为-1.0781且runs_p为0.281，说明中期存在趋势持续倾向，但短周期持续性不强且runs检验并不显著。小时线hurst_dfa为0.5063、vr_5为0.9402、vr_20为0.9442，er_20_mean为0.2647，runs_z为2.0227且runs_p为0.0431，表现为接近随机的弱持续、低效率交替和一定均值回摆特征。开发期候选却显示日线trend与mean_reversion均较集中，小时线trend类占top20的11个、breakout类占4个；因此小时线的DPO、CCI_Rev等不能仅按经典均值回归理解，输入行为标注中多为trend_like。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3583、vol_intraday_ann为0.31、vol_gap_ann为0.1734、overnight_var_ratio为0.2383、natr_14_med为0.0249、wick_ratio_med为0.5527，并有11个jump_flag；小时线vol_yz_ann为0.3429、vol_intraday_ann为0.2862、vol_gap_ann为0.1888、overnight_var_ratio为0.3033、natr_14_med为0.0076、wick_ratio_med为0.5429，并有18个jump_flag。小时线night_cc_var_share为0.3434、night_open_gap_share为0.8125，说明夜盘开盘跳空对小时线结构尤其重要；同时小时线ret_skew为-1.4008、tail_kurt_winsor为4.4813，尾部与下行冲击风险明显高于日线的ret_skew为-0.2007和tail_kurt_winsor为1.996。
- **量仓博弈与投机度**：日线spec_ratio_med为1.6315，corr_ret_doi为-0.1523，corr_doi_next_ret为0.0386，corr_vol_absret为0.2414；小时线spec_ratio_med为0.164，corr_ret_doi为-0.0549，corr_doi_next_ret为-0.016，corr_vol_absret为0.329。两周期持仓变化对下一期收益的线性预测关系都较弱，日线当期收益与持仓变化呈轻微负相关，小时线接近于零；成交量与绝对收益的相关性在小时线更高，说明量能更可能反映波动放大而非稳定的方向预测。日、小时的投机度指标差异较大，不能直接用同一套量仓解释框架处理。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert（仅有开发期探索样本，尚缺独立 Holdout 检验）`）
- **四大类适配分 (0-100)**：`trend=74` ｜ `mean_reversion=70` ｜ `breakout=48` ｜ `volume_combo=45`
- **优先大类**：trend（趋势跟踪）, mean_reversion（均值回归与单手区间网格） ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：先以SAR@LS作为开发期WF基线进行模拟跟踪，其oos Sharpe为1.4376、oos Calmar为4.1165、oos最大回撤为0.22%、oos交易8笔、胜率0.5、dev_be_bps为109.14、dev_net_pnl_3bps为1471.41；同时复核DMA_Rev@LongOnly、TRIX_Rev@LongOnly和MACD_Rev@LongOnly，但这些静态候选的Sharpe分别为4.795、4.230和4.052，交易次数仅4、3和4笔，不能直接提拔。日线Buy_and_Hold的WF OOS Sharpe为3.416、Calmar为9.513、total_pnl为3571.0，说明应保留正向多头结构对照，不应仅因SAR未跑赢Buy_and_Hold而否定LS或LongOnly方向。
- **应避开类型**：暂不优先提拔Donchian_Filtered、OBV等top20占比较低的突破或量价组合，也应避开仅凭极少交易产生高Sharpe的DMA_Rev、TRIX_Rev、MACD_Rev单一配置；日线只有1个WF折、8笔primary OOS交易且无Holdout，任何静态高分策略均需先做追加滚动回测与模拟跟踪。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert（仅有开发期探索样本，尚缺独立 Holdout 检验）`）
- **四大类适配分 (0-100)**：`trend=78` ｜ `mean_reversion=50` ｜ `breakout=68` ｜ `volume_combo=56`
- **优先大类**：trend（趋势跟踪）, breakout（突破与波动） ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：以最新折SAR@LS作为当前WF基线，优先复核MA_Cross@LS、HCL@LS及DPO@LS的趋势型行为；其中MA_Cross@LS的开发期Sharpe为4.557、Calmar为9.685、交易54笔，HCL@LS的Sharpe为4.677、Calmar为10.945、交易22笔，DPO@LS虽归入mean_reversion类别但行为标注为trend_like，Sharpe为4.816、交易18笔。primary DMA_Rev@LongOnly可作为反向对照而非直接首选。primary OOS Sharpe为0.799、Calmar为1.7945、最大回撤为0.23%、交易32笔、胜率0.5312、dev_be_bps为14.24、dev_net_pnl_3bps为618.86，显示小时线可交易性弱于静态开发分数，必须纳入夜盘跳空和滑点压力测试。
- **应避开类型**：避免把DPO、CCI_Rev等仅因类别名称归入均值回归后直接按反转策略实盘，输入行为标注均为trend_like；同时避免直接采用开发期高Sharpe的MA_Cross、HCL、DPO或OutsideBar_Rev，因截至2026-10-29仍无独立Holdout，且小时线night_open_gap_share为0.8125、ret_skew为-1.4008、tail_kurt_winsor为4.4813，夜盘跳空和尾部冲击可能造成开发期表现失真。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测且recorded_strategies为空，不进行实盘扩指标或直接替换。两周期均为ShortHistory_Exploratory，仅有开发期探索样本，尚缺独立Holdout检验；建议先对1day的SAR@LS、DMA_Rev@LongOnly以及1h的SAR@LS、MA_Cross@LS、HCL@LS进行追加滚动回测、手续费滑点敏感性分析和模拟跟踪，待获得独立Holdout后再决定提拔或淘汰。
- **风险提示**：日线仅有1个WF折，primary OOS交易8笔、oos_hac_pval为0.3346；小时线仅有2个WF折，primary OOS交易32笔、oos_hac_pval为0.6151，统计证据不足以支持直接实盘。
- **风险提示**：截至2026-10-29，1day和1h的holdout_to_2026-10-29均为null，evidence_grade均为U_Short_or_Alert；日线DMA_Rev、TRIX_Rev、MACD_Rev的开发期交易次数仅4、3、4笔，小时线DPO、HCL、MA_Cross等高Sharpe结果也都没有独立盲测确认，存在过拟合风险。
- **风险提示**：WF OOS中Buy_and_Hold表现高于primary策略：日线Buy_and_Hold Sharpe为3.416、Calmar为9.513，而SAR@LS Sharpe为1.4376、Calmar为4.1165；小时线Buy_and_Hold Sharpe为2.005、Calmar为3.667，而primary OOS Sharpe为0.799、Calmar为1.7945。该结果提示样本期存在正向方向暴露，应保留多头或LS对照，但不能据此直接否定所有方向策略。
- **风险提示**：小时线night_open_gap_share为0.8125、night_cc_var_share为0.3434，且ret_skew为-1.4008、tail_kurt_winsor为4.4813、jump_flag_count为18，夜盘开盘跳空与负向尾部风险可能显著影响实际成交和止损执行。
- **风险提示**：日线dev_be_bps为109.14、小时线dev_be_bps为14.24，均未低于6 bps，因此未触发仅适合低手续费或极低滑点账户的硬性警示；但小时线盈亏平衡单边费率明显低于日线，仍需重点验证手续费、滑点和夜盘跳空对净收益的侵蚀。
- **风险提示**：日线corr_doi_next_ret为0.0386、小时线为-0.016，持仓变化对下一期收益的方向预测较弱；而corr_vol_absret在日线为0.2414、小时线为0.329，量能更偏向波动放大信号，不能单独作为稳定方向入场依据。

---

# 中证主连（KQ.m@CFFEX.IC）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线弱回归与低效率型` · `小时线近随机噪声型` · `负偏度与波动聚集型` · `开发期空头候选但实证未稳` · `开发期优势与Holdout失效型`
- **一句话总结**：日线统计略偏弱回归、小时线接近随机且开发期趋势策略曾有优势，但日线与小时线候选在截至2026-10-29的Holdout均转负，当前不宜提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量51435.88、平均收盘持仓量77420.32，zero_vol_ratio为0.0、zero_ret_ratio为0.0008且has_quality_alert为false；小时线平均成交量10288.75、平均收盘持仓量73815.03，zero_vol_ratio为0.0003、zero_ret_ratio为0.0037且has_quality_alert为false。两周期均无停盘或零成交质量告警，日线成交切片更充裕，小时线成交量明显较低，实际交易需重点控制滑点。
- **趋势持续性 vs 均值回归**：日线hurst_rs为0.5591但hurst_dfa仅0.4376，vr_5为0.9649、vr_20为0.8448，er_10_mean为0.3191、er_20_mean为0.2245，acf_1为-0.0196，整体更接近低效率、弱反转而非稳定趋势；runs_z为3.6696、runs_p为0.0002，说明收益序列显著偏离随机游走，但不能单独证明趋势持续。小时线hurst_rs为0.5514、hurst_dfa为0.4677，vr_5为1.0286、vr_20为1.0072，er_10_mean为0.3291、er_20_mean为0.2390，acf_1为-0.0123，统计上更接近随机噪声；runs_z为4.1186、runs_p为0.0同样显示非随机结构，但开发期趋势策略优势未能在Holdout延续。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2378、vol_intraday_ann为0.2176、vol_gap_ann为0.1121、overnight_var_ratio为0.2099，jump_flag_count为65，wick_ratio_med为0.541，呈现中高波动、一定跳空贡献和较明显上下影线结构；ret_skew为-0.5708，存在负偏度。小时线vol_yz_ann为0.2330、vol_intraday_ann为0.2102、vol_gap_ann为0.1127、overnight_var_ratio为0.2233，jump_flag_count为65，wick_ratio_med为0.5324，波动水平与日线接近且同样存在毛刺和负偏度。小时线has_night_session为false，night_cc_var_share与night_open_gap_share均为0.0，因此不能将小时线波动解释为夜盘交易贡献。
- **量仓博弈与投机度**：日线spec_ratio_med为0.6398，corr_ret_doi为-0.0917、corr_doi_next_ret为0.0704、corr_vol_absret为0.1389，投机度与量仓博弈更明显，持仓变化与当期收益略呈反向关系、对下一期收益仅有弱正相关。小时线spec_ratio_med仅为0.1332，corr_ret_doi为-0.0745、corr_doi_next_ret为0.0154、corr_vol_absret为0.2323，量仓对方向预测作用很弱，但成交量与绝对收益的联动强于日线，更偏向波动确认而非方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak；Holdout失效）`）
- **四大类适配分 (0-100)**：`trend=44` ｜ `mean_reversion=47` ｜ `breakout=39` ｜ `volume_combo=24`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅作为研究候选，优先复核CCI_Rev@LS、DKX@LS和HCL@LS。开发期静态表现中CCI_Rev@LS的Sharpe为0.791、Calmar为0.872，DKX@LS的Sharpe为0.69，HCL@LS的Sharpe为0.718；但开发期主策略BollingerGrid@ShortOnly的OOS Sharpe为-0.4718、Calmar为-0.2198，最新折叠WR@ShortOnly在Holdout的Sharpe为-0.8256、Calmar为-0.4277，因此不能据此直接确定反做或ShortOnly方向，当前应维持观望并重新回测。
- **应避开类型**：避开将BollingerGrid@ShortOnly、WR@ShortOnly或CCI_Rev@LS直接提拔为实盘首选。前两者分别是开发期主策略和最新折叠策略，但Holdout表现明显为负；CCI_Rev@LS虽然开发期Sharpe为0.791，但其behavior为trend_like，且没有对应的独立Holdout优势证据，存在选择偏差和过拟合风险。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost（Valid_OOS_Positive但Holdout失效）`）
- **四大类适配分 (0-100)**：`trend=50` ｜ `mean_reversion=33` ｜ `breakout=46` ｜ `volume_combo=29`
- **优先大类**：趋势跟踪, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若仅按开发期候选排序，优先研究MACD@LS与ATR_Breakout@LS，二者均为正向trend_like策略：MACD@LS开发期Sharpe为0.971、Calmar为0.972，ATR_Breakout@LS开发期Sharpe为1.235、Calmar为1.477；但WF主策略MACD@LS的OOS Sharpe仅为0.2801，Holdout Sharpe为-0.5776、Calmar为-0.2763、最大回撤为0.7816，故当前只能作为待回测候选，不能作为实盘推荐。
- **应避开类型**：避开直接提拔MACD@LS、MA_Cross@LS及ATR_Breakout@LS。MACD@LS开发期表现为正但Holdout转负，MA_Cross@LS开发期Sharpe为0.879但缺少Holdout验证，ATR_Breakout@LS虽开发期Sharpe为1.235却同样未获得Holdout确认；小时线平均成交量仅10288.75，频繁交易对滑点和手续费更敏感。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测且recorded_strategies为空，不应扩展为已实盘或直接替换指标。日线与小时线均应按待回测流程保留候选：日线复核CCI_Rev、DKX、HCL及ShortOnly稳健性，小时线复核MACD与ATR_Breakout的参数稳定性、交易成本和跨区间表现；在新的滚动样本或成本压力测试未证明Holdout改善前，建议仅模拟跟踪，并将现有开发期优胜策略作为待淘汰或待复核对象。
- **风险提示**：日线开发期主策略BollingerGrid@ShortOnly的OOS Sharpe为-0.4718、Calmar为-0.2198、OOS年化收益为-0.0009；最新折叠WR@ShortOnly在Holdout的Sharpe为-0.8256、Calmar为-0.4277、年化收益为-0.2126、最大回撤为0.497，开发期和Holdout均未形成可靠优势。
- **风险提示**：小时线MACD@LS开发期OOS Sharpe为0.2801、OOS Calmar为0.1808，但Holdout Sharpe降至-0.5776、Calmar降至-0.2763、年化收益为-0.216、最大回撤为0.7816，属于典型开发期有效而Holdout失效的过拟合或状态切换风险。
- **风险提示**：Holdout中日线Buy_and_Hold的Sharpe为0.0892、Calmar为0.072，小时线Buy_and_Hold的Sharpe为0.0901、Calmar为0.068，而对应策略的hold_last与hold_mode指标均为负，当前没有证据显示候选策略在Holdout中优于简单持有基准。
- **风险提示**：日线dev_be_bps与hold_last_be_bps均为0.0，小时线dev_be_bps为4.35、hold_last_be_bps为0.0，均低于6 bps阈值；这些报告值仅适合低手续费、极低滑点账户，不能据此假设普通交易成本下仍具备正收益。
- **风险提示**：小时线开发期ATR_Breakout@LS的be_bps为97.96、MACD@LS为10.44，虽然表面上比低盈亏平衡阈值候选更耐摩擦，但二者均缺少正向Holdout验证，不能仅凭开发期高Sharpe提拔。
- **风险提示**：日线ret_skew为-0.5708、小时线ret_skew为-0.3008，两个周期arch_lm5_p均为0.0，且均有65次jump_flag，说明负尾部和波动聚集风险不能通过单一方向策略或静态参数简单消除。
- **风险提示**：小时线zero_ret_ratio为0.0037、平均成交量为10288.75，虽未触发质量告警，但相较日线平均成交量51435.88更容易受到成交切片、滑点和信号频繁切换影响。

---

# 低硫燃料油主连（KQ.m@INE.lu）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`中低效率反转倾向` · `小时线夜盘跳空显著` · `收益分布左偏且波动聚集` · `日线开发与盲测严重背离` · `量仓相关性偏弱`
- **一句话总结**：统计画像与开发期候选整体偏均值回归，但日线主策略在 Holdout 明显失效，小时线虽保持小幅正收益仍弱于同期买入持有，宜优先审慎观察小时线反转类而非扩展日线实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 90926.52、平均收盘持仓量 68326.37，小时线均成交量 13096.41、平均收盘持仓量 69225.21；两周期 zero_vol_ratio 分别为 0.0 和 0.0002，has_quality_alert 均为 false，Holdout 数据质量均为 Clean，未见输入标记的停盘或零成交质量警报。日线开发期均成交量为 88477.58，小时线为 12740.37；整体具备回测流动性基础，但实际可交易性仍需结合账户手续费与滑点验证。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa 为 0.4677，vr_5/vr_20 为 0.9088/0.8714，er_20_mean 为 0.2095，runs_z 为 0.6488；小时线 hurst_dfa 为 0.4606，vr_5/vr_20 为 0.9284/0.8456，er_20_mean 为 0.256，runs_z 为 2.54。两周期 DFA Hurst 均低于 0.5、VR 均低于 1，整体呈反持续/回归倾向；小时线 runs_z=2.54 且 runs_p=0.0111，显示运行序列结构显著，不能仅凭单项指标认定稳定回归。开发期分类榜中多个 Rev 策略标记为 mr_like，支持反转方向作为候选，但日线 Holdout 已对开发期优势形成明显反证。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann 为 0.3922，vol_intraday_ann 为 0.3244，vol_gap_ann 为 0.2137，overnight_var_ratio 为 0.3025，wick_ratio_med 为 0.5306，jump_flag_count 为 21；小时线对应 vol_yz_ann 为 0.4092，vol_intraday_ann 为 0.2673，vol_gap_ann 为 0.2919，overnight_var_ratio 为 0.544，night_cc_var_share 为 0.4302，night_open_gap_share 为 0.4207，wick_ratio_med 为 0.5581，jump_flag_count 为 200。小时线隔夜方差与夜盘开盘跳空贡献突出，且两周期 arch_lm5_p 均为 0.0，波动聚集明显；应防范跳空和影线造成的反转信号失真。
- **量仓博弈与投机度**：日线 spec_ratio_med 为 1.34，小时线为 0.158；corr_ret_doi 分别为 -0.0384 和 -0.0405，corr_doi_next_ret 分别为 -0.0044 和 -0.0063，均显示价格收益与持仓变动及持仓变动对下一期收益的线性关联较弱。corr_vol_absret 日线为 0.1126、小时线为 0.4105，小时线成交量与绝对收益的联动更明显，可作为波动确认信息，但不宜将量仓关系视作可靠方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / A_Strong_3bps_Liq（开发期评级；Holdout 实测失效）`）
- **四大类适配分 (0-100)**：`trend=27` ｜ `mean_reversion=34` ｜ `breakout=29` ｜ `volume_combo=22`
- **优先大类**：均值回归, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：统计特征与开发期榜单偏反转：开发期 HULLMA_Rev@LS 为主策略，OOS Sharpe 1.4286、Calmar 1.7794、盈亏平衡单边费率 62.24 bps；静态候选中 HCL_Rev@LS Sharpe 2.101、HULLMA_Rev@LS Sharpe 2.036，且买入持有开发期 OOS Sharpe 为 -0.665。但 Holdout 中主策略 Sharpe -1.4689、Calmar -0.9408、年化收益 -0.7266、最大回撤 0.7724，且与开发期最后策略/模式不一致；当前不宜据开发期结果继续实盘扩展，先观察并重新做独立验证。
- **应避开类型**：避免将 HULLMA_Rev@LS、HCL_Rev@LS 或反空头类策略直接作为日线实盘首选：这些开发期表现较强的反转候选未能阻止主策略 Holdout 大幅亏损。台账现有反OUTSIDEBAR空头、反SAR+EMA120空头也应优先复核并限制扩仓；Holdout 盈亏平衡 bps 为 0.0，不应解读为策略具备低摩擦优势。

### 小时线 `1h`（`Standard_Holdout / A_Strong_3bps_Liq（开发期评级；Holdout 正收益但弱于买入持有）`）
- **四大类适配分 (0-100)**：`trend=59` ｜ `mean_reversion=72` ｜ `breakout=49` ｜ `volume_combo=55`
- **优先大类**：均值回归, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先以均值回归候选做小规模验证，而非把单一开发期冠军直接视作实盘优势：WF 主策略 BOLL@LS 的 OOS Sharpe 为 1.0713、Calmar 为 1.2001、交易 101 笔；Holdout 主策略 Sharpe 0.3734、Calmar 0.457、年化收益 0.162%、34 笔、胜率 0.6765，盈亏平衡单边费率 25.2236 bps，但同期买入持有 Sharpe/Calmar 为 1.147/1.3003。静态均值回归候选 PercentStepGrid@LS Sharpe 1.857、盈亏平衡 22.68 bps，ADTM@LS Sharpe 1.631、盈亏平衡 7.43 bps；趋势类 Supertrend_Rev@LS Sharpe 1.51、盈亏平衡 28.97 bps。建议对这些候选继续做盲测与摩擦压力测试，台账现有反超级趋势空头不宜仅凭开发期候选榜加码。
- **应避开类型**：避免将开发期 Sharpe 排名直接等同于 Holdout 优势，也避免无过滤的纯突破策略作为优先方向：突破类虽有 Turtle_Rev、Donchian_Filtered_Rev 进入榜单，但整体数量少于均值回归类，且小时线夜盘开盘跳空占比 0.4207。ADTM@LS 盈亏平衡 7.43 bps，虽未低于 6 bps 强制提示线，但对手续费和滑点仍较敏感；需按真实成交成本复核。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为已实盘：日线反OUTSIDEBAR空头、反SAR+EMA120空头应因 Holdout 严重转负而优先暂停扩展并复核；小时线反超级趋势空头可保留为小规模观察对象，但其实测 Holdout 虽为正收益，Sharpe 0.3734、Calmar 0.457，仍弱于买入持有，不宜提拔为核心策略。新指标优先在小时线均值回归及反转趋势类开展模拟跟踪和摩擦压力测试，确认稳健后再考虑实盘扩指标。
- **风险提示**：日线开发期 OOS Sharpe 1.4286、Calmar 1.7794 与 Holdout Sharpe -1.4689、Calmar -0.9408、年化收益 -0.7266 明显背离，且 Holdout 最大回撤 0.7724；开发期有效性不能外推为当前可交易优势。
- **风险提示**：小时线 Holdout Sharpe 0.3734、Calmar 0.457，低于同期买入持有的 1.147 和 1.3003；Holdout 正收益不足以证明策略具备相对优势。
- **风险提示**：小时线 overnight_var_ratio 为 0.544、night_open_gap_share 为 0.4207、night_cc_var_share 为 0.4302，隔夜与夜盘跳空风险突出；小时线 jump_flag_count 为 200，需重点压力测试跳空成交与止损滑点。
- **风险提示**：小时线 ADTM@LS 开发期盈亏平衡单边费率为 7.43 bps，距离 6 bps 提示线不远，真实费率、滑点和成交质量可能显著侵蚀优势；PercentStepGrid@LS 对应为 22.68 bps。
- **风险提示**：两周期 corr_doi_next_ret 均接近零（日线 -0.0044、小时线 -0.0063），不宜将持仓变化作为可靠的下一期方向预测依据。

---

# 债三十主连（KQ.m@CFFEX.TL）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1h`
- **性格标签**：`低波动国债型` · `日线持续性证据偏弱` · `小时线趋势候选较多` · `量仓相关性弱` · `开发期与盲测表现不一致`
- **一句话总结**：数据质量干净且日内流动性有基础，但两个周期开发期均为 D_No_Edge；小时线 Holdout 有一定改善而与开发期主策略不一致，宜继续验证、暂不直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 69484.73、均持仓量 92258.21；小时线均成交量 11587.59、均持仓量 92554.92。两个周期 zero_vol_ratio 均为 0、has_quality_alert 均为 false，Holdout dq 均为 Clean，未见输入所示零成交或质量告警；小时线成交量明显低于日线统计口径，实盘可交易性仍需结合成本检验。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa=0.4715，vr_5=1.0329、vr_20=1.0139，er_20_mean=0.2522，runs_z=0.936；小时线 hurst_dfa=0.5108，vr_5=0.9874、vr_20=1.089，er_20_mean=0.2697，runs_z=0.463。VR 与 runs 检验未呈现强显著持续或反转证据；小时线长窗口 VR 略高于 1，且开发期趋势类候选较多，可优先观察趋势类，但不足以认定存在稳定趋势优势。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann=0.0616、vol_intraday_ann=0.0518、vol_gap_ann=0.0336、overnight_var_ratio=0.2964、wick_ratio_med=0.5106；小时线 vol_yz_ann=0.0616、vol_intraday_ann=0.0499、vol_gap_ann=0.0341、overnight_var_ratio=0.3179、wick_ratio_med=0.5333。波动水平整体不高，但影线占比约为一半；小时线标注无夜盘，night_cc_var_share 与 night_open_gap_share 均为 0，不能据此解释为夜盘跳空主导。
- **量仓博弈与投机度**：日线 spec_ratio_med=0.717，corr_ret_doi=0.038、corr_doi_next_ret=-0.0191、corr_vol_absret=0.2223；小时线 spec_ratio_med=0.1162，corr_ret_doi=0.0086、corr_doi_next_ret=-0.0119、corr_vol_absret=0.3604。收益与持仓变化的同期及下一期相关性均接近零，量仓方向信号较弱；小时线成交量与绝对收益相关性高于日线，但尚不能单凭该相关性证明量价组合策略有效。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=40` ｜ `mean_reversion=38` ｜ `breakout=30` ｜ `volume_combo=18`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂不将策略作为实盘首选。开发期 TRIX@ShortOnly、TRIX@LS 的 Sharpe 分别为 1.463、1.433，但属于候选排序表现；整体 OOS Sharpe=-0.5316、evidence_grade=D_No_Edge。主策略 DMA_Rev@LongOnly 在 Holdout Sharpe=-1.2217，且与末折 PercentStepGrid@LS 不一致。Holdout mode Sharpe=2.4941、Calmar=6.6969，但 hold_mode_be_bps=30.7229，且不能替代末策略盲测结果，建议重新做稳健性与成本验证。
- **应避开类型**：避免依据开发期高排名直接采用 TRIX 或反向均线策略；日线整体 OOS 为负，主策略 Holdout 也为负。谨慎对待 PercentStepGrid@LS，其为末折策略但 Holdout 表现不佳；Holdout mode 的高收益表现与末策略不一致，存在选模或样本偶然性风险。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=53` ｜ `mean_reversion=34` ｜ `breakout=42` ｜ `volume_combo=50`
- **优先大类**：trend, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先作为后续回测方向，而非直接实盘提拔：开发期趋势类在 top20 中有 10 个，TRIX@ShortOnly Sharpe=1.779、AROON@ShortOnly Sharpe=1.625；量价共振类 RSI_ADX@ShortOnly Sharpe=2.008、Calmar=4.153。但整体开发 OOS Sharpe=-0.1089、evidence_grade=D_No_Edge，主策略 KDJ@LongOnly 与末折 MACD@LS 均未在 Holdout 得到一致验证。Holdout 末策略 Sharpe=0.4145，而 mode Sharpe=1.5218；两者与 Buy&Hold Sharpe=1.9985 相比均不占优，需独立复验。末策略 hold_last_be_bps=0.7848、mode hold_mode_be_bps=1.9243，均低于 6 bps，仅适合低手续费/极低滑点账户。
- **应避开类型**：暂避将 RSI_ADX@ShortOnly 或 TRIX@ShortOnly 的开发期高 Sharpe 直接视为稳定优势；开发期整体 OOS 为负且 Holdout 模式与末策略不一致。KDJ@LongOnly、MACD@LS 也缺少开发与 Holdout 的一致性支持。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议维持待回测，不提拔为实盘指标。优先针对小时线趋势与量价共振候选做滚动复验、费用压力测试和方向稳定性检验；日线因整体 OOS 与主策略 Holdout 均为负，暂列观察。当前数据质量干净，但开发期两周期均为 D_No_Edge，且 Holdout 与开发期策略选择不一致，先模拟跟踪并补充验证。
- **风险提示**：日线 OOS Sharpe=-0.5316、Calmar=-0.4799，主策略 DMA_Rev@LongOnly 的 Holdout Sharpe=-1.2217、Calmar=-1.0033；开发期与 Holdout 均未形成稳定正向证据。
- **风险提示**：小时线开发期 OOS Sharpe=-0.1089、evidence_grade=D_No_Edge；Holdout 末策略 Sharpe=0.4145、mode Sharpe=1.5218，但 is_consistent_last_eq_mode=false，结果对策略选择敏感。
- **风险提示**：小时线 hold_last_be_bps=0.7848、hold_mode_be_bps=1.9243，均低于 6 bps，仅适合低手续费/极低滑点账户；开发期 dev_be_bps=0.0 也不能作为成本承受能力充足的证据。
- **风险提示**：日线 Holdout mode 的 Sharpe=2.4941、Calmar=6.6969，但 hold_mode_be_bps=30.7229，且与负向末策略结果差异显著，不能仅凭 mode 结果认定可交易优势。
- **风险提示**：开发期候选策略交易数有限，例如日线 TRIX@ShortOnly 为 7 笔；候选高 Sharpe 可能受样本数量与筛选影响，须避免把静态候选排名等同于稳健实证结论。

---

# 债二主连（KQ.m@CFFEX.TS）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`低波动债券型` · `日线弱持续兼轻微均值回归` · `小时线反持久性更明显` · `小时线负偏度尾部风险` · `量仓联动偏弱`
- **一句话总结**：债二主连整体波动低、量仓相关性弱，日线均值回归类相对占优但实证边际弱，小时线静态反转表现较好却与Walk-Forward主策略严重不一致，当前更适合低费率条件下模拟跟踪而非直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1986根，平均成交量22369.86、平均持仓量41838.32，zero_vol_ratio为0.0且无质量告警，基础流动性与数据连续性较好；但V3.1为Valid_OOS_Weak、证据等级D_No_Edge。小时线11913根，平均成交量3729.25、平均持仓量41948.85，zero_vol_ratio为0.0124、zero_ret_ratio为0.1248，存在一定不活跃小时或价格不动时段，但holdout数据为Clean且无质量告警，小时线实际可交易性弱于日线。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.52，vr_5为0.8971且p值0.2298，vr_20为0.9535且p值0.7761，er_20_mean为0.2185，runs_z为1.9026、p值0.0571，整体仅表现为弱持续与轻微反持久性混合，尚不足以支持稳定趋势；dev20_adf_p为0.0，结合VR低于1，均值回归特征略占优。小时线hurst_dfa为0.4859，vr_5为0.9484且p值0.0361，vr_20为0.8614且p值0.052，er_20_mean为0.2504，acf_1为-0.0343，显示短周期反持久性与回归特征更明显；runs_z为4.7064、p值为0.0，说明收益运行结构显著，但并未转化为稳定的Walk-Forward策略优势。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.0107，vol_intraday_ann为0.0081，vol_gap_ann为0.0065，overnight_var_ratio为0.3889，natr_14_med为0.0007，wick_ratio_med为0.5424，整体是低波动、约四成方差来自隔夜或跨时段变动且存在一定上下影线的结构；ret_skew为-0.8173、tail_kurt_winsor为1.5702，负尾部风险高于对称情形。小时线vol_yz_ann同为0.0107，natr_14_med降至0.0002，wick_ratio_med为0.5，overnight_var_ratio为0.3916；该周期has_night_session为false、night_cc_var_share和night_open_gap_share均为0.0，不能归因于夜盘跳空。小时线ret_skew为-2.0925、tail_kurt_winsor为2.6711，负偏度和尾部风险显著强于日线；两个周期jump_flag_count均为0。
- **量仓博弈与投机度**：日线spec_ratio_med为0.4801，corr_ret_doi为0.0005，corr_doi_next_ret为-0.0139，corr_vol_absret为-0.056，收益、持仓变化及成交量与绝对收益之间的线性联动均较弱。小时线spec_ratio_med为0.072，corr_ret_doi为-0.0063，corr_doi_next_ret为-0.0104，corr_vol_absret为0.0449，同样缺乏有效的持仓领先收益关系，仅成交量与绝对收益呈很弱正相关。整体不适合依赖单一量仓信号做强方向判断。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / Valid_OOS_Weak / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=49` ｜ `mean_reversion=57` ｜ `breakout=39` ｜ `volume_combo=18`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先将ADTM_Rev作为日线模拟候选，方向以LS为主并保留LongOnly对照：开发期ADTM_Rev@LS的Sharpe为1.263、Calmar为1.416、136笔交易，ADTM_Rev@LongOnly的Sharpe为1.155、Calmar为1.387；但滚动OOS主结果Sharpe仅0.0612、Calmar为0.0497、HAC p值为0.9115，且3bps下开发期净损益为-4.24。Holdout中最近策略ADTM_Rev@LongOnly的Sharpe为0.5125、Calmar为0.732，模式结果Sharpe为0.4264，均低于Buy&Hold的Sharpe 0.7784，因此只能作为低费率条件下的观察候选，不能视为已验证优势。
- **应避开类型**：避免将volume_combo作为优先方向，该类别Top20数量为0；同时谨慎使用低频突破策略，OutsideBar@LongOnly虽有Sharpe 1.133、Calmar 1.33，但仅12笔交易，且盈亏平衡单边费率为6.73bps，样本稀疏且抗摩擦性不足。趋势类中多个高排名样本实际behavior为mr_like，不能仅按指标名称将其当作稳定趋势策略。

### 小时线 `1h`（`Standard_Holdout / Valid_OOS_Weak / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=46` ｜ `mean_reversion=58` ｜ `breakout=43` ｜ `volume_combo=38`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：静态候选优先观察RSI_Rev@LongOnly与RSI_Rev@LS：开发期Sharpe分别为0.938和0.874，Calmar分别为0.835和0.555，且盈亏平衡单边费率仅0.19bps和0.13bps；但V3.1选出的SAR@LS开发期OOS Sharpe为-0.6199、Calmar为-0.2623，表明Walk-Forward主结论并不支持趋势正向策略。Holdout中dev_last对应的SAR_Rev@LongOnly Sharpe为1.2638、Calmar为2.4943，但hold_mode Sharpe为-1.0806、Calmar为-0.6762，且is_consistent_last_eq_mode为false，不能据此直接提拔，只能以LongOnly反转策略进行小规模模拟和稳定性复核。
- **应避开类型**：避免直接采用SAR@LS或将Holdout中的SAR_Rev@LongOnly高Sharpe视为稳定边际，该策略开发期OOS为负、Holdout不同模式结果方向相反，存在明显样本偶然性或策略选择不稳定风险；同时避免过度依赖volume_combo和突破类，虽然BOLL_RSI@LongOnly的Sharpe为0.762、Keltner@LongOnly为0.724，但各自交易数仅34笔和25笔，尚不足以证明跨阶段稳健性。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，不建议直接进入实盘提拔。日线可将ADTM_Rev@LS与ADTM_Rev@LongOnly纳入低手续费、低滑点条件下的进一步回测和模拟跟踪；小时线仅保留RSI_Rev@LongOnly、RSI_Rev@LS作为候选，并重点复核SAR开发期负表现与Holdout正表现之间的不一致。后续应以跨滚动窗口、交易成本敏感性和模式一致性为主要淘汰标准，暂不扩展为已实盘策略。
- **风险提示**：两个周期的证据等级均为D_No_Edge、test_validity均为Valid_OOS_Weak，不能将开发期Top候选的Sharpe直接视为可复制交易优势。
- **风险提示**：日线V3.1主策略ADTM_Rev@LS的OOS Sharpe仅0.0612，HAC p值为0.9115，开发期3bps净损益为-4.24；Holdout最近策略Sharpe为0.5125，仍低于Buy&Hold的0.7784。
- **风险提示**：小时线选定的SAR@LS开发期OOS Sharpe为-0.6199，但Holdout中的SAR_Rev@LongOnly Sharpe为1.2638，同时hold_mode Sharpe为-1.0806，模式结果不一致，存在明显过拟合或阶段偶然性风险。
- **风险提示**：日线dev_be_bps为0.07、Holdout最近策略和模式分别为0.277和0.1652bps；小时线dev_be_bps为0.0、Holdout最近策略和模式分别为0.316和0.0bps，相关策略仅适合低手续费/极低滑点账户。
- **风险提示**：小时线zero_ret_ratio为0.1248、zero_vol_ratio为0.0124，且natr_14_med仅0.0002，频繁不动与低波动状态可能放大手续费、价差和成交时序误差影响。
- **风险提示**：小时线ret_skew为-2.0925、tail_kurt_winsor为2.6711，高于日线的-0.8173和1.5702，LongOnly反转策略仍需防范负向尾部损失和单阶段回撤集中。

---

# 债五主连（KQ.m@CFFEX.TF）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1day`
- **性格标签**：`低效率均值回归倾向` · `反做策略占优` · `低费率与低滑点敏感` · `波动聚集且小时线负偏更重` · `日线量仓关联强于小时线`
- **一句话总结**：日线与小时线均显示持续性偏弱、反转特征较强，开发期和Holdout均支持反做型均值回归，但证据等级为C且3bps成本下开发净收益为负，当前更适合作为低费率备选并继续回测观察。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量31092.73、平均收盘持仓量73140.39，小时线平均成交量5183.11、平均收盘持仓量73336.74；两个周期zero_vol_ratio均为0.0，has_quality_alert均为false，test_validity均为Valid_OOS_Positive，Holdout数据质量均为Clean，未见停盘或零成交异常。整体流动性和历史长度满足Standard_Holdout，但小时线单根成交量明显低于日线，且小时线zero_ret_ratio为0.0686，高于日线的0.0175，短周期存在较多平价或低变动K线。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4977、vr_5为0.8879、vr_20为0.9065、er_20_mean为0.2214、runs_z为1.9336；小时线hurst_dfa为0.5024、vr_5为0.9796、vr_20为0.9041、er_20_mean为0.2475、runs_z为3.5905且runs_p为0.0003。两个周期DFA均接近0.5，VR在中长期低于1，ER偏低，说明趋势持续性不强、路径效率较低；小时线正向runs_z更显著，交替和反转特征更突出。dev20_adf_p在两个周期均为0.0，支持价格序列存在较强的均值回复或平稳化特征，但不足以单独证明策略可交易。分类候选中均值回归类进入Top20的数量均为9，且多数高排名策略为带_Rev后缀并标记为mr_like，因此应优先分析反做版本；KDJ、RSI、DPO等不能仅按经典名称判断，需以输入中的_Rev版本与behavior为准。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.0248、vol_intraday_ann为0.0189、vol_gap_ann为0.0139、overnight_var_ratio为0.3517、wick_ratio_med为0.5294；小时线对应数值为0.0250、0.0186、0.0140、0.3621和0.5476。两个周期arch_lm5_p均为0.0，存在明显波动聚集；日线ret_skew为-0.6047、tail_kurt_winsor为1.1326，小时线ret_skew为-1.8082、tail_kurt_winsor为2.2327，小时线的负偏和尾部特征更重。两个周期jump_flag_count均为0，未见输入定义下的跳跃标记。小时线has_night_session为false，night_cc_var_share和night_open_gap_share均为0.0，因此不能将小时线归为夜盘主导型；其overnight_var_ratio为0.3621应结合无夜盘标记谨慎解释。
- **量仓博弈与投机度**：日线spec_ratio_med为0.4022，小时线为0.0638，说明日线量仓结构或投机度相关特征明显强于小时线。两个周期corr_ret_doi均约为-0.128，表明当期收益与持仓变化存在弱负相关；corr_doi_next_ret仅为日线0.015、小时线0.0062，持仓变化对下一期收益的方向预测力很弱。corr_vol_absret日线为-0.0243，基本不显著，小时线为0.1452，小时成交量与绝对收益存在弱正相关，量能更多反映短线波动放大而非稳定方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=61` ｜ `mean_reversion=84` ｜ `breakout=46` ｜ `volume_combo=37`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先回测BOLL@LS与ZScore_Revert@LS，最新折为ZScore_Revert@LS，参数w=17、ent=1.8、exit=0.25；开发期OOS Sharpe为0.5287、Calmar为0.3489、79笔交易、胜率0.6329，开发期盈亏平衡单边费率为2.04bps。Holdout中最新策略Sharpe为0.8681、Calmar为1.6031、21笔交易、胜率0.7143、hold_last_be_bps为2.4123，且高于同期Buy&Hold的Sharpe 0.7286和Calmar 0.8512；但is_consistent_last_eq_mode为false，且开发期3bps净盈亏为-1.54，因此应作为低费率条件下的优先候选，而非直接实盘首选。
- **应避开类型**：避免将经典正向KDJ、RSI或单纯趋势交叉策略直接作为主策略，输入中高排名主要是KDJ_Rev、RSI_Rev和其他mr_like反做版本。突破类暂不作为核心，虽然ATR_Breakout_Rev@LS的Sharpe为1.101、Calmar为1.261，但仅11笔交易且be_bps为33.69，OutsideBar@LongOnly也仅16笔交易；量价组合Top20仅1个，支持度明显弱于均值回归类。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=63` ｜ `mean_reversion=86` ｜ `breakout=51` ｜ `volume_combo=41`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先围绕TRIX_Rev@LS与最新折ZScore_Fixed3@ShortOnly进行成本敏感回测，最新参数为w=19、ent=1.91、h=3。开发期主策略TRIX_Rev@LS的OOS Sharpe为0.7287、Calmar为0.492、225笔交易、胜率0.5911，dev_be_bps为0.95；最新折策略Holdout Sharpe为0.8543、Calmar为0.6722、76笔交易、胜率0.5658、hold_last_be_bps为0.3408，高于同期Buy&Hold的Sharpe 0.6022和Calmar 0.6545。但Holdout的hold_mode Sharpe为-0.6822、Calmar为-0.3934，且is_consistent_last_eq_mode为false，说明策略选择和方向模式不稳定，应先以LS框架进行仿真和滚动验证，不宜直接锁定ShortOnly或单一反多头模式。
- **应避开类型**：避免直接把开发期主策略TRIX_Rev@LS或Holdout中偶然表现较好的单一方向模式提拔为实盘核心，因为hold_mode在Holdout中Sharpe为-0.6822、Calmar为-0.3934，明显弱于hold_last。量价组合Top20仅1个，OBV_Rev@LongOnly虽有Sharpe 0.817但不宜单独承担主策略功能；突破类候选的Sharpe和Calmar整体低于均值回归类，暂不宜作为首选。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，建议按“待回测提拔或淘汰”处理，不直接扩展为实盘指标。优先对1day的BOLL@LS、ZScore_Revert@LS以及少量KDJ_Rev@LongOnly、RSI_Rev@LongOnly进行含真实手续费、滑点和方向约束的复核；1h仅作为辅助候选，重点检验TRIX_Rev@LS与ZScore_Fixed3@ShortOnly在不同滚动窗口下的稳定性。若成本后仍能保持正收益并解决is_consistent_last_eq_mode为false的问题，再考虑进入待实盘观察；否则应淘汰高换手或高盈亏平衡费率的突破候选。
- **风险提示**：两个周期evidence_grade均为C_Thin_or_ZeroCost，开发期dev_be_bps分别为2.04bps和0.95bps，均低于6bps，因此仅适合低手续费、极低滑点账户；不能把零成本或低成本回测结果直接外推为实盘优势。
- **风险提示**：开发期在3bps成本下净盈亏均为负，1day为-1.54，1h为-9.42，说明策略边际收益对交易摩擦高度敏感。
- **风险提示**：两个周期is_consistent_last_eq_mode均为false；1day虽然hold_last Sharpe为0.8681、hold_mode Sharpe为1.7759，但仅有21笔Holdout交易；1h的hold_last Sharpe为0.8543，而hold_mode Sharpe为-0.6822，存在明显的模式选择和过拟合风险。
- **风险提示**：高排名策略以_Rev版本和LongOnly反多头为主，但Walk-Forward主策略或最新折并不始终采用同一方向：1day主策略与最新折均为LS，1h主策略为TRIX_Rev@LS而最新折为ZScore_Fixed3@ShortOnly，方向暴露不稳定，不应仅依据单个Top1策略锁定方向。
- **风险提示**：日线均值回归候选虽有9个进入Top20，但部分高Sharpe策略交易数有限；ATR_Breakout_Rev@LS仅11笔交易且be_bps为33.69，突破类的高指标容易受到小样本和低成本假设影响。
- **风险提示**：小时线ret_skew为-1.8082、tail_kurt_winsor为2.2327、zero_ret_ratio为0.0686，较日线具有更强负尾部和更多平价K线，短线信号可能受到微观结构噪声与尾部波动影响。
- **风险提示**：corr_doi_next_ret仅为日线0.015、小时线0.0062，持仓变化对下一期收益缺乏稳定预测力；不宜将量仓关系简单解释为方向性领先信号。

---

# 债十主连（KQ.m@CFFEX.T）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1day`
- **性格标签**：`低波动弱趋势型` · `日线反向多头占优` · `小时线开发与盲测分化` · `量仓领先效应弱` · `低摩擦敏感型`
- **一句话总结**：债十整体处于低波动、弱趋势和弱量仓预测环境，日线反向多头策略的开发期与Holdout方向一致但不及Buy-and-Hold，小时线Holdout较强却与开发期策略不一致，适合低费率账户谨慎推进而不宜直接放量。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为55247.92、平均收盘持仓量为126256.88，小时线平均成交量为9209.74、平均收盘持仓量为126678.82；两个周期zero_vol_ratio均为0.0，has_quality_alert均为false，Walk-Forward与Holdout数据质量均为Clean，说明样本连续性良好。小时线成交量显著低于日线，策略对成交成本和滑点更敏感，但当前输入未显示停盘或零成交异常。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4835、vr_5为0.9763、vr_20为0.8803、er_20_mean为0.2241，整体不是强趋势，较长窗口存在一定反持续和均值回归倾向；但runs_z为2.5721且runs_p为0.0101，说明收益序列仍存在显著连续段。小时线hurst_dfa为0.4931、vr_5为1.0081、vr_20为0.9904、er_20_mean为0.2484，VR更接近随机游走，趋势与回归均不强；runs_z升至4.4311且runs_p为0.0，表现为更明显的序列聚集。两个周期dev20_adf_p均为0.0，静态候选中反向策略占优势，但其behavior_type并不完全等同于类别标签，例如日线ADTM_Rev标注为trend_like，而小时线DPO虽位于mean_reversion类别却标注为trend_like，需按实际行为而非类别名称使用。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.0342、小时线为0.0343，年化波动均较低；日线vol_gap_ann为0.0188、overnight_var_ratio为0.303，小时线对应为0.0189和0.3179，隔夜或开收盘变动贡献约三成方差，但两个周期jump_flag_count均为0。日线wick_ratio_med为0.527，小时线为0.5455，存在一定上下影线和噪声。小时线ret_skew为-1.6056、tail_kurt_winsor为2.1044，尾部和负偏特征强于日线。小时线has_night_session为false、night_cc_var_share为0.0、night_open_gap_share为0.0，因此小时线不存在可由夜盘时段直接解释的收益贡献。
- **量仓博弈与投机度**：日线spec_ratio_med为0.4682，小时线为0.0743，投机度指标存在明显周期差异。corr_ret_doi分别为-0.0927和-0.0925，显示收益与持仓变化仅有弱负相关；corr_doi_next_ret分别为0.0005和0.0048，几乎没有持仓变化对下一期收益的领先预测。corr_vol_absret日线为0.0641、小时线为0.2934，小时成交量与绝对收益的联动明显更强，量能更偏向波动状态识别而非方向预测。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / C_Thin_or_ZeroCost（Valid_OOS_Positive，Clean）`）
- **四大类适配分 (0-100)**：`trend=76` ｜ `mean_reversion=82` ｜ `breakout=40` ｜ `volume_combo=48`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：日线优先复核ADTM_Rev@LongOnly：开发期top1默认策略SR为1.51，Walk-Forward OOS Sharpe为0.4863、Calmar为0.3781，Holdout保持同一策略且is_consistent_last_eq_mode为true，Holdout Sharpe为0.5339、Calmar为0.5744、34笔交易、胜率0.5882，Holdout盈亏平衡单边费率为1.4544bps。可将其作为现有日线指标的替换或并行候选，并同步比较Supertrend_Rev@LongOnly（静态Sharpe 1.501、Calmar 1.729）和RSI_Rev@LongOnly（静态Sharpe 1.441、Calmar 1.29）。但ADTM_Rev的behavior_type为trend_like，不能仅因其属于mean_reversion类别就按经典均值回归理解；同时该策略Holdout Sharpe和Calmar低于Buy-and-Hold的0.9384和1.0851，且dev_be_bps为2.43、dev_net_pnl_3bps为-0.93，实际推进应以低成本和严格复核为前提。
- **应避开类型**：避免将突破类作为日线主策略，当前breakout仅有2个候选进入top20，Donchian_Filtered_Rev@LongOnly和OutsideBar_Rev@LongOnly静态Sharpe分别为0.886和0.835，证据弱于反向趋势与均值回归候选；同时避免高摩擦量价组合直接放量，例如BOLL_RSI_Rev@LongOnly的be_bps为42.27、SAR_EMA120_Rev@LongOnly为15.3。现有SAR多头和反KDJ空头不应仅凭台账记录继续扩张，需先与ADTM_Rev@LongOnly在相同成本假设下复核；KDJ经典交叉版本也不能直接等同于均值回归版本。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost（Valid_OOS_Positive，Clean）`）
- **四大类适配分 (0-100)**：`trend=70` ｜ `mean_reversion=76` ｜ `breakout=55` ｜ `volume_combo=64`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线应把RSI_Rev@LongOnly和KDJ_Rev@LongOnly作为低成本模拟候选，静态Sharpe分别为0.896和0.873、be_bps分别为0.62和0.72；同时复核最新折中的ZScore_Fixed3@ShortOnly，其Holdout Sharpe为0.8863、Calmar为0.6477、88笔交易、胜率0.5909、Holdout盈亏平衡单边费率为0.444bps。Holdout mode的Sharpe和Calmar进一步达到1.258和1.6911，且高于Buy-and-Hold的0.7278和0.786，但dev_primary_strategy为BBI_Rev@LS、dev_last_strategy为ZScore_Fixed3@ShortOnly，is_consistent_last_eq_mode为false；开发期OOS Sharpe仅0.0669、HAC p值为0.8949，因此Holdout强表现只能作为候选信号，不能直接确认方向或放量。小时线正向BOLL_RSI@LongOnly的开发期默认Sharpe为1.12，但be_bps为8.23，需与反向RSI/KDJ及ShortOnly方案分开评估。
- **应避开类型**：避免把BBI_Rev@LS作为已验证主策略，原因是其开发期OOS Sharpe仅0.0669、Calmar仅0.0335、HAC p值为0.8949，且Holdout使用的最新策略和开发主策略不一致；对Holdout偶然较高的ZScore_Fixed3@ShortOnly也避免直接实盘放大。当前台账中的反BOLL空头应暂不追加仓位，需先完成同成本下的独立复核。突破类虽然Turtle@LongOnly和HCL@LongOnly进入top20，但静态Sharpe仅0.713和0.707，不宜优先于反向RSI/KDJ；BOLL_RSI@LongOnly虽静态Sharpe为1.118，但仅39笔交易且be_bps为8.23，不能视为低摩擦核心策略。

## 三、行动建议与风险提示
- **实盘台账建议**：当前已实盘但不建议立即扩仓。日线可优先推进ADTM_Rev@LongOnly作为待实盘替换或并行观察指标，并与现有SAR多头、反KDJ空头进行相同交易成本下的对照；小时线暂按待回测提拔或淘汰处理，仅保留RSI_Rev、KDJ_Rev和ZScore_Fixed3@ShortOnly的模拟跟踪，不因Holdout Sharpe 1.258的偶然高值直接替换现有反BOLL空头。整体以日线为主、小时线为低费率补充，暂不做无成本假设下的规模化扩展。
- **风险提示**：两个周期证据等级均为C_Thin_or_ZeroCost，不能将开发期静态top策略的Sharpe直接视为稳定实盘收益。
- **风险提示**：日线ADTM_Rev@LongOnly虽保持了开发期与Holdout的策略一致性，但Holdout Sharpe为0.5339、Calmar为0.5744，低于Buy-and-Hold的0.9384和1.0851，说明其价值主要在风险形态和方向暴露控制，而非已证明的收益超越。
- **风险提示**：小时线开发期OOS Sharpe仅0.0669、HAC p值为0.8949，Holdout mode Sharpe虽为1.258但开发策略与最新Holdout策略不一致，存在样本偶然性、策略切换和过拟合风险。
- **风险提示**：日线dev_be_bps为2.43、hold_last_be_bps为1.4544，小时线dev_be_bps为0.04、hold_last_be_bps为0.444，均低于6bps，相关策略仅适合低手续费/极低滑点账户；小时线开发期在3bps成本下net_pnl为-45.53，日线为-0.93。
- **风险提示**：小时线corr_vol_absret为0.2934，显著高于日线的0.0641，成交量更容易在波动放大时上升，可能增加高波动时段的交易频率和执行冲击。
- **风险提示**：两个周期corr_doi_next_ret仅为0.0005和0.0048，持仓变化没有显示出可靠的下一期方向预测能力，不宜将量仓信号作为单独方向依据。

---

# 原木主连（KQ.m@DCE.lg）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`短历史探索型` · `低效率回归倾向` · `小时级反转信号较多` · `量价波动联动` · `独立盲测缺失`
- **一句话总结**：日线与小时线开发样本均偏向反转或均值回归候选，但历史短且没有独立 Holdout，现阶段仅宜模拟跟踪，小时级策略还需重点验证交易摩擦。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为14511.86、平均收盘持仓量为17540.01；小时线均成交量为2904.83、平均收盘持仓量为17814.01。两个周期零成交占比均为0且has_quality_alert为false，输入未提示停盘或零成交质量异常；但均为ShortHistory_Exploratory，不能据此视为已通过独立盲测。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4531，vr_5为0.8529、vr_20为0.6716，er_20_mean为0.2242，runs_z为0.0967；整体显示较弱持续性并带有回归倾向。小时线hurst_dfa为0.4768，vr_5为1.0716、vr_20为0.9725，er_20_mean为0.2573，runs_z为2.1327且runs_p为0.033；持续性证据并不一致，均值回归候选较多，但不宜仅凭统计量认定单一稳定行为。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1583，overnight_var_ratio为0.1777，vol_gap_ann为0.0611，wick_ratio_med为0.622，jump_flag_count为2。小时线vol_yz_ann为0.1652，overnight_var_ratio为0.18，vol_gap_ann为0.0614，wick_ratio_med为0.6，jump_flag_count为2；小时线标记has_night_session为false，night_cc_var_share与night_open_gap_share均为0。小时线arch_lm5_p为0.0285，提示波动聚集检验值得关注。
- **量仓博弈与投机度**：日线spec_ratio_med为0.5775，corr_ret_doi为0.2175，corr_doi_next_ret为-0.0496，corr_vol_absret为0.393；小时线spec_ratio_med为0.0854，corr_ret_doi为0.1866，corr_doi_next_ret为0.0072，corr_vol_absret为0.512。两周期当期收益与持仓变化相关性为正，但持仓变化对下一期收益的相关性接近零；小时线成交量与绝对收益相关性较高，量能更多与波动幅度联动，尚无明显的持仓领先方向证据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert`）
- **四大类适配分 (0-100)**：`trend=40` ｜ `mean_reversion=55` ｜ `breakout=30` ｜ `volume_combo=35`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期 Walk-Forward 主策略为MACD_Rev@LS，OOS Sharpe为0.5168、Calmar为1.1958、14笔交易，dev_be_bps为8.91；日线均值回归类在top20中有10个候选，趋势类有5个。可将反转型LS作为模拟验证起点，但单折且尚无Holdout，不能据此提拔实盘；开发期Buy&Hold OOS Sharpe为-0.888、Calmar为-1.25，也不能单凭其表现否定某一单边策略。
- **应避开类型**：避免将少量交易的高Sharpe候选直接作为实盘首选：例如StochRSI@ShortOnly Sharpe为2.695但仅5笔，ATRBandGrid@ShortOnly Sharpe为2.572但仅4笔。避免把趋势或突破类正向信号视为已获验证；当前仅1个WF折且没有独立Holdout。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert`）
- **四大类适配分 (0-100)**：`trend=45` ｜ `mean_reversion=55` ｜ `breakout=35` ｜ `volume_combo=40`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：开发期Walk-Forward主策略为OBV_Rev@LongOnly，OOS Sharpe为0.9058、Calmar为1.0914、92笔交易，但dev_be_bps仅2.76且dev_net_pnl_3bps为-3.56；按输入要求，该盈亏平衡费率低于6 bps，仅适合低手续费/极低滑点账户。静态候选中ADTM@LS Sharpe为2.554、125笔、be_bps为5.99，TRIX@LS Sharpe为1.496、39笔、be_bps为10.81，可与OBV反转信号并行模拟比较，均不能视为Holdout验证结果。
- **应避开类型**：避免在未计入实际费用与滑点前直接采用OBV_Rev@LongOnly；其开发期3bps净PnL为-3.56且盈亏平衡费率仅2.76 bps。也避免因静态候选Sharpe较高便直接提拔ADTM等策略：小时线仅2个WF折且无独立Holdout，反转与趋势候选表现并存。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待实盘，当前记录的小时策略为SAR多空。原木主连两个周期均为ShortHistory_Exploratory：仅有开发期探索样本，尚缺独立Holdout检验。暂不建议将SAR多空或新候选直接提拔实盘；先对小时级SAR多空、OBV反转及ADTM候选进行含真实费率和滑点的模拟跟踪，再积累独立样本评估。小时级dev_be_bps为2.76，且dev_net_pnl_3bps为-3.56，只有低手续费、极低滑点条件下才值得继续观察。
- **风险提示**：日线n_bars为472、小时线n_bars为2358，但两个周期data_tier均为ShortHistory_Exploratory，holdout_to_2026_10_29均为空；开发期表现不能替代独立盲测。
- **风险提示**：日线Walk-Forward仅1个fold，OOS仅14笔交易；小时线为2个fold，虽有92笔交易，仍缺Holdout，估计稳定性有限。
- **风险提示**：小时线dev_be_bps为2.76，低于6 bps，且dev_net_pnl_3bps为-3.56；仅适合低手续费/极低滑点账户，成本稍有上升即可能侵蚀策略收益。
- **风险提示**：小时静态候选ADTM@LS的be_bps为5.99，低于6 bps；仅适合低手续费/极低滑点账户，且该候选尚未通过独立Holdout检验。
- **风险提示**：日线部分高Sharpe候选交易数很少，例如StochRSI@ShortOnly为5笔、ATRBandGrid@ShortOnly为4笔；其高指标可能受小样本影响，不宜直接当作稳定性证据。

---

# 原油主连（KQ.m@INE.sc）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`高波动跳空敏感` · `小时线交替震荡` · `夜盘风险权重高` · `空头候选相对占优` · `策略优势偏薄`
- **一句话总结**：原油主连双周期均缺乏显著长期持续性，小时线量价与空头候选相对突出，但开发期优势薄、策略间Holdout分化明显，宜暂缓台账MACD多空直接上线，优先模拟核验CCI多空及低换手量价策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2084根、小时线22207根，均为Standard_Holdout，has_quality_alert均为false，开发期与Holdout数据质量均为Clean，不触发异常数据降级。日线平均成交量130415.78、平均持仓量29983.45；小时线分别为12238.77和31091.48，具备较好的成交基础，但均值不能替代具体时段盘口和实际滑点核验。日线零成交比例0.0，小时线0.0003；开发期平均成交量分别为134297.93和12634.0，小时策略的主要约束更偏向交易摩擦与信号稳定性，而非样本整体成交不足。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5023，vr_5/vr_20为1.0448/1.0509，对应p值0.541/0.7489；小时线hurst_dfa为0.5007，vr_5/vr_20为0.9816/1.0338，对应p值0.4035/0.5331，均不能支持显著的单一趋势或回归结构。日线er_20_mean为0.236，小时线为0.2722，价格路径效率均不高。日线runs_z为-1.3244、p为0.1854，持续性不显著；小时线runs_z为3.072、p为0.0021，更支持方向频繁交替。两周期dev20_adf_p均为0.0，说明偏离序列有回归线索，但不等于扣费后存在可交易优势。小时线KDJ、RSI虽在mean_reversion库内，输入behavior均为trend_like，不能据其静态排名认定传统均值回归占优。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.4003和0.4045，波动水平高；overnight_var_ratio分别为0.3405和0.4613，非连续交易间隔风险不可忽略。小时线存在夜盘，night_cc_var_share为0.5411、night_open_gap_share为0.4707，夜盘及其开盘跳空是重要风险来源。日线与小时线wick_ratio_med分别为0.5344和0.5652，影线较多，追价和紧止损容易受到毛刺干扰。小时线收益偏度-0.5263、tail_kurt_winsor为3.446，且两周期arch_lm5_p均为0.0，需防范波动聚集及下行尾部风险。
- **量仓博弈与投机度**：日线spec_ratio_med为4.369，小时线为0.3018；两者统计周期不同，不宜直接据此判断投机程度升降。日线corr_ret_doi为0.0072、corr_doi_next_ret为-0.0332，小时线分别为-0.0026和-0.0054，持仓变化对当期及下一期方向均缺少明显线性解释力。corr_vol_absret由日线0.0991提高至小时线0.4019，小时成交量更适合辅助识别波动活跃度，而非直接推断涨跌方向。量价策略值得研究，但仍需逐策略独立验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=18` ｜ `mean_reversion=40` ｜ `breakout=42` ｜ `volume_combo=33`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：日线执行层面按P3暂缓/避雷处理，评分仅反映研究优先级。WF胜出AROON@LS开发OOS Sharpe为-0.3716、Calmar为-0.1542，76笔交易，dev_be_bps为0.0，3bps净损益为-195.73；Holdout Sharpe仅0.1229、Calmar为0.1443，23笔交易，尚不足以确立实盘优势。研究上可保留Donchian_Filtered_Rev@ShortOnly与Turtle_Rev@ShortOnly，静态Sharpe分别为0.855和0.85，均为mr_like，属于突破库中的反向回归交易；另可保留ZScore_Revert@ShortOnly，静态Sharpe为0.713。这些候选没有对应独立Holdout结果，不应直接替代WF结论。
- **应避开类型**：避免将AROON@LS作为日线首选，开发期本就无正优势，不能因Holdout轻微转正而认定稳定。开发WF的dev_be_bps为0.0，抗摩擦极弱，仅适合低手续费/极低滑点账户做探索，不构成上线理由。避免把Donchian或Turtle的反向空头成绩解释为正向突破有效，也不要仅凭BOLL@ShortOnly的0.709静态Sharpe上线，其仅9笔交易。SAR、AROON等反向版本在此呈mr_like，不代表趋势跟踪类整体获证。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost / Valid_OOS_Positive`）
- **四大类适配分 (0-100)**：`trend=45` ｜ `mean_reversion=52` ｜ `breakout=54` ｜ `volume_combo=59`
- **优先大类**：volume_combo, mean_reversion ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先模拟最新折CCI@LS，参数为(20,100)，其Holdout Sharpe为0.2599、Calmar为0.199，118笔交易，胜率0.6441，盈亏平衡单边费率9.0188bps，属于温和正收益证据而非强优势。开发WF整体OOS Sharpe为0.2354、日收益口径Sharpe为0.228、Calmar为0.2474，共799笔交易，但这些是滚动组合结果，不能当作CCI固定策略的专属开发成绩。量价研究候选以BOLL_RSI_Rev@ShortOnly为先，其静态Sharpe为0.855、Calmar为0.987、60笔交易、be_bps为39.31，且反向版本实际为trend_like；其次观察OBV@ShortOnly，静态Sharpe为0.782、be_bps为6.46。突破库可备选Keltner@ShortOnly，静态Sharpe为0.667、be_bps为32.97。上述静态候选均缺少各自Holdout验证，暂不能优先于已有盲测记录的CCI直接上线；ShortOnly结构应独立评价，不因未跑赢Buy&Hold而否定。
- **应避开类型**：避免直接沿用开发主策略ADTM@LS：其对应hold_mode Sharpe为-0.8169、Calmar为-0.5807、be_bps为0.0，与开发WF弱正表现明显分化，存在选择过拟合或状态失配风险，不能作为首选。台账MACD多空没有本输入中的独立开发及Holdout成绩，不应借其他策略结果直接上线。KDJ@ShortOnly、KDJ@LS、RSI@ShortOnly及AMA@ShortOnly的be_bps分别为4.22、2.89、3.37和3.66，均仅适合低手续费/极低滑点账户。KDJ和RSI经典交叉版在此为trend_like，不能按逆势抄底摸顶策略部署；正反版本也不能未经验证直接互换。

## 三、行动建议与风险提示
- **实盘台账建议**：当前为待实盘，建议将台账“小时MACD多空”由待上线调整为待复核，不依据现有资料直接实盘。小时线先模拟跟踪CCI@LS并核验全成本，明确其与开发主策略ADTM@LS的差异；同时将BOLL_RSI_Rev@ShortOnly、Keltner@ShortOnly列入追加独立验证清单，OBV@ShortOnly作为成本敏感备选。只有在模拟成交、夜盘滑点及新增样本稳定性通过后，再考虑小规模推进。日线保持现金观察，不因静态反向空头排名较高而提拔上线。四类分数为基于现有统计、证据等级与摩擦约束的适配判断，并非收益预测或新增回测结果。
- **风险提示**：小时线开发WF的dev_be_bps仅1.19，低于6bps，且3bps净损益为-169.01；整体开发优势仅适合低手续费/极低滑点账户，CCI最新折Holdout的9.0188bps不能替代全开发期成本检验。
- **风险提示**：小时线开发OOS HAC p值为0.6897，日线为0.5551，均缺乏强统计显著性；不能把小时线OOS Sharpe为0.2354视为稳健套利证据。
- **风险提示**：小时线主策略与最新折策略不一致：ADTM@LS对应hold_mode Sharpe为-0.8169，而CCI@LS的hold_last Sharpe为0.2599，存在显著策略选择敏感性及过拟合或状态失配风险。
- **风险提示**：日线AROON@LS开发OOS Sharpe为-0.3716，Holdout仅0.1229且只有23笔交易；开发长期无优势后的轻微转正可能具有样本偶然性，不宜据此提级。
- **风险提示**：静态高分候选缺少逐策略独立Holdout结果；日线ZScore_Revert@ShortOnly仅11笔、Turtle_Rev@ShortOnly仅14笔，小时线BOLL_RSI_Rev@ShortOnly为60笔，排序与盈亏平衡费率均可能受少数交易影响。
- **风险提示**：小时线night_cc_var_share为0.5411、night_open_gap_share为0.4707，wick_ratio_med为0.5652；平均成交量充足并不保证夜盘开盘及跳空时按回测价格成交。
- **风险提示**：OBV@ShortOnly的静态be_bps为6.46，虽高于6bps门槛但成本余量有限；KDJ、RSI等高换手候选的静态Sharpe较高，不代表扣除实际费用后仍有效。
- **风险提示**：Holdout的Buy&Hold Sharpe日线为0.4795、小时线为0.4939，仅可作为环境参照；对ShortOnly策略应结合其自身收益、回撤、成本和独立样本表现判断，不能仅凭低于Buy&Hold予以淘汰。

---

# 国际铜主连（KQ.m@INE.bc）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`弱持续低效率` · `夜盘跳空敏感` · `多头候选占优` · `量增伴随波动` · `滚动优势未证实`
- **一句话总结**：国际铜双周期统计持续性均弱，静态候选偏向多头、小时线尤以趋势类突出，但滚动开发期均为负且小时线均值回归在Holdout继续亏损，当前宜暂缓实盘，优先重验小时线多头趋势而非直接部署胜出策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1440根、小时线12795根，均覆盖2020-11-19至2026-10-29；日线与小时线均无质量告警，开发期及Holdout数据均为Clean，不属于停盘异常或短历史样本。日线平均成交量10879.69、平均收盘持仓10555.53，小时线分别为1224.44和10642.16；开发期平均成交量分别为11486.42和1290.44。小时零成交比例0.0003，日线为0。数据可用于研究，但仅凭均量不能认定盘口深度充裕，尤其小时策略仍须校验实际下单规模、夜盘价差与冲击成本。
- **趋势持续性 vs 均值回归**：日线与小时线hurst_dfa分别为0.4977和0.4971，接近随机游走；虽然hurst_rs分别为0.6002和0.5701，但不宜单据此认定强趋势。日线VR(5/20)为0.9821/0.9233，对应p值0.8362/0.6518；小时线为0.9628/0.9444，对应p值0.2086/0.3681，均不足以确认显著均值回归。日线ER20为0.2065、小时线为0.2437，方向效率偏低；runs_z分别为1.7305和0.5205，p值0.0835和0.6027，日线存在较弱交替倾向，小时线不显著。两周期dev20_adf_p均为0.0只支持偏离序列平稳，不能替代可交易回归优势的验证。小时线趋势类静态占优与低总体持续性可以并存，但尚未获得滚动及独立盲测确认。
- **波动、夜盘跳空与毛刺**：日线与小时线YZ年化波动分别为0.2041和0.2045，overnight_var_ratio分别为0.2816和0.3504。小时线存在夜盘，night_cc_var_share为0.5257、night_open_gap_share为0.6592，夜盘及其开盘跳空对风险贡献突出，不能把这些比例混同为同一口径的夜盘方差。两周期影线中位占比分别为0.5476和0.5455，追价突破与窄止损容易受到影线扰动。ARCH检验p值均为0.0，波动具有聚集性；小时收益偏度-0.4448、缩尾尾部峰度2.2562，需防范负向尾部和跳空导致的止损滑点。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为1.1883和0.1057，周期口径不同，不宜直接据此认定投机活跃度差异。corr_ret_doi分别为0.0416和-0.0077，corr_doi_next_ret分别为-0.04和0.0073，量仓变化对方向的线性解释及领先作用均弱。corr_vol_absret分别为0.3097和0.4274，成交放大更明确地对应波动放大，而非确定方向；因此可研究成交量辅助的波动或信号过滤，但不能把量增直接当作多头确认。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=35` ｜ `breakout=20` ｜ `volume_combo=27`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：仅作为多头方向的研究候选，不建议直接实盘。静态Top20中均值回归库占10席、趋势库占8席：StochRSI@LongOnly为mr_like，Sharpe 1.209，但仅12笔；RSI@LongOnly虽归入均值回归库，实际为trend_like，Sharpe 1.105、56笔、盈亏平衡19.96bps；AMA@LongOnly为趋势候选，Sharpe 1.07、33笔、39.5bps。可围绕正向RSI/AMA及反向回归候选分别重验，不应把库分类等同于真实行为。现有WF主策略MA_Cross_Rev@LS的滚动OOS Sharpe为-0.1478、Calmar为-0.0736、47笔，尚无稳定优势；最新RSI@LongOnly在216根Holdout中Sharpe仅0.2167、Calmar 0.2721、23笔、盈亏平衡6.5818bps，至多支持弱观察。评分仅表示相对研究顺序，不代表通过实盘准入。
- **应避开类型**：暂避直接部署MA_Cross_Rev@LS或依据静态排名挑选高Sharpe策略。SAR_EMA120_Rev@LongOnly静态Sharpe 1.227但仅9笔，TRIX_Rev和GUPPYMA_Rev分别仅13笔和10笔，均存在小样本及筛选过拟合风险；未提供这些候选各自的Holdout结果。突破库仅HCL_Rev@LongOnly入围且行为为mr_like，不能据此推荐正向追突破。不可把RSI经典交叉版视为纯抄底策略，也不能把单手网格扩展成未经验证的加仓网格。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=12` ｜ `breakout=39` ｜ `volume_combo=32`
- **优先大类**：trend, breakout ｜ **正反向**：`正向` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：优先重验正向多头AROON/TRIX，备选Keltner或OutsideBar突破，但目前均仅具静态候选证据。趋势库占Top20的12席，AROON@LongOnly Sharpe 1.694、Calmar 2.727、96笔、盈亏平衡19.45bps，TRIX@LongOnly Sharpe 1.509、108笔、15.99bps；AROON@LS亦有Sharpe 1.474、188笔、11.84bps，可作方向对照，不能宣称只做多已被最终验证。突破库占4席，Keltner@LongOnly Sharpe 1.207、32笔、43.14bps，OutsideBar@LongOnly Sharpe 1.146、104笔、13.69bps。上述候选均缺少各自独立Holdout结果。现有WF选择的ZScore_Fixed3@LongOnly开发期OOS Sharpe为-0.3302、日收益口径Sharpe为-0.2942，Holdout进一步降至-0.7828，不应继续作为首选。
- **应避开类型**：明确回避现有参数w=26,ent=1.96,h=3的ZScore_Fixed3@LongOnly直接实盘：开发期149笔、胜率0.349，3bps净损益-10772.75；Holdout39笔、Sharpe -0.7828、Calmar -0.5511、盈亏平衡0bps，开发与盲测均未形成优势。不要把DPO@LongOnly的静态Sharpe 1.092归因于均值回归，其behavior为trend_like。PercentStepGrid@LongOnly虽有静态Sharpe 1.045、37笔，但不足以抵消已验证回归策略的失败，也没有独立盲测证据。避免将AROON等静态高分直接外推为实盘收益，或将OBV的量价相关性视为方向预测能力。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待回测且无已记录策略，建议保留研究观察、不提拔待实盘；暂缓的是资金部署，并非因数据质量淘汰品种。下一轮优先对小时线AROON/TRIX多头及Keltner/OutsideBar开展锁参滚动检验、方向对照和成本压力测试，日线RSI/AMA列次级候选。先模拟跟踪，只有新增独立样本与实际滑点记录共同确认正净收益后再考虑升级；不得用已查看的截至2026-10-29 Holdout反复调参后仍称其为独立盲测。
- **风险提示**：双周期均为D_No_Edge且开发期HAC p值分别为0.8279和0.6478，未显示显著优势；日线仅2折、小时线仅3折，静态排名不能替代滚动稳定性。
- **风险提示**：日线与小时线dev_be_bps均为0.0，低于6bps，按成本门槛仅适合低手续费/极低滑点账户；但零盈亏平衡预算意味着即使低费率也不能证明可交易，3bps开发期净损益分别为-4508.64和-10772.75。
- **风险提示**：小时线ZScore_Fixed3@LongOnly开发期Sharpe -0.3302、Holdout Sharpe -0.7828，属于开发期与盲测共同缺乏优势，而非已经证实有效后偶然回撤；继续择参存在过拟合风险。
- **风险提示**：日线Holdout模式口径Sharpe 0.8242、盈亏平衡30.0723bps，但开发期滚动Sharpe为-0.1478，不能将这段正收益解释为稳定优势，须警惕样本偶然性。该周期is_consistent_last_eq_mode为false，模式口径与最新RSI口径不能混用，也不能拼接成同一策略的连续业绩。
- **风险提示**：日线最新RSI Holdout盈亏平衡6.5818bps，仅略高于6bps门槛，23笔交易不足以确认稳健性；小时线模式口径盈亏平衡仅0.4443bps，仅适合低手续费/极低滑点账户，且该模式口径与最新策略结果不可互相替代。
- **风险提示**：静态高分尚未获得候选级Holdout验证：日线SAR_EMA120_Rev仅9笔、StochRSI仅12笔；小时线AROON@LongOnly虽有96笔和Sharpe 1.694，也不能排除多策略筛选偏差。
- **风险提示**：小时线夜盘收益方差占比0.5257、夜盘开盘跳空占比0.6592，叠加影线中位占比0.5455，须单独评估跨时段持仓、跳空止损及成交冲击，历史均量不等于任意规模均可成交。
- **风险提示**：多头候选并不因未跑赢Buy&Hold而自动失效；当前暂缓依据是策略自身滚动收益、成本承受力与盲测证据不足，而不是要求其机械跑赢持有基准。

---

# 多晶硅主连（KQ.m@GFEX.ps）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`高波动且波动聚集` · `中低效率震荡中带持续性` · `日线空头样本占优` · `小时线突破表现较突出` · `开发期样本有限`
- **一句话总结**：统计特征显示多晶硅波动较高、持续性与均值回归信号并存；日线空头网格开发期优势有限，小时线 OutsideBar 突破相对突出，但两周期均仅有开发期探索样本、尚缺独立 Holdout 检验。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 157215.25、均收盘持仓量 78460.38；小时线均成交量 31471.4、均收盘持仓量 80828.08。两周期 zero_vol_ratio 均为 0，has_quality_alert 均为 false，开发期数据质量标记为 Clean；样本成交活跃，但短历史探索等级限制了证据强度。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa 为 0.5615，vr_5/vr_20 为 1.0545/1.2462，er_20_mean 为 0.2343，runs_z 为 1.8629，表现为一定持续性但效率不高，且 runs 检验接近显著边界。小时线 hurst_dfa 为 0.5275，vr_5/vr_20 为 1.0021/1.0839，er_20_mean 为 0.2616，runs_z 为 1.5194，持续性较弱、短周期更接近中性。开发期候选中日线均值回归类样本较多；小时线实际领先策略 OutsideBar 的 behavior_type 为 trend_like，不能仅凭指标名称推断为反转。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann 为 0.4248、vol_intraday_ann 为 0.3671、vol_gap_ann 为 0.1846，overnight_var_ratio 为 0.2018、wick_ratio_med 为 0.5599；小时线对应 vol_yz_ann 为 0.4295、vol_intraday_ann 为 0.3644、vol_gap_ann 为 0.1862，overnight_var_ratio 为 0.2071、wick_ratio_med 为 0.6。两周期 ARCH-LM5 检验 p 值分别为 0.0001 和 0.0006，显示波动聚集。小时线 has_night_session 为 false，night_cc_var_share 与 night_open_gap_share 均为 0.0；不能据此推断日线夜盘特征。
- **量仓博弈与投机度**：日线 spec_ratio_med 为 1.2669，corr_ret_doi 为 0.0343、corr_doi_next_ret 为 0.0565、corr_vol_absret 为 0.2645，量仓变化与收益方向相关性较弱，成交量与绝对收益呈一定正相关。小时线 spec_ratio_med 为 0.1983，corr_ret_doi 为 0.0574、corr_doi_next_ret 为 -0.018、corr_vol_absret 为 0.3706；量价波动关联更明显，但持仓变化对下一期收益的相关性接近于零。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert；Valid_OOS_Positive、Clean，1 个 fold；仅有开发期探索样本，尚缺独立 Holdout 检验`）
- **四大类适配分 (0-100)**：`trend=56` ｜ `mean_reversion=68` ｜ `breakout=40` ｜ `volume_combo=44`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：开发期 WF 主策略为 PercentStepGrid@ShortOnly，step=1.0%，OOS Sharpe 0.2396、Calmar 0.5937、年化收益率 0.0038、最大回撤 0.0065，16 笔交易，胜率 0.4375；dev_be_bps 为 7.92、3bps 净 PnL 为 599.53。静态候选 CCI@LS Sharpe 2.70、CCI@ShortOnly Sharpe 2.46，但分别仅 11 笔和 6 笔，均不能视作已验证优势。基于开发期证据可将空头网格作为模拟跟踪对象，不宜直接提拔实盘。
- **应避开类型**：避免依据静态榜单直接挑选 BOLL_RSI@LS（仅 3 笔、Sharpe 3.15）或其他低交易数高 Sharpe 候选；WF 仅 1 个 fold、HAC p 值 0.8013，且无 Holdout，尚不足以确认稳定性。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert；Valid_OOS_Positive、Clean，2 个 folds；仅有开发期探索样本，尚缺独立 Holdout 检验`）
- **四大类适配分 (0-100)**：`trend=66` ｜ `mean_reversion=35` ｜ `breakout=78` ｜ `volume_combo=64`
- **优先大类**：breakout, trend ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先模拟跟踪 OutsideBar@LS：WF OOS Sharpe 0.9819、Calmar 1.8855、年化收益率 0.0218、最大回撤 0.0116，28 笔交易、胜率 0.5，dev_be_bps 为 29.06、3bps 净 PnL 为 5380.66；静态候选 OutsideBar@LS Sharpe 2.33、39 笔，行为标记为 trend_like。开发期结果支持突破类正向策略优先验证，但仍缺独立 Holdout。
- **应避开类型**：不建议仅凭静态排名追逐低交易数高 Sharpe 候选；例如小时线 SAR_EMA120_Rev@LS Sharpe 2.15、26 笔，虽有一定样本但仍是开发期候选，反做表现不能替代独立验证。均值回归类在该周期 top20 中为 0 个，暂不作为首选方向。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议暂不直接提拔实盘；先对小时线 OutsideBar@LS 与日线 PercentStepGrid@ShortOnly 进行模拟跟踪，并补充独立 Holdout 与后续滚动验证。两周期均为 ShortHistory_Exploratory，现阶段仅有开发期探索样本，尚缺独立 Holdout 检验。
- **风险提示**：1day WF 仅 1 个 fold，OOS Sharpe 为 0.2396、HAC p 值为 0.8013，且仅 16 笔交易，开发期优势证据偏弱。
- **风险提示**：1h WF 虽有 2 个 folds、OOS Sharpe 为 0.9819，但仅 28 笔交易且无 Holdout；静态 OutsideBar@LS 的 39 笔表现仍属于开发期证据。
- **风险提示**：日线 dev_be_bps 为 7.92，小时线 dev_be_bps 为 29.06；盈亏平衡费率对成本存在敏感性，需按实际手续费和滑点复核。
- **风险提示**：日线 ret_mean_ann 为 -0.0782，小时线为 -0.0809；日线 Buy-and-Hold OOS Sharpe 为 -0.868、total_pnl 为 -6290.0，小时线 Buy-and-Hold OOS Sharpe 为 0.237、total_pnl 为 2075.0。不能将两个周期的方向性结论简单等同。
- **风险提示**：两周期 overnight_var_ratio 分别为 0.2018 和 0.2071，wick_ratio_med 分别为 0.5599 和 0.6，且波动聚集检验 p 值较低，策略应关注隔夜风险、毛刺及波动状态变化。

---

# 对二甲苯主连（KQ.m@CZCE.PX）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`日线方向性偏弱` · `小时级轻度反转特征` · `夜盘开盘跳空占比高` · `量增伴随波动放大` · `日线实证证据不足`
- **一句话总结**：日线开发期与Holdout表现分化且Walk-Forward为负，暂不宜提拔；小时线ZScore短空有正向开发与Holdout表现，但显著性和样本量有限，适合低成本条件下优先复核。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量184530.13、均持仓量124612.23；小时线均成交量26593.84、均持仓量125600.86。两个周期zero_vol_ratio均为0且has_quality_alert为false，数据质量未见输入所示的零成交异常；小时成交量是单小时口径，不宜与日线直接比较。日线开发期均成交量169223.55，小时线为24676.73。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4923，vr_5/vr_20为1.0171/1.0141且对应p值0.8871/0.9557，er_20_mean为0.2112、runs_z为0.0371，整体缺乏显著持续性信号。hurst_rs为0.6232与hurst_dfa不一致，方向判断宜谨慎。小时线hurst_dfa为0.5006，vr_5/vr_20为0.9288/0.8606，但p值0.1614/0.2199，未显示显著偏离；er_20_mean为0.2442，runs_z为1.9734、runs_p为0.0485，呈现一定序列结构，但不足以单凭统计量确认稳定回归。小时线Walk-Forward的ZScore短空及Holdout表现为均值回归策略提供了实证支持。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.301、vol_intraday_ann为0.2508、vol_gap_ann为0.1326，overnight_var_ratio为0.2186，wick_ratio_med为0.5455；jump_flag_count为16。小时线vol_yz_ann为0.3004、vol_intraday_ann为0.241、vol_gap_ann为0.1733，overnight_var_ratio为0.341、night_cc_var_share为0.3395、night_open_gap_share为0.4902，wick_ratio_med为0.5714、jump_flag_count为30；夜盘开盘跳空对小时线结构影响较明显，需防范跳空与影线造成的进出场偏差。
- **量仓博弈与投机度**：日线spec_ratio_med为1.2221，corr_ret_doi为0.0278、corr_doi_next_ret为0.0353，量仓变化与当期及下一期收益的线性关联均较弱；corr_vol_absret为0.3801，成交量与绝对收益有一定正相关。小时线spec_ratio_med为0.1466，corr_ret_doi为0.086、corr_doi_next_ret为0.0038，持仓变化对下一期收益的关联接近于零；corr_vol_absret为0.4782，小时线量增与波动放大关系更明显。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak；Clean）`）
- **四大类适配分 (0-100)**：`trend=54` ｜ `mean_reversion=58` ｜ `breakout=32` ｜ `volume_combo=28`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂不提拔为实盘策略。开发期主策略ADTM_Rev@ShortOnly的OOS Sharpe为-1.3526、Calmar为-0.8175，13笔交易；Holdout末段策略Sharpe为1.0077、Calmar为1.8473，但仅7笔交易，且is_consistent_last_eq_mode为false、Holdout模式Sharpe为-0.4909。静态候选中DPO_Rev@LongOnly的Sharpe为2.952、Calmar为4.635，但样本仅17笔且属于开发候选，不足以推翻Walk-Forward的D_No_Edge结论；建议仅列入复核。
- **应避开类型**：避免将日线开发期高Sharpe的反向候选直接作为首选，也避免仅凭Holdout末段7笔交易的正收益提拔策略。开发期OOS为负而Holdout末段转正，且模式口径表现为负，策略稳定性及过拟合风险需优先复核。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost（Valid_OOS_Positive；Clean）`）
- **四大类适配分 (0-100)**：`trend=66` ｜ `mean_reversion=78` ｜ `breakout=54` ｜ `volume_combo=61`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先复核ZScore_Fixed3@ShortOnly及最新折ZScore_Revert@ShortOnly。开发期OOS Sharpe为0.3795、Calmar为0.3654，48笔交易，3bps净PnL为102.84，dev_be_bps仅4.49；Holdout末段Sharpe为1.317、Calmar为3.4243，17笔交易、胜率0.6471，盈亏平衡单边费率25.3913bps；Holdout模式Sharpe为0.8799、盈亏平衡单边费率8.6018bps。方向以短空为主，但HAC p值为0.6929且Holdout末段与模式口径不完全一致，仍需成本和参数稳健性复核。
- **应避开类型**：不宜把静态候选中的高Sharpe反向策略直接视为稳定优势；例如SAR_EMA120_Rev@LongOnly的候选Sharpe为3.407，但开发主策略和Holdout显示的方向与策略并非同一口径。避免忽视夜盘开盘跳空和手续费滑点，并避免仅凭17笔Holdout交易认定策略已稳健。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测且尚无已记录策略。建议将小时线ZScore_Fixed3@ShortOnly与ZScore_Revert@ShortOnly列为优先复核对象，先做手续费、滑点、参数扰动及分段稳定性检验；满足成本与稳健性要求后再考虑提拔。日线暂不提拔，保持观察并复核开发期与Holdout分化。
- **风险提示**：小时线dev_be_bps为4.49bps，低于6bps：仅适合低手续费/极低滑点账户；Holdout模式盈亏平衡单边费率为8.6018bps，末段策略为25.3913bps，成本承受能力口径存在差异。
- **风险提示**：小时线开发期OOS Sharpe为0.3795、HAC p值为0.6929，统计显著性不足；Holdout末段17笔交易虽有Sharpe 1.317，但样本仍有限。
- **风险提示**：日线Walk-Forward OOS Sharpe为-1.3526、Calmar为-0.8175，证据等级为D_No_Edge；Holdout末段7笔交易为正，但Holdout模式Sharpe为-0.4909且一致性标记为false，存在结果不稳定及过拟合风险。
- **风险提示**：小时线night_open_gap_share为0.4902、overnight_var_ratio为0.341，夜盘开盘跳空与隔夜波动占比不可忽略，需纳入风险控制和成交假设。
- **风险提示**：日线与小时线corr_vol_absret分别为0.3801和0.4782，量增伴随绝对收益扩大；应关注波动突增时的滑点和止损执行风险。

---

# 尿素主连（KQ.m@CZCE.UR）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`无夜盘隔夜跳空型` · `弱持续高影线` · `小时反复切换` · `反向空头候选占优` · `小时实测摩擦敏感`
- **一句话总结**：尿素整体缺乏显著长记忆，日线优先观察抗摩擦尚可但收益证据偏弱的CCI正空头，小时反向突破与量价策略开发期突出，但已盲测的OBV反空头优势明显收窄，仅宜低成本跟踪。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1749根、小时线8743根，零成交比例均为0，has_quality_alert均为false，开发期及Holdout质量均为Clean，不触发数据质量避雷。日线平均成交量186793.82、平均持仓量157417.22；小时线分别为37367.31、160527.7，具有持续交易基础。开发期均成交量分别为186687.47和37303.0，但成交量不能替代盘口深度及实际滑点验证，尤其小时策略的实测费率空间较薄。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4781，vr_5为0.9458、vr_20为1.014，对应p值0.3821和0.926；er_20_mean为0.2325，runs_z为0.7089、p值0.4784，整体更接近低效率随机波动，而非稳定趋势或强显著回归。小时hurst_dfa为0.4933，vr_5为0.9678、vr_20为0.9542，对应p值0.2741和0.518，也不足以确认显著均值回归；er_20_mean为0.2679，但runs_z为3.5511、p值0.0004，提示收益符号切换偏频繁。策略上应区分统计弱持续性与局部可交易趋势：小时MA_Cross、MACD的正向候选仍有开发期支持，不能一概反做。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2841和0.2878，overnight_var_ratio分别为0.3094和0.3138，跨交易时段跳空风险不可忽视。小时数据明确has_night_session为false，night_cc_var_share和night_open_gap_share均为0，因此不能解释为夜盘主导。两周期wick_ratio_med分别为0.5652和0.5833，影线较多，追价突破容易受到往返波动干扰。小时ret_skew为-0.6285、tail_kurt_winsor为3.2968，需防范负向尾部；两周期arch_lm5_p均为0，波动具有聚集性。
- **量仓博弈与投机度**：日线spec_ratio_med为0.997，小时为0.1569，两个周期的成交与持仓统计尺度不同，不宜直接据此比较投机强弱。日线corr_ret_doi为0.0378、corr_doi_next_ret为-0.024，小时分别为0.0191和0.0017，量仓变化对方向的线性解释力有限。corr_vol_absret日线为0.2793、小时为0.418，成交量与波动幅度的关联强于持仓变化与后续方向的关联；量价共振应依赖策略实测，而非把增仓机械解释为上涨或下跌。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=54` ｜ `mean_reversion=70` ｜ `breakout=57` ｜ `volume_combo=62`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先观察均值回归类CCI@ShortOnly，参数(20,100)，其实际behavior为mr_like，不能因latest_train_direction为trend而归入趋势类。3折WF的OOS Sharpe为0.2568、Calmar为0.1671、交易22笔，dev_be_bps为19.29；Holdout延续同一策略，Sharpe为0.1195、Calmar为0.0827、交易5笔、胜率0.6、盈亏平衡单边费率15.9308 bps，方向一致但收益强度有限。反做可作为后续扩展：静态DPO_Rev@LS的Sharpe为1.178、Calmar为0.757、51笔；SAR_EMA120_Rev@LS为1.0、1.256、25笔，分别支持均值回归类和量价共振类候选，但均无输入所示的对应独立Holdout结果，不能替代已验证的CCI。当前属于P1稳健观察，不宜仅凭静态排名直接上线反向组合。
- **应避开类型**：避免把DPO_Rev、HULLMA_Rev、HCL_Rev或SAR_EMA120_Rev的静态高Sharpe直接当作盲测结论。趋势库HULLMA_Rev和突破库HCL_Rev的实际behavior均为mr_like，不构成正向趋势或追突破适配证据。SAR_EMA120_Rev@ShortOnly虽胜率为1.0，但仅12笔，需防小样本与筛选过拟合。未提供ATRBandGrid、PercentStepGrid、BollingerGrid的候选实证，不据均值回归类得分直接推荐网格。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=64` ｜ `mean_reversion=47` ｜ `breakout=67` ｜ `volume_combo=60`
- **优先大类**：breakout, volume_combo ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：按P2低费率备选管理：已有直接Holdout对应的是最新折OBV_Rev@ShortOnly，而非开发期主策略DKX@LS。整体WF OOS Sharpe为0.5203、Calmar为0.4991、交易205笔、dev_be_bps为8.67；最新折OBV反空头Holdout Sharpe为0.2271、Calmar为0.2294、71笔、胜率0.7324，但hold_last_be_bps仅2.4071，模式口径也仅2.9465 bps，故仅适合低手续费/极低滑点账户。下一轮独立验证优先考察突破类Donchian_Filtered_Rev@ShortOnly：静态Sharpe为1.089、Calmar为0.726、84笔、be_bps为28.23；其属于反突破回归行为，尚无对应Holdout结果。趋势类MA_Cross@LS静态Sharpe为0.804、306笔、be_bps为9.33，可作正向对照组，不应把本周期全部策略统一反做。
- **应避开类型**：暂不批准台账中的OutsideBar_Rev@LS直接实盘：输入未给出该具体策略的开发期与Holdout表现，不能用Donchian反突破的结果代证。避免在常规成本账户上线OBV_Rev@ShortOnly，其Holdout盈亏平衡单边费率仅2.4071 bps。ADTM_Rev@LS的be_bps为5.0、RSI_Rev@ShortOnly为4.38，均仅适合低手续费/极低滑点账户；且ADTM_Rev实际behavior为trend_like，不应因归属均值回归策略库就当作纯回归策略。不要把DKX@LS的开发期主策略身份误当作最新折OBV的同策略盲测验证。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待实盘，已记录的小时“反OutsideBar多空”应保留为待验证候选，暂不转实盘，也不凭其他反突破指标的成绩直接替换上线。优先建立日线CCI正空头的模拟跟踪，核验成交与成本后再决定是否小规模试运行；其相对小时已验证方案具有更厚的费率空间，但并非高确定性收益策略。小时OBV反空头降为P2低费率备选，先记录真实滑点；将Donchian_Filtered反空头、日线DPO反多空及SAR_EMA120反多空列入新增独立样本验证队列，未通过前不作为台账首选实盘指标。
- **风险提示**：两个周期虽均为B_Survive_3bps，但WF收益显著性不足：日线oos_hac_pval为0.7076，小时为0.4076；不能把正Sharpe解释为已确认的稳定超额收益。
- **风险提示**：日线CCI开发期22笔、Holdout仅5笔，Sharpe由0.2568降至0.1195，Calmar由0.1671降至0.0827；费率空间尚可不等于收益强度充分，需继续积累独立交易样本。
- **风险提示**：小时最新折OBV_Rev@ShortOnly的静态候选Sharpe为0.868、be_bps为15.8，而Holdout Sharpe为0.2271、be_bps为2.4071，显示明显样本外衰减和筛选过拟合风险，但并非Holdout大亏。仅适合低手续费/极低滑点账户，不能依靠开发期8.67 bps的整体WF费率空间替代盲测成本校验。
- **风险提示**：小时is_consistent_last_eq_mode为false，开发期主策略为DKX@LS，最新折为OBV_Rev@ShortOnly；hold_last与hold_mode必须分口径解读，不能拼接为单一固定策略的连续业绩。
- **风险提示**：日线SAR_EMA120_Rev@ShortOnly静态胜率为1.0但仅12笔，DPO_Rev@ShortOnly为25笔；高胜率与高费率空间仍可能受小样本及候选筛选影响，尚缺这些具体策略的独立Holdout证据。
- **风险提示**：小时无夜盘，但overnight_var_ratio为0.3138，wick_ratio_med为0.5833；跨时段跳空与影线反复仍可能使止损及反向进场成交偏离回测假设。
- **风险提示**：ShortOnly候选应依据其自身开发期与Holdout一致性评价，而非仅按是否跑赢Buy&Hold淘汰；当前主要限制是证据强度、具体策略盲测缺口及实测摩擦，而不是单边方向本身。

---

# 工业硅主连（KQ.m@GFEX.si）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`负收益漂移与空头偏向` · `日线开发期无稳定优势` · `小时级反做空头占优` · `影线偏长且波动带跳空成分` · `小时策略对交易摩擦敏感`
- **一句话总结**：日线开发期与Holdout均未验证出稳定优势，而小时线MACD_Rev@ShortOnly在开发期与Holdout方向一致并取得正收益，但显著性和成本缓冲仍有限，宜作为观察与扩指标候选而非直接扩大实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量208767.18、平均收盘持仓量170019.69；小时线均成交量41771.4、平均收盘持仓量172205.47。两个周期zero_vol_ratio均为0且has_quality_alert为false，Holdout数据质量均为Clean，未见输入所示的零成交或质量告警；小时线成交量低于日线统计口径，策略实用性仍需结合其交易频率和摩擦评估。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5501，vr_5为0.9154、vr_20为1.0054，er_20_mean为0.2588，runs_z为1.1267（runs_p为0.2599），显示持续性信号不强、较长窗口VR接近1。小时线hurst_dfa为0.5164，vr_5为0.9295、vr_20为0.8508，er_20_mean为0.2468，runs_z为4.1769（runs_p为0.0）；小时线更偏短周期回归特征，且开发与Holdout都支持反做空头候选，但统计特征并不等同于策略显著性。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2905，vol_intraday_ann为0.2163、vol_gap_ann为0.1714，overnight_var_ratio为0.3855，natr_14_med为0.0213，wick_ratio_med为0.5912；日线波动包含一定隔夜方差，且影线占比较高。小时线vol_yz_ann为0.293、vol_intraday_ann为0.219、vol_gap_ann为0.1723，overnight_var_ratio为0.3824，natr_14_med为0.0086、wick_ratio_med为0.5909；小时线has_night_session为false，night_open_gap_share为0.0，不能将其解释为夜盘跳空驱动。两个周期各有12个jump_flag，存在跳变记录。
- **量仓博弈与投机度**：日线spec_ratio_med为0.9662，corr_ret_doi为0.0685、corr_doi_next_ret为-0.0012、corr_vol_absret为0.2967；小时线spec_ratio_med为0.1647，corr_ret_doi为0.0624、corr_doi_next_ret为-0.0092、corr_vol_absret为0.3452。同期收益与持仓变化相关性均较弱，持仓变化对下一期收益的相关性接近零；成交量与绝对收益呈正相关但幅度有限，量价信息类策略可作辅助验证，不足以单独支持方向判断。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=35` ｜ `mean_reversion=28` ｜ `breakout=32` ｜ `volume_combo=30`
- **优先大类**：趋势跟踪, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：不建议当前将某一类作为日线首选实盘策略。开发期主策略DMA@LS的OOS Sharpe为-0.5344、Calmar为-0.3792，证据等级D_No_Edge；Holdout对应末段策略Sharpe为-0.2715、Calmar为-0.4043，且与开发期模式不一致。静态候选中AROON@ShortOnly、OBV@ShortOnly等有较高Sharpe，但交易数仅7至8笔且盈亏平衡单边费率分别为328.0和250.82 bps，不能据此认定稳定优势。建议日线以观察和扩样本验证为主。
- **应避开类型**：避免将DMA@LS或静态Top候选直接视为已验证优势；开发期主策略和Holdout表现均为负，且开发与Holdout模式不一致。对少量交易的AROON@ShortOnly、OBV@ShortOnly等高Sharpe候选保持谨慎，其交易数偏少、盈亏平衡bps较高。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=69` ｜ `mean_reversion=77` ｜ `breakout=66` ｜ `volume_combo=63`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先观察MACD_Rev@ShortOnly：开发期OOS Sharpe为0.7184、Calmar为0.6478，66笔交易、胜率0.6515，dev_be_bps为12.32且dev_net_pnl_3bps为1081.67；Holdout与开发期策略一致，Holdout Sharpe为0.8616、Calmar为1.2389，38笔交易、胜率0.6579，hold_last_be_bps为7.0423。可将其作为小时级反做空头候选继续跟踪；RSI_Rev@ShortOnly等均值回归候选可作对照，不宜只凭静态候选排名替代主验证。
- **应避开类型**：谨慎使用不区分方向的正向多空模式：Holdout模式Sharpe为-0.182、Calmar为-0.208、hold_mode_be_bps为0.0，弱于末段一致策略。也避免把日线静态高Sharpe或小时线单一类别Top候选直接照搬为实盘结论；小时主策略Holdout盈亏平衡单边费率仅7.0423 bps，成本缓冲不宽。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为已实盘。建议优先在小时线扩展跟踪MACD_Rev@ShortOnly，并与现有小时反MA多头、WR空头策略分开评估；先核对实际手续费与滑点、做组合层面的增量验证，再决定是否替换或增加实盘权重。日线反ATR多头不应因静态候选排名而默认有效，日线当前以观察和继续验证为主。
- **风险提示**：日线证据等级为D_No_Edge：开发期oos_sharpe为-0.5344、oos_calmar为-0.3792；Holdout hold_last_sharpe为-0.2715、hold_last_calmar为-0.4043，is_consistent_last_eq_mode为false。
- **风险提示**：小时线虽为B_Survive_3bps且开发期与Holdout策略一致，但仅有2个Walk-Forward folds；开发期oos_hac_pval为0.3772，尚不能据此认定统计显著。
- **风险提示**：小时线MACD_Rev@ShortOnly的hold_last_be_bps为7.0423 bps，成本缓冲有限；实盘手续费和滑点接近该水平时，策略净表现可能明显承压。
- **风险提示**：小时线Holdout hold_last_max_dd_pct为0.128，仍需评估回撤承受能力；同期hold_mode_sharpe为-0.182，方向模式选择对结果影响明显。
- **风险提示**：日线若干静态高Sharpe候选交易数较少，例如AROON@ShortOnly为7笔、OBV@ShortOnly为8笔，且对应be_bps分别为328.0和250.82，静态排名不宜直接外推为可交易优势。

---

# 强麦主连（KQ.m@CZCE.WH）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`零成交占比偏高` · `低效率反转特征` · `小时级均值回归占优` · `量仓相关性偏弱` · `数据质量警报型`
- **一句话总结**：统计画像与开发期候选整体偏向反转/均值回归，但日线与小时线均触发严重数据质量警报且无独立 Holdout 实测，当前应暂缓策略提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为348.44、均持仓量为1585.4；小时线均成交量为69.69、均持仓量为1594.73。两个周期零成交占比分别为0.4147和0.4814，零收益占比分别为0.4455和0.5381，且均标记 has_quality_alert=true、test_validity=Test_Quality_Alert、test_dq_alert=Severe。尽管样本跨度较长，零成交与零收益异常使有效交易性及回测可信度显著受限，不能据名义均成交量认定流动性充裕。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa=0.4501、vr_5=1.0066、vr_20=0.8346、er_20_mean=0.2844、runs_z=3.3988；小时线 hurst_dfa=0.4513、vr_5=0.836、vr_20=0.7961、er_20_mean=0.269、runs_z=11.1627。两周期 DFA Hurst 均低于0.5，且小时线 VR 显示显著反转倾向；低 ER 与高 runs_z 也与趋势延续效率偏低相符。开发期候选中反转版本较多，但数据质量警报限制了这些特征及策略结果的可采信程度。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann=0.1855、overnight_var_ratio=0.6103、wick_ratio_med=0.5714，vol_gap_ann=0.1352；小时线 vol_yz_ann=0.1877、overnight_var_ratio=0.5626、wick_ratio_med=0.5，vol_gap_ann=0.1366。日线 jump_flag_count=56、小时线为57，且两周期 arch_lm5_p=0.0，显示波动聚集及尾部风险值得关注。小时线标记 has_night_session=false，night_open_gap_share=0.0；日线未提供 night_open_gap_share，不能据此推断夜盘开盘跳空占比。
- **量仓博弈与投机度**：日线 spec_ratio_med=0.1228、corr_ret_doi=0.0696、corr_doi_next_ret=0.0039、corr_vol_absret=0.2922；小时线 spec_ratio_med=0.0148、corr_ret_doi=0.0753、corr_doi_next_ret=-0.0155、corr_vol_absret=0.2692。收益与持仓变化相关性偏弱、持仓变化对下一期收益的相关性接近零，成交量与绝对收益仅呈有限正相关；结合较高零成交比例，量仓信号的稳健性需要谨慎验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert（Severe），无独立 Holdout 实测`）
- **四大类适配分 (0-100)**：`trend=5` ｜ `mean_reversion=8` ｜ `breakout=4` ｜ `volume_combo=3`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅作为后续复核假设，开发期主策略为 OBV_Rev@LS，OOS Sharpe=0.5024、Calmar=0.3139、仅12笔交易，HAC p值=0.3683；分类候选中 HULLMA_Rev@LS Sharpe=1.087、54笔、dev BE=64.0 bps，RSI_Rev@LS Sharpe=0.698、61笔、dev BE=31.74 bps。指标方向偏反转，但在严重质量警报、仅3折且 non_cash_fold_ratio=0.333、无 Holdout 实测的情况下，不应据此交易或提拔。
- **应避开类型**：暂避所有日线实盘策略提拔，尤其避免把 HULLMA_Rev 或 OBV_Rev 的开发期排名视为稳健证据。零成交占比0.4147、零收益占比0.4455，且测试有效性为 Severe 警报；主策略仅12笔、HAC p值0.3683，证据不足。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert（Severe），无独立 Holdout 实测`）
- **四大类适配分 (0-100)**：`trend=6` ｜ `mean_reversion=10` ｜ `breakout=5` ｜ `volume_combo=3`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若进入数据清洗后的模拟验证，优先检验 DPO_Rev@LS 与 DPO_Rev@LongOnly：开发期 Sharpe 分别为1.248和1.202，交易数分别为143和70；WF 主策略 BBI_Rev@LS 的 OOS Sharpe=1.4321、Calmar=1.596、211笔交易、HAC p值=0.0107，dev BE=20.74 bps。然而 latest fold 为 Cash_NoStrategy，non_cash_fold_ratio=0.333，且无 Holdout 实测；当前只能列为待验证候选，不构成交易建议。
- **应避开类型**：在修复数据质量前避开小时线全部策略实盘应用；尤其不能仅凭 BBI_Rev@LS 的 WF 数值或 DPO_Rev 的开发期表现认定稳健。零成交占比0.4814、零收益占比0.5381，测试有效性为 Severe 警报，且 WF 有2/3折未选出非现金策略。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测。暂不提拔或替换指标，先核查并处理两个周期的零成交、零收益与停盘异常，再进行修正后的滚动回测及独立 Holdout 验证；验证前仅可做模拟跟踪。
- **风险提示**：日线与小时线均 has_quality_alert=true，test_validity=Test_Quality_Alert，test_dq_alert=Severe，触发 P3 暂缓/避雷。
- **风险提示**：日线零成交占比0.4147、零收益占比0.4455；小时线零成交占比0.4814、零收益占比0.5381，异常数据可能显著影响信号和回测收益。
- **风险提示**：两个周期 holdout_to_2026_10_29 均为 null；Standard_Holdout 标签不等于已有独立 Holdout 成绩，当前不能判断开发期表现的样本外延续性。
- **风险提示**：日线 WF OOS 仅12笔交易且 HAC p值=0.3683；小时线虽有211笔交易且 HAC p值=0.0107，但 latest fold 为 Cash_NoStrategy、non_cash_fold_ratio=0.333，稳定性仍不足。
- **风险提示**：dev_be_bps 日线为98.42、小时线为20.74；这些开发期盈亏平衡成本数字不能替代质量修复和独立样本外检验。

---

# 早稻主连（KQ.m@CZCE.RI）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`极低流动性` · `零成交主导` · `表观反持续` · `非夜盘跳空型` · `双周期质量否决`
- **一句话总结**：早稻日线与小时线均呈表观反持续性，但大量零成交、极低持仓及双周期严重回测质量告警使静态回归收益不可直接采信，当前应维持空仓并列为P3暂缓/避雷。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量8.88、平均收盘持仓17.06，零成交比例0.8321、零收益比例0.8374；小时线均成交量1.78、平均收盘持仓17.03，零成交比例0.9079、零收益比例0.9145，成交连续性与可执行性均极弱。开发期均成交量分别仅10.46和2.09。尽管两个stat_profile的has_quality_alert均为false，WF的test_validity均为Test_Quality_Alert、test_dq_alert均为Severe，必须按回测质量红线否决，不能以历史跨度长或静态Sharpe为由放行。
- **趋势持续性 vs 均值回归**：日线hurst_dfa=0.4637、vr_5=0.8882、vr_20=0.7999，偏反持续，但VR检验p值分别为0.1003和0.1684，证据不强；runs_z=1.9492、runs_p=0.0513，也仅接近常用显著性边界。小时线hurst_dfa=0.4436、vr_5=0.761、vr_20=0.6672，对应p值为0.0和0.0001，runs_z=5.2124、runs_p=0.0，表观交替与回归特征更强。日线和小时线er_20_mean分别为0.4573和0.4784，但在大量零成交、零收益背景下，不宜据此认定为可交易的高效率趋势。统计上的回归倾向只能作为清洗后复核方向，不能替代真实成交验证。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.1753和0.1784，overnight_var_ratio分别为0.6562和0.5995，说明跳空成分相对重要。小时线明确has_night_session=false，night_cc_var_share=0.0、night_open_gap_share=0.0，因此不能称为夜盘驱动，应理解为非夜盘时段的跨交易间隔跳变风险。日线wick_ratio_med=0.4222、小时线为0.1798，但两周期natr_14_med均为0.0，结合大量静止价格，常规波动与影线指标的交易解释需降级。收益偏度分别为-3.8201和-5.0563，tail_kurt_winsor分别为13.0732和23.0921，需警惕稀疏交易背景下的负向尾部跳变。
- **量仓博弈与投机度**：两周期spec_ratio_med均为0.0，不能据此认定为正常、稳定的低投机市场，更可能受极低成交活跃度影响。日线corr_ret_doi=0.0476、corr_doi_next_ret=-0.0619，小时线分别为0.0305和-0.022，量仓变化对方向的支持较弱。corr_vol_absret日线为0.4367、小时线为0.3977，成交放大与价格变动存在正相关，但不足以建立量价共振优势；两周期volume_combo在静态前20名中均无入选策略。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert / Severe；实际Holdout结果缺失`）
- **四大类适配分 (0-100)**：`trend=3` ｜ `mean_reversion=4` ｜ `breakout=2` ｜ `volume_combo=0`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：P3暂缓/避雷，当前唯一可执行建议是Cash_NoStrategy。3折WF的non_cash_fold_ratio=0.0、OOS交易数=0、OOS Sharpe=0.0，不能解释为策略稳定或风险为零。若未来数据质量与流动性恢复，可仅将回归行为列为复核方向：静态ADTM@LongOnly的Sharpe=0.92、Calmar=1.443、交易24笔；BOLL@LS的Sharpe=0.867、Calmar=1.546，但仅6笔。趋势库中的DKX_Rev@LongOnly实为mr_like，Sharpe=1.053也仅有6笔，不能当作趋势跟踪优势。类别评分已施加质量否决，推荐类别仅表示后续研究顺序，不构成交易推荐。
- **应避开类型**：当前避开全部实盘指标及网格部署，尤其不能根据DKX_Rev@LongOnly、BOLL@LS等少量交易的静态高分直接上线。KDJ@LS虽然归入mean_reversion策略库，但behavior为trend_like，不能将其Sharpe=0.641视作纯回归证据；HCL_Rev与OutsideBar_Rev虽归入breakout库，实际为mr_like，也不证明正向突破有效。volume_combo无静态前20名入选证据。多头候选并非因未跑赢Buy&Hold而被否定，否决原因是严重数据质量告警、低流动性和缺少独立Holdout验证。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert / Severe；实际Holdout结果缺失`）
- **四大类适配分 (0-100)**：`trend=4` ｜ `mean_reversion=5` ｜ `breakout=3` ｜ `volume_combo=0`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：P3暂缓/避雷，维持Cash_NoStrategy。3折WF的non_cash_fold_ratio=0.0、OOS交易数=0、OOS Sharpe=0.0，没有可执行策略胜出。仅供修复数据后研究：WR@LS为mr_like，静态Sharpe=1.629、Calmar=4.914、交易41笔、be_bps=93.26；BBI_Rev@LS虽属于trend库，但行为为mr_like，静态Sharpe=1.805、Calmar=3.184、交易85笔、be_bps=35.83。二者只能提示表观回归线索，不能升级为实盘首选。小时线统计信号虽较日线明显，但零成交比例更高，故不赋予实际交易优先级。
- **应避开类型**：当前避开所有小时线实盘策略，特别是根据BBI_Rev、WR或PercentStepGrid静态收益部署回归及单手区间网格。PercentStepGrid@LS的Sharpe=1.36、交易35笔，无法证明稀疏成交环境下网格可持续成交。ATR_Breakout_Rev@LS与HCL_Rev@LS的behavior均为mr_like，其静态Sharpe分别为1.309和1.308，不代表正向突破获证。BBI_Rev@LongOnly的Sharpe=1.767同样不能绕过质量红线；并非排斥单边多头，而是缺少可靠执行与盲测证据。volume_combo缺少入选样本，不宜补配。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议从常规策略提拔队列转入数据质量与可交易性观察名单，不进入实盘，也不因静态排名追加指标。优先核验零成交、停滞报价及跳变记录，随后验证实际可成交性；只有质量告警解除且流动性具备可执行基础后，才以回归行为为研究线索重跑WF并补充独立Holdout，再开展模拟成交跟踪。当前虽标注Standard_Holdout，但截至2026-10-29两个周期的Holdout字段均为null，不能视为已有盲测通过。
- **风险提示**：双周期test_validity均为Test_Quality_Alert、test_dq_alert均为Severe，构成硬性质量否决；stat_profile中的has_quality_alert=false不能覆盖该结论。
- **风险提示**：日线与小时线零成交比例分别为0.8321和0.9079，平均持仓分别仅17.06和17.03；价格信号存在并不等于能够按回测价格成交。
- **风险提示**：双周期WF均为Cash_NoStrategy，OOS交易数均为0、Sharpe均为0.0、HAC p值均为1.0。零回撤是空仓结果，不是策略风险已被验证。
- **风险提示**：静态高分缺少独立验证：日线DKX_Rev@LongOnly的Sharpe=1.053仅来自6笔交易；小时线BBI_Rev@LS的Sharpe=1.805也没有Holdout结果支持，需警惕参数筛选、稀疏报价与样本偶然性造成的收益高估。
- **风险提示**：两个周期holdout_to_2026_10_29均为null，无法比较Dev OOS与Holdout的一致性，也不能虚构Holdout盈利或亏损。证据不足来自质量告警及盲测缺失，不应误称为短上市历史。
- **风险提示**：双周期dev_be_bps均为0.0，按低于6 bps的规则须注明“仅适合低手续费/极低滑点账户”；但本例该值来自空仓零交易，不是可交易策略的真实费率容量，低费率也不能解除质量与流动性否决。静态候选较高的be_bps同样不能替代成交验证。
- **风险提示**：小时线没有夜盘，night_open_gap_share=0.0；不得把日线0.6562、小时线0.5995的overnight_var_ratio解释为夜盘收益机会。

---

# 晚稻主连（KQ.m@CZCE.LR）AI 定量画像与策略适配卡

- **台账状态**：`未分类` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`零成交主导型` · `极低流动性` · `小时线表观回归` · `非夜盘跳变风险` · `双周期质量红灯`
- **一句话总结**：晚稻主连日线与小时线均被实证流程标记为严重数据质量异常，小时线虽呈表观均值回归、静态候选偏向StochRSI与ADTM，但无法排除大量零成交和价格停滞的污染，双周期均应空仓暂缓。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量232.21、均持仓278.65，小时线分别为46.45和285.06；开发期均成交量分别为273.87和54.67，流动性极弱。日线零成交占比80.32%、零收益占比81.34%，小时线进一步升至86.70%和88.15%，存在大量无成交及价格停滞观测。虽然两周期stat_profile.has_quality_alert均为false，但实证流程均为Test_Quality_Alert且test_dq_alert=Severe，应按更严格的回测质量红线处理。不能用名义样本长度或静态收益替代真实可成交性验证。
- **趋势持续性 vs 均值回归**：日线hurst_dfa=0.5153，vr_5=0.9128、p=0.3618，vr_20=1.0128、p=0.941，未显示可靠的持续趋势或方差比回归证据；er_20_mean=0.5321，但在大量零收益背景下不能直接解读为可交易趋势效率。日线runs_z=2.8749、p=0.004，提示符号切换偏多。小时线hurst_dfa=0.4931，vr_5=0.7208、p=0.0002，vr_20=0.6599、p=0.0159，acf_1=-0.1437，runs_z=5.1605，配合er_20_mean=0.4384，表观上更偏短周期反持续与回归；但零成交和陈旧价格可能显著污染这些统计量，不能直接据此部署反转策略。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann=0.1793、隔夜方差占比0.5296，小时线分别为0.1781和0.4623，说明非连续交易时段的价格变化不可忽视。小时线明确has_night_session=false，night_cc_var_share与night_open_gap_share均为0.0，不能将隔夜风险描述成夜盘主导。日线与小时线wick_ratio_med分别为0.4212和0.4059，natr_14_med均为0.0，结合79次和82次跳变标记，更应警惕长期静止夹杂离散跳变，而非将影线机械视作可成交的回归机会。收益偏度分别为-1.7339和-2.0815，截尾峰度分别为16.8994和21.2172，左尾及厚尾风险明显。
- **量仓博弈与投机度**：两周期spec_ratio_med均为0.0，应结合大量零成交理解，不能据此确认存在稳定的低投机交易结构。日线corr_ret_doi=0.0285、corr_doi_next_ret=-0.1198，小时线分别为0.0819和-0.0337，量仓方向关联较弱，且未提供可支持稳定预测能力的检验证据。corr_vol_absret日线为0.3373、小时线为0.2681，显示成交活跃与价格变动幅度存在正相关，但不足以支持OBV等量价策略；当前也没有volume_combo静态入围证据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert / Test_Quality_Alert（Severe）/ P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=2` ｜ `mean_reversion=4` ｜ `breakout=1` ｜ `volume_combo=0`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：四类评分已施加严重质量降级，均为极低分；mean_reversion仅列为数据修复后的优先复核方向，不代表交易推荐。3折WF的主策略及最新折均为Cash_NoStrategy，非空仓折占比0.0，OOS交易0笔、Sharpe=0.0，不存在可确认的动态交易优势。静态前20中mean_reversion占13席，StochRSI@ShortOnly的behavior为mr_like，Sharpe=1.218、Calmar=28.631，但只有9笔交易、胜率0.222；ADTM@ShortOnly的Sharpe=0.857、11笔交易。这些仅支持探索正向空头回归候选，不支持上线。截止2026-10-29的Holdout字段为null，无法检验开发期与独立盲测的一致性。
- **应避开类型**：当前避开全部实盘技术策略，尤其不能把StochRSI@ShortOnly的高Calmar当作稳健证据。DMI@ShortOnly虽有Sharpe=0.691，但仅6笔交易；ATR_Breakout@LS的Sharpe仅0.115，反做版本为-0.115，均不足以支持突破或反向突破。volume_combo没有前20候选，区间网格也没有独立候选证据，不应从均值回归类别排名外推。ShortOnly不因单边形式而被否定，暂缓依据是质量异常、成交不足和缺失Holdout，而非与Buy&Hold的比较。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert / Test_Quality_Alert（Severe）/ P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=1` ｜ `mean_reversion=4` ｜ `breakout=0` ｜ `volume_combo=0`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：mean_reversion仅是质量修复后的研究排序，不能把小时线显著小于1的VR直接转成可交易优势。3折WF全部空仓，非空仓折占比0.0，OOS交易0笔、Sharpe=0.0。静态前20中mean_reversion占13席：StochRSI@LS明确为mr_like，Sharpe=0.704、Calmar=1.426、17笔交易、be_bps=85.28；ADTM@ShortOnly的Sharpe=0.620、17笔交易、be_bps=33.76。可在修复后模拟比较正向LS与ShortOnly，但当前方向必须维持Cash_Observe。Holdout为null，没有可用于确认方向和收益稳定性的独立实测。
- **应避开类型**：避开依赖频繁成交的反转、单手网格和量价共振部署，零成交占比86.70%使理论信号与实际成交可能严重脱节。HULLMA@LS虽有Sharpe=0.597、20笔交易，也不能绕过质量红线；DMA_Rev@LS的Sharpe=-0.184、be_bps=0.0，不应因统计回归倾向而机械反做趋势指标。breakout与volume_combo均无前20入围，缺乏正向实证支持。不得将本例StochRSI的mr_like行为泛化到经典KDJ、DPO、RSI交叉版，正反向选择须依各自behavior与后续独立检验确定。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为未分类且无已记录策略，建议标记为质量隔离、暂不纳入实盘候选池，不做指标扩充或策略替换。先核验零成交、价格停滞及跳变记录，并验证真实成交与报价条件；核验完成前最多保留模拟观察，不用静态排名提拔策略。后续仅在数据质量及流动性达到可验证条件后，重跑WF与独立Holdout，再复核StochRSI、ADTM的正向LS及ShortOnly候选。虽然数据层级标记Standard_Holdout，但实际Holdout为空，不能将其写成已通过盲测；本品种也不是ShortHistory_Exploratory。
- **风险提示**：双周期test_validity均为Test_Quality_Alert、test_dq_alert均为Severe，证据等级均为U_Short_or_Alert；这足以触发P3暂缓/避雷，不受stat_profile.has_quality_alert=false的影响。
- **风险提示**：日线与小时线零成交占比分别为80.32%和86.70%，开发期均成交量仅273.87和54.67；静态回测中的信号价格不代表能够按该价格成交，理论盈亏平衡费率无法覆盖未建模的流动性约束。
- **风险提示**：两周期dev_be_bps均为0.0，但源于Cash_NoStrategy且OOS交易数为0，不能解释为已测得的可交易策略费率上限。对真实交易候选，若be_bps<6 bps，仅适合低手续费/极低滑点账户；本例日线ATR_Breakout_Rev@LS和小时线DMA_Rev@LS均为0.0且Sharpe为负，低成本也不足以构成推荐理由。
- **风险提示**：日线StochRSI@ShortOnly的Sharpe=1.218、Calmar=28.631仅来自9笔交易，小时线StochRSI@LS的Sharpe=0.704仅来自17笔交易；交易样本稀少且质量异常，存在参数筛选、少数跳变驱动及过拟合风险，不能把静态最优当成WF胜出。
- **风险提示**：两个周期截至2026-10-29的Holdout记录均为null，缺少开发期与盲测一致性证据；统计画像结束于2026-01-16，不能推断其后至2026-10-29的真实收益或流动性表现。
- **风险提示**：日线与小时线WF均为全程空仓，OOS最大回撤0.0、Sharpe=0.0仅说明没有交易，不代表策略低风险或具备抗摩擦能力。
- **风险提示**：小时线无夜盘，night_open_gap_share=0.0，但隔夜方差占比仍为0.4623；日线隔夜方差占比为0.5296，不能因无夜盘而忽视跨交易时段跳变及无法及时退出的风险。

---

# 普麦主连（KQ.m@CZCE.PM）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`极端稀疏成交` · `零收益停滞主导` · `间歇跳变厚尾` · `小时线表观回归` · `双周期质量否决`
- **一句话总结**：普麦双周期均被V3.1判定为严重数据质量告警，极高零成交与零收益比例使趋势、回归及静态高Sharpe均缺乏可交易性支撑，当前只接受空仓观察，列为P3暂缓/避雷。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2604根、小时线13017根，历史长度不短，但日线均成交量仅0.53、小时线仅0.11，平均收盘持仓量均为3.6；开发期均成交量分别为0.62和0.12，无法支持流动性充裕或可扩容判断。日线零成交比例0.9224、零收益比例0.927，小时线分别高达0.9741和0.977。虽然两个stat_profile.has_quality_alert均为false，但两周期test_validity均为Test_Quality_Alert、test_dq_alert均为Severe，应以实证质量闸门否决交易准入。四类适配评分均记0分，表示质量门槛未通过，不是对静态候选收益的重新估计。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4407，vr_5为0.9467、vr_20为0.8215，但对应p值0.5858和0.3367，不能据此确认显著均值回归；runs_z为2.6205、runs_p为0.0088，提示收益符号交替倾向。小时线hurst_dfa为0.4454，vr_5为0.8212、vr_20为0.7474，对应p值0.0011和0.0148，acf_1为-0.096，runs_z为3.1266、runs_p为0.0018，表观反持续性更明显。日线与小时线er_20_mean分别为0.5918和0.6852，但在零收益占绝大多数的序列中，较高效率比可能反映少量离散跳变，不能直接解读为连续、可成交的趋势。小时线回归信号也可能受到稀疏成交和陈旧价格影响，尚不足以支持反做实盘。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.1626和0.1614，vol_gap_ann分别为0.1363和0.1378，overnight_var_ratio分别为0.6795和0.591，显示输入定义下的跨时段缺口方差占比较高。小时线明确has_night_session=false，night_cc_var_share和night_open_gap_share均为0.0，因此不能称为夜盘主导。两周期natr_14_med均为0.0，wick_ratio_med分别为0.0204和0.0，不能把低影线比例解释为盘口平滑或低滑点。日线与小时线jump_flag_count分别为86和88，tail_kurt_winsor分别为23.7947和60.1188，表现为大量静止记录与少量厚尾跳变并存，连续止损和突破成交假设均需审慎。
- **量仓博弈与投机度**：两周期spec_ratio_med均为0.0，结合极低成交量，更适合解释为典型时段交易活动不足，而不是资金结构稳定。日线corr_ret_doi为0.1098、corr_doi_next_ret为-0.0083，小时线分别为0.0608和-0.0262，未显示足够明确的量仓方向预测依据。corr_vol_absret分别为0.5845和0.5855，说明成交放大与绝对收益变动存在同向关联，但在极端稀疏样本下不能据此推导OBV或量价共振策略具有稳定优势，更不能推断机构增仓或多空主导。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert / Severe；P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=0` ｜ `mean_reversion=0` ｜ `breakout=0` ｜ `volume_combo=0`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：上述类别仅表示数据修复后的静态复核顺序，不构成交易推荐。3折WF主策略及最新折策略均为Cash_NoStrategy，non_cash_fold_ratio为0.0，OOS Sharpe为0.0、交易数为0、HAC p值为1.0；截至2026-10-29的Holdout字段为null，不能宣称存在独立盲测验证。趋势库静态候选MACD@LS的Sharpe为1.154、Calmar为1.948，但仅9笔交易；TRIX@LS的Sharpe为0.875、交易数10。回归库CCI@LS的Sharpe为0.573、交易数8。它们只能保留为研究线索，当前最优执行方案仍为空仓。
- **应避开类型**：暂停全部四类策略实盘，包括单手区间网格，不能由低波动中位数推断可反复成交。trend类虽有10个Top20席位，但GUPPYMA_Rev@LS实际为mr_like，不能把其Sharpe 0.903归因为顺势能力；breakout类4个席位中的Turtle_Rev、Donchian_Filtered_Rev、ATR_Breakout_Rev亦均为mr_like，不能视作正向突破证据。volume_combo没有Top20候选。MACD等少量交易上的高分存在选择偏差及过拟合风险，未获有效WF与Holdout确认；缺少Holdout不能写成Holdout亏损。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert / Severe；P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=0` ｜ `mean_reversion=0` ｜ `breakout=0` ｜ `volume_combo=0`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：上述类别只作为数据修复后的探索顺序，其中breakout优先复核反做的回归行为，并非推荐正向追突破。3折WF主策略及最新折均为Cash_NoStrategy，non_cash_fold_ratio为0.0，OOS Sharpe为0.0、交易数为0；最新训练方向trend不构成交易授权。静态mean_reversion占Top20的11席：StochRSI@LS为mr_like，Sharpe 0.985、Calmar 1.478、35笔交易、胜率0.171；RSI_Rev@LS为mr_like，Sharpe 0.874、18笔交易。breakout库HCL_Rev@LS亦为mr_like，Sharpe 1.012、Calmar 1.328、19笔交易。均仅可作为研究线索，截至2026-10-29无可用Holdout结果，当前继续空仓。
- **应避开类型**：暂停正向突破、反向突破、回归网格及量价策略实盘。Supertrend_Rev@LS和BBI_Rev@LS虽属trend策略库，输入行为均为mr_like，不应按顺势优势解释；HCL_Rev的静态高分也不能绕过严重质量告警。OBV_Rev@LS仅Sharpe 0.346、Calmar 0.268，且成交数据极度稀疏，无量价共振首选依据。StochRSI@LongOnly的Sharpe为0.852、17笔交易，不因单边模式或Buy&Hold比较而直接否定，但同样受质量与独立验证缺失约束。静态排名不足以判断正向或反做、LS或单边谁更稳健，禁止据此选优上线，防范小样本选择偏差和过拟合。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待回测且无已记录策略，建议转为质量隔离观察，不提拔至待实盘，也不扩大指标搜索。先核查主连数据、零成交记录、价格更新与实际可成交条件，再对有效交易样本重建统计和回测；数据合格后优先模拟跟踪日线MACD及小时线回归行为候选，并补充独立Holdout验证。两个周期虽标记Standard_Holdout，但Holdout结果均为null，不属于ShortHistory_Exploratory，也不能视为已通过盲测。只有流动性、数据质量及含摩擦验证均合格，才重新讨论策略适配与实盘准入。
- **风险提示**：质量红线：日线与小时线test_validity均为Test_Quality_Alert、test_dq_alert均为Severe；stat_profile.has_quality_alert=false不能抵销这一告警，双周期均必须维持P3暂缓/避雷。
- **风险提示**：成交与容量风险：日线及小时线零成交比例分别为0.9224和0.9741，开发期均成交量分别仅0.62和0.12，平均收盘持仓量均为3.6；静态回测成交价不能直接视为真实可获得的成交。
- **风险提示**：证据不足：两个周期WF均为3折、非空仓折占比0.0、OOS交易数0、HAC p值1.0；Sharpe 0.0和最大回撤0.0来自空仓，不能作为稳健盈利或低风险证明，Holdout均缺失。
- **风险提示**：摩擦筛选：两周期dev_be_bps均为0.0，低于6 bps，按门槛须标注“仅适合低手续费/极低滑点账户”；但此处数值对应零交易空仓，并非有效策略的盈亏平衡费率，低成本账户也不能解除质量禁入。Holdout缺失，无法核验hold_last_be_bps。
- **风险提示**：静态抗摩擦值不等于实盘容量：日线MACD的be_bps为279.21但仅9笔交易，小时线HCL_Rev为125.59但仅19笔交易；这些数值不能抵消零成交、成交不确定性及缺乏独立验证的风险。
- **风险提示**：跳变与回归伪象：日线、小时线零收益比例分别为0.927和0.977，tail_kurt_winsor分别为23.7947和60.1188；小时线VR显著低于1也可能受陈旧价格影响，不能直接推导可实现的回归套利。
- **风险提示**：胜率与方向不能单独决策：小时线StochRSI@LS胜率0.171，HCL_Rev@LS胜率0.842，但两者均缺乏可用Holdout验证；既不能据高胜率优先上线，也不能仅因单边结构或未跑赢Buy&Hold而否定策略。

---

# 棉纱主连（KQ.m@CZCE.CY）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率震荡` · `静态候选偏空` · `夜盘开盘跳空突出` · `小时信号摩擦敏感` · `滚动优势未确立`
- **一句话总结**：棉纱日线偏弱回归、小时线方向交替较多，静态候选呈偏空结构，但双周期滚动样本外均无稳定优势，日线末折策略的Holdout亮点尚不足以支持实盘，当前宜暂停台账中的小时SAR多空上线。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2229根、小时线15391根，历史均成交量分别为6764.83和979.72，均持仓量分别为6918.62和7037.38；开发期均成交量分别为6043.36和876.52，小时执行应重视盘口深度与实际滑点，不能仅凭均量认定流动性充裕。日线、小时零成交比例分别为0.0372、0.0388，零收益比例分别为0.0516、0.0827，均有26个跳变标记；但has_quality_alert均为false，开发期与Holdout质量标记均为Clean，不属于质量异常强制淘汰。双周期均为Standard_Holdout，弱证据主要来自交易表现而非短历史。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4873，vr_5/vr_20为0.9398/0.9237，对应p值0.4935/0.6254，er_20_mean为0.233，runs_z为0.1982、p值0.8429，整体接近随机游走并略偏回归，不能宣称存在显著均值回归优势。小时hurst_dfa为0.4833，vr_5/vr_20为0.9724/0.9677，对应p值0.3373/0.6592，er_20_mean为0.2482；runs_z为6.6138、p值为0.0，提示方向交替偏多，但并不自动转化为可盈利回归策略。小时静态DMI等趋势候选较强，与全样本统计并不矛盾，需由分阶段交易验证。
- **波动、夜盘跳空与毛刺**：日线、小时vol_yz_ann分别为0.1967、0.196，overnight_var_ratio分别为0.2589、0.2647，跨时段跳空风险不可忽略。小时存在夜盘，night_cc_var_share为0.4056，night_open_gap_share为0.6644，夜盘开盘是跳空风险的重要来源，但不能将其误读为全部波动均由夜盘主导。日线、小时wick_ratio_med分别为0.572、0.5556，影线占比较高，追突破需防假信号；收益偏度分别为-1.4571、-2.1261，下行尾部风险明显。ARCH检验p值分别为0.0、0.0004，提示波动聚集。
- **量仓博弈与投机度**：日线、小时spec_ratio_med分别为0.8582、0.1017，属于不同周期口径，不能直接据此推断参与者身份。corr_ret_doi分别为0.1127、0.1104，涨跌与增减仓仅弱正相关；corr_doi_next_ret分别为0.0451、-0.009，持仓变化对下一期收益的线性预测信息很弱。corr_vol_absret分别为0.1935、0.2544，放量与波动扩大有一定关联，小时更明显，但不足以证明量价共振策略具备稳定方向优势。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=22` ｜ `mean_reversion=34` ｜ `breakout=28` ｜ `volume_combo=25`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：上述类别仅为研究优先级，不代表实盘推荐。3折WF主策略OutsideBar_Rev@LS，OOS Sharpe为-0.3118、Calmar为-0.147，40笔交易，HAC p值0.5569，未形成可确认优势。末折StochRSI@LS在334根Holdout上Sharpe为1.1765、Calmar为1.9447，19笔、胜率0.7368、盈亏平衡单边费率39.8392bps，值得冻结参数继续模拟；但它与开发期主策略不一致，主策略Holdout Sharpe为-0.1739，不能以末折亮点覆盖整体负证据。静态候选中CCI@ShortOnly的Sharpe为0.769、22笔，ATR_Breakout_Rev@ShortOnly为1.201、仅6笔，可作为偏空回归方向的复核对象，均未获得输入所示独立Holdout支持。
- **应避开类型**：避免直接上线OutsideBar_Rev@LS，亦不应将ATR_Breakout_Rev@ShortOnly的6笔全胜视为可靠突破优势：其behavior为mr_like，实质是反向回归行为。趋势库的MA_Cross_Rev@ShortOnly静态Sharpe为0.688，也属于mr_like，不能据此提高正向趋势评价；量价类SAR_EMA120_Rev@ShortOnly虽有0.979的静态Sharpe，但仅13笔且缺独立验证。RSI@ShortOnly虽归入mean_reversion库，输入behavior为trend_like，不应误作经典回归证据。WF开发期dev_be_bps为0.0、3bps净收益为-4367.91，不具备已验证的成本安全垫。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=29` ｜ `mean_reversion=18` ｜ `breakout=33` ｜ `volume_combo=24`
- **优先大类**：breakout, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅建议以正向ShortOnly作为下一轮研究方向，不建议立即交易。静态DMI@ShortOnly的Sharpe为0.961、214笔、盈亏平衡费率9.94bps，但滚动WF Sharpe为-0.3313、Calmar为-0.1436，365笔、HAC p值0.5513，说明静态排名未转化为稳定样本外收益。同一DMI策略在2309根Holdout上Sharpe仅0.098、Calmar为0.0789，95笔，盈亏平衡单边费率仅0.4656bps，仅适合低手续费/极低滑点账户，且当前仍不值得上线。突破类Keltner@ShortOnly静态Sharpe为0.761、33笔、42.26bps，ATR_Breakout@ShortOnly为0.695、28笔、47.8bps，成本缓冲优于高换手候选，可优先补做冻结参数的独立验证，而非直接替换为实盘策略。
- **应避开类型**：暂缓台账中的SAR多空：输入未提供该具体策略的有效WF及Holdout证据，SAR_EMA120@ShortOnly也不能替代其验证。避免仅凭静态DMI排名认定可交易，存在选择过拟合或阶段依赖风险。DMI@LS、MA_Cross@ShortOnly、ADTM@ShortOnly、RSI@ShortOnly的静态盈亏平衡费率分别为4.92、4.65、3.17、2.19bps，仅适合低手续费/极低滑点账户。BOLL_Rev@ShortOnly和RSI@ShortOnly均标为trend_like，不能把它们的排名作为均值回归或单手网格有效的证据；输入也未展示网格候选的验证优势。量价类OBV@ShortOnly静态Sharpe为0.719、240笔、7.31bps，尚缺独立Holdout支持，不宜直接推广。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待实盘，建议将小时SAR多空转为暂停上线、模拟跟踪，不以本次静态候选榜直接替换上线。日线单独冻结StochRSI@LS参数，继续积累前瞻模拟样本，检验19笔Holdout亮点能否持续；小时优先复核Keltner@ShortOnly与ATR_Breakout@ShortOnly的独立样本外表现，并纳入实际成交滑点。只有滚动、独立验证与成本压力测试一致改善后，再讨论提拔实盘。当前P3依据是双周期D_No_Edge及成本脆弱性，而非数据质量异常。
- **风险提示**：双周期开发期WF均为负：日线Sharpe为-0.3118，小时为-0.3313；HAC p值分别为0.5569、0.5513，尚无稳定统计优势。
- **风险提示**：日线末折StochRSI@LS的Holdout Sharpe为1.1765，但仅19笔，且开发期滚动整体为负、主策略Holdout Sharpe为-0.1739，存在样本偶然性与事后挑选赢家风险，不能宣称已完成一致性验证。
- **风险提示**：小时DMI@ShortOnly从静态Sharpe 0.961降至滚动WF -0.3313，Holdout仅0.098，提示静态选择过拟合或市场阶段依赖；判断不建立在其是否跑赢Buy&Hold之上。
- **风险提示**：小时Holdout盈亏平衡单边费率仅0.4656bps，仅适合低手续费/极低滑点账户；双周期dev_be_bps均为0.0，开发期3bps净收益分别为-4367.91和-7188.63，不存在已验证的正成本缓冲。
- **风险提示**：日线ATR_Breakout_Rev@ShortOnly静态Sharpe为1.201，但仅6笔、胜率1.0；SAR_EMA120_Rev@ShortOnly也仅13笔，不应由小样本高胜率推导稳健收益。
- **风险提示**：小时开发期均成交量876.52，夜盘开盘跳空占比0.6644、收益偏度-2.1261，需单独核验成交容量、跳空止损偏离与尾部滑点，不能用回测盈亏平衡费率代替实盘执行评估。

---

# 棉花主连（KQ.m@CZCE.CF）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1day`
- **性格标签**：`日线温和趋势持续型` · `小时近随机高磨损型` · `夜盘跳空贡献较高` · `量仓同向但次期预测弱` · `日线开发期强于最新盲测`
- **一句话总结**：棉花日线存在温和持续性且趋势与突破策略开发期适配度较高，但最新持仓模式表现失真；小时线开发期无边际优势且盲测显著亏损，当前只宜优先观察日线、暂缓小时线实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为289097.02、平均收盘持仓量为390234.04，零成交占比为0；小时线平均成交量为39857.66、平均收盘持仓量为382574.89，零成交占比仅0.0004。两个周期均无质量告警，日线流动性更充裕，小时线虽成交量较低但整体交易连续性尚可；日线零收益占比0.0213，小时线为0.064，小时级别存在更多不变价或低信息增量样本。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5595、hurst_rs为0.6121，vr_5为1.0277且p值0.676，vr_20为1.1467且p值0.2777，er_20_mean为0.2439、runs_z为1.1503且p值0.25，显示中长期有温和持续性和一定趋势倾向，但VR证据并不显著，非强趋势市场。小时线hurst_dfa为0.5404、hurst_rs为0.5797，vr_5为0.9924、vr_20为0.976，均接近随机游走，er_20_mean为0.2469；runs_z为6.1949且p值为0，说明路径结构显著偏离随机，但不能单独据此认定为稳定趋势或稳定均值回归。结合KDJ的输入behavior_type为trend_like，小时KDJ经典交叉版不应被简单当作均值回归策略。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2052、vol_intraday_ann为0.1829、vol_gap_ann为0.0863，overnight_var_ratio为0.1821；小时线vol_yz_ann为0.2057、vol_intraday_ann为0.1763、vol_gap_ann为0.093，overnight_var_ratio为0.2178。小时线夜盘收盘波动占比night_cc_var_share为0.3715，夜盘开盘跳空贡献night_open_gap_share为0.5569，说明夜盘及开盘跳空对小时收益影响较大。日线jump_flag_count为36、小时线为37，wick_ratio_med分别为0.5926和0.5882，均显示上下影线和跳变风险不可忽略；日线natr_14_med为0.0156，小时线为0.0051。
- **量仓博弈与投机度**：日线spec_ratio_med为0.6698，明显高于小时线的0.0757，按该指标看日线投机参与特征更突出。corr_ret_doi日线为0.2386、小时线为0.194，收益与持仓变化同期呈弱正相关；corr_doi_next_ret分别为-0.0281和-0.0115，持仓变化对下一期收益的预测性接近于零。corr_vol_absret日线为0.332、小时线为0.4336，成交量与绝对收益正相关，且小时线更强，放量更多对应波动放大而非明确方向预测。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=68` ｜ `mean_reversion=60` ｜ `breakout=72` ｜ `volume_combo=50`
- **优先大类**：breakout, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：日线优先研究正向趋势与突破组合。开发期AROON@LS的Sharpe为1.184、Calmar为1.412，32笔交易，盈亏平衡单边费率为125.13bps；Donchian_Filtered@LS的Sharpe为1.093、Calmar为1.444，54笔交易，盈亏平衡单边费率为66.05bps；BOLL_Rev@LS开发期Sharpe最高为1.295，但仅13笔交易且盈亏平衡单边费率为377.68bps，虽可作为反做方向的研究候选，不宜直接作为首选。V3.1开发期OOS Sharpe为0.1822、Calmar为0.0891、52笔交易，dev_be_bps为8.6bps，说明仅有较弱但可存活的边际。需要特别警惕最新Donchian_Filtered@LS持仓模式Holdout Sharpe为-0.172、Calmar为-0.1112、年化收益为-5.45%、最大回撤为49%，而Holdout模式整体Sharpe为0.5086、Calmar为0.3953，接近Buy_and_Hold的0.5112和0.4554，因此建议先以低仓位模拟验证AROON/Donchian，并将BOLL_Rev作为辅助研究，不直接放量实盘。
- **应避开类型**：避免直接照搬最新Donchian_Filtered@LS或仅凭开发期Sharpe选择BOLL_Rev。Donchian开发期Sharpe为1.093但最新Holdout为负且is_consistent_last_eq_mode为false，存在模式失配；BOLL_Rev虽开发期Sharpe为1.295，但交易仅13笔、盈亏平衡单边费率高达377.68bps，统计稳定性和抗摩擦能力不足。日线台账中的DKX多空没有提供对应的WF与Holdout实证，不应仅凭已记录状态直接扩展实盘规模。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=34` ｜ `mean_reversion=20` ｜ `breakout=28` ｜ `volume_combo=38`
- **优先大类**：volume_combo, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：小时线不建议当前实盘采用任何方向。虽然开发期静态候选中SAR_EMA120@LS的Sharpe为1.067、Calmar为0.947，BOLL_RSI_Rev@LS的Sharpe为0.886、Calmar为1.196，且volume_combo进入Top20的策略数为10个，但V3.1主策略KDJ@ShortOnly开发期OOS Sharpe已为-0.2973、Calmar为-0.1111、净收益为-6948.18，Holdout进一步恶化至Sharpe -0.5597、Calmar -0.2549、年化收益-16.26%、最大回撤63.8%，说明开发期候选优势没有转化为盲测优势。SAR_EMA120和BOLL_RSI_Rev目前只能列为重新回测对象，不应据此替代失效的KDJ空头策略。
- **应避开类型**：避开KDJ@ShortOnly及其当前参数(14,3,3)，该策略开发期与Holdout方向一致但均为负，Holdout 235笔交易胜率仅0.3362。也不要因为SAR_EMA120@LS开发期Sharpe为1.067或BOLL_RSI_Rev@LS开发期Sharpe为0.886就直接实盘，这些静态候选缺乏输入中对应的独立Holdout结果；小时线Holdout模式Sharpe为-0.6881，而Buy_and_Hold为0.3843，整体策略失效风险明确。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘，已记录日线DKX多空。由于DKX在输入中没有独立的Walk-Forward与Holdout绩效，不建议直接扩指标或放量；应将日线作为唯一优先周期，先对AROON@LS和Donchian_Filtered@LS进行替换指标模拟与小规模验证，BOLL_Rev仅作为低频辅助候选。小时线标记为待回测提拔或淘汰，当前Cash_Observe，不进入实盘。日线整体仅属于低费率备选而非强Alpha首选，因为最新Donchian模式亏损且Holdout模式收益基本不超过Buy_and_Hold。
- **风险提示**：日线最新持仓模式Holdout Sharpe为-0.172、Calmar为-0.1112、年化收益为-5.45%、最大回撤为49%，且is_consistent_last_eq_mode为false，开发期与最新盲测存在明显模式不一致。
- **风险提示**：日线虽然获得B_Survive_3bps，但开发期OOS Sharpe仅0.1822、HAC p值为0.743，统计显著性不足；Holdout模式Sharpe为0.5086但略低于Buy_and_Hold的0.5112，不能视为明确超额收益。
- **风险提示**：小时线KDJ@ShortOnly的开发期OOS Sharpe为-0.2973，Holdout Sharpe为-0.5597，Holdout最大回撤为63.8%，且Holdout胜率为0.3362，应视为明确避雷对象。
- **风险提示**：日线Holdout最新模式的hold_last_be_bps为0，小时线开发与Holdout相关模式的be_bps也为0；低于6bps的盈亏平衡结果仅适合低手续费/极低滑点账户，且在本品种中这些结果伴随负收益或策略失效，不能将0bps解读为可交易优势。
- **风险提示**：日线BOLL_Rev@LS开发期仅13笔交易，盈亏平衡单边费率为377.68bps；小时线SAR@LS虽然盈亏平衡单边费率为6.52bps，但其开发期优势未有对应Holdout确认，均需警惕样本稀疏与过拟合。
- **风险提示**：小时线night_open_gap_share为0.5569、night_cc_var_share为0.3715，夜盘开盘跳空与夜盘波动贡献较高；小时线corr_vol_absret为0.4336，放量伴随波动放大，实盘需重点控制跳空、滑点和连续止损风险。

---

# 棕榈主连（KQ.m@DCE.p）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`日线弱持续性、方向证据不足` · `小时线跳空贡献偏高` · `小时线零收益比例偏高且质量告警` · `量仓相关性偏弱` · `策略收益对交易摩擦敏感`
- **一句话总结**：日线开发期整体无显著优势但 Holdout 模式表现略正，小时线开发期微正却在 Holdout 大幅回撤且存在质量告警；现阶段不宜直接提拔实盘策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 607821.52、均收盘持仓量 353821.88，零成交比例为 0，且 has_quality_alert=false，数据质量正常。小时线均成交量 84550.89、均收盘持仓量 351925.0，零成交比例 0.0004；但 has_quality_alert=true，必须按质量告警降级处理，不能仅凭 Walk-Forward 的正向结果判断可交易性。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa=0.4884，vr_5=0.9761、vr_20=1.0218，er_20_mean=0.2386，runs_z=-0.0269，整体持续性与反转证据都不强。小时线 hurst_dfa=0.5005，vr_5=0.9702、vr_20=0.9624，er_20_mean=0.2566；runs_z=3.5293 且 runs_p=0.0004，显示序列运行结构有显著特征，但不足以抵消质量告警及 Holdout 大幅亏损。静态候选中，日线 RSI 虽归入均值回归候选类但 behavior 为 trend_like；小时线 KDJ_Rev 的 behavior 为 mr_like，应与经典 KDJ 区分。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann=0.2668、overnight_var_ratio=0.2653、wick_ratio_med=0.561；小时线 vol_yz_ann=0.2645、overnight_var_ratio=0.3296、night_open_gap_share=0.6214、wick_ratio_med=0.5714。小时线夜盘开盘跳空对波动贡献较突出，且小时线 ret_skew=-1.7381、tail_kurt_winsor=1.9551，需防范负偏与尾部波动；两周期 arch_lm5_p 均为 0.0，波动存在聚集特征。
- **量仓博弈与投机度**：日线 spec_ratio_med=1.5229，corr_ret_doi=-0.0448、corr_doi_next_ret=0.0093、corr_vol_absret=0.2729；小时线 spec_ratio_med=0.1847，corr_ret_doi=-0.0725、corr_doi_next_ret=-0.0026、corr_vol_absret=0.3724。量仓与收益方向的相关性均较弱，持仓变化对下一期收益的指示性有限；成交量与绝对收益呈正相关，小时线相关性更高。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=42` ｜ `breakout=15` ｜ `volume_combo=35`
- **优先大类**：趋势跟踪, 均值回归与单手区间网格 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：仅建议继续低成本验证，不宜直接提拔。开发期主策略 ADTM_Rev@LongOnly 的 OOS Sharpe=0.0277、Calmar=0.0116，HAC p 值=0.9594，证据等级为 D_No_Edge；Holdout last 策略 Sharpe=0.0612、Calmar=0.0781，但仅 15 笔交易、胜率 0.3333，且与开发期方向模式不一致。Holdout mode Sharpe=0.3537、Calmar=0.4641、盈亏平衡单边费率 10.2228 bps，可作为后续独立复核线索，但不能替代稳定性验证。开发期 dev_be_bps=2.36，小于 6 bps，相关策略仅适合低手续费/极低滑点账户；开发期 3 bps 净 PnL 为 -61.27。
- **应避开类型**：避免将 ADTM_Rev@LongOnly 或最新折 ZScore_Fixed3@ShortOnly 直接视为已验证首选：开发期整体 OOS 接近零且显著性不足，Holdout 末策略仅 15 笔交易、胜率 0.3333，开发期与 Holdout 模式也不一致。突破类开发期 Top20 入选数为 0，暂缺支持其优先部署的证据。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；has_quality_alert=true，P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=8` ｜ `mean_reversion=6` ｜ `breakout=5` ｜ `volume_combo=4`
- **优先大类**：趋势跟踪, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议实盘采用任何类别。开发期 BBI@LongOnly 的 OOS Sharpe=0.1995，但 evidence_grade=C_Thin_or_ZeroCost、dev_be_bps=2.68，开发期 3 bps 净 PnL 为 -194.9；Holdout 同一末策略 Sharpe=-1.2018、Calmar=-0.4837、年化收益率=-0.2227、最大回撤 0.4604，且 85 笔交易胜率仅 0.2706。静态候选中趋势类与突破类入选数量较多，但这些开发期候选表现不能抵消 Holdout 失效和数据质量告警。
- **应避开类型**：避开当前小时线 MA多空实盘提拔及将 BBI@LongOnly 作为首选；该策略 Holdout 大幅亏损，存在明显开发期与 Holdout 不一致及过拟合风险。全周期 has_quality_alert=true，必须 P3暂缓/避雷。dev_be_bps=2.68 小于 6 bps，开发期优势仅适合低手续费/极低滑点账户；小时线 KDJ_Rev 候选虽为 mr_like 且盈亏平衡单边费率为 4.3 bps，仍不能据此忽略质量告警和 Holdout 风险。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待实盘，当前登记的小时策略为 MA多空。建议暂不将小时策略提拔实盘，也不以开发期单一胜出结果替换上线；先暂停小时线自动交易并复核质量告警。日线可保留为低成本模拟跟踪与独立复验对象，重点检验 Holdout mode 的表现能否重复，未获得更强稳健证据前不作实盘提拔。
- **风险提示**：小时线 has_quality_alert=true，按数据质量规则应极低评分并执行 P3暂缓/避雷；不能因其 test_validity 为 Valid_OOS_Positive 而忽略。
- **风险提示**：小时线 BBI@LongOnly 开发期 OOS Sharpe=0.1995，但 Holdout Sharpe=-1.2018、Calmar=-0.4837、年化收益率=-0.2227、最大回撤 0.4604，开发期与 Holdout 显著背离，存在过拟合风险。
- **风险提示**：日线 evidence_grade=D_No_Edge，OOS Sharpe=0.0277、HAC p 值=0.9594；Holdout last 仅 15 笔交易，且 is_consistent_last_eq_mode=false，不能把 Holdout 的轻微正收益视为稳健证据。
- **风险提示**：日线 dev_be_bps=2.36、小时线 dev_be_bps=2.68，均低于 6 bps，仅适合低手续费/极低滑点账户；两周期开发期 3 bps 净 PnL 均为负。
- **风险提示**：小时线 night_open_gap_share=0.6214、overnight_var_ratio=0.3296，夜盘开盘跳空贡献偏高；需特别关注隔夜与开盘时段风险。

---

# 橡胶主连（KQ.m@SHFE.ru）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线持续性偏弱且统计信号分化` · `小时线均值回归与序列持续性并存` · `夜盘开盘跳空贡献突出` · `成交活跃但量仓领先关系偏弱` · `开发期候选与Holdout实测脱节`
- **一句话总结**：橡胶日线与小时线的候选策略均未通过实证验证：尽管开发期出现若干反向及均值回归候选，两个周期的Walk-Forward与Holdout核心策略表现均偏弱或为负，当前宜暂缓提拔、保持观望。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量304291.07、均收盘持仓量177531.81，zero_vol_ratio为0.0；小时线均成交量44115.74、均收盘持仓量178920.12，zero_vol_ratio为0.0003。两个周期has_quality_alert均为false，回测数据质量标记为Clean，未见输入所示的停盘或零成交质量告警；但流动性充裕不等于策略具备可交易优势。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5166，vr_5为0.9696（p=0.5012）、vr_20为0.9737（p=0.8039），er_20_mean为0.2393；runs_z为2.2546（p=0.0242）。整体持续性信号不强，VR接近1且检验不显著，runs统计则显示序列结构偏离随机。小时线hurst_dfa为0.502，vr_5为0.9736（p=0.154）、vr_20为0.9364（p=0.1343），er_20_mean为0.2487，runs_z为8.1016（p=0.0）；VR略偏均值回归，但runs统计又显示明显的同向序列结构，信号并不一致。开发期候选中多项behavior为mr_like，但不能据此视作已验证优势。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2851、vol_intraday_ann为0.2408、vol_gap_ann为0.1427，overnight_var_ratio为0.26，wick_ratio_med为0.5775，jump_flag_count为37。小时线vol_yz_ann为0.2845、vol_intraday_ann为0.2398、vol_gap_ann为0.1499，overnight_var_ratio为0.2808、night_cc_var_share为0.4491、night_open_gap_share为0.7545，wick_ratio_med为0.5833，jump_flag_count为40。小时线夜盘开盘跳空占比较高，且两周期均有一定影线比例与跳变记录，需防范跳空和盘中噪声对策略执行的影响。
- **量仓博弈与投机度**：日线spec_ratio_med为1.6097，corr_ret_doi为0.1755、corr_doi_next_ret为-0.0642、corr_vol_absret为0.2388；小时线spec_ratio_med为0.2037，corr_ret_doi为0.155、corr_doi_next_ret为-0.0241、corr_vol_absret为0.3974。收益与当期持仓变化的相关性均为弱正，持仓变化对下一期收益的相关性偏弱负；小时线成交量与绝对收益相关性高于日线。spec_ratio_med跨周期差异明显，不宜将其单独作为方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak；数据质量Clean）`）
- **四大类适配分 (0-100)**：`trend=22` ｜ `mean_reversion=31` ｜ `breakout=24` ｜ `volume_combo=20`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议实盘优先策略。开发期主策略DPO_Rev@LongOnly的OOS Sharpe为-0.5154、Calmar为-0.1323，34笔交易；同一策略Holdout Sharpe为-0.0154、Calmar为-0.0096，年化收益率字段为-0.0071，13笔交易。Holdout胜率虽为0.7692，但不足以抵消整体表现偏弱及hold_last_max_dd_pct为0.738的风险。静态候选中均值回归类有8项进入Top20，PercentStepGrid@LongOnly的Sharpe为1.061、盈亏平衡单边费率为35.22 bps，可留作研究复核，但不应替代Holdout结论。
- **应避开类型**：避免将DPO_Rev@LongOnly或开发期静态高Sharpe候选直接提拔为实盘首选；Turtle_Rev@LS虽在开发期类别样本中Sharpe为1.40，但并非已通过独立Holdout验证的主策略。当前四类均缺少稳健实证支持，尤其避免据单一静态候选表现推断反向或区间策略已形成稳定优势。dev_be_bps与hold_last_be_bps均为0.0 bps；按低于6 bps的门槛，若进一步评估相关信号，仅适合低手续费/极低滑点账户，且不能据此改变当前观望结论。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak；数据质量Clean）`）
- **四大类适配分 (0-100)**：`trend=18` ｜ `mean_reversion=32` ｜ `breakout=28` ｜ `volume_combo=22`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议实盘优先策略。开发期主策略HCL_Rev@LS的OOS Sharpe为-0.0034、Calmar为-0.0014，378笔交易；Holdout Sharpe为-0.2855、Calmar为-0.2159，年化收益率字段为-0.1984，143笔交易，hold_last_max_dd_pct为0.919。Holdout胜率0.6434未能扭转负向表现。静态类别候选中均值回归类有8项、突破类有6项进入Top20；ATRBandGrid@LongOnly开发期Sharpe为0.982、Calmar为1.242，ATR_Breakout_Rev@LS Sharpe为1.045，但都应视为待验证候选而非已确认策略。
- **应避开类型**：避免将HCL_Rev@LS作为首选，也不要因ATR_Breakout_Rev或网格类开发期候选排名靠前而忽略Holdout转弱。趋势类Top20候选较少，且示例均为mr_like行为，不应仅凭策略名称将其当作已验证的正向趋势策略。dev_be_bps与hold_last_be_bps均为0.0 bps；小时线静态候选BBI_Rev的盈亏平衡费率为2.83及4.12 bps、OBV_Rev@LongOnly为5.94 bps，均低于6 bps，相关候选仅适合低手续费/极低滑点账户，且目前不构成实盘推荐。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测。暂不提拔为实盘策略，也不建议据当前结果替换或扩充实盘指标；将少量开发期表现较好的均值回归、网格及反向突破候选保留为研究对象，复核成本敏感性、参数稳定性与Holdout回撤后再决定模拟跟踪或淘汰。
- **风险提示**：日线证据等级为D_No_Edge，Walk-Forward OOS Sharpe为-0.5154，Holdout Sharpe为-0.0154；小时线OOS Sharpe为-0.0034，Holdout Sharpe为-0.2855，两个周期的核心实证均未显示可靠正收益。
- **风险提示**：日线Holdout仅394根bar、13笔交易，尽管胜率为0.7692，Sharpe和Calmar仍分别为-0.0154和-0.0096，且hold_last_max_dd_pct字段为0.738；胜率不能单独作为策略有效性的依据。
- **风险提示**：小时线Holdout有2717根bar和143笔交易，但Sharpe为-0.2855、Calmar为-0.2159，hold_last_max_dd_pct字段为0.919；开发期候选表现不能替代该周期Holdout检验。
- **风险提示**：两周期dev_be_bps与hold_last_be_bps均为0.0 bps；低于6 bps的候选仅适合低手续费/极低滑点账户，且当前负向或弱势的Holdout结果不支持因此推进实盘。
- **风险提示**：小时线night_open_gap_share为0.7545，夜盘开盘跳空占比较突出；实施任何后续策略前应单独评估跳空及滑点风险。

---

# 欧线集运主连（KQ.m@INE.ec）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`日线持续性偏强但开发外证据弱` · `小时线趋势与突破相对占优` · `负偏度与跳跃风险突出` · `小时线量价相关性较明显` · `日线策略样本外稳定性不足`
- **一句话总结**：日线指标虽呈一定持续性，但WF与Holdout未形成稳定验证；小时线 Donchian_Filtered 有开发期与Holdout方向一致的正收益证据，适合作为优先模拟跟踪方向而非直接视为稳健实盘策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为61817.59、平均收盘持仓量为35059.23；小时线均成交量为13084.35、平均收盘持仓量为36781.15。两个周期 zero_vol_ratio 均为0且 has_quality_alert=false，WF与Holdout质量标记均为Clean；数据质量未见输入所示异常，但小时线成交量低于日线统计值。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa=0.5809、vr_5=1.057、vr_20=1.3338（vr_20_p=0.056）、er_20_mean=0.3327、runs_z=1.7407（runs_p=0.0817），体现一定持续性但并非强显著证据。小时线 hurst_dfa=0.5436、vr_5=0.9858、vr_20=0.9865、er_20_mean=0.2872、runs_z=2.814（runs_p=0.0049）；VR接近1而runs检验显示序列结构偏离随机，结合WF结果，趋势/突破策略相对更值得检验，不能据此推断强均值回归。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann=1.0555、overnight_var_ratio=0.6286、wick_ratio_med=0.5835；小时线 vol_yz_ann=1.0442、overnight_var_ratio=0.6244、wick_ratio_med=0.5957。日线 jump_flag_count=38、小时线为153，且日线 ret_skew=-0.8416、小时线 ret_skew=-1.9673，说明收益分布存在负偏与跳跃特征。小时线 has_night_session=false，night_cc_var_share与night_open_gap_share均为0；不可将日线隔夜方差占比直接解释为夜盘占比。
- **量仓博弈与投机度**：日线 spec_ratio_med=1.1591，corr_ret_doi=0.0023、corr_doi_next_ret=-0.0221、corr_vol_absret=0.1099，量仓与收益的线性同步关系较弱。小时线 spec_ratio_med=0.1958，corr_ret_doi=-0.0017、corr_doi_next_ret=-0.0139，而corr_vol_absret=0.2993，成交量与绝对收益的联系相对更明显，但持仓变化方向对后续收益的相关性仍弱。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=34` ｜ `breakout=32` ｜ `volume_combo=30`
- **优先大类**：趋势跟踪, 均值回归 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂不把已记录的 MACD做多作为已验证实盘策略。开发期主策略 DMA@LS 的 OOS Sharpe=-0.2919、Calmar=-0.3974，17笔交易胜率0.3529；最新折策略 KDJ@ShortOnly 的Holdout Sharpe=-1.1003、Calmar=-1.2445。虽然Holdout mode Sharpe=1.1834、Calmar=2.0601，但 hold_mode_be_bps=566.9231，且 is_consistent_last_eq_mode=false，不能据此选为首发策略。开发期候选可继续观察 SAR、GUPPYMA_Rev 与 HCL 等，但需重新做稳健验证。
- **应避开类型**：避免将 DMA@LS 或 KDJ@ShortOnly 作为当前优先策略：前者开发期OOS为负，后者Holdout Sharpe=-1.1003且与开发主策略不一致。也不宜因GUPPYMA_Rev@LS开发期Sharpe=1.683就直接推荐，其证据来自候选静态表现，尚未证明Holdout一致性。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps；Valid_OOS_Positive`）
- **四大类适配分 (0-100)**：`trend=72` ｜ `mean_reversion=52` ｜ `breakout=74` ｜ `volume_combo=48`
- **优先大类**：突破与波动, 趋势跟踪 ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先模拟跟踪 Donchian_Filtered@LS（n=23+ER/BBW）：开发期OOS Sharpe=0.6682、Calmar=0.9171、73笔交易，dev_be_bps=30.53且dev_net_pnl_3bps=715.61；Holdout与开发主策略一致，hold_last_sharpe=0.3197、Calmar=0.3517、35笔交易胜率0.5429，hold_last_be_bps=18.9464。Holdout表现为正但低于开发期，且hold_bh_sharpe=0.359，高于策略Holdout Sharpe，因此宜继续观察而非据此宣称稳定超额。开发候选中 DMI@ShortOnly 与 Donchian_Filtered@ShortOnly表现较好，可作为方向敏感性对照，不应仅因其未跑赢买入持有而否定。
- **应避开类型**：避免把开发期Sharpe较高的单一候选直接等同于Holdout首选：例如 CCI_Rev@ShortOnly开发期Sharpe=1.73，但输入未提供其Holdout实测。Donchian_Filtered虽开发与Holdout方向一致，Holdout Sharpe=0.3197仍低于同期 buy-and-hold Sharpe=0.359，需防止高估优势。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待实盘，当前日线记录为 MACD做多；建议暂不直接提拔该日线策略。将小时线 Donchian_Filtered@LS 作为优先模拟跟踪与后续复核对象，保留日线策略观察但不据开发期静态候选替换上线；确认策略在新样本中的成本后表现和方向稳定性后，再讨论实盘推进。
- **风险提示**：日线属于 D_No_Edge：开发主策略 DMA@LS 的OOS Sharpe=-0.2919，最新折策略Holdout Sharpe=-1.1003，且开发与Holdout模式不一致，存在策略选择不稳定与过拟合风险。
- **风险提示**：日线 hold_mode_be_bps=566.9231虽高，但 is_consistent_last_eq_mode=false；该模式表现不能替代一致的主策略验证。
- **风险提示**：小时线 Donchian_Filtered@LS 的开发期 Sharpe=0.6682、Holdout Sharpe=0.3197，存在表现回落；Holdout Sharpe=0.3197低于 buy-and-hold Sharpe=0.359。
- **风险提示**：小时线 hold_last_be_bps=18.9464、dev_be_bps=30.53，盈亏平衡费率均高于6 bps，但实际可交易性仍依赖账户手续费与滑点；输入未提供实际账户成本，不能据此保证净收益。
- **风险提示**：小时线收益偏度为-1.9673且 jump_flag_count=153，需关注负向尾部与跳跃对止损、回撤和持仓管理的影响。

---

# 氧化铝主连（KQ.m@SHFE.ao）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线中期弱持续性` · `小时线近随机震荡` · `夜盘跳空主导型` · `量增伴随波动放大` · `空头候选较多但尚未验证`
- **一句话总结**：氧化铝日线存在弱持续性而小时线接近随机震荡，夜盘跳空贡献显著，但两周期Walk-Forward与Holdout均未形成稳定正收益，当前不宜提拔任何策略直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量274754.23、平均收盘持仓量184006.16，小时线平均成交量30925.05、平均收盘持仓量187357.83；两个周期zero_vol_ratio均为0.0，且has_quality_alert均为false、holdout_dq均为Clean，统计样本流动性与数据完整性较好。但日线zero_ret_ratio为0.0111，小时线为0.0467，小时线存在一定不变动观测，实际成交容量仍需结合账户滑点和盘口进一步验证。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5883、hurst_rs为0.6533，vr_20为1.3893且p值0.0603，显示中期存在弱持续性但证据未达到稳定显著；vr_5为1.0764、p值0.4152，短期持续性较弱。日线er_20_mean为0.2555、runs_z为-0.3236且p值0.7463，方向效率偏低，趋势容易受到震荡磨损。小时线hurst_dfa为0.5536、hurst_rs为0.5851，但vr_5为0.9948、vr_20为1.005，p值分别为0.8666和0.945，基本接近随机游走；er_20_mean为0.2563，runs_z为2.1081且p值0.035，说明局部序列形态存在显著异常，但不足以支持稳定趋势。日线dev20_adf_p和小时线dev20_adf_p均为0.0，不能单独替代策略层面的正收益证据。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2777、vol_intraday_ann为0.2433、vol_gap_ann为0.0983，overnight_var_ratio为0.1404，natr_14_med为0.0228，wick_ratio_med为0.5617，并有8次jump_flag；小时线vol_yz_ann为0.2860、vol_intraday_ann为0.2445、vol_gap_ann为0.1019，overnight_var_ratio为0.1479，natr_14_med为0.0068、wick_ratio_med为0.6000，同样有8次jump_flag。小时线night_cc_var_share为0.4521、night_open_gap_share为0.8014，夜盘开盘跳空对小时线波动影响尤其突出。两个周期arch_lm5_p分别为0.0001和0.0016，存在明显波动聚集，策略需防范波动状态切换与跳空滑点。
- **量仓博弈与投机度**：日线spec_ratio_med为1.2843，corr_ret_doi为-0.0025，corr_doi_next_ret为0.0356，持仓变化对当期及下一期收益的线性解释力很弱；corr_vol_absret为0.3222，成交量上升与绝对收益存在中等程度同步关系。小时线spec_ratio_med为0.1196，低于日线；corr_ret_doi为-0.0098、corr_doi_next_ret为-0.0007，量仓方向信号几乎不存在，但corr_vol_absret为0.4387，成交量对波动放大的关联更明显。因此OBV等量价策略可作为研究候选，但不能仅凭量仓变化推断方向。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=25` ｜ `mean_reversion=29` ｜ `breakout=22` ｜ `volume_combo=18`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期静态候选中，均值回归类ADTM@ShortOnly的Sharpe为1.545、Calmar为2.755、盈亏平衡单边费率为51.62bps，ADTM@LS的Sharpe为1.512、Calmar为2.793、盈亏平衡单边费率为42.45bps；趋势类HULLMA@ShortOnly的Sharpe为1.083、Calmar为1.430。上述结果仅能作为后续模拟候选。日线主策略OBV@LS的开发期OOS Sharpe为-1.2058、Calmar为-0.6265，最新折叠RSI_ADX@ShortOnly的Holdout Sharpe为-0.8323，Holdout模式Sharpe为-1.4225，且is_consistent_last_eq_mode为false，因此当前应Cash_Observe；若继续研究，优先复核ADTM的ShortOnly与LS版本，并将KDJ@ShortOnly视为trend_like行为而非经典均值回归证据。
- **应避开类型**：避免将OBV@LS、RSI_ADX@ShortOnly或静态开发期高Sharpe策略直接上线。日线top20中虽然趋势类有9个、均值回归类有7个，但开发期正收益未被Holdout确认；KDJ@ShortOnly的behavior为trend_like，不能仅因其被列入mean_reversion候选就按均值回归处理。反向策略如TRIX_Rev@LS和OutsideBar_Rev@LS也只有开发期证据，不宜直接反做。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=28` ｜ `mean_reversion=32` ｜ `breakout=30` ｜ `volume_combo=24`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期候选中，均值回归类StochRSI@LS的Sharpe为1.210、Calmar为1.944、盈亏平衡单边费率为15.52bps，且behavior为mr_like；突破类Turtle@ShortOnly的Sharpe为1.594、Calmar为1.980、盈亏平衡单边费率为52.63bps，Donchian_Filtered@ShortOnly的Sharpe为1.257、盈亏平衡单边费率为13.40bps。趋势类MA_Cross@LS的Sharpe为0.943、盈亏平衡单边费率为5.75bps，仅适合低手续费/极低滑点账户。由于小时线主策略DKX@LS的开发期OOS Sharpe为-0.8092，最新折叠OutsideBar@LS在Holdout中的Sharpe为-0.4577，Holdout模式Sharpe虽为-0.0900但仍为负，故上述策略仅适合作为模拟复核候选，当前不应直接实盘；台账已有的SAR多空也不应直接提拔。
- **应避开类型**：避免把Turtle@ShortOnly的开发期Sharpe 1.594或StochRSI@LS的开发期Sharpe 1.210直接视为稳定优势；二者均缺少对应的独立Holdout正收益确认。避免直接实盘SAR多空、DKX@LS和OutsideBar@LS，因为小时线Holdout模式与最后策略均未取得正Sharpe。OBV@LS和OBV@ShortOnly虽有量价候选表现，但其盈亏平衡单边费率分别为7.65bps和10.00bps，且量仓方向相关性接近零，不宜作为首选方向信号。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘，小时线已记录SAR多空。由于日线和小时线证据等级均为D_No_Edge、test_validity均为Valid_OOS_Weak，且两周期is_consistent_last_eq_mode均为false，建议暂缓实盘，不将SAR多空直接上线；将日线ADTM@ShortOnly/ADTM@LS、小时线StochRSI@LS与Turtle@ShortOnly作为模拟跟踪和重新滚动验证候选，待新的独立Holdout确认后再决定替换或提拔指标。
- **风险提示**：日线开发期主策略OBV@LS的OOS Sharpe为-1.2058、Calmar为-0.6265、胜率为0.2941，17笔交易的dev_net_pnl_3bps为-940.6；Holdout最后策略Sharpe为-0.8323、年化收益率为-2.46%、最大回撤为2.26%，仅3笔交易，说明不是单纯因为未跑赢Buy-and-Hold而被否定，而是策略自身OOS与Holdout收益均为负。
- **风险提示**：小时线开发期主策略DKX@LS的OOS Sharpe为-0.8092、Calmar为-0.4146、胜率为0.3925；Holdout最后策略Sharpe为-0.4577、Calmar为-0.5376、年化收益率为-4.24%、最大回撤为7.88%，Holdout模式Sharpe为-0.0900，仍未形成正收益边际。
- **风险提示**：开发期高分与Holdout表现存在明显断裂：日线开发期ADTM@ShortOnly的Sharpe为1.545，但对应周期整体Holdout模式Sharpe为-1.4225；小时线开发期Turtle@ShortOnly的Sharpe为1.594，但Holdout最后策略OutsideBar@LS的Sharpe为-0.4577，存在参数或策略选择过拟合风险。
- **风险提示**：报表中的日线和小时线dev_be_bps均为0.0，Holdout的last_be_bps也均为0.0；按低于6bps阈值只能在低手续费、极低滑点账户下观察，且该数值不代表已有摩擦缓冲，因为对应净收益仍为负。小时线MA_Cross@LS的开发期盈亏平衡单边费率为5.75bps，同样仅适合低手续费/极低滑点账户。
- **风险提示**：小时线night_open_gap_share为0.8014、night_cc_var_share为0.4521，日线与小时线均有8次jump_flag，且arch_lm5_p分别为0.0001和0.0016；夜盘跳空与波动聚集可能造成信号执行偏差和滑点放大。
- **风险提示**：小时线vr_5为0.9948、vr_20为1.005，日线er_20_mean为0.2555、小时线er_20_mean为0.2563，方向效率整体偏低；若频繁交易，容易在震荡和手续费中磨损，即使静态候选Sharpe较高也需谨慎外推。

---

# 沥青主连（KQ.m@SHFE.bu）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`小时弱回归` · `低效率震荡磨损` · `夜盘跳空敏感` · `放量伴随波动` · `跨样本表现分化`
- **一句话总结**：沥青小时线更适合研究反向信号与区间回归，但KDJ_Rev开发期WF亏损、Holdout转强，尚未形成稳定证据链；日线开发期优势也未延续到盲测，当前宜模拟观察而非直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量409777.17、平均持仓量282881.23，小时线分别为58805.12和284483.87；开发期均成交量分别为420292.69和60246.18，具备开展常规策略研究的流动性基础，但均值不能替代分时盘口与冲击成本核验。日线2626根、小时线18299根，均为Standard_Holdout；has_quality_alert均为false，开发期及Holdout质量均为Clean。日线零成交占比0.0，小时线0.0022，未触发质量降级红线。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4636，vr_5为0.9603、p值0.5237，vr_20为0.9763、p值0.8546，runs_z为1.1877、p值0.235，不能据此确认显著回归或稳定趋势；er_20_mean仅0.2435，体现路径效率偏低。小时线hurst_dfa为0.4817，vr_5为0.9538且p值0.0319，支持短尺度弱回归；vr_20为0.9192但p值0.1218，中尺度证据不足。小时线runs_z为8.0248、p值记录为0.0，结合acf_1为-0.0383，说明方向交替较多；er_20_mean为0.2522，同样不支持高效率单边延伸。日线与小时线hurst_rs分别为0.5659和0.5459，与DFA指向不完全一致，不宜单凭一种Hurst估计认定趋势性。
- **波动、夜盘跳空与毛刺**：日线和小时线vol_yz_ann分别为0.3308和0.3347，overnight_var_ratio分别为0.294和0.3873，跳空对风险的贡献不可忽略。小时线存在夜盘，night_cc_var_share为0.4035、night_open_gap_share为0.519，表明夜盘收益波动与夜盘开盘跳空均值得单独管理；这些指标口径不同，不能直接相加。两周期wick_ratio_med分别为0.5814和0.5833，影线较多，与低路径效率相呼应。小时线收益偏度-0.394、尾部峰度2.5182，日线分别为-0.0138和1.4292；反向与网格策略需防范跳空后持续延伸，而非把所有偏离都视为可回归机会。
- **量仓博弈与投机度**：日线spec_ratio_med为1.3039，小时线为0.1592，反映各自周期口径下的成交持仓关系，不宜直接据此推断参与者构成。日线corr_ret_doi为-0.016、corr_doi_next_ret为0.0127，小时线分别为-0.047和0.002，持仓变化对方向及下一期收益的线性解释力较弱。corr_vol_absret日线为0.3828、小时线为0.4378，成交量更适合作为波动与执行风险过滤条件，而非直接作为方向预测依据。小时线量价共振类没有进入静态Top20的候选，不能仅因量与波动相关就提高该类策略评价。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=18` ｜ `mean_reversion=38` ｜ `breakout=30` ｜ `volume_combo=25`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅保留均值回归与反向突破作为后续研究方向，不推荐当前直接部署。开发期WF主策略为ATRBandGrid@LongOnly，OOS Sharpe仅0.0683、Calmar为0.0267，24笔交易，HAC p值0.8936；dev_be_bps为12.25、3bps净收益161.59，只能说明开发期有微弱成本后余量。Holdout主策略口径Sharpe为-0.0647，末折SAR_EMA120_Rev@ShortOnly的Sharpe为-0.6162、Calmar为-0.3551，均未形成正向验证。静态候选中PercentStepGrid@LS的Sharpe为0.913、be_bps为17.4，HCL_Rev@LS的Sharpe为0.771、be_bps为67.27，可列入下一轮独立验证；前者是正向区间网格，后者虽属于breakout指标库，实际行为为mr_like，不能据此推荐正向追突破。
- **应避开类型**：避开将SAR_EMA120_Rev@ShortOnly作为首选：其静态开发候选Sharpe为0.56、be_bps为87.8，但末折策略Holdout Sharpe降至-0.6162，存在参数或方向选择过拟合、市场状态依赖风险。ATRBandGrid@LongOnly的Holdout主策略口径同样为负，不能仅凭B_Survive_3bps评级实盘。正向趋势追随缺乏有力候选支持；静态Top20的trend类仅1个，且是mr_like的Supertrend_Rev@LS。ADTM_Rev虽归入mean_reversion指标库，输入behavior为trend_like，不应当作纯均值回归证据。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=45` ｜ `mean_reversion=58` ｜ `breakout=36` ｜ `volume_combo=10`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先模拟跟踪KDJ_Rev@LS，而非直接提拔实盘。该策略是开发期主策略及末折策略，最新参数为(21,5,5)，行为为mr_like；Holdout末折Sharpe为1.5566、Calmar为2.4786，264笔交易、胜率0.7235、单边盈亏平衡费率19.67bps，具有继续研究价值。但开发期滚动OOS Sharpe为-0.6417、按日Sharpe为-0.6203，420笔交易、胜率0.431，3bps净收益-2683.79，尚不能排除Holdout阶段性适配或样本偶然性。Holdout另报主策略口径Sharpe为0.5464、be_bps为3.759，不可与末折高绩效混用。备选研究WR@LS、BollingerGrid@LS，以及trend库中的MA_Cross_Rev@LS；其静态Sharpe分别为1.33、0.998和1.209，但没有各自独立Holdout结果。trend类推荐仅指反向指标用法，MA_Cross_Rev及TRIX_Rev的实际行为均为mr_like。
- **应避开类型**：避免把静态KDJ_Rev@LS的Sharpe 1.195或末折Holdout Sharpe 1.5566单独当成稳定优势证明；开发期WF长期为负的矛盾尚未解决。避免照搬台账中的反SAR多空直接实盘，输入未提供该小时策略的独立实证结果，且不能用日线SAR_EMA120结果代替小时SAR验证。暂不优先正向趋势追随、正向突破及量价共振：小时静态突破候选均为ATR_Breakout_Rev，实际行为是回归，volume_combo进入Top20数量为0。经典KDJ交叉与KDJ_Rev的行为不能混同，当前证据支持研究的是反向版本。

## 三、行动建议与风险提示
- **实盘台账建议**：当前为待实盘，建议暂缓按原台账的小时反SAR多空上线，将其降为待验证候选；优先建立小时KDJ_Rev@LS模拟跟踪，并以WR@LS、BollingerGrid@LS和MA_Cross_Rev@LS作为对照。P1仅表示研究与观察优先级，不代表已具备实盘准入资格。应冻结参数，在后续新增样本中核验开发期与Holdout分化、真实手续费滑点及夜盘跳空风险；日线暂不提拔实盘。不得因多头或空头策略未跑赢Buy&Hold而直接淘汰，但本次日线降级依据是策略自身Holdout为负，而非相对买入持有落后。
- **风险提示**：小时线证据等级为D_No_Edge：开发期OOS Sharpe为-0.6417，HAC p值0.2258，dev_be_bps为0.0；末折Holdout Sharpe虽为1.5566，仍须警惕样本偶然性与状态依赖，不能反向覆盖开发期负证据。
- **风险提示**：成本口径不可混用：小时末折Holdout的hold_last_be_bps为19.67，但主策略口径hold_mode_be_bps仅3.759，低于6bps，仅适合低手续费/极低滑点账户；开发期dev_be_bps为0.0，意味着开发期本身没有正的摩擦承受空间，低成本也不保证盈利。
- **风险提示**：日线末折SAR_EMA120_Rev@ShortOnly的Holdout Sharpe为-0.6162、年化收益为-0.1848%、最大回撤为0.5204%，仅6笔交易、胜率0.3333；开发期静态表现向盲测失效，存在过拟合或样本状态依赖风险，且小交易样本使判断不稳定。
- **风险提示**：日线Holdout末折与主策略的盈亏平衡费率均为0.0，低于6bps；仅适合低手续费/极低滑点账户是成本筛选的必要限制，不是部署理由，当前更应暂缓交易。
- **风险提示**：日线WF只有24笔OOS交易、Sharpe为0.0683、HAC p值0.8936；静态ATR_Breakout_Rev@LS虽有347.61bps的盈亏平衡费率，但仅10笔交易，不应以高费率余量替代统计可靠性。
- **风险提示**：小时night_open_gap_share为0.519、overnight_var_ratio为0.3873，wick_ratio_med为0.5833；回归与网格策略必须单独评估夜盘开盘跳空、影线触发及连续单边偏离风险。
- **风险提示**：日线Holdout的is_consistent_last_eq_mode为false，主策略与末折策略不同；小时该标记虽为true，仍同时提供末折Sharpe 1.5566与主策略口径Sharpe 0.5464，实盘决策前必须核对对应权益曲线和统计口径，不能择优引用。
- **风险提示**：四类评分保留策略库归属，但不等同于行为判断：小时trend类优势来自MA_Cross_Rev等回归型用法，日线及小时breakout候选优势也主要来自反向突破；没有证据支持把这些结果外推为正向趋势或正向突破有效。

---

# 沪深主连（KQ.m@CFFEX.IF）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`日线弱均值回归倾向` · `小时线方向连续性不足` · `空头策略开发样本占优` · `日线负偏与跳变风险` · `开发期与Holdout表现分化`
- **一句话总结**：沪深主连日线更适合谨慎复核反向短空与区间型候选，但整体开发期证据不足；小时线开发期低成本策略在Holdout显著失效，当前不宜直接实盘推进。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量57933.42、平均持仓量81468.92，zero_vol_ratio为0.0、zero_ret_ratio为0.0011；小时线平均成交量11588.45、平均持仓量77034.02，zero_vol_ratio为0.0003、zero_ret_ratio为0.0062。日线成交更充裕，小时线成交量明显较低但持仓量仍较高；两个周期has_quality_alert均为false，Holdout均为Clean，数据质量可用于研究。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4484、vr_5为0.9477、vr_20为0.7999，er_10_mean为0.3184、er_20_mean为0.2245，整体更偏弱持续、低效率和均值回归；但hurst_rs为0.567，runs_z为1.797且runs_p为0.0723，说明趋势与反转信号并不完全一致。小时线hurst_dfa为0.4776、vr_5为1.0475、vr_20为1.0172，接近随机游走，er_10_mean为0.3326、er_20_mean为0.2411；runs_z为2.7065且runs_p为0.0068，显示方向交替较明显、连续趋势不足。日线最新训练方向为mr，小时线最新训练方向为neutral，与上述统计特征基本一致。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1994、vol_intraday_ann为0.1745、vol_gap_ann为0.0988、overnight_var_ratio为0.2427、natr_14_med为0.0149、wick_ratio_med为0.5489，并有36次jump_flag，且收益偏度为-0.4957，存在负偏和跳变风险。小时线vol_yz_ann为0.1967、vol_intraday_ann为0.167、vol_gap_ann为0.0996、overnight_var_ratio为0.2622、natr_14_med为0.0062、wick_ratio_med为0.5421，并有41次jump_flag，收益偏度为-0.1957、tail_kurt_winsor为1.5067。小时线has_night_session为false，night_cc_var_share和night_open_gap_share均为0.0，因此不应将其归类为夜盘驱动型；但跨时段缺口波动仍占一定比例。
- **量仓博弈与投机度**：日线spec_ratio_med为0.709，corr_ret_doi为-0.0622，corr_doi_next_ret为0.0474，corr_vol_absret为0.1746；小时线spec_ratio_med为0.1436，corr_ret_doi为-0.0594，corr_doi_next_ret为0.006，corr_vol_absret为0.2675。收益与持仓变化的同期相关性均较弱，持仓变化对下一期收益的预测能力日线仅弱正、小时线接近于零；成交量与绝对收益的相关性小时线更高，说明小时线放量更多对应波动放大，而不是稳定方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak，Clean）`）
- **四大类适配分 (0-100)**：`trend=58` ｜ `mean_reversion=62` ｜ `breakout=64` ｜ `volume_combo=57`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：仅建议将OutsideBar_Rev@ShortOnly作为日线优先复核候选：它是开发期primary_strategy_full和latest_fold_strategy_full，Holdout中is_consistent_last_eq_mode为true，hold_last_sharpe为0.0979、hold_last_calmar为0.068、hold_last_ann_ret_pct为0.0117、hold_last_max_dd_pct为0.1724、12笔交易胜率为0.5833，且优于同期Buy&Hold的hold_bh_sharpe为-0.027。但其开发期OOS Sharpe为-0.2006、OOS Calmar为-0.0836、HAC p值为0.7152，dev_net_pnl_3bps为-513.42，说明真实优势很弱，只适合重新回测和模拟跟踪，不宜直接提拔。开发期BOLL_RSI@ShortOnly的Sharpe为0.991但仅9笔交易、盈亏平衡为166.69bps，且未有对应Holdout验证，不能作为首选。
- **应避开类型**：避免将BOLL_RSI@ShortOnly、Supertrend@ShortOnly等仅凭开发期高Sharpe的策略直接实盘化，也避免将日线候选泛化为LS或LongOnly。开发期top1为BOLL_RSI@ShortOnly、top2为Supertrend@ShortOnly，但主策略的开发期OOS仍为负；同时dev_be_bps为0.0，低于6bps，任何依赖该开发期盈亏平衡结果的策略仅适合低手续费、极低滑点账户，必须以含至少3bps成本的复核结果为准。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost（Valid_OOS_Positive但经济意义弱，Clean）`）
- **四大类适配分 (0-100)**：`trend=45` ｜ `mean_reversion=44` ｜ `breakout=38` ｜ `volume_combo=35`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：小时线不建议当前实盘采用任何类别。若继续研究，可将ADTM@ShortOnly作为低成本均值回归候选复核，其开发期Sharpe为0.697、Calmar为0.566、412笔交易、be_bps为3.93；但该结果低于6bps，仅适合低手续费、极低滑点账户，且没有对应Holdout验证。MACD@ShortOnly开发期Sharpe为0.659、be_bps为9.27，但Holdout采用的latest策略为Supertrend@ShortOnly后表现显著恶化，说明开发期候选与实际持有模式缺乏稳定一致性。
- **应避开类型**：避开直接提拔MACD、Supertrend、SAR_Rev及其短空组合。小时线开发期OOS Sharpe仅为0.0084、OOS Calmar为0.0032、HAC p值为0.9862，dev_net_pnl_3bps为-265.76；Holdout中dev_last_strategy对应的Supertrend@ShortOnly hold_last_sharpe为-0.4631、hold_last_calmar为-0.1992、hold_last_ann_ret_pct为-0.0559、hold_last_max_dd_pct为0.2804、胜率仅0.2917，且is_consistent_last_eq_mode为false。hold_mode_sharpe进一步降至-1.1344，属于明显的开发期过拟合或状态切换风险。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测且recorded_strategies为空，不应直接扩指标或进入实盘。建议将日线OutsideBar_Rev@ShortOnly列为唯一优先复核候选，重新进行含交易成本和滑点的Walk-Forward及滚动Holdout验证，并先模拟跟踪；日线仅可作为低优先级备选，不能因Holdout相对Buy&Hold略优而直接提拔。小时线暂不进入实盘候选池，ADTM@ShortOnly和MACD@ShortOnly仅保留为研究样本，待解决开发期低成本依赖和Holdout失效后再决定提拔或淘汰。
- **风险提示**：日线主策略开发期OOS Sharpe为-0.2006、Calmar为-0.0836、HAC p值为0.7152，Holdout虽转正但Sharpe仅0.0979、年化收益率仅1.17%，绝对优势有限。
- **风险提示**：小时线开发期OOS Sharpe为0.0084且HAC p值为0.9862，Holdout hold_last_sharpe为-0.4631、最大回撤为28.04%、胜率为29.17%，latest策略与开发primary策略不一致，存在明显样本外失效风险。
- **风险提示**：日线dev_be_bps为0.0、小时线dev_be_bps为0.15，小时线ADTM@ShortOnly和ADTM@LS的开发期be_bps分别为3.93和2.12，均低于6bps，仅适合低手续费、极低滑点账户；这些低盈亏平衡结果不能视为稳健实盘容量。
- **风险提示**：日线和小时线开发期top候选均明显集中于ShortOnly，不能据此确认长期空头优势；日线Holdout仅显示OutsideBar_Rev@ShortOnly的有限改善，小时线ShortOnly候选则在Holdout显著亏损。
- **风险提示**：日线overnight_var_ratio为0.2427、小时线为0.2622，两个周期均存在一定跨时段波动贡献；同时日线jump_flag_count为36、小时线为41，wick_ratio_med分别为0.5489和0.5421，跳变与影线噪声可能放大止损和滑点影响。
- **风险提示**：小时线平均成交量仅11588.45，低于日线57933.42，且zero_ret_ratio为0.0062；尽管没有质量告警，小时线高频换手策略仍需额外验证成交执行与成本敏感性。

---

# 沪金主连（KQ.m@SHFE.au）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`长周期偏多结构` · `小时方向交替频繁` · `夜盘与跳空敏感` · `影线磨损明显` · `策略优势费率敏感`
- **一句话总结**：沪金呈偏多漂移但短线持续性不强的交易性格，小时正向动量策略的跨期证据优于日线，但有效优势很薄，现有小时SAR多空应先做同口径复核，仅将KDJ多空及偏多候选纳入低费率条件下的验证队列。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线28085根，均覆盖2016年至2026-10-29；两个周期均为Standard_Holdout，test_validity均为Valid_OOS_Positive，开发期与Holdout质量标记均为Clean，has_quality_alert均为false，不触发质量避雷红线。日线平均成交量153935.85、平均收盘持仓153621.92，小时平均成交量14393.29、平均收盘持仓154892.39；开发期平均成交量分别为130397.84和12255.34，具有持续交易基础。日线零成交比例0.0，小时0.0004；不能仅凭平均成交量认定盘口深度、冲击成本或大资金容量充裕，仍需实盘成交校验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4472，vr_5为0.9179、vr_20为0.797，形态偏弱回归，但对应p值0.5327和0.336，未提供显著偏离随机游走的证据；er_20_mean为0.2283，runs_z为-0.0866、runs_p为0.931，持续单向运行效率不高。小时hurst_dfa为0.4776，vr_5为0.9954、vr_20为1.0453，对应p值0.8537和0.4728，同样缺少显著线性持续性；er_20_mean为0.2721，略高于日线，runs_z为4.173、runs_p为0.0，提示方向交替较频繁。两周期年化平均收益分别为0.1274和0.1275，支持历史偏多漂移，但不能据此把所有震荡指标解释成回归策略：小时KDJ、RSI正向候选均标记trend_like，ADTM才标记mr_like。
- **波动、夜盘跳空与毛刺**：日线与小时vol_yz_ann分别为0.1653和0.1683，overnight_var_ratio分别为0.3179和0.484，跳空成分不可忽略。小时存在夜盘，night_cc_var_share为0.5137，night_open_gap_share为0.4234，夜盘及夜盘开盘缺口是重要风险来源。日线与小时wick_ratio_med分别为0.5536和0.5708，影线占比较高，追价突破和紧止损容易受到往返波动影响。两周期arch_lm5_p均为0.0，提示波动聚集；日线收益偏度-1.3962、小时收益尾部峰度3.9274，需分别防范负向尾部和小时级厚尾冲击。
- **量仓博弈与投机度**：日线spec_ratio_med为0.8646，小时为0.0634，反映不同采样周期下成交相对持仓的周转强度，不能直接据此认定小时市场投机性低。日线与小时corr_ret_doi分别为0.0896和0.0707，价格与持仓变化仅弱正相关；corr_doi_next_ret分别为0.0088和-0.0033，持仓变化对下一期收益几乎没有线性预测力。corr_vol_absret分别为0.432和0.4835，量能更适合辅助识别波动放大，而非单独判断涨跌方向；量价类仍需依靠具体策略的独立样本验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=38` ｜ `breakout=30` ｜ `volume_combo=29`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：日线仅作低优先级观察，不作为新增实盘首选。3折动态WF的整体OOS Sharpe仅0.0634、Calmar为0.0237、HAC p值0.9104，dev_be_bps为1.25，3bps净损益为-16.19，仅适合低手续费/极低滑点账户。最新折MACD@LongOnly在394根Holdout中Sharpe为0.1423、Calmar为0.0754、24笔交易、盈亏平衡单边费率11.1505bps，仅支持边际正向观察，不能据此反推整个开发期具备抗摩擦优势。静态探索可优先复核DPO_Rev@LongOnly、CCI@LongOnly及BBI_Rev@LongOnly，其中DPO_Rev开发期Sharpe为2.226、47笔交易、be_bps为47.0，但这些偏多静态候选未提供各自独立Holdout结果。评分综合计入WF与Holdout折损，并非直接按静态Sharpe排序。
- **应避开类型**：避免将开发期主模式BBI_Rev@LS继续列为首选：其Holdout模式Sharpe为-0.738、Calmar为-0.4499、be_bps为0.0，存在开发期选择不稳定及过拟合风险。避免把HCL_Rev、Turtle_Rev的静态高分解释成正向突破优势，它们均为mr_like；Turtle_Rev仅10笔交易。避免因DPO_Rev或OBV_Rev静态Sharpe较高就直接上线，也不宜将单手网格推广为无需止损的持续摊仓策略。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=56` ｜ `mean_reversion=51` ｜ `breakout=43` ｜ `volume_combo=41`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先验证KDJ@LS正向多空，但只定位为低费率备选。3折动态WF整体OOS Sharpe为0.9717、日收益口径Sharpe为0.8887、Calmar为0.8369，1008笔交易，HAC p值0.0734；开发期dev_be_bps仅1.97，3bps净损益为-91.97。开发期主模式KDJ@LS在4213根Holdout中Sharpe为0.4358、Calmar为0.491，方向上保持正收益，但hold_mode_be_bps仅1.3216，仅适合低手续费/极低滑点账户。KDJ虽归入mean_reversion策略库，其正向版本在本数据中为trend_like，应按动量逻辑理解。扩指标候选优先补测LongOnly的HULLMA、MA_Cross及KDJ：静态Sharpe分别为1.933、1.879和2.27，be_bps分别为6.79、6.1和4.41；这些单边候选不能因未必跑赢买入持有而被否定，但也不能继承KDJ@LS的Holdout结论。
- **应避开类型**：避免把最新折StochRSI@LongOnly列为首选：其Holdout Sharpe为-0.5614、Calmar为-0.2952、101笔交易、be_bps为0.0，显示最新折选择外推失效及过拟合风险。避免将KDJ、RSI正向交叉机械当作均值回归，亦避免由静态偏多优势直接推导ShortOnly有效。AMA、KDJ、ADTM、RSI的静态be_bps分别为4.53、4.41、4.01和3.24，Donchian_Filtered_Rev为5.98，均仅适合低手续费/极低滑点账户。BOLL_RSI@LongOnly虽有静态Sharpe 1.76及be_bps 23.69，但仅84笔且缺少对应Holdout，不宜直接替换现有实盘。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为已实盘，记录策略为小时SAR多空。本输入未提供该SAR策略的独立WF及Holdout结果，不能据此认定其有效或失效；应先复核现有SAR的实际成交、费滑和样本外净收益，不建议直接扩仓或机械替换。扩指标以小时KDJ@LS为首个低费率验证对象，先模拟跟踪并核对完整交易成本；若成本无法明显低于其Holdout盈亏平衡单边费率1.3216bps，则不新增实盘。HULLMA@LongOnly、MA_Cross@LongOnly及KDJ@LongOnly进入独立盲测队列，作为偏多结构候选而非已获验证策略。暂不将小时StochRSI@LongOnly或日线BBI_Rev@LS接入首选组合，日线仅保留MACD@LongOnly观察及反做偏多候选复核。
- **风险提示**：两个周期证据等级均为C_Thin_or_ZeroCost。日线dev_be_bps为1.25、小时为1.97，均低于6bps，且3bps开发期净损益分别为-16.19和-91.97，相关动态策略仅适合低手续费/极低滑点账户。
- **风险提示**：小时KDJ@LS的Holdout Sharpe为0.4358，但盈亏平衡单边费率仅1.3216bps，略高的滑点即可吞噬优势；开发期整体HAC p值0.0734也未达到常用5%显著性门槛。
- **风险提示**：日线开发期主模式BBI_Rev@LS的Holdout Sharpe为-0.738，小时最新折StochRSI@LongOnly为-0.5614，应警惕策略选择不稳定与过拟合，不得以静态候选高分掩盖外推失败。
- **风险提示**：两周期is_consistent_last_eq_mode均为false。日线最新折MACD@LongOnly与主模式BBI_Rev@LS、小时最新折StochRSI@LongOnly与主模式KDJ@LS必须分别评价，不能混用各自Holdout成绩。
- **风险提示**：日线MACD@LongOnly的Holdout仅24笔交易、Sharpe仅0.1423；静态Turtle_Rev@LongOnly日线仅10笔，SAR_EMA120@LongOnly仅12笔，较高静态收益或费率容忍度仍可能受少数交易影响。
- **风险提示**：小时夜盘方差占比0.5137、夜盘开盘缺口占比0.4234，且影线比例中位数0.5708；跨时段跳空和毛刺可能使实际成交成本显著偏离回测假设。
- **风险提示**：偏多候选应按独立绝对收益、回撤和费后稳定性评价，而非仅与Buy&Hold比高低；但尚未给出独立Holdout的HULLMA、MA_Cross、ADTM、BOLL_RSI等静态候选，也不能视作已验证可交易。
- **风险提示**：平均成交量和零成交比例未触发质量警报，但输入没有盘口深度、实际冲击成本或现有SAR实盘绩效，无法据此确认资金容量和当前持仓策略的真实抗摩擦能力。

---

# 沪铅主连（KQ.m@SHFE.pb）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率震荡偏回归` · `反向信号占优` · `夜盘开盘跳空显著` · `策略样本外稳定性不足`
- **一句话总结**：沪铅统计上呈弱持续、偏反转特征，开发期反向均值回归候选较突出，但日线与小时线主策略均未通过样本外检验，当前应继续回测而非提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为43841.27、平均收盘持仓量为40967.44；小时线均成交量为4984.08、平均收盘持仓量为41694.98。两个周期均无质量警报，日线零成交占比为0.0%，小时线为0.0005%，数据质量整体干净；小时线零收益占比为0.0682%，高于日线的0.0175%。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4782，小时线为0.4838，均略低于0.5；vr_5/vr_20分别为0.887/0.8868与0.945/0.931，呈一定反持续性。er_20_mean为日线0.2086、小时线0.2462，显示路径效率偏低；日线runs_z为1.3656、runs_p为0.1721，小时线runs_z为6.538、runs_p为0.0，小时线存在显著序列结构，但Walk-Forward与Holdout结果未证实可稳定转化为收益。开发期类别候选主要由反向版本构成，均值回归方向可作为研究重点，不宜视为已验证优势。
- **波动、夜盘跳空与毛刺**：年化Yang-Zhang波动率日线为0.1836、小时线为0.1878；隔夜方差占比分别为0.1611和0.1654。日线wick_ratio_med为0.5752，小时线为0.5714，均显示影线波动不可忽略。小时线夜盘收盘收益方差占比为0.4908，night_open_gap_share为0.722，开盘跳空贡献突出；日线jump_flag_count为8，小时线也为8。
- **量仓博弈与投机度**：日线spec_ratio_med为0.9836，小时线为0.0897；日线corr_ret_doi为0.0216、corr_doi_next_ret为0.022，小时线分别为0.0197和-0.0001，量仓变化与当期及下一期收益的线性相关均弱。corr_vol_absret日线为0.1437、小时线为0.34，小时线成交量与绝对收益的关联更明显，但不能单独据此认定量价策略有稳定优势。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=54` ｜ `breakout=27` ｜ `volume_combo=43`
- **优先大类**：均值回归与单手区间网格, 量价与共振 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：仅把LS反向均值回归作为后续验证方向：开发期mean_reversion类别Top20有8个，RSI_Rev@LS Sharpe为0.916、Calmar为0.506、201笔交易、盈亏平衡单边费率为12.02 bps；但开发期主策略BollingerGrid@LS的OOS Sharpe为-0.1486，Holdout最后策略MA_Cross_Rev@LongOnly的Sharpe为-0.0313、Calmar为-0.0251，且仅7笔交易。Holdout模式指标Sharpe为0.9832、Calmar为1.5779，但与开发期主策略不一致，且模式盈亏平衡单边费率为30.4448 bps，尚不足以支持提拔。
- **应避开类型**：避免把开发期高Sharpe反向量价候选直接作为实盘首选：SAR_EMA120_Rev@LongOnly开发期Sharpe为1.145，但盈亏平衡单边费率为75.04 bps；同时主策略OOS Sharpe为负、Holdout最后策略也为负，存在开发期候选筛选偏差及样本外不稳定风险。突破类Top20仅3个，且代表性ATR_Breakout_Rev@LS仅15笔交易、盈亏平衡单边费率126.3 bps，不宜优先。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=47` ｜ `mean_reversion=56` ｜ `breakout=18` ｜ `volume_combo=40`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：若继续研究，优先检验LS反向均值回归，并将交易成本作为首要约束：开发期RSI_Rev@LS Sharpe为1.235、Calmar为0.664、1587笔交易、盈亏平衡单边费率为2.05 bps；KDJ_Rev@LS Sharpe为1.196、Calmar为1.036、1382笔交易、盈亏平衡单边费率为2.26 bps。上述开发期候选的盈亏平衡费率低于6 bps，仅适合低手续费/极低滑点账户。但WF主策略HCL_Rev@LS的OOS Sharpe为-1.284，Holdout最后策略MACD_Rev@LongOnly的Sharpe为-0.3071、Calmar为-0.2182；Holdout模式Sharpe为0.3836、Calmar为0.4324、盈亏平衡单边费率为1.5856 bps，尚未消除开发期与样本外表现不一致的问题。
- **应避开类型**：避免突破类作为当前主方向：开发期breakout类别Top20数量为0。也不应依据反向RSI、KDJ的开发期高Sharpe直接实盘；小时线主策略OOS Sharpe为-1.284、791笔交易胜率为0.4033，Holdout最后策略Sharpe为-0.3071且最大回撤为0.354，显示策略及参数选择的样本外风险。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议维持待回测，不提拔为待实盘或实盘策略。两个周期均为Standard_Holdout且数据质量干净，但证据等级均为D_No_Edge；先对LS反向均值回归候选进行独立复核、交易成本压力测试和滚动样本外检验，再决定是否进入模拟跟踪。
- **风险提示**：日线WF OOS Sharpe为-0.1486、Calmar为-0.043；Holdout最后策略Sharpe为-0.0313、Calmar为-0.0251，开发期主策略与Holdout最后策略不一致。
- **风险提示**：小时线WF OOS Sharpe为-1.284、Calmar为-0.2297；Holdout最后策略年化收益为-0.0772、最大回撤为0.354，不能因Holdout模式Sharpe为0.3836而忽略主策略与最后策略的负表现。
- **风险提示**：小时线代表性RSI_Rev@LS与KDJ_Rev@LS开发期盈亏平衡单边费率分别为2.05和2.26 bps，低于6 bps，仅适合低手续费/极低滑点账户；Holdout模式盈亏平衡单边费率为1.5856 bps，也对交易摩擦敏感。
- **风险提示**：日线Holdout模式盈亏平衡单边费率为30.4448 bps，但该模式未与开发期主策略保持一致；日线开发期与Holdout最后策略的盈亏平衡单边费率均为0.0，结合其负收益表现不能据此解读为可承受成本高。
- **风险提示**：小时线night_open_gap_share为0.722、夜盘收盘收益方差占比为0.4908，夜盘开盘跳空对风险贡献较大；持仓变化与下一期收益相关性接近零，量仓方向信号缺少明显线性支持。

---

# 沪铜主连（KQ.m@SHFE.cu）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`日线低效率但存在均值回归优势` · `小时线夜盘跳空与量价波动占比较高` · `日线多空方向不稳定、长期空头候选较强` · `量仓领先关系偏弱、成交量与绝对收益相关` · `小时线策略对低手续费和低滑点高度敏感`
- **一句话总结**：沪铜日线统计上更适合以ADTM、ZScore_Revert等均值回归策略为核心的小规模观察，而小时线虽有OBV和Supertrend开发期优势但Holdout一致性弱且摩擦承受力不足，暂不宜直接实盘提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为114015.47、平均收盘持仓量为136575.76，zero_vol_ratio为0.0；小时线平均成交量为12961.8、平均收盘持仓量为137519.04，zero_vol_ratio为0.0003。两个周期均无质量告警，日线流动性相对更充足，小时线单根成交量较低但总体样本量达到23099根，数据质量为Clean。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5038，vr_5为0.9596且p值为0.5694，vr_20为0.9991且p值为0.9947，er_20_mean为0.2167，显示线性持续性并不强；但runs_z为4.1762、runs_p为0.0、dev20_adf_p为0.0，存在显著连续段和均值平稳特征，因而均值回归候选在静态排名中明显占优。小时线hurst_dfa为0.5064，vr_5为0.9924、p值为0.7527，vr_20为0.9622、p值为0.4841，er_20_mean为0.2423，整体同样接近弱持续或近随机结构；runs_z为2.5477、runs_p为0.0108，说明仍有一定连续性，但开发期趋势类策略的优势没有在Holdout中稳定延续。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1813，vol_intraday_ann为0.1489，vol_gap_ann为0.0909，overnight_var_ratio为0.2714，wick_ratio_med为0.5533，期间jump_flag_count为12，波动中日内成分较大但仍存在明显隔夜波动与影线噪声。小时线vol_yz_ann为0.1805，vol_intraday_ann为0.1422，vol_gap_ann为0.0997，overnight_var_ratio为0.3296，wick_ratio_med为0.5714，jump_flag_count为28；夜盘收盘收益方差占比为0.4972，夜盘开盘跳空占比为0.5622，说明小时线受夜盘和开盘跳空影响更明显，短周期突破和追涨杀跌容易受到毛刺干扰。
- **量仓博弈与投机度**：日线spec_ratio_med为0.7694，corr_ret_doi为0.1101，corr_doi_next_ret为0.0207，corr_vol_absret为0.4635；量仓变化与当期收益仅弱正相关，对下一期收益的领先关系接近于零，但成交量与绝对收益存在中等相关。小时线spec_ratio_med为0.0741，corr_ret_doi为0.0854，corr_doi_next_ret为-0.001，corr_vol_absret为0.5301；量仓对下一小时收益几乎没有预测力，而成交量与波动强度的联动强于日线，支持量价波动类信号但不支持将持仓变化直接作为方向领先指标。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=80` ｜ `breakout=15` ｜ `volume_combo=51`
- **优先大类**：均值回归与单手区间网格, 量价与共振 ｜ **正反向**：`正向` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：优先研究ADTM@LongOnly（开发期主策略，OOS Sharpe为0.23、OOS Calmar为0.1093、OOS年化收益为0.0034、最大回撤为3.12%；Holdout Sharpe升至0.8682、Calmar为0.7822、年化收益为2.3558%、最大回撤为3.012%、27笔交易胜率为0.5185），并以ZScore_Revert@ShortOnly和ZScore_Revert@LS作为开发期备选。ZScore_Revert@ShortOnly开发期Sharpe为1.447、Calmar为1.422，ZScore_Revert@LS开发期Sharpe为1.226、Calmar为1.272；但这两者尚未提供对应的Holdout实测，不应直接替代ADTM作为首选。Holdout中ADTM模式优于买入持有的Sharpe为1.0092和Calmar为1.0777，仍需以小规模观察验证其稳定性。
- **应避开类型**：避免将MACD多头作为日线唯一实盘核心，也应回避突破类策略和未经Holdout验证的高开发期排名策略。日线breakout在Top20中计数为0；开发期主策略ADTM的OOS Sharpe仅为0.23且HAC p值为0.6588，而Holdout Sharpe为0.8682，存在Holdout阶段偶然增强或样本阶段差异风险。趋势类中MA_Cross_Rev@LS和SAR_Rev@LS虽分别达到开发期Sharpe 0.974和0.777，但其反向属性应作为辅助验证，不宜直接把当前MACD多头记录等同于已验证趋势优势。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=55` ｜ `mean_reversion=45` ｜ `breakout=32` ｜ `volume_combo=58`
- **优先大类**：量价与共振, 趋势跟踪 ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线仅建议作为低成本模拟研究，优先观察OBV@LS和Supertrend@LS，必要时单独比较Supertrend@LongOnly。开发期OBV@LS Sharpe为1.064、Calmar为1.096、707笔交易、盈亏平衡单边费率为4.43bps，Supertrend@LS开发期Sharpe为0.912、Calmar为0.699；但Walk-Forward主策略BBI@LS的OOS Sharpe仅为0.0634、Calmar为0.032、HAC p值为0.9037，且3bps成本下净收益为-32085.05。最新Holdout沿用Supertrend@LongOnly时Sharpe为0.2272、Calmar为0.1713，低于买入持有的Sharpe 0.9307和Calmar 0.8275，因此不宜直接实盘提拔。
- **应避开类型**：避免直接实盘使用当前台账中的KDJ多空，也避免把OBV开发期高Sharpe视为已确认优势。KDJ经典交叉应按动量或趋势行为处理，不能仅因其被归入均值回归策略库就当作均值回归信号；输入未提供其优于其他候选的独立Holdout证据。OBV开发期Sharpe为1.064，但开发期主策略BBI与最新策略Supertrend并不一致，is_consistent_last_eq_mode为false，Holdout模式Sharpe为-0.2006，存在过拟合和策略模式漂移风险。breakout类仅有Keltner@LongOnly和Keltner@LS进入Top20，开发期Sharpe分别为0.456和0.447，暂不足以弥补短周期交易摩擦。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘。建议不直接按原记录的日线MACD多头和小时KDJ多空上线，先将日线作为主观察周期：以ADTM@LongOnly为首选候选，以ZScore_Revert@ShortOnly或LS为替代候选，进行小规模仿真和实盘前跟踪；日线开发期dev_be_bps为8.92，3bps成本下净收益为3941.77，具备一定摩擦承受力，但Holdout虽为正仍落后于买入持有。小时线暂不提拔为正式实盘策略，只保留OBV@LS、Supertrend@LS/LongOnly的低成本模拟跟踪，等待更长Holdout或新的滚动窗口确认。
- **风险提示**：日线Walk-Forward主策略ADTM@LongOnly的OOS Sharpe仅为0.23，OOS Calmar为0.1093，OOS年化收益为0.0034，HAC p值为0.6588，统计显著性不足；Holdout Sharpe升至0.8682但仍低于买入持有的1.0092，Holdout Calmar为0.7822也低于买入持有的1.0777。
- **风险提示**：日线ADTM的Holdout实测明显强于开发期OOS，Holdout年化收益为2.3558%、最大回撤为3.012%，而开发期OOS年化收益为0.0034、最大回撤为3.12%，需要警惕阶段性偶然增强，不能仅凭单段Holdout表现扩大仓位。
- **风险提示**：小时线Walk-Forward证据等级为C_Thin_or_ZeroCost，dev_be_bps仅为0.18，3bps成本下净收益为-32085.05；Holdout最后策略be_bps为4.3098，低于6bps，明确仅适合低手续费、极低滑点账户，普通交易摩擦下不宜直接实盘。
- **风险提示**：小时线Holdout最后策略Sharpe为0.2272、Calmar为0.1713，整体Holdout模式Sharpe为-0.2006，而买入持有Sharpe为0.9307；同时开发主策略BBI@LS与最新策略Supertrend@LongOnly不一致，存在模型选择漂移和开发期过拟合风险。
- **风险提示**：小时线夜盘收盘收益方差占比为0.4972、夜盘开盘跳空占比为0.5622，wick_ratio_med为0.5714，且vol_yz_ann为0.1805，短周期信号容易受到夜盘跳空、影线和波动聚集影响。
- **风险提示**：日线corr_doi_next_ret为0.0207、小时线corr_doi_next_ret为-0.001，持仓变化对下一期收益的方向预测力接近于零，不宜将增仓或减仓单独作为方向入场依据。

---

# 沪铝主连（KQ.m@SHFE.al）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线低效率弱回归` · `小时夜盘开盘跳空主导` · `开发期反做候选占优但实证边际弱` · `量仓方向相关性弱` · `波动聚集且对成交量冲击敏感`
- **一句话总结**：沪铝日线与小时线均呈低效率、弱回归特征，开发期反做或KDJ候选表现较好但Walk-Forward证据为D级且小时Holdout明显失效，当前不宜直接提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量158623.11、平均收盘持仓量160417.86，zero_vol_ratio为0.0且has_quality_alert为false，基础流动性与数据完整性较好；小时线平均成交量18126.0、平均收盘持仓量166828.92，zero_vol_ratio为0.0004，但zero_ret_ratio为0.066，说明小时级存在较多无价格变动柱，执行与信号有效性仍需谨慎。两个周期均为Standard_Holdout、holdout_dq为Clean，但Walk-Forward均为Valid_OOS_Weak。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4954、小时线为0.4862，均接近随机游走；vr_5/vr_20分别为日线0.9316/0.9864、小时线0.9678/0.9598，均略低于1，但对应p值日线为0.251/0.9177、小时线为0.1822/0.4423，未形成强统计显著的趋势或回归证据。er_20_mean日线0.2313、小时线0.2451，显示方向效率偏低；runs_z分别为2.9947和3.4638，runs_p为0.0027和0.0005，存在显著的运行结构。acf_1分别为-0.02和-0.0203，短周期反转信号较弱；dev20_adf_p两个周期均为0.0，仅能支持局部平稳或回归背景，不能替代策略实证边际。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1855、vol_intraday_ann为0.1638、vol_gap_ann为0.0743，overnight_var_ratio为0.1708，jump_flag_count为10，wick_ratio_med为0.5504；小时线vol_yz_ann为0.1776、vol_intraday_ann为0.1538、vol_gap_ann为0.074，overnight_var_ratio为0.1881，jump_flag_count为12，wick_ratio_med为0.5714。小时线夜盘收益方差占比night_cc_var_share为0.4358、night_open_gap_share为0.6863，说明夜盘尤其是开盘跳空对小时线风险贡献突出；两个周期arch_lm5_p均为0.0，存在明显波动聚集。
- **量仓博弈与投机度**：日线spec_ratio_med为0.837、corr_ret_doi为0.0896、corr_doi_next_ret为-0.0231、corr_vol_absret为0.4316；小时线spec_ratio_med为0.0829、corr_ret_doi为0.0599、corr_doi_next_ret为0.0197、corr_vol_absret为0.5026。量仓变化与当期收益相关性均较弱，持仓变化对下一期收益的方向预测相关性日线略负、小时线略正但都接近于零；成交量与绝对收益的相关性在小时线更高，说明量能更适合作为波动或风险放大过滤器，而不是单独的方向信号。日线与小时线spec_ratio_med差异显著，表明该投机度代理指标对采样周期较敏感。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak）`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=62` ｜ `breakout=38` ｜ `volume_combo=42`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：若继续研究，优先检验均值回归与反做方向，开发期KDJ_Rev@LongOnly的Sharpe为0.66、Calmar为0.552、盈亏平衡单边费率为21.42bps，KDJ_Rev@LS的Sharpe为0.643、Calmar为0.803、盈亏平衡单边费率为16.30bps；趋势类中SAR_Rev@LS的Sharpe为0.622、Calmar为0.333、盈亏平衡单边费率为32.63bps。最新折为ZScore_Revert@LS，但整体WF主策略AROON@LS的OOS Sharpe为-0.7568、Calmar为-0.2225、年化收益为-0.61%，且dev_net_pnl_3bps为-9754.3。Holdout中最新等权模式Sharpe为0.3323、Calmar为0.5421、年化收益为9.92%，但与开发期最后策略不一致，且低于同期Buy_and_Hold的Sharpe 0.4787，因此只能作为谨慎复核候选，不应直接上线。
- **应避开类型**：避开直接实盘采用AROON@LS及未经Holdout验证的开发期Top策略；AROON@LS开发期主策略OOS Sharpe为-0.7568、OOS Calmar为-0.2225。KDJ_Rev、OBV_Rev等候选虽在开发期排名靠前，但当前仅有静态候选优势，不能因开发期Sharpe约0.63至0.66而替代独立稳健性证据。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak）`）
- **四大类适配分 (0-100)**：`trend=56` ｜ `mean_reversion=58` ｜ `breakout=44` ｜ `volume_combo=34`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期候选中KDJ@LS的Sharpe为0.78、Calmar为0.576、1140笔交易、盈亏平衡单边费率为2.38bps，KDJ@LongOnly的Sharpe为0.72、Calmar为0.58、盈亏平衡单边费率为3.09bps；但KDJ属于均值回归库，在本样本中的behavior为trend_like，应按经典交叉动量行为理解，而非直接视为反转策略。趋势库中的DMA_Rev@LS和SAR_Rev@LongOnly开发期Sharpe分别为0.629和0.518，但Walk-Forward主策略Donchian_Filtered@LongOnly的OOS Sharpe为-0.4259，最新折TRIX@LS的OOS表现同样不支持。Holdout中最新策略Sharpe为-0.27、Calmar为-0.2379、年化收益为-13.20%、最大回撤55.5%，而Buy_and_Hold Sharpe为0.7319、Calmar为0.7255，因此当前不应从开发期KDJ或反做候选直接提拔实盘。
- **应避开类型**：避开直接上线当前台账中的KDJ多空，以及Donchian_Filtered@LongOnly、TRIX@LS等开发期或WF主策略。小时线开发期KDJ@LS虽然Sharpe为0.78，但Holdout检验的是最新TRIX@LS及等权模式，分别为-0.27和-0.1541，整体策略与Holdout表现未形成一致证据；同时夜盘开盘跳空占比为0.6863，小时信号容易受到时段结构和交易摩擦影响。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘，已记录小时KDJ多空。建议暂不将KDJ多空直接提拔上线，也不将日线开发期KDJ_Rev、OBV_Rev或AROON候选直接替换进实盘；先维持模拟跟踪，优先补充KDJ、DMA_Rev、SAR_Rev及均值回归候选的独立Holdout和滚动稳定性检验，待开发期与Holdout方向、收益和回撤特征一致后再评估实盘。
- **风险提示**：两个周期evidence_grade均为D_No_Edge，Walk-Forward均为Valid_OOS_Weak，不能把开发期Top策略的正Sharpe视为稳定交易边际。
- **风险提示**：日线开发期主策略AROON@LS的OOS Sharpe为-0.7568、Calmar为-0.2225、年化收益为-0.61%，而Holdout最新策略Sharpe为0.3323且与最后开发策略不一致，存在样本偶然性与策略切换不一致风险。
- **风险提示**：小时线开发期主策略Donchian_Filtered@LongOnly的OOS Sharpe为-0.4259，Holdout最新策略Sharpe为-0.27、最大回撤为55.5%，而同期Buy_and_Hold Sharpe为0.7319，策略相对持有基准的机会成本明显。
- **风险提示**：小时线night_open_gap_share为0.6863、night_cc_var_share为0.4358，夜盘开盘跳空与夜盘收益对风险贡献较高；wick_ratio_med为0.5714，需防止毛刺和时段切换造成的信号失真。
- **风险提示**：报告的日线与小时线dev_be_bps均为0.0，小时线hold_last_be_bps和hold_mode_be_bps也均为0.0；若策略优势依赖这些低盈亏平衡费率结果，仅适合低手续费/极低滑点账户。
- **风险提示**：小时线开发期KDJ@LS的盈亏平衡单边费率为2.38bps、KDJ@LongOnly为3.09bps，均低于6bps，仅适合低手续费/极低滑点账户；DMA_Rev@LS为4.56bps、SAR_Rev@LongOnly为4.46bps，同样仅适合低手续费/极低滑点账户。
- **风险提示**：日线hold_last_be_bps为12.0071、hold_mode_be_bps为21.2599，虽然高于6bps，但对应Holdout收益仅中等且低于Buy_and_Hold，不能据此认定已具备稳健实盘优势。

---

# 沪银主连（KQ.m@SHFE.ag）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`小时级动量延续` · `日线开发期证据偏弱` · `夜盘跳空贡献显著` · `长影线与波动聚集` · `小时策略对低成本敏感`
- **一句话总结**：沪银小时线的趋势型动量策略在开发期与Holdout均有正表现，但成本余量有限且最优策略模式并不完全一致；日线仅有弱开发期证据，宜以小时线谨慎维护、日线继续观察。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为624335.54、平均收盘持仓量为367867.21；小时线均成交量为58376.54、平均收盘持仓量为373258.27。两个周期均无质量告警，小时线零成交占比为0.0006，日线为0.0，整体样本质量干净；小时线零收益占比为0.0502，日线为0.008。小时线dev_avg_volume为55490.84，流动性统计尚可，但策略盈亏平衡费率显示成本敏感性不可忽视。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4816，vr_5为1.069（p=0.4866）、vr_20为0.9737（p=0.8949），er_20_mean为0.224、runs_z为2.2315（p=0.0256）：长周期方差比未显示显著持续性，路径效率偏低，但游程检验提示一定连续性。小时线hurst_dfa为0.491，vr_5为1.0043（p=0.88）、vr_20为1.1025（p=0.1692），er_20_mean为0.2739、runs_z为6.014（p=0.0）：方差比证据不强，但游程连续性显著，且开发期趋势型策略与Holdout结果支持小时级动量适配。需注意，入选均值回归策略库的小时线KDJ、RSI候选在输入中标为trend_like，不应按经典反转行为解读。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2955，overnight_var_ratio为0.2817，wick_ratio_med为0.5604；小时线vol_yz_ann为0.2983，overnight_var_ratio为0.3959，night_open_gap_share为0.4773，night_cc_var_share为0.5105，wick_ratio_med为0.5926。小时线夜盘开盘跳空占比和夜盘方差贡献较高，且两周期arch_lm5_p均为0.0，显示波动聚集；长影线占比也提示需要防范盘中反复与跳空风险。
- **量仓博弈与投机度**：日线spec_ratio_med为1.3093，小时线为0.094；日线corr_ret_doi为0.0605、corr_doi_next_ret为-0.0191、corr_vol_absret为0.3803，小时线对应为0.0443、-0.0074、0.4444。收益与持仓变动、持仓变动与下一期收益的相关性均较弱，量仓信号方向性有限；成交量与绝对收益的相关性为正，小时线更高，放量更常伴随波动放大。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=46` ｜ `mean_reversion=57` ｜ `breakout=44` ｜ `volume_combo=30`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：日线WF主策略DMA@LongOnly的OOS Sharpe为-0.3161、Calmar为-0.1468，证据等级D_No_Edge，不宜据此扩仓。该策略至2026-10-29的Holdout为Sharpe 0.6271、Calmar 0.3998，优于同期Buy-and-Hold的0.2882和0.1594；可将正多头DMA作为小规模观察对象，但Holdout仅12笔交易，不能视为稳定验证。开发期静态候选中DPO_Rev@LongOnly Sharpe为1.209、ZScore_Fixed3@LongOnly为1.146，但尚无对应独立Holdout证据。
- **应避开类型**：避免把日线开发期静态候选的高Sharpe直接当作可实盘优势，也避免重仓依赖DMA单一Holdout结果：开发期主策略OOS为负而Holdout转正，且Holdout交易仅12笔，存在样本不稳定风险。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；Valid_OOS_Positive`）
- **四大类适配分 (0-100)**：`trend=82` ｜ `mean_reversion=75` ｜ `breakout=42` ｜ `volume_combo=25`
- **优先大类**：趋势跟踪, 均值回归与单手区间网格 ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线开发期主策略KDJ@LS的OOS Sharpe为0.7035、Calmar为0.5058，958笔交易；Holdout中last策略RSI@LongOnly的Sharpe为1.0381、Calmar为1.0666，363笔交易，优于同期Buy-and-Hold的Sharpe 0.2826、Calmar 0.1474。可优先维持KDJ/MA现有指标并谨慎验证KDJ@LS与RSI@LongOnly，但dev主策略与Holdout last策略不同，is_consistent_last_eq_mode为false，方向模式需继续滚动复核。KDJ与RSI在本次候选中的behavior_type为trend_like，应按动量趋势解释，而非按经典反转解释。
- **应避开类型**：避免未计成本地推广高换手KDJ/RSI：dev_be_bps为2.76，KDJ@LS候选be_bps为3.39，均低于6 bps，仅适合低手续费/极低滑点账户；均值回归策略库中的这些候选实际标记为trend_like，不应简单反做。突破类候选数量少且代表性表现弱，不宜优先投入。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为已实盘，小时记录已有KDJ多空与MA多空。建议维持小时线现有策略并将其作为低费率条件下的重点观察对象，不因Holdout正收益直接扩仓；重点滚动对比KDJ@LS与RSI@LongOnly，复核开发期主模式与Holdout last模式不一致的问题。日线DMA正多头Holdout虽为正且优于同期Buy-and-Hold，但开发期OOS为负、Holdout交易较少，暂不作为新增实盘主策略。
- **风险提示**：小时线dev_be_bps为2.76，低于6 bps，开发期3 bps净PnL为-254.65；KDJ@LS候选be_bps为3.39。相关策略仅适合低手续费/极低滑点账户，执行成本稍有上升就可能侵蚀优势。
- **风险提示**：小时线开发期主策略为KDJ@LS、Holdout last策略为RSI@LongOnly，且is_consistent_last_eq_mode为false；Holdout虽有Sharpe 1.0381，但不能据此认定开发期策略模式稳定迁移。
- **风险提示**：日线DMA@LongOnly开发期OOS Sharpe为-0.3161、Calmar为-0.1468，而Holdout Sharpe为0.6271；Holdout仅12笔交易，开发期与Holdout差异及小样本都构成不确定性。
- **风险提示**：小时线night_open_gap_share为0.4773、night_cc_var_share为0.5105，overnight_var_ratio为0.3959；夜盘开盘跳空及夜盘波动贡献较高，需控制隔夜持仓和跳空风险。
- **风险提示**：小时线ret_skew为-2.6802、tail_kurt_winsor为4.8622，wick_ratio_med为0.5926；负偏与长影线结构提示尾部下跌和盘中反复风险。

---

# 沪锌主连（KQ.m@SHFE.zn）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`日线低效率均值回归倾向` · `小时线夜盘跳空主导型` · `量价波动联动但量仓预测弱` · `开发期有效但日线Holdout衰减` · `小时线数据质量预警型`
- **一句话总结**：沪锌日线更适合均值回归、网格及反向趋势策略，小时线回测表现较强但存在停盘或零成交质量预警，整体应以日线低费率复核为主、小时线暂缓。

## 一、微观统计画像归因
- **流动性与数据质量**：1day平均成交量181179.88、平均收盘持仓量99591.11，zero_vol_ratio为0.0且has_quality_alert=false，数据完整性较好；1h平均成交量20607.32、平均收盘持仓量101285.83，但zero_vol_ratio为0.0003、zero_ret_ratio为0.0392且has_quality_alert=true，虽然成交与持仓基础存在，仍需按质量预警处理。
- **趋势持续性 vs 均值回归**：1day的hurst_dfa为0.448、vr_5为0.8948、vr_20为0.7692且vr_20_p为0.0483，er_20_mean仅0.2061，显示价格持续性有限、均值回归特征相对明显；runs_z为0.6868、runs_p为0.4922，未显示显著连续运行。1h的hurst_dfa为0.4785、vr_5为0.9529、vr_20为0.9162、er_20_mean为0.2456，整体接近随机并略偏回归，但runs_z为3.675、runs_p为0.0002，存在显著运行结构；结合小时线数据质量预警，不宜直接将该持续性解释为可交易趋势。
- **波动、夜盘跳空与毛刺**：1day的vol_yz_ann为0.2111、vol_intraday_ann为0.1795、vol_gap_ann为0.0934、overnight_var_ratio为0.2131、wick_ratio_med为0.5591，并有11次jump_flag；波动中存在跳空与较明显影线。1h的vol_yz_ann为0.2105、vol_intraday_ann为0.1825、vol_gap_ann为0.0976、overnight_var_ratio为0.2223、wick_ratio_med为0.5714，有20次jump_flag；night_cc_var_share为0.518、night_open_gap_share为0.7156，小时线的夜盘开盘跳空影响显著。1day输入未提供night_open_gap_share。
- **量仓博弈与投机度**：1day的spec_ratio_med为1.6851，但corr_ret_doi为0.0342、corr_doi_next_ret为0.0029，量仓变化对当期及下一期收益的线性预测均弱；corr_vol_absret为0.3695，成交量与绝对收益存在中等联动。1h的spec_ratio_med为0.1664，corr_ret_doi为0.0132、corr_doi_next_ret为-0.0026，同样缺乏量仓方向预测能力，但corr_vol_absret升至0.5035，表明小时线成交量更明显地反映波动强弱而非方向。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=58` ｜ `mean_reversion=74` ｜ `breakout=53` ｜ `volume_combo=43`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先复核均值回归与网格：开发期ZScore_Revert@LongOnly的Sharpe为1.022、Calmar为0.962，但仅12笔交易；PercentStepGrid@LS的Sharpe为0.899、Calmar为0.732、159笔交易、盈亏平衡单边费率为15.98bps，样本交易数更充分。趋势类可将GUPPYMA_Rev@ShortOnly作为观察候选，其开发期OOS Sharpe为0.2757、Calmar为0.2058、49笔交易且非空仓折数占比为1.0，但截至2026-10-29的Holdout Sharpe仅0.028、Calmar为0.021，10笔交易，暂不宜直接升为主策略。日线Holdout中该策略仍为正收益且盈亏平衡单边费率为2.5197bps，但强度明显弱于开发期。
- **应避开类型**：避免把GUPPYMA_Rev@ShortOnly作为日线首选实盘策略，也避免仅依据12笔交易的ZScore_Revert@LongOnly高Sharpe直接放大仓位；GUPPYMA开发期与Holdout表现明显衰减，且Holdout Buy-and-Hold Sharpe为0.31、Calmar为0.3422，高于该策略的0.028和0.021。日线Holdout盈亏平衡单边费率为2.5197bps，低于6bps时仅适合低手续费/极低滑点账户。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost / P3暂缓/避雷（has_quality_alert=true）`）
- **四大类适配分 (0-100)**：`trend=7` ｜ `mean_reversion=10` ｜ `breakout=6` ｜ `volume_combo=4`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若完成小时线停盘、零成交与零收益异常清洗后，仅可将ZScore_Fixed3@ShortOnly和Keltner@LS列为模拟复核候选：开发期两者Sharpe分别为0.922和0.852，Holdout中ZScore_Fixed3@ShortOnly的Sharpe为0.7158、Calmar为0.5716，Holdout最后策略HULLMA_Rev@LS的Sharpe为0.7158、Calmar为0.5716，且Holdout Buy-and-Hold Sharpe仅0.3474。但由于has_quality_alert=true、zero_vol_ratio为0.0003、zero_ret_ratio为0.0392，当前即使Holdout表现较好也只能观察，不能据此部署。
- **应避开类型**：P3暂缓/避雷：避免所有小时线策略直接实盘，尤其避免在数据质量问题未修复前依据HULLMA_Rev@LS或ZScore_Fixed3@ShortOnly扩展指标。小时线开发主策略为GUPPYMA_Rev@LongOnly，而Holdout最后策略为HULLMA_Rev@LS，is_consistent_last_eq_mode=false，存在策略选择不一致。开发期盈亏平衡单边费率为4.73bps、Holdout最后策略为3.1984bps，均低于6bps，仅适合低手续费/极低滑点账户。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测。建议先推进1day的均值回归、PercentStepGrid及反向趋势候选的独立成本敏感回测，并将GUPPYMA_Rev@ShortOnly定位为观察候选而非首选；1h因has_quality_alert=true维持数据清洗和模拟观察，不进行实盘替换或扩指标提拔。日线与小时线部分候选的盈亏平衡单边费率低于6bps，仅适合低手续费/极低滑点账户。
- **风险提示**：1h存在明确数据质量风险：has_quality_alert=true，zero_vol_ratio为0.0003、zero_ret_ratio为0.0392；即使Holdout Sharpe为0.7158，也必须按P3暂缓/避雷处理。
- **风险提示**：1day主策略GUPPYMA_Rev@ShortOnly开发期OOS Sharpe为0.2757、Calmar为0.2058，Holdout Sharpe降至0.028、Calmar降至0.021，Holdout仅10笔交易，存在显著表现衰减与过拟合风险。
- **风险提示**：1day Holdout Buy-and-Hold Sharpe为0.31、Calmar为0.3422，高于GUPPYMA_Rev@ShortOnly的0.028和0.021，不能仅因策略收益为正就视为已验证有效。
- **风险提示**：1h开发主策略为GUPPYMA_Rev@LongOnly，Holdout最后策略为HULLMA_Rev@LS，且is_consistent_last_eq_mode=false，策略选择稳定性不足。
- **风险提示**：1day Holdout最后策略盈亏平衡单边费率为2.5197bps，1h开发期为4.73bps、Holdout为3.1984bps，均低于6bps，仅适合低手续费/极低滑点账户。
- **风险提示**：日线corr_doi_next_ret为0.0029，小时线为-0.0026，量仓变化对下一期收益的方向预测弱；不要将持仓量变化单独作为方向信号。
- **风险提示**：小时线night_open_gap_share为0.7156、night_cc_var_share为0.518，夜盘跳空及夜盘波动占比较高，实盘滑点、开盘成交和隔夜风险可能显著影响回测复现。

---

# 沪锡主连（KQ.m@SHFE.sn）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1h`
- **性格标签**：`跨周期弱趋势` · `小时线回归候选集中` · `夜盘跳空敏感` · `上下影线偏长` · `动态选型稳定性不足`
- **一句话总结**：沪锡日线与小时线均呈弱持续性、偏震荡特征，小时线静态均值回归候选较集中，但两个周期的动态 Walk-Forward 均无正向证据，暂不宜据静态排名直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 66209.65、均持仓量 25786.81，小时线分别为 7527.02、25641.42；开发期均成交量分别为 48709.61 和 5597.04，具备一定成交基础，但实际容量仍需按账户和时段检验。日线零成交比例为 0，小时线为 0.0003；两个周期均无质量警报，开发及 Holdout 数据质量均标记为 Clean，但 OOS 有效性均为 Valid_OOS_Weak。
- **趋势持续性 vs 均值回归**：日线与小时线的 Hurst DFA 分别为 0.5084、0.5151，均接近随机游走；VR_5 分别为 0.9078、0.9725，VR_20 分别为 0.7907、0.9618，方向上偏弱持续或回归，但相应 VR 检验 p 值均高于 0.05，不能据此断言显著回归。ER_20 均值分别为 0.205、0.2426，价格路径效率不高；runs_z 分别为 3.2488、6.0468，提示收益方向序列存在非随机性。小时线静态回归候选更集中，但不能与动态策略已验证有效等同。
- **波动、夜盘跳空与毛刺**：日线与小时线 Yang-Zhang 年化波动率分别为 0.2752、0.2741，隔夜方差占比分别为 0.1536、0.1788；小时线有夜盘，夜盘收盘至收盘方差占比为 0.4366，夜盘开盘跳空占比为 0.6353，需关注开盘跳空及其成交风险。上下影线比例中位数分别为 0.5691、0.58，提示两周期均存在较明显的盘中回撤或毛刺。
- **量仓博弈与投机度**：日线和小时线投机度中位数分别为 1.7927、0.1593，周期口径不同，不宜直接比较。收益与持仓变化相关系数分别为 0.1084、0.0808，持仓变化与下一期收益相关系数分别为 -0.0094、-0.0017，线性方向信息偏弱；成交量与绝对收益相关系数分别为 0.3613、0.4305，放量与波动扩大有一定关联，但不代表可预测方向。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak，数据质量 Clean`）
- **四大类适配分 (0-100)**：`trend=25` ｜ `mean_reversion=15` ｜ `breakout=30` ｜ `volume_combo=10`
- **优先大类**：breakout, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅将正向多空 ATR_Breakout 和 AROON 列为后续研究候选，不作为实盘首选：静态候选 Sharpe 分别为 0.868、0.741，但 ATR_Breakout 仅有 8 笔交易。动态 WF Sharpe 为 -0.1689，3bps 净盈亏为 -46888.24；最新折 OBV@LS 的 Holdout Sharpe 为 -0.3653，故上述静态候选仍需独立样本检验。
- **应避开类型**：避免直接部署 WF 主策略 DKX@LS 或最新折 OBV@LS；后者静态 Sharpe 为 0.697，Holdout 却为 -0.3653、最大回撤为 36.052%，存在明显样本不一致和过拟合风险。CCI_Rev 虽归入均值回归指标库，其输入行为类型为 trend_like，不应作为日线均值回归有效的证据；日线动态开发及最新折 Holdout 盈亏平衡单边费率均为 0 bps，没有可用摩擦余量。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak，数据质量 Clean`）
- **四大类适配分 (0-100)**：`trend=30` ｜ `mean_reversion=40` ｜ `breakout=30` ｜ `volume_combo=5`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：优先模拟研究正向 ZScore_Revert@LongOnly 和反做 DMA_Rev@LongOnly：前者静态 Sharpe 为 1.067、121 笔，后者静态 Sharpe 为 0.814、254 笔，二者行为均为 mr_like。最新折 DMA_Rev@LongOnly 的 Holdout Sharpe 为 0.3619、Calmar 为 0.4204，但单边盈亏平衡费率仅 5.6105 bps，仅适合低手续费/极低滑点账户；其 Holdout 表现不能抹去整体动态 WF Sharpe -0.9548 和 3bps 净亏损 -239036.11，也不能视为 ZScore 候选的独立验证。
- **应避开类型**：避免将动态 WF 胜出策略直接投入实盘，也不要因静态高排名而直接追逐正向趋势或突破；上榜的 DMA_Rev 和 ATR_Breakout_Rev 实际均为 mr_like。量价共振类静态 Top20 数量为 0，暂不优先。最新折 Holdout 盈利相对于动态开发期亏损存在样本偶然性风险，需继续验证。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测：暂不提拔实盘，优先以小时线均值回归和反向 DMA 为候选开展模拟跟踪及成本敏感性复核；日线突破与趋势候选保留为次级研究方向。只有在后续独立样本、交易成本和滑点检验均通过后，才考虑提拔。
- **风险提示**：两个周期证据等级均为 D_No_Edge，动态 WF Sharpe 分别为 -0.1689 和 -0.9548，均不支持直接实盘。
- **风险提示**：日线 OBV@LS 静态 Sharpe 0.697，但最新折 Holdout Sharpe -0.3653、最大回撤 36.052%，提示静态筛选过拟合风险。
- **风险提示**：小时线最新折 Holdout Sharpe 0.3619，与整体动态 WF Sharpe -0.9548 方向相反，正收益可能具有样本偶然性；Holdout 主模式 Sharpe 0.8549 亦不代表开发期动态流程已稳健。
- **风险提示**：小时线最新折 Holdout 单边盈亏平衡费率为 5.6105 bps，仅适合低手续费/极低滑点账户；两个周期的动态开发期盈亏平衡费率均为 0 bps，日线最新折 Holdout 亦为 0 bps，均无可用摩擦余量。
- **风险提示**：日线 ATR_Breakout 静态 Sharpe 虽为 0.868，但仅 8 笔交易；Keltner 静态 Sharpe 0.817 也仅 9 笔，结果对样本较敏感。
- **风险提示**：小时线夜盘开盘跳空占比为 0.6353，且小时线上下影线比例中位数为 0.58，跳空与毛刺可能放大实际执行偏差。

---

# 沪镍主连（KQ.m@SHFE.ni）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`日线中低效率回归倾向` · `小时线夜盘跳空主导` · `量仓信号偏弱` · `反转候选开发与盲测分化` · `高波动且需严控交易成本`
- **一句话总结**：沪镍统计上偏回归、夜盘跳空与波动特征突出，但两个周期开发期均为 D_No_Edge，小时线 Holdout 的单策略盈利与开发及模式结果不一致，当前宜审慎复核而非直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 317954.07、均持仓量 137407.55；小时线均成交量 36146.47、均持仓量 139256.02，样本成交与持仓规模显示具备一定交易基础。两周期均 has_quality_alert=false、test_dq_alert=Clean，零成交占比日线 0.0004、小时线 0.0009；统计质量未见输入所示异常，但这不代表策略已验证有效。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa=0.4756、vr_5=0.8834、vr_20=0.7731、er_20_mean=0.2152、runs_z=3.7349；小时线 hurst_dfa=0.4806、vr_5=0.9588、vr_20=0.9693、er_20_mean=0.2507、runs_z=6.3887。两周期 DFA Hurst 均略低于 0.5，VR 也低于 1，整体更偏回归而非强趋势，但小时线 VR 更接近 1；较高 runs_z 提示方向序列存在持续性特征，不能单凭这些指标认定单一策略范式。小时线 KDJ 虽列在 mean_reversion 类候选中，但 behavior_type 为 trend_like，应按经典正向动量行为理解，不能等同于 KDJ_Rev。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann=0.3097、overnight_var_ratio=0.2607、vol_gap_ann=0.1539、wick_ratio_med=0.5622；小时线 vol_yz_ann=0.3082、overnight_var_ratio=0.2777、night_open_gap_share=0.8001、night_cc_var_share=0.5583、wick_ratio_med=0.5769。两周期年化波动约 0.31，小时线夜盘开盘跳空占比高，且影线比例均超过 0.56，提示跳空与盘中毛刺均需纳入执行和止损评估。
- **量仓博弈与投机度**：日线 spec_ratio_med=2.036、corr_ret_doi=0.0005、corr_doi_next_ret=0.0047、corr_vol_absret=0.0537；小时线 spec_ratio_med=0.2062、corr_ret_doi=-0.0041、corr_doi_next_ret=0.0027、corr_vol_absret=0.2966。量仓与收益的同期及领先相关性均接近零，未显示清晰的持仓方向预测关系；小时线成交量与绝对收益相关性相对更高，为 0.2966，日线该相关性仅 0.0537。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=42` ｜ `mean_reversion=56` ｜ `breakout=38` ｜ `volume_combo=22`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期主策略为 HCL_Rev@ShortOnly，3 折 OOS Sharpe=-0.1156、Calmar=-0.0767、84 笔交易，dev_net_pnl_3bps=-37158.15；静态候选中 ZScore_Revert@ShortOnly Sharpe=1.476、盈亏平衡单边费率 175.11 bps，但这些开发期候选表现不能替代滚动 OOS 证据。Holdout 中一致延续的 HCL_Rev@ShortOnly Sharpe=0.0484、Calmar=0.0375，仅 12 笔交易，盈亏平衡单边费率 6.3918 bps，证据偏弱。可将反转类作为后续复核对象，不建议当前按 ShortOnly 直接提拔。
- **应避开类型**：避免将开发期高 Sharpe 的 ZScore_Revert 或 HCL_Rev 直接视作已验证优势：整体开发期 OOS 为负，Holdout 的 HCL_Rev 仅 12 笔且 Sharpe=0.0484。趋势类静态候选虽有 BBI_Rev、MACD_Rev 等入围，但其 behavior 为 mr_like，不应据此误判存在可靠正向趋势优势；量价共振类 top20 计数为 0，优先级较低。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=47` ｜ `breakout=52` ｜ `volume_combo=44`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期主策略 ADTM@LS 的 3 折 OOS Sharpe=-0.7879、Calmar=-0.1734、814 笔交易，3bps 净损失 194149.73；最新折策略 SAR_Rev@LS 与开发主策略也不一致。Holdout 的 SAR_Rev@LS Sharpe=0.4344、Calmar=0.3131、192 笔交易、盈亏平衡单边费率 4.4723 bps，但开发与 Holdout 模式不一致，且 hold_mode_sharpe=-1.703、hold_mode_calmar=-0.5483，不能据单一 Holdout 模式提拔。OutsideBar_Rev 与 OBV_Rev 可作为候选做独立复核；任何盈亏平衡费率低于 6 bps 的策略仅适合低手续费/极低滑点账户。
- **应避开类型**：避免直接采用开发期排名靠前的 KDJ 正向策略：虽 KDJ@LS 开发期 Sharpe=1.425，但 behavior_type=trend_like，且整个小时线开发期 OOS Sharpe=-0.7879。也不应把 SAR_Rev@LS 的 Holdout 正收益当作稳健结论：它与开发主策略 ADTM@LS 不一致，hold_mode_sharpe=-1.703，存在明显的样本偶然性或模式选择风险。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议暂不实盘提拔或记录为已验证策略。优先对小时线 SAR_Rev@LS、OutsideBar_Rev 与 OBV_Rev 做独立复核，并重点检查开发期与 Holdout 的策略及模式不一致；日线 HCL_Rev@ShortOnly 仅有 12 笔 Holdout 交易，暂作观察对象。按待回测品种推进，先做含实际手续费、滑点和夜盘开盘执行假设的模拟跟踪。
- **风险提示**：日线与小时线开发期 OOS Sharpe 分别为 -0.1156 和 -0.7879，证据等级均为 D_No_Edge。
- **风险提示**：小时线 Holdout 的 SAR_Rev@LS Sharpe=0.4344，但开发主策略为 ADTM@LS，且 hold_mode_sharpe=-1.703、hold_mode_calmar=-0.5483，存在明显的开发与盲测结果分化风险。
- **风险提示**：日线 Holdout 一致策略 HCL_Rev@ShortOnly 仅 12 笔交易，Sharpe=0.0484，样本量不足以支撑稳定性结论。
- **风险提示**：小时线 SAR_Rev@LS 的 hold_last_be_bps=4.4723，低于 6 bps，仅适合低手续费/极低滑点账户；小时线 MA_Cross@LS 的候选 be_bps=5.57，同样低于 6 bps。
- **风险提示**：小时线 night_open_gap_share=0.8001，夜盘开盘跳空占比较高；小时线 corr_vol_absret=0.2966，需关注跳空时段成交和滑点放大。
- **风险提示**：日线 HCL_Rev@ShortOnly 的 hold_last_be_bps=6.3918，策略优势空间有限，实际交易成本可能削弱其微弱 Holdout 表现。

---

# 淀粉主连（KQ.m@DCE.cs）AI 定量画像与策略适配卡

- **台账状态**：`未分类` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1h`
- **性格标签**：`中低效率、弱持续性` · `小时线短周期回归倾向` · `夜盘开盘跳空占比较高` · `开发期与Holdout分化` · `量增伴随波动放大`
- **一句话总结**：淀粉日线未呈现稳定可验证的策略优势，小时线开发期偏反转但Holdout出现明显分化，暂宜低成本、轻仓模拟跟踪而非直接晋级实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量129390.57、平均收盘持仓量169949.95；小时线均成交量20494.58、平均收盘持仓量167860.23，零成交占比分别为0.0和0.0001，两个周期has_quality_alert均为false且Holdout数据质量为Clean。统计样本与流动性指标未显示输入所标注的数据质量警报，但这不代表策略收益已通过稳健性检验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4982，vr_5为1.0095、vr_20为0.9444，er_20_mean为0.2362，持续性整体偏弱；runs_z为1.8204、runs_p为0.0687，未达到强显著信号。小时线hurst_dfa为0.4866，vr_5为0.955且vr_5_p为0.0203、vr_20为0.9367，er_20_mean为0.2578，runs_z为4.204、runs_p为0.0，表现出更明显的短周期反转/非持续特征；与小时线开发期反转类候选较多相符，但Holdout并未稳定复现。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1612、vol_intraday_ann为0.1338、vol_gap_ann为0.0762，overnight_var_ratio为0.2449，wick_ratio_med为0.5591。小时线vol_yz_ann为0.1614、vol_intraday_ann为0.1349、vol_gap_ann为0.0777，overnight_var_ratio为0.2491、night_cc_var_share为0.2432、night_open_gap_share为0.414，wick_ratio_med为0.5714；夜盘开盘跳空在小时线夜盘结构中占比较高，需注意跳空与影线带来的信号噪声。两个周期arch_lm5_p分别为0.0和0.0284，波动聚集检验显著。
- **量仓博弈与投机度**：日线spec_ratio_med为0.7391、corr_ret_doi为0.0825、corr_doi_next_ret为-0.0092、corr_vol_absret为0.3832；小时线spec_ratio_med为0.0974、corr_ret_doi为0.0676、corr_doi_next_ret为-0.0034、corr_vol_absret为0.4715。收益与持仓变化的同期相关性偏弱，持仓变化对下一期收益的相关性接近零；成交量与绝对收益相关性为正，小时线更高，量能放大时波动也更活跃，但量仓数据本身未提供清晰的方向预测证据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=42` ｜ `mean_reversion=45` ｜ `breakout=48` ｜ `volume_combo=20`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：日线开发期静态候选中OutsideBar@LS和OutsideBar@ShortOnly分别有Sharpe 1.366和1.263，盈亏平衡单边费率为88.54和100.94 bps；但整体Walk-Forward OOS Sharpe为-0.5651、Calmar为-0.1792，证据等级为D_No_Edge。Holdout中最近折策略Donchian_Filtered_Rev@ShortOnly的Sharpe仅0.0635、Calmar为0.0452，且与开发期主策略不一致；不宜据静态候选直接实盘，宜将OutsideBar及均值回归候选作为后续验证对象。
- **应避开类型**：避免把开发期静态高排名的OutsideBar或MA_Cross_Rev直接当作已验证优势；Walk-Forward整体为负且Holdout最近折与开发主策略不一致。量价共振类在开发期Top20中没有候选，不宜优先配置。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；Valid_OOS_Positive`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=62` ｜ `breakout=35` ｜ `volume_combo=56`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线开发期反转候选相对突出：KDJ_Rev@LS的开发期Sharpe为0.896、盈亏平衡单边费率为2.41 bps；SAR_EMA120_Rev@LS开发期Sharpe为1.429、盈亏平衡单边费率为23.13 bps，Walk-Forward整体Sharpe为0.6762、Calmar为0.8723。但Holdout最近折SAR_EMA120_Rev@LS的Sharpe为-0.8401、年化收益为-0.0437、最大回撤为0.1382；Holdout mode Sharpe仅0.1606。应仅在低成本条件下模拟跟踪反转类，不能据开发期结果直接提拔。
- **应避开类型**：避免将SAR_EMA120_Rev@LS或KDJ_Rev@LS作为已确立的实盘首选：开发期较好但最近折Holdout显著转弱，存在开发期过拟合或阶段失效风险。KDJ_Rev的开发期盈亏平衡单边费率为2.41 bps，低于6 bps，仅适合低手续费/极低滑点账户。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为未分类，建议暂不登记为已实盘或待实盘策略。小时线可作为优先研究周期，对反转类与量价共振类做低成本模拟跟踪并补充独立验证；日线整体OOS为负，暂不提拔。待确认Holdout表现、交易成本与滑点后，再考虑调整台账状态。
- **风险提示**：日线Walk-Forward OOS Sharpe为-0.5651、Calmar为-0.1792，证据等级D_No_Edge；Holdout最近折Sharpe仅0.0635，且开发主策略与最近折策略不一致，日线优势不足以支持实盘推进。
- **风险提示**：小时线开发期Walk-Forward Sharpe为0.6762，但Holdout最近折Sharpe为-0.8401、Calmar为-0.3163、年化收益为-0.0437，开发期与Holdout显著分化，需警惕过拟合或策略阶段失效。
- **风险提示**：小时线KDJ_Rev@LS的开发期盈亏平衡单边费率为2.41 bps，SAR_Rev@LongOnly为5.09 bps，均低于6 bps；相关策略仅适合低手续费/极低滑点账户。
- **风险提示**：小时线night_open_gap_share为0.414，overnight_var_ratio为0.2491，夜盘开盘跳空贡献不可忽略；实测策略需检验跳空场景下的成交与风控表现。

---

# 烧碱主连（KQ.m@CZCE.SH）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`日小时收益均偏空` · `日线趋势与空头策略占优` · `小时线均值回归反空有效` · `夜盘开盘跳空占比高` · `量仓相关性偏弱`
- **一句话总结**：烧碱日线更适合谨慎偏空的趋势策略，小时线则以经过 Holdout 验证的反向均值回归空头为优先，需重点管理夜盘开盘跳空风险。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量306931.26、均收盘持仓量130750.21；小时线均成交量44233.86、均收盘持仓量132494.62。两个周期 zero_vol_ratio 均为0且 has_quality_alert 均为false，数据质量正常。日线证据等级为A_Strong_3bps_Liq，小时线为B_Survive_3bps；小时线开发期盈亏平衡单边费率为12.36 bps，Holdout为24.6357 bps，需将实际交易摩擦纳入评估。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa 为0.5472，vr_5为1.0162、vr_20为1.2043，er_20_mean为0.2604、runs_z为0.9072，显示持续性并不强但中期略偏趋势；开发期趋势类占Top20的13个，且MACD@ShortOnly与MA_Cross@ShortOnly表现靠前。小时线 hurst_dfa为0.5289，vr_5为0.9567、vr_20为0.8968，er_20_mean为0.2487、runs_z为2.0856（runs_p为0.037），统计结构更偏短期反转/均值回归；均值回归类占Top20的7个，ZScore_Revert表现突出。需区分行为标签：小时线KDJ_Rev为mr_like，不能与经典KDJ交叉策略混为一谈。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3148，vol_intraday_ann为0.2516，vol_gap_ann为0.156，overnight_var_ratio为0.2776，wick_ratio_med为0.5556。小时线vol_yz_ann为0.3183，vol_intraday_ann为0.2558，vol_gap_ann为0.1609，overnight_var_ratio为0.2835，wick_ratio_med为0.5833；night_cc_var_share为0.4807，而night_open_gap_share为0.8992，说明小时线夜盘风险尤其集中在开盘跳空，突破策略不应仅凭趋势统计加分。
- **量仓博弈与投机度**：日线spec_ratio_med为2.0606、corr_ret_doi为0.0955、corr_doi_next_ret为-0.0092、corr_vol_absret为0.171；小时线spec_ratio_med为0.2554、corr_ret_doi为0.0685、corr_doi_next_ret为-0.0096、corr_vol_absret为0.3351。两个周期收益与持仓变化的相关性都较弱，持仓变化对下一期收益的相关性接近零；小时线成交量与绝对收益的相关性高于日线，但量价共振类在两周期Top20中均无入选策略。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / A_Strong_3bps_Liq`）
- **四大类适配分 (0-100)**：`trend=82` ｜ `mean_reversion=63` ｜ `breakout=38` ｜ `volume_combo=25`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先继续检验MACD@ShortOnly、MA_Cross@ShortOnly等正向空头趋势策略：开发期Sharpe分别为2.564和2.335，盈亏平衡单边费率分别为301.24和211.86 bps；日线收益年化均值为-0.2234，Buy&Hold开发期Sharpe为-0.557。WF主策略DMA@LS的Holdout一致性标记为false；末段策略Holdout Sharpe为0.7038、Calmar为0.8165，而Holdout模式Sharpe为1.9721，需分别看待模式表现与末段策略表现，不宜据此直接认定DMA@LS稳健。
- **应避开类型**：不建议将DMA@LS或最新折KDJ@LS作为未经复核的唯一首选：Holdout一致性标记为false，末段策略Holdout仅Sharpe 0.7038、胜率0.4167；突破类开发期Top20仅1个候选，量价共振类为0个，不宜优先配置。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=57` ｜ `mean_reversion=88` ｜ `breakout=20` ｜ `volume_combo=22`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先小规模跟踪KDJ_Rev@ShortOnly（反空头、mr_like）：开发期Sharpe为1.4619、Calmar为1.596、153笔交易，且Holdout与开发期主策略一致；Holdout Sharpe为4.2195、Calmar为7.6154、胜率为0.7969，模式Holdout Sharpe为4.8831。静态均值回归候选ZScore_Revert@LS开发期Sharpe为2.18、盈亏平衡单边费率24.36 bps，可作为备选对照；Holdout结果不应视为未来收益保证。
- **应避开类型**：避免把经典正向KDJ或趋势突破直接等同于KDJ_Rev的反转表现；突破类和量价共振类在开发期Top20中均无入选策略。夜盘开盘跳空占比为0.8992，需防范开盘跳空导致反转信号失效。

## 三、行动建议与风险提示
- **实盘台账建议**：品种台账状态为已实盘。建议小时线优先以KDJ_Rev@ShortOnly作为扩指标验证对象，并与现有DKX空头、HCL空头及反BOLL+RSI多头记录分开评估；日线MA空头可继续观察，但应补充核验Holdout不一致情况下的策略稳定性，不宜仅凭开发期排名替换实盘指标。
- **风险提示**：日线WF主策略DMA@LS与最新折KDJ@LS的Holdout一致性标记为false；末段策略Holdout Sharpe为0.7038、最大回撤为0.0804，且12笔交易的胜率为0.4167，策略表现存在阶段差异。
- **风险提示**：小时线KDJ_Rev@ShortOnly Holdout表现显著强于开发期：Sharpe由1.4619升至4.2195，胜率由0.549升至0.7969；虽主策略一致，但Holdout仅覆盖783根小时K线，需警惕阶段性偶然。
- **风险提示**：小时线night_open_gap_share为0.8992，且wick_ratio_med为0.5833，夜盘开盘跳空与影线波动可能增加反转策略的止损和成交偏差风险。
- **风险提示**：小时线开发期盈亏平衡单边费率为12.36 bps、Holdout为24.6357 bps；日线开发期为176.28 bps、末段策略Holdout为33.8391 bps。应以实际策略换手和账户摩擦核验可交易性，不将回测费率空间直接视为实盘收益。

---

# 热卷主连（KQ.m@SHFE.hc）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`日线空头Holdout转正` · `小时线样本外失效` · `短周期反转候选较多` · `夜盘开盘跳空占比较高` · `量仓信号偏弱`
- **一句话总结**：热卷日线空头BBI在Holdout转正但开发期证据偏弱，小时线开发期盈利信号未能通过Holdout，宜优先复核日线、暂缓小时线实盘推进。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量402451.13、平均收盘持仓量638780.82；小时线均成交量57753.79、平均收盘持仓量636032.98。两个周期均无质量警报，日线零成交占比为0.0%，小时线为0.0021%，整体未见输入所示停盘或零成交异常；小时线成交量较日线低。日线有效OOS偏弱、小时线Holdout明显转负，交易证据质量需与数据质量区分看待。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4958，vr_5为0.9442、vr_20为0.939，er_20_mean为0.2391，runs_z为1.513；小时线hurst_dfa为0.4901，vr_5为0.96、vr_20为0.9252，er_20_mean为0.2431，runs_z为2.7661。两周期DFA与VR整体接近但略低于随机游走基准，ER偏低，支持持续性不强、反转类候选值得检验；小时线runs_z显著为正（runs_p=0.0057），显示方向序列特征不同于日线，但不足以单独证明可交易趋势。候选行为也并非一概按指标名称归类：例如小时线KDJ与ADTM_Rev标注为trend_like，而Donchian_Filtered_Rev标注为mr_like。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2477、overnight_var_ratio为0.1341、wick_ratio_med为0.5532；小时线vol_yz_ann为0.2462、overnight_var_ratio为0.1661、wick_ratio_med为0.5625。小时线夜盘收盘方差占比night_cc_var_share为0.3509，night_open_gap_share为0.6279，表明夜盘开盘缺口对夜盘波动贡献较高；两周期wick_ratio_med均超过0.55，需关注影线与反复波动造成的信号磨损。ARCH检验p值均为0.0，波动存在聚集特征。
- **量仓博弈与投机度**：日线spec_ratio_med为0.6957，corr_ret_doi为-0.0369、corr_doi_next_ret为0.0306、corr_vol_absret为0.1199；小时线spec_ratio_med为0.0895，三项相关性分别为-0.0279、0.0074、0.2806。收益与持仓变动、持仓变动与下一期收益的相关性在两个周期都接近零，量仓方向信号偏弱；小时线成交量与绝对收益相关性相对更高，为0.2806，成交活跃度与波动幅度存在一定联系，但不能据此认定方向预测能力。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=61` ｜ `mean_reversion=55` ｜ `breakout=47` ｜ `volume_combo=59`
- **优先大类**：trend, volume_combo ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：可将BBI@ShortOnly作为日线首要复核对象：开发期primary为该策略且3折均非空仓，但OOS Sharpe为-0.4759、Calmar为-0.2136，证据等级为D_No_Edge；截至2026-10-29的Holdout则Sharpe为0.8155、Calmar为0.8135、年化收益为4.36%，20笔交易、胜率45%，且Buy&Hold Sharpe为-0.3296。Holdout表现转正但与开发期弱势不一致，宜先做参数稳定性与成本压力复核，不据单段Holdout直接提拔。开发期静态候选中OBV_Rev@ShortOnly Sharpe为1.097，MA_Cross_Rev@ShortOnly为0.854，但这些是候选表现而非独立Holdout验证。
- **应避开类型**：避免将开发期静态榜单直接当作已验证优势：主策略开发OOS为负、HAC p值为0.3673；Holdout虽转正但仅20笔交易，样本有限。特别是OBV_Rev、SAR_EMA120_Rev等候选尚无输入所示独立策略级Holdout验证，不宜直接作为实盘首选。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；Valid_OOS_Positive，但Holdout失效`）
- **四大类适配分 (0-100)**：`trend=34` ｜ `mean_reversion=39` ｜ `breakout=43` ｜ `volume_combo=25`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议小时线策略提拔：开发期AMA@LS的OOS Sharpe仅0.1666、Calmar为0.0828，dev_be_bps为0.92；Holdout Sharpe为-0.9736、Calmar为-0.4874、年化收益为-7.34%、最大回撤为15.06%，且开发期主策略AMA与末折DKX不一致。开发期候选中的Donchian_Filtered_Rev@ShortOnly Sharpe为1.134、KDJ@ShortOnly为0.922，但Holdout整体明显转负，宜仅保留为后续研究对象。
- **应避开类型**：避免按开发期候选榜单直接部署AMA、DKX、Donchian_Filtered_Rev或KDJ：开发期表现未获Holdout支持，主策略Holdout转为明显亏损。当前dev_be_bps为0.92、hold_last_be_bps为0.0，均低于6 bps，相关开发期盈亏平衡指标仅适合低手续费/极低滑点账户；且Holdout亏损，低摩擦条件也不能消除样本外失效风险。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议先围绕日线BBI@ShortOnly开展独立复核与成本敏感性测试，确认开发期偏弱而Holdout转正是否稳定后再考虑提拔；小时线暂不进入实盘候选，维持观察并避免以静态开发期排名替代样本外验证。
- **风险提示**：日线BBI@ShortOnly开发OOS Sharpe为-0.4759、Calmar为-0.2136，证据等级D_No_Edge；Holdout虽有Sharpe 0.8155、Calmar 0.8135，但只有20笔交易，开发期与Holdout表现不一致。
- **风险提示**：小时线AMA@LS开发OOS Sharpe为0.1666，Holdout Sharpe降至-0.9736、年化收益为-7.34%、最大回撤为15.06%；开发期正向结果未能在Holdout延续。
- **风险提示**：小时线dev_be_bps为0.92、hold_last_be_bps为0.0，低于6 bps，相关指标仅适合低手续费/极低滑点账户；但Holdout亏损，不能仅凭低盈亏平衡成本认定策略可交易。
- **风险提示**：日线dev_be_bps为0.0，低于6 bps，开发期该盈亏平衡指标仅适合低手续费/极低滑点账户；日线Holdout的hold_last_be_bps为25.7326，成本条件需按具体策略口径分别复核。
- **风险提示**：小时线night_open_gap_share为0.6279，night_cc_var_share为0.3509，夜盘开盘缺口贡献较高；策略回测与执行评估需关注夜盘开盘时段的跳空影响。

---

# 焦炭主连（KQ.m@DCE.j）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低持续性震荡` · `小时涨跌交替` · `影线噪声偏重` · `夜盘开盘跳空集中` · `静态优势难兑现`
- **一句话总结**：焦炭双周期整体接近弱持续性的噪声市场，静态候选中均值回归较突出，但滚动选策及其Holdout未形成可靠正收益证据，当前应暂缓实盘、转向固定规则复核与模拟跟踪。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线18880根，均为Standard_Holdout，数据质量标记Clean且has_quality_alert为false，不属于短历史或异常数据降级。日线平均成交量122200.45、平均持仓量88587.37，小时线分别为16996.74和85844.69；开发期平均成交量分别为138985.19和19280.11，具有持续交易基础。日线零成交占比0.0、小时线0.0004，未触发质量告警；但均量不能替代盘口深度、实际滑点与容量检验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4862，vr_5为1.0002、vr_20为1.051，对应p值0.9973和0.6658，runs_z为0.7917、p值0.4285，不支持稳定趋势或强回归结论。小时线hurst_dfa为0.5044，vr_5为0.9803、vr_20为0.9965，对应p值0.2959和0.9366，也接近随机游走；但runs_z为4.9394、runs_p记录为0.0，提示涨跌符号交替偏多。两周期er_20_mean分别为0.2457和0.2623，路径效率偏低。虽然hurst_rs分别为0.573和0.5644，其他检验并未同步确认强持续性；dev20_adf_p均记录为0.0，也不能单独证明可交易回归收益。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.3641和0.3651，overnight_var_ratio分别为0.1309和0.1534，整体并非隔夜方差绝对主导。小时线存在夜盘，night_cc_var_share为0.3614、night_open_gap_share为0.7599，表明夜盘贡献部分波动且开盘跳空集中于夜盘，应单独核算跨时段执行成本。日线与小时线wick_ratio_med分别为0.5389和0.5714，影线噪声较明显；ret_skew分别为-0.561和-1.0488，tail_kurt_winsor分别为0.9425和1.7118，小时线负偏与尾部风险更突出。两周期arch_lm5_p均记录为0.0，需防范波动聚集。
- **量仓博弈与投机度**：日线spec_ratio_med为1.0658，小时线为0.1315，统计口径跨周期不宜直接等量比较。corr_ret_doi分别为0.0696和0.0783，持仓变化与当期收益仅弱相关；corr_doi_next_ret分别为0.0281和-0.0059，未显示稳定的持仓领先方向信号。corr_vol_absret分别为0.1048和0.2558，小时成交量与波动幅度的联系相对更强，但不能据此推导量价组合具有正收益。当前量仓信息更适合作为执行和风险过滤条件，而非独立方向依据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=29` ｜ `mean_reversion=42` ｜ `breakout=9` ｜ `volume_combo=9`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅保留研究优先级，不形成实盘推荐：优先复核mean_reversion中的ZScore_Fixed3@LS，静态Sharpe为0.858、Calmar为1.393、39笔、be_bps为65.61；其次研究归属于trend库、实际行为却为mr_like的TRIX_Rev@LS，静态Sharpe为0.803、be_bps为130.5。正向ZScore与反向TRIX均指向回归行为，不能将trend类得分理解为顺势有效。滚动WF整体Sharpe仅0.027、Calmar为0.0095、HAC p值0.959，32笔，dev_be_bps为5.12；实际选策仅适合低手续费/极低滑点账户，且尚不足以建立可靠优势。最新策略TRIX_Rev@ShortOnly的Holdout Sharpe为-0.2558、Calmar为-0.1895，主策略OutsideBar_Rev@LongOnly的Holdout Sharpe为-0.5607，两者均不能作为当前首选。所列静态候选缺少各自独立Holdout结果，需固定参数后重新验证。
- **应避开类型**：避开直接部署TRIX_Rev@ShortOnly及OutsideBar_Rev@LongOnly：前者静态Sharpe为0.697，但最新参数实例Holdout转负，存在参数选择与过拟合风险；后者主策略Holdout同样为负。OutsideBar_Rev虽属breakout策略库，实际为mr_like，不能视作突破成功证据。breakout与volume_combo均未进入静态Top20，不宜无证据扩展；单手网格也无直接候选实证。不能把静态高be_bps套用到滚动选策，也不能仅凭胜率或单边方向决定上线。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=27` ｜ `mean_reversion=43` ｜ `breakout=30` ｜ `volume_combo=20`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正向` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅建议固定策略研究与模拟：mean_reversion优先比较ZScore_Fixed3@LS与ZScore_Fixed3@LongOnly，静态Sharpe分别为1.427和1.391、Calmar分别为2.056和2.32、交易343笔和169笔、be_bps分别为11.04和15.5；LongOnly有独立研究价值，不因未超越Buy&Hold而否定。breakout可将HCL@LS作为次级对照，静态Sharpe为0.701、Calmar为0.68、be_bps为16.81。上述均不是已获独立Holdout确认的策略。现有滚动WF Sharpe为-0.0593、Calmar为-0.0223、848笔、dev_be_bps为0.0，3bps成本净损益为-1628.31；最新SAR_Rev@ShortOnly的Holdout Sharpe为-0.0169，主策略KDJ@LS为-0.4715，当前不宜实盘。现有选策即使仅适合低手续费/极低滑点账户，也尚未证明零成本下具有优势。
- **应避开类型**：避开沿用KDJ@LS和SAR_Rev@ShortOnly作为上线默认值。KDJ虽归于mean_reversion策略库，本次primary_behavior为trend_like，不能将其失败解释为所有回归策略失效。trend静态Top20占13席，MACD@LS静态Sharpe为0.69、TRIX@LS为0.634，但类内数量不代表滚动稳健性；不得据此直接扩展趋势组合。BOLL_RSI@ShortOnly虽静态Sharpe为0.593、be_bps为48.37，但仅60笔且缺少其独立Holdout，不宜升级为量价主策略。避免以静态ZScore高Sharpe替代盲测，也避免未经验证的高频网格加仓。

## 三、行动建议与风险提示
- **实盘台账建议**：台账保持“待回测”，暂不提拔至待实盘；本次P3源于交易优势证据不足，而非数据质量异常。先以固定规则和固定参数复核日线ZScore_Fixed3@LS、小时线ZScore_Fixed3@LS及LongOnly，明确其独立验证窗口，再进行含真实手续费、滑点及夜盘跳空执行约束的模拟跟踪。小时HCL仅作为次级对照，日线反向TRIX保留诊断研究，不沿用已经Holdout转负的最新实例。当前Holdout已被用于评估，后续调参不得继续把同一窗口称为未见盲测；待新增独立样本确认后再考虑升级。
- **风险提示**：日线滚动WF Sharpe仅0.027、HAC p值0.959；小时线分别为-0.0593和0.9111，均缺少稳定正收益的统计支持。Valid_OOS_Positive标签不能替代对日线微弱收益的经济意义审查。
- **风险提示**：日线TRIX_Rev@ShortOnly静态Sharpe为0.697，但最新参数实例Holdout Sharpe为-0.2558；主策略OutsideBar_Rev@LongOnly的Holdout Sharpe为-0.5607，需警惕参数选择、过拟合与跨期失效。
- **风险提示**：小时线最新SAR_Rev@ShortOnly的Holdout Sharpe为-0.0169，主策略KDJ@LS为-0.4715；小时ZScore_Fixed3@LS的静态Sharpe虽为1.427，但没有该候选的独立Holdout结果，不能据此宣称已验证有效。
- **风险提示**：日线dev_be_bps为5.12，小时线为0.0，两周期hold_last_be_bps及hold_mode_be_bps均为0.0：仅适合低手续费/极低滑点账户；其中0.0并不代表低成本即可盈利，而是当前没有显示正向摩擦预算。
- **风险提示**：日线最新策略Holdout仅9笔，胜率0.6667但Sharpe为-0.2558；小时线最新策略115笔、胜率0.6但Sharpe为-0.0169，胜率不能替代盈亏比和净收益验证。
- **风险提示**：小时night_open_gap_share为0.7599、wick_ratio_med为0.5714、ret_skew为-1.0488，夜盘跳空、影线触发和负尾风险可能侵蚀回测优势，需验证成交可实现性。
- **风险提示**：两周期is_consistent_last_eq_mode均为false，最新策略与主策略不是同一部署口径，应分别审查其Holdout，不得混用。单边策略应按自身跨期净收益和风险评价，不以是否跑赢Buy&Hold作为唯一淘汰标准。

---

# 焦煤主连（KQ.m@DCE.jm）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`低效率震荡切换` · `夜盘开盘跳空集中` · `影线偏长易磨损` · `正反策略依周期分化` · `小时负偏尾险`
- **一句话总结**：焦煤双周期均缺乏强持续性，日线反向BBI多头可保留观察，但最新折策略盲测几乎无收益；小时线虽有DKX、MACD及ZScore静态亮点，滚动选模与Holdout却未形成有效优势，暂不宜按台账直接上线。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线18880根，均为Standard_Holdout且无质量警报，Holdout数据均为Clean。日线平均成交量245600.26、平均持仓172122.13，小时线分别为34160.29、167851.91；开发期平均成交量分别为129340.13、17779.24，具备开展策略研究的成交基础。日线零成交比例0，小时线0.0004，不构成输入所标识的数据质量异常，但平均成交量不能替代盘口深度与实际滑点检验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4993，vr_5/vr_20为0.9926/1.0176，对应p值0.8863/0.883，整体接近随机游走；小时线hurst_dfa为0.5093，vr_5/vr_20为0.9687/0.9714，对应p值0.084/0.5072，仅有较弱的短程回归倾向。日线与小时线er_20_mean分别为0.2374、0.2484，路径效率均不高；runs_z分别为3.2004、5.4008，提示收益符号切换较频繁。不能据此认定纯趋势或纯回归全面占优，应以具体行为及独立验证结果筛选。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.4031、0.4107，overnight_var_ratio分别为0.1857、0.2077，波动不可忽视且隔夜跳空不是唯一来源。小时线夜盘收益方差占比0.4221、night_open_gap_share为0.8307，表明夜盘贡献较多波动，开盘缺口结构尤其需要控制。日线与小时线wick_ratio_med分别为0.5543、0.5769，影线占比较高，追价突破容易受反复穿越影响。小时线收益偏度-1.1817、缩尾峰度1.8321，需重点防范下行尾部风险。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为1.0571、0.1343，周期聚合口径不同，不宜直接据其高低判断投机强弱变化。corr_ret_doi分别为0.0886、0.079，corr_doi_next_ret分别为0.0268、0.0107，增仓与方向及后续收益关系均较弱，不支持将持仓变化单独作为强方向信号。corr_vol_absret分别为0.1302、0.2829，小时线成交量更偏向反映波动强弱，而非直接提供涨跌预测；量价组合仍需逐策略验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=64` ｜ `mean_reversion=43` ｜ `breakout=51` ｜ `volume_combo=15`
- **优先大类**：trend, breakout ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：优先观察BBI_Rev@LongOnly：按策略库属于trend，但实际行为为mr_like，不应解释成追涨趋势。开发期滚动选模整体OOS Sharpe为0.1846、Calmar为0.1037，45笔交易，dev_be_bps为25.85，3bps净收益436.67；这些是滚动组合证据，不是BBI单策略的独立开发期成绩。Holdout的mode口径与last口径不一致，主策略对应mode口径Sharpe为0.5984、Calmar为0.6831、be_bps为35.6351，可保留为日线观察对象。突破类仅作为后续复验方向：OutsideBar_Rev@LS静态Sharpe为1.035、Calmar为1.381，行为实为mr_like；正向DMI@ShortOnly静态Sharpe为0.854，可作为另一方向的候选，不应与反向BBI混成同一交易逻辑。
- **应避开类型**：不宜优先上线最新折Donchian_Filtered_Rev@ShortOnly：Holdout Sharpe仅0.0034、Calmar为0.0026，9笔交易，be_bps仅0.9171，仅适合低手续费/极低滑点账户，且即便如此优势仍近乎为零。OutsideBar_Rev和DMI的静态高分不等于已通过各自独立Holdout，避免直接按静态排名部署并防范选择过拟合。mean_reversion类中的RSI@LS及CCI_Rev@ShortOnly均被标记为trend_like，不能据其表现推导单手区间网格有效；volume_combo未进入Top20，暂不优先。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=39` ｜ `mean_reversion=38` ｜ `breakout=10` ｜ `volume_combo=30`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前仅做研究排序，不形成上线推荐。滚动主策略与最新折均为BBI_Rev@ShortOnly，开发期OOS Sharpe为-0.0715、Calmar为-0.0351，430笔交易，3bps净收益-693.54；Holdout同口径Sharpe进一步降至-0.5442、Calmar为-0.3579，221笔交易，未建立可交易优势。若继续复验，趋势类优先核查台账DKX@LS，其静态Sharpe为0.844、Calmar为0.545、be_bps为28.8，并与MACD@LS静态Sharpe 0.848对照；真正回归类可核查ZScore_Fixed3@LongOnly，静态Sharpe为1.092、be_bps为15.32。上述候选均未提供各自独立Holdout结果，只适合冻结参数后模拟跟踪。
- **应避开类型**：暂缓BBI_Rev@ShortOnly及据此扩展的小时反向空头方案：开发期和Holdout均负，dev_be_bps与hold_last_be_bps均为0；摩擦条件上仅适合低手续费/极低滑点账户，但低成本也不能挽救当前负收益证据。不要因DKX、MACD、ZScore静态表现较好就认定其可替代上线，须排除静态筛选过拟合。DPO@LS虽然归入mean_reversion，实际behavior为trend_like，不能用其Sharpe 0.867证明回归或网格有效。breakout无Top20候选，暂缓；SAR_EMA120与OBV只有静态支持，不宜将量价共振视为已验证优势。

## 三、行动建议与风险提示
- **实盘台账建议**：维持品种待实盘状态，不直接上线台账中的小时DKX多空，也不以失败的小时BBI反空替换。日线BBI_Rev@LongOnly提为优先模拟观察对象，明确固定mode策略与滚动last策略是不同口径；小时线按P3暂缓/避雷管理，DKX@LS仅保留冻结参数复验资格。先完成包含真实费用、夜盘开盘滑点和逐笔收益分布的前向模拟，再决定是否启用日线方案或恢复小时候选；不因单边方向或未跑赢Buy&Hold而直接淘汰策略。
- **风险提示**：日线开发期OOS HAC p值为0.7547，小时线为0.8891，均缺乏强统计显著性；日线B_Survive_3bps不能等同于稳健盈利已获确认。
- **风险提示**：日线Holdout的mode与last不一致：mode Sharpe为0.5984，而last仅0.0034。不能将mode表现包装为最新折Donchian_Filtered_Rev@ShortOnly的成绩，也不能忽略策略切换风险。
- **风险提示**：日线最新折Holdout只有9笔交易，胜率0.7778但Sharpe仅0.0034，说明高胜率不代表有效收益优势；hold_last_be_bps为0.9171，仅适合低手续费/极低滑点账户。
- **风险提示**：小时BBI_Rev@ShortOnly开发期OOS Sharpe为-0.0715，Holdout为-0.5442，Holdout胜率虽为0.6787仍亏损；应核查盈亏分布，不能据胜率继续推进。其开发期和Holdout盈亏平衡费率均为0，不具备已验证的抗摩擦空间。
- **风险提示**：小时DKX@LS静态Sharpe为0.844、ZScore_Fixed3@LongOnly为1.092，但缺少各自独立Holdout证据；日线OutsideBar_Rev@LS静态Sharpe为1.035亦存在同样证据缺口，须防范多候选筛选过拟合。
- **风险提示**：小时night_open_gap_share为0.8307、收益偏度为-1.1817，叠加wick_ratio_med为0.5769，夜盘开盘滑点、负向跳变与止损反复触发均需专项压力测试。
- **风险提示**：单边候选应按自身风险收益评价：日线DMI@ShortOnly静态Sharpe为0.854，小时ZScore_Fixed3@LongOnly为1.092，不能仅因Holdout买入持有Sharpe分别为0.4652、0.4163而否定其方向结构；但也不能据静态优势跳过独立检验。

---

# 燃油主连（KQ.m@SHFE.fu）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`弱持续低效率` · `反转候选占优` · `跳空与影线磨损` · `量仓方向信号弱` · `滚动实证无优势`
- **一句话总结**：燃油日线与小时线均缺乏稳定趋势持续性，静态候选偏向反转交易，但日线滚动选择持续空仓、小时线胜出策略独立Holdout转负，当前应暂缓实盘，仅保留回归及反突破方向的研究价值。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量615038.8、平均收盘持仓206485.55，小时线分别为95494.11和221144.56；开发期平均成交量分别为612500.42和96327.65，均量显示具备一定交易承载基础，但不能据此保证具体时段的盘口深度与滑点。日线和小时线零成交比例分别为0.2094和0.1758，零收益比例分别为0.2114和0.2059，历史非活跃记录不可忽视；不过两周期has_quality_alert均为false，开发期及Holdout质量均为Clean，不应误判为Test_Quality_Alert。当前降级主要来自策略证据不足，而非已触发的数据质量红线。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4645，略偏反持续；vr_5为0.9917、vr_20为0.9944，对应p值0.887和0.9646，不能拒绝随机游走。小时线hurst_dfa为0.4978，接近随机；vr_5为0.9482、p值0.0817，仅提供较弱的短程回归线索，vr_20为0.9633、p值0.5341，证据不显著。日线和小时线er_20_mean分别为0.2952和0.3013，路径方向效率均不高；日线runs_z为0.5831、p值0.5598，符号序列无显著异常，小时线runs_z为3.972、p值0.0001，支持收益符号更频繁交替。整体更适合优先研究反转，而非假定存在可稳定交易的趋势或均值回归优势。
- **波动、夜盘跳空与毛刺**：日线和小时线vol_yz_ann分别为0.3986和0.4069，overnight_var_ratio分别为0.4506和0.6033，表明开收盘间隔跳空相关方差不可忽视；小时线该指标不能直接等同于夜盘方差占比。小时线明确存在夜盘，night_cc_var_share为0.3804，night_open_gap_share为0.3554。日线和小时线wick_ratio_med分别为0.5227和0.5625，影线较多，追价突破容易遭遇回撤与反复触发。两周期ARCH检验p值分别为0.0001和0.0，存在波动聚集；小时线收益偏度-1.4647、尾部峰度4.5387，需特别防范负向尾部冲击。
- **量仓博弈与投机度**：日线spec_ratio_med为2.7005，小时线为0.3073，两者受周期聚合尺度影响，不宜直接解释为交易者结构的差异。日线corr_ret_doi为-0.0296、corr_doi_next_ret为0.0213；小时线分别为-0.0115和-0.0103，持仓变化对同期及下一期方向的线性提示均很弱。日线corr_vol_absret为0.3339，小时线为0.281，成交活跃度与波动幅度存在正相关，但不能由此推出量价指标具有稳定方向预测能力。量价共振类在静态前20名中的覆盖也较少，日线为0项、小时线为2项。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_NoStrategy_Cash`）
- **四大类适配分 (0-100)**：`trend=18` ｜ `mean_reversion=32` ｜ `breakout=12` ｜ `volume_combo=5`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：实盘首选仍为空仓。3折Walk-Forward的non_cash_fold_ratio为0.0，主策略与最新折均为Cash_NoStrategy，开发期及394根日线Holdout均无交易，不能将空仓零回撤理解为有效交易策略。仅作为后续研究，可优先复核RSI_Rev@LS和KDJ_Rev@LS：静态Sharpe分别为1.516和1.485，盈亏平衡单边费率分别为51.17和60.53bps；但这些数值不是滚动胜出策略的Holdout结果。均值回归类占静态前20名的10项，构成相对研究优先级，不构成上线依据。
- **应避开类型**：避免直接上线静态高Sharpe的RSI_Rev、KDJ_Rev或HULLMA_Rev，也不宜据此扩大到未经验证的网格策略。HULLMA_Rev@LS虽归属trend库、静态Sharpe为1.37，但behavior为mr_like，不能作为正向趋势有效的证据；HCL_Rev@LS归属breakout库，但同样为反转行为，Sharpe仅0.754。KDJ、RSI在此入选的是_Rev版本，不能把结论外推至经典交叉版。volume_combo无静态前20名候选，暂不优先；LongOnly候选可保留研究，不因是否跑赢Buy&Hold而单独否定，但同样缺少独立策略验证。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=27` ｜ `mean_reversion=38` ｜ `breakout=35` ｜ `volume_combo=10`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：不建议上线当前胜出策略BOLL_RSI@LS。其开发期OOS Sharpe仅0.0618、Calmar为0.0423、HAC p值0.8996，26笔交易不足以支持稳定优势；Holdout共37笔交易，Sharpe降至-0.6851、Calmar为-0.3264、年化收益为-0.2778%，实证未通过。后续模拟研究可优先考察正向VWAP_Revert@LS，以及反向ATR_Breakout_Rev@LS、OutsideBar_Rev@LS，静态Sharpe分别为1.105、1.155和1.069，盈亏平衡单边费率分别为50.51、45.3和37.41bps。这些候选均为mr_like，其中后两者按指标库仍归breakout类，并不代表顺势突破获支持；输入未提供它们各自的独立Holdout结果，不能替代现有失败策略直接实盘。
- **应避开类型**：避开继续实盘部署BOLL_RSI@LS，以及仅凭静态排名认定反突破已验证有效的做法，需警惕策略筛选与参数适配造成的过拟合风险。量价共振类的SAR_EMA120_Rev@LS和OBV_Rev@LS静态Sharpe仅0.58和0.549，后者盈亏平衡单边费率仅6.18bps，摩擦余量有限。PercentStepGrid@LS静态Sharpe虽为1.022，但624笔交易对应盈亏平衡费率8.91bps，不能忽视执行磨损。TRIX@LS属于正向trend_like，静态Sharpe0.935，可作次级研究对照，不能因整体反转倾向而一概排除；LongOnly也不应仅因Buy&Hold表现更高而被否定。

## 三、行动建议与风险提示
- **实盘台账建议**：台账当前为待实盘，已记录小时RSI&ADX，应暂停该品种的实盘提拔。输入并未提供RSI_ADX自身的滚动与Holdout结果，不能将BOLL_RSI的结果冒充其验证结果，也不能据台账记录认定已经过关。日线继续空仓观察；小时线保留VWAP_Revert、ATR_Breakout_Rev及OutsideBar_Rev作为模拟跟踪候选，TRIX作为趋势对照，先补做候选级滚动验证、参数稳定性及费率压力测试，再冻结规则开展新增样本的前瞻跟踪。不得反复利用截至2026-10-29的既有Holdout筛选后，再将其称为独立盲测。
- **风险提示**：两周期证据等级均为D_No_Edge。日线3折滚动非空仓比例为0.0，小时线为0.333；静态候选Sharpe较高不等于动态选择流程具备可交易优势。
- **风险提示**：小时BOLL_RSI@LS开发期OOS Sharpe为0.0618、HAC p值0.8996，Holdout Sharpe为-0.6851、最大回撤为0.8512%，提示优势不稳及筛选过拟合风险；停用依据是自身实证弱且转负，而非仅未跑赢Holdout Buy&Hold Sharpe 0.6665。
- **风险提示**：小时胜出策略dev_be_bps为6.27，抗摩擦余量不宽，Holdout盈亏平衡单边费率为0.0bps。按低于6bps的摩擦警戒标准，即便后续修复，也仅适合低手续费/极低滑点账户；当前Holdout亏损不能靠低手续费自动修复，不应据此放行实盘。
- **风险提示**：日线dev_be_bps和hold_last_be_bps均为0.0，对应Cash_NoStrategy及零交易，不是有效交易策略的成本承受能力，也不是低费率即可盈利的证据。
- **风险提示**：日线与小时线零成交比例分别为0.2094和0.1758，虽未触发质量警报，仍应核查历史非活跃区间、连续合约拼接与实际交易时段，避免均量掩盖局部执行风险。
- **风险提示**：小时线overnight_var_ratio为0.6033、night_open_gap_share为0.3554，且收益偏度为-1.4647；反转与单手网格均需防范跳空穿越止损及持续单边冲击，不能用高胜率代替尾部风险控制。
- **风险提示**：日线RSI_Rev@LS的静态胜率为0.739、HULLMA_Rev@LS为0.771，小时SAR_EMA120_Rev@LS为0.75，但均不能替代独立Holdout证据；研究适配评分不代表收益概率或上线通过率。

---

# 玉米主连（KQ.m@DCE.c）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`低波动高流动性` · `跳空贡献不可忽视` · `收益持续性偏弱` · `小时线量价波动关联较强` · `策略方向稳定性待验证`
- **一句话总结**：玉米成交活跃、整体波动偏低且收益持续性证据有限；小时线开发期与Holdout表现相对较好，但证据等级偏薄且成本敏感，宜低成本模拟观察后再决定实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量413539.25、均收盘持仓量768103.65；小时线均成交量65501.78、均收盘持仓量786213.84。两个周期has_quality_alert均为false，Holdout均为Clean，零成交占比日线0.0、小时线0.0001，样本质量与成交活跃度总体良好；小时线零收益占比为0.1084。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5029，vr_5为1.0096、vr_20为0.9068（对应p值0.8377、0.3754），er_20_mean为0.2454、runs_z为0.9324，未见显著持续性或回归证据。小时线hurst_dfa为0.4967，vr_5为0.9948、vr_20为1.0097，er_20_mean为0.2698；runs_z为6.3768、runs_p为0.0，符号序列存在显著的分段/切换特征，但VR接近1，整体仍不支持单一趋势或均值回归结论。hurst_rs虽分别为0.5767和0.5722，需结合其他指标谨慎解读。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1375，overnight_var_ratio为0.3053，wick_ratio_med为0.56；小时线vol_yz_ann为0.1394，overnight_var_ratio为0.3314，night_open_gap_share为0.2292、night_cc_var_share为0.2075、wick_ratio_med为0.6。波动水平整体不高，但隔夜方差与夜盘开盘缺口占比不可忽略，小时线影线占比偏高，执行中需考虑跳空与毛刺风险。
- **量仓博弈与投机度**：日线spec_ratio_med为0.5063，corr_ret_doi为0.0566、corr_doi_next_ret为-0.0072、corr_vol_absret为0.2497；小时线对应为0.0647、0.0552、0.0009和0.3997。收益与持仓变化、持仓变化与下一期收益的相关性均较弱，持仓信号缺少明显领先证据；成交量与绝对收益的关联在小时线更强。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / C_Thin_or_ZeroCost；数据质量正常，但开发期统计证据偏弱`）
- **四大类适配分 (0-100)**：`trend=57` ｜ `mean_reversion=62` ｜ `breakout=64` ｜ `volume_combo=45`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：可将Donchian_Filtered@LongOnly作为低仓位观察候选，但开发期OOS Sharpe仅0.0534、Calmar为0.023，HAC p值0.9199；Holdout last Sharpe为1.3445、年化收益4.23%、最大回撤2.4%，但仅26笔交易且is_consistent_last_eq_mode为false，hold_mode Sharpe为-0.2498。Holdout结果有参考价值，但尚不足以确认方向与模式稳定性；与买入持有Holdout Sharpe -0.2045相比，不能仅因未跑赢基准否定LongOnly候选。
- **应避开类型**：避免仅凭开发期静态排名追逐ATR_Breakout：其Sharpe为0.741但仅8笔交易、盈亏平衡单边费率为200.8 bps；同时谨慎对待KDJ@ShortOnly，其仅为最新折策略，与主策略Donchian_Filtered@LongOnly方向不一致。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；数据质量正常，但策略证据与成本承受力有限`）
- **四大类适配分 (0-100)**：`trend=78` ｜ `mean_reversion=65` ｜ `breakout=47` ｜ `volume_combo=74`
- **优先大类**：trend, volume_combo ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先以GUPPYMA@LS作为正向趋势观察候选（静态Sharpe 1.269、Calmar 2.006、144笔交易，盈亏平衡单边费率18.56 bps），并将BOLL_RSI_Rev@LS作为反做对照。开发期主策略BOLL_RSI_Rev@LS的OOS Sharpe为0.2249、Calmar为0.1597、116笔交易；Holdout last Sharpe为0.463、年化收益1.15%、最大回撤3.76%、53笔交易，但Holdout模式Sharpe仅0.0108且is_consistent_last_eq_mode为false，需继续验证。
- **应避开类型**：避免把突破类作为首选：其Top20仅1个候选。对BOLL_RSI_Rev高摩擦静态候选保持谨慎，其ShortOnly和LS版本的盈亏平衡单边费率分别为39.75和22.92 bps；也不要把低盈亏平衡费率的OBV@LS静态表现直接视为Holdout有效性证据。

## 三、行动建议与风险提示
- **实盘台账建议**：台账当前为待实盘，小时已有SAR多空记录。暂不建议直接替换为单一新策略或扩展为实盘策略组；先以小时线为重点，对SAR多空、GUPPYMA@LS与BOLL_RSI_Rev开展含实际费率和滑点的模拟跟踪，并检查方向与模式一致性。日线Donchian_Filtered@LongOnly可作为辅助观察，不宜仅凭Holdout的26笔交易提高仓位。
- **风险提示**：日线开发期dev_be_bps为1.98 bps，小时线为3.22 bps，均低于6 bps；小时Holdout last盈亏平衡单边费率为4.1013 bps。相关结果仅适合低手续费/极低滑点账户。
- **风险提示**：两个周期evidence_grade均为C_Thin_or_ZeroCost，开发期OOS HAC p值分别为日线0.9199、小时线0.6637，统计证据不足以确认稳定超额收益。
- **风险提示**：日线Holdout last Sharpe为1.3445，但仅26笔交易，且is_consistent_last_eq_mode为false；同周期hold_mode Sharpe为-0.2498，表现对策略模式可能敏感。
- **风险提示**：小时Holdout last Sharpe为0.463、53笔交易，而hold_mode Sharpe仅0.0108；开发期与Holdout结果虽均为正，但模式一致性仍未通过。
- **风险提示**：小时线night_open_gap_share为0.2292、wick_ratio_med为0.6；隔夜跳空与影线结构可能增加实际成交偏差。

---

# 玻璃主连（KQ.m@CZCE.FG）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`低效率反复震荡` · `空头候选占优` · `影线噪声偏重` · `夜盘开盘跳空集中` · `开发盲测表现分化`
- **一句话总结**：玻璃双周期整体接近随机游走、方向交替较多，静态候选偏向空头趋势，但滚动开发期均未验证稳定优势；小时线ATR反向突破虽有较好Holdout表现，目前仍宜模拟观察，不宜直接将台账中的日线DKX多空推进实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线19047根，均为Standard_Holdout，has_quality_alert均为false，开发与Holdout质量标记均为Clean，不触发数据质量避雷。日线均成交量720038.71、均收盘持仓554466.49；小时线分别为99271.37和540485.35。开发期均成交量分别为579474.2和78910.84，成交活跃度具备研究基础，但均值不能替代盘口深度与实际冲击成本检验。日线零成交比例0.0，小时线0.0004；小时线零收益比例0.0877，需保留执行与报价离散性检查。
- **趋势持续性 vs 均值回归**：日线与小时线hurst_dfa分别为0.4896、0.4832，均接近0.5，不能据此认定强均值回归。日线vr_5/vr_20为1.0061/0.9871，对应p值0.9065/0.9147；小时线为0.9739/0.9711，对应p值0.1817/0.5156，均未给出显著偏离随机游走的证据。er_20_mean分别仅0.2475、0.2498，路径方向效率有限；runs_z分别为4.6189、6.7422，runs_p均为0.0，提示方向交替较多。静态空头趋势候选的表现应理解为特定策略和阶段的方向优势，而非全样本强趋势性格；小时线DPO虽归入mean_reversion库，输入behavior为trend_like，不能当作均值回归成功证据。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.3042、0.3103，overnight_var_ratio分别为0.1502、0.1623，隔夜跳空并非总体方差的绝对主导。小时线有夜盘，night_cc_var_share为0.412，night_open_gap_share为0.8629，说明夜盘波动不可忽略且开盘跳空份额高度集中于夜盘，但不能将0.8629解释为全部收益方差占比。日线与小时线wick_ratio_med分别为0.5714、0.6，影线较重，裸突破易受噪声干扰；arch_lm5_p分别为0.0、0.0036，存在波动聚集，需验证波动过滤与跳空成交假设。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为1.1204、0.1352，体现不同K线聚合尺度下的成交持仓周转特征，不宜直接据此判定哪一周期投机更强。corr_ret_doi分别为0.0275、0.0282，corr_doi_next_ret分别为-0.0124、-0.0052，量仓变化对方向的线性解释和预测均很弱。corr_vol_absret分别为0.3209、0.3985，成交量与波动幅度的联系比与方向的联系更明确，量价指标宜作为活跃度或波动过滤，不宜单凭增仓追涨杀跌。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=44` ｜ `mean_reversion=25` ｜ `breakout=42` ｜ `volume_combo=28`
- **优先大类**：trend, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂无可直接实盘的日线首选，类别评分仅表示后续研究排序。静态前20名中trend占12席，MACD@ShortOnly的Sharpe为1.259、Calmar为1.245、27笔交易，MA_Cross@ShortOnly的Sharpe为1.143；breakout中OutsideBar_Rev@ShortOnly的Sharpe为1.38、Calmar为1.623、20笔交易，可作为空头方向的冻结参数复验候选。上述候选均缺少输入中的各自独立Holdout结果。实际滚动WF的Sharpe为-0.1173、HAC p值0.8268、69笔交易，不能用静态排名替代滚动验证。末折ATR_Breakout_Rev@LS在Holdout的Sharpe为0.5716、Calmar为0.5167、盈亏平衡单边费率215.9661 bps，但仅7笔交易，不足以提拔为首选。
- **应避开类型**：暂缓ADTM@LongOnly及未经验证的日线DKX多空上线：前者开发期主策略所对应的Holdout mode Sharpe为-0.5531，mode盈亏平衡费率为0.0 bps；后者只有台账记录，没有输入中的独立策略业绩。避免将末折ATR反向突破7笔交易的正收益视为稳定优势，或将静态最优空头策略视为已通过盲测。mean_reversion库中的CCI_Rev、BOLL_Rev均标记trend_like，不应据此推广单手区间网格；volume_combo仅1个静态前20候选，亦不足以优先部署。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=45` ｜ `mean_reversion=39` ｜ `breakout=63` ｜ `volume_combo=34`
- **优先大类**：breakout, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先模拟跟踪ATR_Breakout_Rev@LS，参数(14,1.5)，其策略库归属为breakout、实际行为为mr_like。开发期主策略与末折策略名称相同，Holdout末折口径Sharpe为1.1527、Calmar为1.2537、77笔交易、胜率0.6364，盈亏平衡单边费率39.0881 bps，明显优于日线末折候选的交易样本量。但开发期WF Sharpe为-0.0242、HAC p值0.9631、394笔交易，尚不能认为跨阶段优势成立。Holdout mode口径Sharpe仅0.3015、Calmar为0.2315、盈亏平衡费率19.0868 bps，应核对两种净值口径。正向空头Donchian_Filtered可作次级独立复验候选，静态Sharpe为1.02、Calmar为1.087、177笔交易，但无该候选独立Holdout数据。
- **应避开类型**：避免仅凭Holdout末折Sharpe 1.1527直接重仓ATR反向突破，开发期接近零且为负，存在样本偶然性与参数选择风险。避免把DPO@LS的静态Sharpe 0.914解释为均值回归优势，其behavior为trend_like；BOLL_Rev@ShortOnly同样为trend_like，不能推广至传统抄底摸顶或网格。量价共振暂不优先，OBV@LS静态盈亏平衡费率仅8.09 bps、690笔交易，相比低换手候选更需检验摩擦；不应将量能相关性直接当作方向预测能力。

## 三、行动建议与风险提示
- **实盘台账建议**：维持“待实盘”，不将现有日线DKX多空直接转为实盘，也不依据其他指标的成绩替DKX背书。把小时线ATR_Breakout_Rev@LS(14,1.5)列为优先模拟跟踪候选，先核对Holdout last与mode的净值构造、交易清单和费用假设，再用冻结参数新增前向样本，重点验证夜盘开盘跳空成交、滑点及开发至盲测的一致性。日线MACD空头、OutsideBar反向空头和小时线Donchian正向空头仅进入独立复验队列；未形成持续净成本后优势前，不作实盘替换或扩仓。
- **风险提示**：双周期均为D_No_Edge：日线WF Sharpe为-0.1173、HAC p值0.8268；小时线为-0.0242、0.9631，当前没有显著的滚动开发期优势。
- **风险提示**：两个周期dev_be_bps均为0.0，3 bps成本下开发期净损益分别为-293.32、-467.14。若继续开发期同类试验，仅适合低手续费/极低滑点账户；即使低摩擦也不能据此认定策略盈利。
- **风险提示**：小时线ATR反向突破的Holdout末折Sharpe为1.1527，但开发期WF Sharpe为-0.0242，存在阶段依赖、样本偶然性及选择过拟合风险，不能凭单段盲测将其定为成熟首选。
- **风险提示**：小时线is_consistent_last_eq_mode虽为true，last与mode的Sharpe仍分别为1.1527和0.3015，盈亏平衡费率分别为39.0881和19.0868 bps；该标记不能替代净值口径核对，也不能认为两组业绩相同。
- **风险提示**：日线is_consistent_last_eq_mode为false，末折Holdout仅7笔交易、Sharpe为0.5716，而mode Sharpe为-0.5531；策略选择与口径分化明显，不宜忽略主策略失效及潜在过拟合风险。
- **风险提示**：日线和小时线静态空头候选较强，但并无这些候选逐一对应的独立Holdout结果。Buy&Hold开发期Sharpe分别为-0.847、-0.374，只提供阶段背景，不能替代策略自身的正收益与稳健性检验，也不能因单边结构而否定有效空头策略。
- **风险提示**：小时线night_open_gap_share为0.8629、wick_ratio_med为0.6，夜盘开盘与影线噪声可能放大止损和突破成交偏差；均成交量充足并不保证特定时点滑点可控。

---

# 瓶片主连（KQ.m@CZCE.PR）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线短历史探索型` · `小时线夜盘跳空主导型` · `低效率弱趋势与均值回摆并存` · `开发期空头网格占优` · `量仓变化对后续收益预测弱`
- **一句话总结**：瓶片日线开发期以反向均值回归和空头网格表现较好但尚无独立Holdout，小时线则出现开发期优势与Holdout大幅失效的明显断裂，当前不宜扩展实盘指标。

## 一、微观统计画像归因
- **流动性与数据质量**：日线521根K线，avg_volume为58508.35、avg_close_oi为33684.25，zero_vol_ratio为0.0，has_quality_alert为false，成交与持仓基础正常；但data_tier为ShortHistory_Exploratory且仅有2个WF折。小时线3613根K线，avg_volume为8436.99、avg_close_oi为34001.02，zero_vol_ratio为0.0、has_quality_alert为false，数据质量清洁，但按小时Bar口径成交量低于日线，开发期dev_avg_volume为7699.76。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5437，略高于0.5但vr_5为1.0217、vr_20为1.0615且对应p值为0.8751和0.8451，er_20_mean仅为0.2052，runs_z为0.0414、runs_p为0.967，说明持续性和方向性证据较弱，偏弱趋势与均值回摆混合。小时线hurst_dfa为0.5161，vr_5为0.954、vr_20为0.9497，er_20_mean为0.2524，整体接近随机并略偏反转；runs_z为2.1979、runs_p为0.028，序列结构显著偏离随机，但不足以单独确认稳定趋势。开发期候选中的反向趋势指标实际均标注为mr_like，应按行为类型而非指标名称判断。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3001、vol_intraday_ann为0.2635、vol_gap_ann为0.129、overnight_var_ratio为0.1933，jump_flag_count为12，wick_ratio_med为0.5423，整体波动不低但隔夜贡献低于小时线。小时线vol_yz_ann为0.299、vol_intraday_ann为0.2367、vol_gap_ann为0.1643、overnight_var_ratio为0.3252，night_cc_var_share为0.3373、night_open_gap_share为0.5048，jump_flag_count为25，wick_ratio_med为0.5625，且ret_skew为-1.5331、tail_kurt_winsor为3.8173，显示夜盘和开盘跳空对小时线收益影响突出并伴随明显左尾与毛刺。
- **量仓博弈与投机度**：日线spec_ratio_med为1.4582，corr_ret_doi为-0.071，corr_doi_next_ret为0.0295，corr_vol_absret为0.3567，量仓变化与当期收益略负相关，但对下一期收益预测几乎没有关系，成交量对绝对收益有中等确认作用。小时线spec_ratio_med为0.1649，corr_ret_doi为-0.0102，corr_doi_next_ret为-0.0034，corr_vol_absret为0.447，量仓相关性和下一期收益预测关系更弱，而成交量对波动放大的确认作用强于日线。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=42` ｜ `mean_reversion=52` ｜ `breakout=15` ｜ `volume_combo=24`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪中的反向版本 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：开发期静态候选以均值回归类更突出：ATRBandGrid@ShortOnly的Sharpe为2.354、Calmar为4.15、6笔交易，BollingerGrid@ShortOnly的Sharpe为2.194、Calmar为4.169、6笔交易；PercentStepGrid@LongOnly也有Sharpe 2.093、Calmar 4.584、20笔交易。趋势类中MA_Cross_Rev@LS的Sharpe为2.114、Calmar为2.956、21笔交易。可是V3.1主策略OutsideBar_Rev@LS的OOS Sharpe为-0.5296、Calmar为-0.6243、仅5笔交易，dev_net_pnl_3bps为-827.47；该周期仅有开发期探索样本，尚缺独立Holdout检验，因此只能优先模拟跟踪空头网格及反向均值回归，不能据此扩展实盘。报告dev_be_bps为0.0 bps，低于6 bps，仅适合低手续费/极低滑点账户。
- **应避开类型**：应避开突破类作为首选，因breakout在开发期top20中为0且主策略OutsideBar_Rev@LS的OOS表现为负；同时不要直接放大ATRBandGrid@ShortOnly和BollingerGrid@ShortOnly等仅有6笔交易的开发期高Sharpe结果。由于无独立Holdout，所有开发期高分策略均存在过拟合与方向偶然性风险。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=30` ｜ `mean_reversion=38` ｜ `breakout=34` ｜ `volume_combo=10`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期top20中均值回归类有8个、突破类有6个，代表性候选包括ATRBandGrid@LongOnly，Sharpe为2.007、Calmar为3.473、27笔交易，以及Turtle_Rev@LongOnly，Sharpe为2.555、Calmar为7.202、20笔交易；但开发期主策略PercentStepGrid@LS在Holdout中Sharpe为-2.2133、Calmar为-2.644、年化收益为-0.8863%、最大回撤为0.3352、110笔交易胜率为0.3909，hold_mode Sharpe也为-1.419。同期Buy_and_Hold的Holdout Sharpe为1.5176、Calmar为3.7788，说明策略并未捕捉到该阶段的多头收益。当前不应提拔任何开发期候选，维持Cash_Observe并重新回测。报告dev_be_bps与hold_last_be_bps均为0.0 bps，低于6 bps，仅适合低手续费/极低滑点账户。
- **应避开类型**：应明确避开PercentStepGrid@LS及其直接替代版本，因其开发期弱负表现延续为Holdout大亏；同时避免直接采用Turtle_Rev@LongOnly、ATRBandGrid@LongOnly等开发期高分策略，除非经过新的滚动训练与独立Holdout验证。volume_combo在top20中为0，当前缺乏启用依据。

## 三、行动建议与风险提示
- **实盘台账建议**：当前瓶片已实盘，台账记录日线反MACD空头、反ADTM空头和反AROON多空，但不建议据此扩展指标或提高仓位。日线仅有开发期探索样本，尚缺独立Holdout检验，建议先模拟跟踪开发期的空头网格与反向均值回归候选；小时线已有Standard_Holdout但主策略Holdout Sharpe为-2.2133且最大回撤为0.3352，应暂停提拔并回测淘汰PercentStepGrid及其同类替代策略。
- **风险提示**：日线data_tier为ShortHistory_Exploratory，仅2个WF折，主策略OOS Sharpe为-0.5296、Calmar为-0.6243、仅5笔交易，开发期高Sharpe不能视为稳定证据。
- **风险提示**：小时线开发期主策略PercentStepGrid@LS的Sharpe为-0.1545，Holdout Sharpe进一步降至-2.2133，Holdout胜率由开发期候选常见的较高水平转为0.3909，存在明显的开发期失效和过拟合风险。
- **风险提示**：小时线Holdout中Buy_and_Hold Sharpe为1.5176、Calmar为3.7788，而hold_last策略Sharpe为-2.2133、Calmar为-2.644，不能仅因策略未跑赢基准就否定单边结构，但本次策略自身确实未捕捉到该阶段多头收益。
- **风险提示**：小时线night_open_gap_share为0.5048、night_cc_var_share为0.3373、overnight_var_ratio为0.3252，且ret_skew为-1.5331、tail_kurt_winsor为3.8173，夜盘跳空和左尾风险可能造成小时级信号不稳定。
- **风险提示**：日线开发期ATRBandGrid@ShortOnly和BollingerGrid@ShortOnly均仅6笔交易，不能仅凭Sharpe分别为2.354和2.194确认稳健性；小时线Turtle_Rev@LongOnly也仅20笔交易。
- **风险提示**：日线dev_be_bps、小时线dev_be_bps以及小时线hold_last_be_bps均为0.0 bps，按规则低于6 bps，仅适合低手续费/极低滑点账户；同时小时线hold_last_trades为110但净表现仍显著为负，不能依赖增加交易次数解决失效问题。

---

# 甘醇主连（KQ.m@DCE.eg）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率弱回归` · `小时级频繁反转` · `影线磨损明显` · `量增波动放大` · `样本外优势不足`
- **一句话总结**：甘醇呈低方向效率、小时级符号反转偏多的交易性格，但日线静态回归优势未通过滚动验证，小时线仅有低费率敏感的微弱盲测收益，双周期均不宜直接提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1911根、小时线13004根，平均成交量分别为346185.31和50873.59，平均收盘持仓量分别为272453.38和277364.81；开发期平均成交量分别为308570.65和45356.04，具备开展策略研究的成交基础，但不能据此推断盘口深度和实际滑点。日线零成交占比0.0、小时线0.0002，两个周期has_quality_alert均为false，开发期及Holdout质量均为Clean，无须因数据质量直接否决；当前低评级来自策略证据不足，而非停盘或零成交异常。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4708，vr_5为0.989、p值0.8904，vr_20为1.0485、p值0.7749，runs_z为-0.0336、p值0.9732，整体更接近无显著方向持续性的过程，不能仅凭Hurst略低于0.5认定存在强回归。小时线hurst_dfa为0.4786，vr_5为0.9569、p值0.1263，vr_20为0.962、p值0.5703，方差比同样未形成显著回归证据，但runs_z为3.3796、p值0.0007，配合acf_1为-0.0256，说明收益符号交替较频繁。日线与小时线er_20_mean分别为0.23和0.2455，方向效率均偏低。统计画像支持优先研究震荡过滤与回归机制，不支持无条件追趋势，也不保证回归策略能够覆盖交易成本。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2958和0.296，overnight_var_ratio分别为0.1856和0.2652，跨时段价格变动不可忽略。小时线存在夜盘，night_cc_var_share为0.3212、night_open_gap_share为0.4111，夜盘及夜盘开盘跳空需要纳入持仓和成交模拟，但不能称为全部波动的主导来源。两个周期wick_ratio_med均为0.5625，影线较重，突破追价和窄止损容易受到反复触发影响。两个周期arch_lm5_p均为0.0，提示波动聚集；小时线收益偏度为-0.5002，还应关注向下冲击风险。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为1.1275和0.1404，周期口径不同，不宜直接据此比较投机强弱。corr_ret_doi分别为0.0593和0.036，corr_doi_next_ret分别为0.0021和0.0022，增仓与当期方向关系弱，对下一期方向更缺少预测证据。corr_vol_absret分别为0.432和0.5055，成交量与波动幅度的联系明显强于持仓变化与收益方向的联系，因此成交量更适合作为波动或交易活跃度过滤条件，不能直接解释为确定的多空信号。小时线OBV静态表现较好仍需独立样本外验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=18` ｜ `mean_reversion=30` ｜ `breakout=22` ｜ `volume_combo=18`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅将均值回归与单手区间网格作为后续研究优先级，不构成实盘推荐。静态PercentStepGrid@LS的Sharpe为1.722、Calmar为1.536、交易92次、be_bps为32.85，值得重新进行冻结参数的滚动验证；但当前3折WF整体Sharpe为-0.2844、Calmar为-0.1174，21次交易，HAC p值0.6437，开发期3bps净损益为-477.92。最新折GUPPYMA_Rev@LongOnly在Holdout中Sharpe为-0.0557、Calmar为-0.059，仅4次交易，主策略BOLL_RSI@LS的Holdout Sharpe也为-0.1731。两种冻结策略口径均未显示正向优势，当前应空仓观察。分类按策略库归属保留，但GUPPYMA_Rev、DKX_Rev和Donchian_Filtered_Rev的实际行为均偏回归；ADTM_Rev虽归入mean_reversion，输入行为却为trend_like，不应一概视为反转策略。
- **应避开类型**：避免将静态高Sharpe直接升级为实盘依据。GUPPYMA_Rev@LongOnly静态Sharpe为1.258、胜率0.933，但最新折冻结策略Holdout Sharpe为-0.0557、胜率0.25，存在选择偏差、参数过拟合或状态失配风险，不应作为首选。BOLL_RSI@LS的Holdout Sharpe为-0.1731，也不宜继续充当核心。反向突破Donchian_Filtered_Rev@LS虽静态Sharpe为1.52、Calmar为2.334，但行为是mr_like，不能当作正向突破已获验证的证据。开发期及最新折Holdout的be_bps均为0.0；按摩擦门槛仅适合低手续费/极低滑点账户进一步研究，且低费率本身不能使负向证据转为有效优势。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=28` ｜ `mean_reversion=38` ｜ `breakout=34` ｜ `volume_combo=33`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：正向LS仅指模拟研究的优先配置，不代表批准实盘。优先跟踪最新折ZScore_Revert@LS，冻结参数w=26、ent=1.88、exit=0.25：Holdout Sharpe为0.1827、Calmar为0.1291，59次交易、胜率0.5593，hold_last_be_bps仅4.2996，故仅适合低手续费/极低滑点账户。其静态同名候选Sharpe为0.503、be_bps为3.65，但不能替代冻结参数的独立验证。3折WF整体Sharpe为-0.1651、日收益口径Sharpe为-0.1753、HAC p值0.7874，说明小时线整体尚无稳健优势，不能把这次微正Holdout视为开发期结果已被扭转。第二研究方向为HCL@LS，静态Sharpe为0.731、Calmar为0.62、交易229次、be_bps为7.05，摩擦空间相对更宽，但输入未提供其独立Holdout结果。OBV@LS可作为量价类备选，静态Sharpe为0.769，但be_bps仅4.06。DPO@LS虽属于mean_reversion库，behavior为trend_like，不能作为纯回归证据。
- **应避开类型**：避免把OutsideBar_Rev@ShortOnly直接延续为主策略，其Holdout Sharpe为-0.4102、Calmar为-0.2352、be_bps为0.0，失效依据是自身收益与稳定性，而非未跑赢Buy&Hold；存在模型选择过拟合或市场状态失配风险。避免在常规摩擦账户直接部署DMI@LongOnly、DMI@LS、DPO@LS、ZScore_Revert@ShortOnly及OBV正向策略：对应静态be_bps分别为5.42、3.14、4.0、4.76，OBV@LS与OBV@LongOnly分别为4.06和4.63，均仅适合低手续费/极低滑点账户。不能因DMI@LongOnly或ZScore_Revert@ShortOnly是单边策略而否定其研究价值，但现有静态表现不足以支持实盘。

## 三、行动建议与风险提示
- **实盘台账建议**：台账当前为待回测，且无已记录策略，建议保留研究状态、暂缓提拔至待实盘。两个周期均有独立Holdout，并非短历史问题，但证据评级均为D_No_Edge。研究资源优先投入小时线：冻结ZScore_Revert@LS参数进行低摩擦模拟跟踪，并对HCL@LS及OBV@LS补充独立样本外检验；日线PercentStepGrid@LS只进入备选复核，不因静态高Sharpe直接上线。后续须在新增样本、真实费用及滑点约束下确认稳定正收益，再讨论台账升级。
- **风险提示**：双周期滚动证据均偏弱：日线与小时线WF Sharpe分别为-0.2844和-0.1651，HAC p值分别为0.6437和0.7874，3bps开发期净损益分别为-477.92和-846.68；不能用静态榜单替代样本外证据。
- **风险提示**：日线存在明显的静态与盲测落差：GUPPYMA_Rev@LongOnly静态Sharpe为1.258、15次交易，最新折Holdout Sharpe为-0.0557且仅4次交易，既有过拟合或状态失配风险，也有交易样本不足风险。
- **风险提示**：小时线最新折Holdout Sharpe虽为0.1827，但整体WF仍为负，且主策略OutsideBar_Rev@ShortOnly的Holdout Sharpe为-0.4102；局部转正可能具有样本偶然性，不能据此确认稳定优势。
- **风险提示**：小时线ZScore_Revert@LS的hold_last_be_bps仅4.2996，OBV@LS静态be_bps仅4.06，均仅适合低手续费/极低滑点账户。双周期WF dev_be_bps均为0.0，说明当前滚动组合本身没有正向摩擦安全垫。
- **风险提示**：两个周期is_consistent_last_eq_mode均为false，最新折策略与开发期主策略不是同一口径；应分别审视其Holdout，不能把最新折的局部改善概括为整个策略体系已通过检验。
- **风险提示**：小时线night_open_gap_share为0.4111，两个周期wick_ratio_med均为0.5625，需防范开盘跳空、影线触发和回归持仓遇到波动扩张；平均成交量充足不等于跳空时可以按回测价格成交。
- **风险提示**：评分与P3结论针对当前可部署证据，不是数据质量否决，也不是因单边策略未跑赢Buy&Hold而否定策略；HCL、OBV及日线网格候选仍缺对应冻结配置的独立Holdout证据。

---

# 生猪主连（KQ.m@DCE.lh）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`空头候选占优` · `弱持续与震荡交织` · `无夜盘隔夜跳空突出` · `影线磨损偏高` · `样本外优势不稳定`
- **一句话总结**：生猪具有弱趋势持续性与偏空候选优势，但隔夜跳空和影线磨损突出，日线突破未通过Holdout延续检验、小时动量策略开发期无优势，当前宜收缩实盘并优先模拟验证空头量价与区间策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1405根、小时线7023根，两周期zero_vol_ratio均为0，has_quality_alert均为false，开发期及Holdout质量均为Clean，不属于异常数据或短历史探索样本。日线平均成交量51360.38、平均持仓76436.91；小时平均成交量10275.0、平均持仓76453.42，具备连续成交基础。开发期平均成交量分别为33576.31和6742.71，不能直接用全样本均量推定开发期执行条件；输入未提供盘口深度与实际冲击成本，尚不能认定大容量交易无摩擦。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5651，vr_5/vr_20为1.0648/1.1578，但对应p值0.3271/0.2258，持续性证据偏弱；er_20_mean为0.2902，runs_z为2.0857、p值0.037，提示方向切换较多，不能将Hurst略高于0.5直接等同于顺畅趋势。小时hurst_dfa为0.5561，vr_5/vr_20为1.087/1.1882，对应p值0.0046/0.0024，多步持续性证据更明确；但er_20_mean仅0.2989，runs_z为1.5495、p值0.1213，实际路径仍有明显磨损。两周期dev20_adf_p均为0.0，说明所测偏离序列具有回归证据，不代表价格本身平稳。策略行为必须逐项识别：日线DPO和BOLL_Rev、小时KDJ均为trend_like，不能因指标名称而视为均值回归。
- **波动、夜盘跳空与毛刺**：日线与小时vol_yz_ann分别为0.319和0.3234，overnight_var_ratio分别为0.5557和0.6063，隔夜跳变在风险中占比较高。小时明确无夜盘，night_cc_var_share与night_open_gap_share均为0.0，因此不能描述为夜盘主导，而应关注跨交易日开盘缺口。日线与小时wick_ratio_med分别为0.5455和0.5769，影线结构增加追突破和紧止损的磨损。两周期jump_flag_count分别为47和51，收益偏度分别为3.5537和8.6719，空头组合尤其需要防范向上跳变，不能仅依据负收益均值忽视尾部风险。
- **量仓博弈与投机度**：日线与小时spec_ratio_med分别为0.5562和0.087，频率口径不同，不宜直接解释为投机程度的跨周期倍数差异。corr_ret_doi分别为0.1044和0.1222，量仓同步关系偏弱；corr_doi_next_ret分别为-0.0794和-0.0181，持仓变化对后续收益的线性指示有限。corr_vol_absret分别为0.1004和0.2509，小时成交放大与波动幅度的联系更明显，但不足以单独支持方向预测。量价类静态候选表现值得研究，仍须由独立样本验证，不能用相关系数替代策略收益证据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps；开发期Valid_OOS_Positive，Holdout转负`）
- **四大类适配分 (0-100)**：`trend=44` ｜ `mean_reversion=26` ｜ `breakout=25` ｜ `volume_combo=48`
- **优先大类**：volume_combo, trend ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：本周期暂不新增实盘，所列类别和方向仅代表下一轮验证优先级。优先研究正向OBV空头及AROON空头：静态候选OBV@ShortOnly的Sharpe为1.373、Calmar为2.851、30笔交易、be_bps为71.95；AROON@ShortOnly的Sharpe为1.289、11笔交易、be_bps为179.68。OBV@LS静态Sharpe为1.43，也可保留作对照，但这些候选均没有输入所示的独立Holdout结果。WF胜出OutsideBar@LS仅取得Dev OOS Sharpe 0.158、HAC p值0.8221、16笔交易，虽dev_be_bps为25.76、3bps净利润998.41，Holdout却降至Sharpe -0.3761、Calmar -0.4808，不能继续作为首选。偏空研究依据是候选结构与负向市场背景，而非要求单边策略必须跑赢Buy&Hold。
- **应避开类型**：避免将OutsideBar@LS作为日线首选或直接加仓：静态Sharpe 1.319未转化为稳定WF优势，Holdout仅6笔交易、胜率0.3333且hold_last_be_bps为0.0，存在筛选过拟合及阶段失配风险。该费率读数对应的策略仅适合低手续费/极低滑点账户，但低成本也不能修复当前负收益证据。避免把DPO@LS和BOLL_Rev@LS的静态盈利解释为经典均值回归有效，两者behavior均为trend_like；单手网格亦无本周期直接验证依据。台账中的DKX空头、反CCI多头、MACD空头未提供逐项WF及Holdout结果，不能据本次OutsideBar结果一概判定有效或无效。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；开发期Valid_OOS_Weak，Holdout弱正且口径待核验`）
- **四大类适配分 (0-100)**：`trend=46` ｜ `mean_reversion=48` ｜ `breakout=27` ｜ `volume_combo=50`
- **优先大类**：volume_combo, mean_reversion ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：本周期仅建议模拟筛选，优先验证OBV_Rev@ShortOnly及正向空头区间策略，并以MACD@ShortOnly作趋势对照。静态OBV_Rev@ShortOnly的Sharpe为1.365、Calmar为2.605、123笔交易、be_bps为17.28；BOLL@ShortOnly与VWAP_Revert@ShortOnly的Sharpe均为1.143、均29笔交易，be_bps分别为55.08和53.88；ATRBandGrid@ShortOnly为单手区间网格候选，Sharpe 1.07、51笔交易、be_bps 25.55，不应外推为加仓摊平策略。MACD@ShortOnly静态Sharpe为1.445、83笔交易、be_bps为24.14，但同样缺少该候选独立Holdout。WF胜出KDJ@LS属于trend_like，Dev OOS Sharpe -0.2182、日频Sharpe -0.2281、3bps净利润-2888.29；Holdout last口径Sharpe虽回升至0.3448，be_bps仅4.1942，仅适合低手续费/极低滑点账户，尚不足以认定优势稳定。
- **应避开类型**：避免直接将KDJ@LS升级为实盘首选：开发期154笔交易仍为负，Holdout 101笔交易仅弱正，存在阶段偶然性与成本侵蚀风险；其dev_be_bps为0.0，低费率并不能证明开发期存在正优势。避免仅凭hold_mode_sharpe为1.006就宣称验证成功，因为hold_last_sharpe为0.3448，两组口径结果不同，需要先核验。小时突破类靠前候选主要是Turtle_Rev、Donchian_Filtered_Rev，behavior均为mr_like，不能据此推荐正向追突破。正反皆可仅指不同策略分别适用：OBV偏反做、BOLL及VWAP_Revert采用输入标注的正向，绝非任意翻转信号都有效。台账GUPPYMA空头、ADTM空头、HCL空头缺少逐项独立验证，不宜直接扩仓。

## 三、行动建议与风险提示
- **实盘台账建议**：当前为已实盘品种，建议暂停扩指标与增配，先逐项复核日线DKX空头、反CCI多头、MACD空头及小时GUPPYMA空头、ADTM空头、HCL空头的真实净值、成本和独立样本表现；本次输入不足以直接淘汰全部存量策略，也不支持继续无条件持有或扩仓。日线OutsideBar不作为新增替换首选，小时KDJ暂不接入常规费率实盘。下一轮先模拟跟踪日线OBV/AROON空头、小时OBV_Rev空头及BOLL/VWAP_Revert/单手ATRBandGrid空头，按真实手续费和滑点重新验证。由于截至2026-10-29的Holdout已被用于观察与决策，后续候选应使用新的前瞻样本检验。类别评分为综合证据下的相对研究优先级，不是收益预测或实盘准入分。
- **风险提示**：日线OutsideBar@LS从静态Sharpe 1.319降至Dev OOS 0.158，再到Holdout -0.3761，存在明显筛选乐观偏差及过拟合风险；开发期HAC p值0.8221，不构成显著优势证据。
- **风险提示**：日线Holdout只有211根、6笔交易，胜率0.3333，年化收益字段为-0.2808%、最大回撤字段为0.584%；应认定延续检验失败，但不能夸大为大幅亏损或据此推断所有日线候选无效。
- **风险提示**：小时KDJ开发期Sharpe -0.2182、HAC p值0.7535、dev_be_bps 0.0，Holdout last Sharpe 0.3448不足以抵消开发期无优势证据，需防范阶段偶然性。
- **风险提示**：小时hold_last_be_bps为4.1942，低于6bps，仅适合低手续费/极低滑点账户；日线hold_last_be_bps与小时dev_be_bps均为0.0，相应区间没有可据以确认的正向成本缓冲。
- **风险提示**：小时输入is_consistent_last_eq_mode为true，但hold_last与hold_mode的Sharpe分别为0.3448和1.006，Calmar分别为0.502和1.8493，be_bps分别为4.1942和7.1418；应核验模式定义及计算口径，不能择优引用较高结果。
- **风险提示**：日线与小时overnight_var_ratio分别为0.5557和0.6063，小时明确无夜盘；空头策略需防范隔夜向上缺口，不能将无夜盘误读为无隔夜风险。
- **风险提示**：静态候选中的日线AROON空头仅11笔交易，小时BOLL空头和VWAP_Revert空头各29笔交易；较高Sharpe与be_bps不能替代独立验证，候选筛选本身仍有多重比较风险。
- **风险提示**：两周期数据质量均为Clean，本次P3源于策略证据不足而非停盘或零成交异常；负向Buy&Hold背景不构成否定有效ShortOnly策略的理由，但也不能替代其自身净收益与成本检验。

---

# 甲醇主连（KQ.m@CZCE.MA）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`日线持续性信号偏弱` · `小时线短周期反持续特征` · `夜盘开盘跳空占比较高` · `均值回归与反做突破样本占优` · `量仓相关性整体较弱`
- **一句话总结**：甲醇小时线的均值回归及反做突破候选更有开发期和Holdout支撑，但费率敏感且回撤不低；日线开发期表现与Holdout明显背离，暂不宜直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量992602.22、平均收盘持仓量740139.41；小时线均成交量136849.58、平均收盘持仓量701384.77。两个周期has_quality_alert均为false，Holdout均为Clean，零成交占比分别为0.0和0.0004，输入未显示明显停盘或零成交质量警报。小时线dev_avg_volume为131671.9。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4758，vr_5为0.9961（p=0.9469）、vr_20为1.0411（p=0.7573），er_20_mean为0.2255、runs_z为-0.0928（p=0.9261），整体缺少显著持续性或均值回归统计证据。小时线hurst_dfa为0.4908，vr_5为0.954（p=0.0499）、vr_20为0.9159（p=0.125），er_20_mean为0.2529；runs_z为3.8239（p=0.0001），显示短周期反持续/均值回归倾向及显著的序列结构异常，但不应将单一统计信号外推为稳定优势。类别候选中小时线mean_reversion有12个进入Top20，breakout有5个，且反做OutsideBar表现突出。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3043，overnight_var_ratio为0.1931，wick_ratio_med为0.5579；小时线vol_yz_ann为0.3091，overnight_var_ratio为0.269，night_cc_var_share为0.3564、night_open_gap_share为0.5179，wick_ratio_med为0.5769。小时线夜盘开盘跳空占比过半，需关注跨时段持仓和跳空风险；两个周期arch_lm5_p均为0.0，波动存在聚集特征。
- **量仓博弈与投机度**：日线spec_ratio_med为1.2906，corr_ret_doi为0.0196，corr_doi_next_ret为-0.018，corr_vol_absret为0.288；小时线spec_ratio_med为0.1643，corr_ret_doi为0.0113，corr_doi_next_ret为-0.0084，corr_vol_absret为0.4181。量仓变化与当期或后续收益的相关性均接近零，小时线成交量与绝对收益的相关性更高，量能更像波动活跃度线索，尚不能据此认定量仓方向信号有效。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / A_Strong_3bps_Liq；Holdout清洁但与开发期策略表现不一致`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=78` ｜ `breakout=55` ｜ `volume_combo=57`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期优先观察ZScore_Fixed3@LongOnly（Sharpe=1.373、Calmar=0.949、盈亏平衡单边费率63.06 bps）及ADTM@LS（Sharpe=0.776、Calmar=0.619、167笔交易）；但开发期主策略ADTM@LS的OOS Sharpe=1.13、Calmar=1.3117，与Holdout末期策略SAR_EMA120_Rev@ShortOnly的Sharpe=-0.255、Calmar=-0.2213不一致。Holdout模式Sharpe仅0.0543，故这些候选只适合重新验证，不宜按开发期成绩直接提拔。
- **应避开类型**：避免将开发期高排名直接视为可实盘策略，尤其不要将SAR_EMA120_Rev@ShortOnly作为首选：Holdout末期仅7笔交易，Sharpe=-0.255、年化收益=-5.13%、最大回撤23.18%。Holdout模式Sharpe=0.0543、Calmar=0.0484，亦明显弱于开发期；模式盈亏平衡单边费率仅2.3974 bps，成本容忍度很低。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；Holdout清洁，开发期主策略与末期策略不同`）
- **四大类适配分 (0-100)**：`trend=35` ｜ `mean_reversion=86` ｜ `breakout=79` ｜ `volume_combo=48`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先模拟跟踪StochRSI@LS（开发期Sharpe=1.212、Calmar=1.408、314笔交易）与OutsideBar_Rev@LS（Sharpe=1.216、Calmar=0.983、317笔交易），并以末期BOLL@LS作Holdout参照：Holdout末期Sharpe=0.4472、Calmar=0.3489、年化收益=10.37%、50笔交易，但最大回撤达29.72%。开发期Walk-Forward主策略AMA@LS的OOS Sharpe=0.4581；Holdout模式Sharpe=0.4738、Calmar=0.4991，整体结果相近，但策略及方向选择并非完全一致。
- **应避开类型**：不宜优先配置单纯趋势跟踪：该类Top20仅1个样本，小时线vr_5低于1且runs_z显著异常，趋势证据有限。量价共振候选数量也较少；OBV@LS虽有开发期Sharpe=0.495，但盈亏平衡单边费率仅4.07 bps。开发期dev_be_bps=5.7，盈亏平衡费率低于6 bps的方案仅适合低手续费/极低滑点账户；Holdout模式盈亏平衡单边费率4.4717 bps，同样有较强成本约束。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议暂不直接提拔或替换指标，先将小时线StochRSI、OutsideBar_Rev及BOLL纳入同口径、含真实费用与滑点的模拟跟踪；重点检验夜盘跳空、策略切换和最大回撤。日线策略开发期与Holdout背离明显，应保留为研究观察，不作为当前优先推进周期。
- **风险提示**：日线开发期OOS Sharpe=1.13、Calmar=1.3117，但Holdout末期Sharpe=-0.255、Calmar=-0.2213、最大回撤23.18%，且仅7笔交易；Holdout模式Sharpe也仅0.0543，存在开发期选型不稳定及样本有限风险。
- **风险提示**：小时线Holdout末期虽有Sharpe=0.4472、年化收益=10.37%，最大回撤仍达29.72%；Holdout模式Sharpe=0.4738，与Buy&Hold的0.476接近，策略优势并不宽裕。
- **风险提示**：小时线dev_be_bps=5.7，Holdout模式hold_mode_be_bps=4.4717；盈亏平衡单边费率低于6 bps的方案仅适合低手续费/极低滑点账户。
- **风险提示**：小时线night_open_gap_share=0.5179、overnight_var_ratio=0.269，夜盘开盘跳空风险不可忽视；日线Holdout模式盈亏平衡单边费率仅2.3974 bps，成本上升可能显著侵蚀表现。

---

# 白糖主连（KQ.m@CZCE.SR）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`中等流动性、数据质量干净` · `均值回归倾向` · `日线反向策略开发期占优` · `小时线夜盘跳空影响显著` · `开发期与Holdout表现分化`
- **一句话总结**：日线反向均值回归候选相对突出，但开发期优势未在Holdout稳定复现；小时线策略还受极低盈亏平衡费率和Holdout亏损约束，当前宜先模拟跟踪、暂不提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量327552.21、平均收盘持仓量368383.18；小时线均成交量45159.45、平均收盘持仓量368116.99。两周期零成交占比分别为0.0和0.0005，has_quality_alert均为false，Holdout数据均为Clean，样本质量未见输入所示异常；小时线成交量明显低于日线统计口径，执行仍需结合策略换手和摩擦评估。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.499，vr_5为0.9563、vr_20为0.8239，er_20_mean为0.2254，runs_z为0.3809，整体缺少强持续性、较长窗口呈回归倾向。小时线hurst_dfa为0.487，vr_5为0.9688、vr_20为0.9255，er_20_mean为0.255，runs_z为5.8704且runs_p为0.0；VR及效率值偏向弱持续或回归，但Runs检验显示序列结构不随机，不能仅凭均值回归统计量直接推断稳定反转。开发期候选中反向策略较多，需以Holdout结果为约束。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.139、vol_intraday_ann为0.117、vol_gap_ann为0.0635，overnight_var_ratio为0.2276、wick_ratio_med为0.5676。小时线vol_yz_ann为0.1389、vol_intraday_ann为0.1142、vol_gap_ann为0.0675，overnight_var_ratio为0.2591、night_open_gap_share为0.6779、night_cc_var_share为0.44、wick_ratio_med为0.5833；小时线夜盘开盘跳空贡献占比较高，且存在一定影线波动，持仓跨时段和短周期信号需谨慎。
- **量仓博弈与投机度**：日线spec_ratio_med为0.8015，小时线为0.0945；corr_ret_doi分别为0.0203和0.0284，corr_doi_next_ret分别为0.0129和-0.018，均显示收益与持仓变化及持仓变化对下一期收益的线性相关较弱。corr_vol_absret日线为0.3657、小时线为0.4816，小时线成交量与绝对收益的联系更明显，量能可用于波动确认，但输入未显示其构成稳定方向预测信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=45` ｜ `mean_reversion=75` ｜ `breakout=62` ｜ `volume_combo=25`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期四类候选中均值回归类top20有11个，StochRSI@LS的Sharpe为0.872、Calmar为0.777，反向OutsideBar_Rev@LS的Sharpe为0.865、Calmar为0.946；WF主策略Donchian_Filtered_Rev@LongOnly的OOS Sharpe为0.5373，但Holdout同一末端策略Sharpe为-0.4126、年化收益为-4.22%、最大回撤为13.78%，不能据此直接提拔。Holdout mode Sharpe为0.1146、盈亏平衡单边费率为3.7452 bps，低于6 bps，相关模式仅适合低手续费/极低滑点账户；建议先模拟比较反向均值回归和反向突破策略，并重新做独立验证。
- **应避开类型**：避免将开发期排名直接当作稳定优势，尤其不宜直接实盘采用Donchian_Filtered_Rev@LongOnly：开发期OOS为正但Holdout Sharpe为-0.4126。量价共振类在开发期top20中没有候选；常规正向突破不应仅凭品类名称优先，先验证其跨样本表现。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost`）
- **四大类适配分 (0-100)**：`trend=42` ｜ `mean_reversion=58` ｜ `breakout=38` ｜ `volume_combo=22`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期均值回归类top20有14个，KDJ_Rev@LS为WF主策略，开发期top候选ADTM_Rev@LS的Sharpe为1.342、Calmar为1.267；但该ADTM候选标注behavior_type为trend_like，不能仅按策略名称视为均值回归。1小时开发期盈亏平衡单边费率仅0.94 bps，低于6 bps，且3 bps成本下净PnL为-1496.01，相关开发期结果仅适合低手续费/极低滑点账户。Holdout末端策略Sharpe为-1.1035、年化收益为-12.46%、最大回撤为30.34%，mode Sharpe为-0.1184，故目前不应将开发期高分反向策略作为实盘首选；仅建议低成本模拟并重新验证。
- **应避开类型**：避免直接采用KDJ_Rev@LS、ADTM_Rev等开发期高排名候选：Holdout末端表现显著转负，存在开发期与Holdout不一致及过拟合风险。所有依赖极低交易摩擦的高换手方案均需谨慎；量价共振类开发期top20无候选。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测且尚无记录策略。当前不建议提拔实盘；优先对日线反向均值回归及反向突破候选做模拟跟踪和新的滚动/独立验证，重点核查Holdout模式表现与费后收益。小时线仅保留低成本模拟研究，不因开发期高Sharpe直接入选。
- **风险提示**：日线开发期WF主策略Donchian_Filtered_Rev@LongOnly的OOS Sharpe为0.5373，但Holdout Sharpe为-0.4126、Calmar为-0.3062，存在明显样本外失效风险。
- **风险提示**：日线Holdout mode Sharpe仅为0.1146，盈亏平衡单边费率为3.7452 bps，低于6 bps，仅适合低手续费/极低滑点账户；末端策略Holdout盈亏平衡单边费率为0.0 bps。
- **风险提示**：小时线开发期盈亏平衡单边费率为0.94 bps，低于6 bps，仅适合低手续费/极低滑点账户；3 bps成本下开发期净PnL为-1496.01。
- **风险提示**：小时线Holdout末端策略Sharpe为-1.1035、年化收益为-12.46%、最大回撤为30.34%，开发期候选高表现未能转化为Holdout优势。
- **风险提示**：小时线night_open_gap_share为0.6779、night_cc_var_share为0.44，夜盘开盘跳空和夜盘波动占比不低，跨时段持仓存在跳空与波动风险。

---

# 短纤主连（KQ.m@CZCE.PF）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`弱回归低效率` · `影线磨损偏重` · `夜盘跳空不可忽视` · `开发期偏空候选占优` · `跨期策略稳定性不足`
- **一句话总结**：短纤呈弱均值回归、低路径效率与较重影线结构，静态候选偏向反向及空头策略，但日线开发期优势未延续至Holdout、小时线开发期无稳定优势，当前宜保留研究而暂缓实盘提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1468根、小时线10192根，均为Standard_Holdout，has_quality_alert均为false，开发期与Holdout质量均为Clean，不属于质量异常或短历史样本。日线平均成交量163000.42、平均持仓量171680.74；小时线分别为23477.69和173791.86，具备继续研究的成交基础。开发期平均成交量分别为158065.22和22803.47。日线零成交比例0.0、小时线0.0002，未触发质量警报；但平均成交量不等于盘口深度，输入不足以确认大资金冲击成本及实际容量。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4422，vr_5为0.9501、vr_20为0.8405，er_20_mean仅0.2028，偏向低效率、弱反持续结构；但VR检验p值分别为0.504和0.3356，runs_z为0.3413、runs_p为0.7329，不能视为显著均值回归证据。小时线hurst_dfa为0.4712，vr_5为0.9693、vr_20为0.9548，对应p值0.3457和0.522，er_20_mean为0.2515，runs_z为1.364、runs_p为0.1726，同样缺乏强方向持续性。两周期hurst_rs分别为0.5678和0.5592，与DFA判断有分歧，进一步说明不能仅凭Hurst决定策略方向。日线回归倾向略强，但需由独立策略实证确认。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.244和0.249，wick_ratio_med分别为0.5333和0.5714，影线较重，追涨杀跌及紧止损策略容易受到往返波动干扰。两周期overnight_var_ratio分别为0.1726和0.2864，应按各自统计口径理解；小时线明确存在夜盘，night_cc_var_share为0.3499、night_open_gap_share为0.4577，夜盘与开盘缺口不可忽视，但不能将后者直接解释为全部收益方差占比。两周期arch_lm5_p均为0.0，存在波动聚集；小时线收益偏度为-0.5412、缩尾尾部峰度为2.2892，需要关注下行尾部与跳空执行风险。
- **量仓博弈与投机度**：日线spec_ratio_med为1.0309、小时线为0.1178，周期口径不同，不宜直接据此判定小时线投机显著更弱。日线corr_ret_doi为-0.0255、corr_doi_next_ret为-0.0446；小时线分别为-0.0223和0.0077，量仓变化对方向的线性解释力很弱，不支持凭增仓直接推断涨跌。corr_vol_absret分别为0.3376和0.4458，成交放大与绝对收益更相关，量能更适合作为波动或执行过滤，而非独立方向信号。静态SAR_EMA120反向候选表现不能据此泛化为所有量价共振策略有效。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps；开发期Valid_OOS_Positive，但Holdout转负`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=49` ｜ `breakout=40` ｜ `volume_combo=22`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：评分仅代表后续研究优先级，不代表可直接实盘。优先独立复核ZScore_Revert@ShortOnly，以及突破类中的反向Turtle_Rev@ShortOnly：静态Sharpe分别为1.894和2.051，be_bps分别为88.37和143.85，但仅11笔和9笔交易，且未提供这两个固定候选的独立Holdout结果。方向上将ShortOnly作为研究假设，不因Holdout买入持有较强就否定空头策略。现有WF仅2折，开发期组合Sharpe为0.7365、Calmar为0.7444、23笔交易、dev_be_bps为44.59、3bps净利润1352.45；然而最新策略SAR_EMA120_Rev@LS在Holdout的Sharpe为-0.5764、Calmar为-0.5859，主策略DKX_Rev@LS对应模式Sharpe为-0.2074，因此两者均不应作为当前首选。研究应以新一轮滚动检验和模拟跟踪为先。
- **应避开类型**：暂避直接上线SAR_EMA120_Rev@LS和DKX_Rev@LS：开发期组合为正但Holdout最新策略与主模式均为负，存在选模不稳定及过拟合风险。trend类Top20有8个，但GUPPYMA_Rev和MA_Cross_Rev样例均为mr_like，不能据此推荐正向趋势追踪；mean_reversion类ADTM_Rev@LS虽静态Sharpe为1.898，behavior却为trend_like，不能把全部优势归因于均值回归。Turtle_Rev的高Sharpe来自小交易样本，不宜追逐排名；未提供网格候选表现，不外推ATRBandGrid、PercentStepGrid或BollingerGrid有效。Holdout最新策略及主模式be_bps均为0.0，按摩擦门槛仅适合低手续费/极低滑点账户，且本案零费率下亦未显示正优势，低成本不能修复负收益。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；开发期Valid_OOS_Weak，Holdout局部转正但未形成一致证据`）
- **四大类适配分 (0-100)**：`trend=30` ｜ `mean_reversion=43` ｜ `breakout=41` ｜ `volume_combo=37`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前以空仓观察和模拟复核为主。均值回归研究优先ZScore_Revert@ShortOnly，其静态Sharpe为1.786、Calmar为2.503、50笔交易、be_bps为17.05，但没有该固定候选的独立Holdout结果。突破类保留OutsideBar@LongOnly作为观察对照：其作为开发期主模式在Holdout的Sharpe为0.9652、Calmar为1.7615、be_bps为28.1053；最新策略StochRSI@ShortOnly的Holdout Sharpe仅0.2967、Calmar为0.2999、34笔交易、be_bps为10.3123。上述局部改善不能抵消3折WF整体Sharpe为-0.2844、日频化Sharpe为-0.3032、85笔交易、dev_be_bps为0.0及3bps净利润-865.14的弱证据，需重新固定规则做滚动检验，不能直接提拔实盘。
- **应避开类型**：避免因OutsideBar@LongOnly在Holdout转好就认定突破类已具稳定优势，也避免把开发期整体负收益误说成OutsideBar单策略长期亏损，输入未提供其独立开发期完整序列。SAR_EMA120_Rev@ShortOnly静态Sharpe为1.487、be_bps为20.87，只能作为次级复核候选，不能由此扩展推荐OBV等未展示策略。MA_Cross_Rev@ShortOnly的be_bps为5.66，KDJ_Rev@ShortOnly和KDJ_Rev@LS分别为4.72和3.22，均仅适合低手续费/极低滑点账户；开发期WF整体be_bps为0.0，更不宜依赖高换手挽救。KDJ经典交叉版不能默认视为均值回归，本例明确的KDJ_Rev候选才为mr_like；不将StochRSI所属类别直接等同于其未经提供的实际行为。

## 三、行动建议与风险提示
- **实盘台账建议**：台账当前为待回测且无已记录策略，暂不提拔至待实盘。保留日线ZScore_Revert@ShortOnly、Turtle_Rev@ShortOnly及小时线ZScore_Revert@ShortOnly、OutsideBar@LongOnly作为分组研究对象，先固定参数与方向进行模拟跟踪，再补充独立滚动验证及真实费用压力测试；双周期方向分别检验，不预设永久空头优势。现有日线SAR_EMA120_Rev@LS、DKX_Rev@LS不作为上线首选，小时线也不凭一次Holdout改善替换为实盘指标。当前P3源于策略证据不一致，而非数据质量异常。
- **风险提示**：日线开发期WF Sharpe为0.7365、HAC p值为0.3026，仅2折、23笔交易，统计置信度有限；Holdout最新策略Sharpe降至-0.5764、主模式降至-0.2074，存在选模过拟合或适用状态漂移风险。
- **风险提示**：日线Holdout最新策略仅6笔交易，胜率0.6667但Sharpe为负，不能以胜率代替收益质量；最新策略与主模式be_bps均为0.0，尚无抗摩擦盈利空间。
- **风险提示**：小时线开发期WF Sharpe为-0.2844、HAC p值为0.6803、3bps净利润为-865.14，Holdout主模式Sharpe为0.9652不能单独确立稳定优势，存在窗口偶然性。
- **风险提示**：两周期is_consistent_last_eq_mode均为false，开发期主策略与最新折策略不同，必须分别解读主模式和最新策略的Holdout，不可拼接最优结果形成虚假稳定性。
- **风险提示**：日线Turtle_Rev@ShortOnly仅9笔交易、胜率1.0，ZScore_Revert@ShortOnly仅11笔交易、胜率1.0；静态高Sharpe和高be_bps均受小样本约束，未见这些固定候选的独立Holdout验证。
- **风险提示**：小时线MA_Cross_Rev@ShortOnly、KDJ_Rev@ShortOnly、KDJ_Rev@LS的be_bps分别为5.66、4.72、3.22，仅适合低手续费/极低滑点账户；真实滑点和手续费可能吞噬静态优势。
- **风险提示**：开发期买入持有Sharpe日线为-0.67、小时线为-0.568，而Holdout分别为1.0961和0.992，提示样本方向环境发生变化；不能将开发期空头候选优势永久化，也不能仅因单边策略未跑赢买入持有就否定其有效性。
- **风险提示**：小时线night_cc_var_share为0.3499、night_open_gap_share为0.4577、wick_ratio_med为0.5714，需单独评估夜盘跳空、止损滑移与毛刺磨损；平均成交量不能替代盘口执行验证。

---

# 硅铁主连（KQ.m@CZCE.SF）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`无夜盘但隔夜波动显著` · `小时级假突破回归` · `日线弱持续与高毛刺并存` · `策略择时稳定性不足` · `交易摩擦敏感`
- **一句话总结**：硅铁日线持续性证据偏弱且Walk-Forward无有效优势，小时线反向突破空头在Holdout中有一定表现，但整体证据弱、需严控摩擦并先行复核。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量134569.29、平均收盘持仓量118487.81；小时线分别为26917.96和119512.94，开发期均成交量分别为119546.07和23890.23，整体具备一定交易基础，但实际容量仍需结合盘口与滑点验证。日线和小时线零成交占比分别为4.76%和5.64%，零收益占比分别为6.4%和9.3%；两个周期均无质量警报，开发期与Holdout数据质量均为Clean。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4777，VR_5为1.1255、VR_20为1.3051，对应p值为0.0766和0.0643，呈弱持续迹象但证据有限；ER_20均值0.2526，runs_z为1.6426。小时线hurst_dfa为0.487，VR_5为0.969、VR_20为1.0339，接近随机游走且对应p值为0.3451和0.7068；ER_20均值0.2643，runs_z为3.4654、p值0.0005，提示游程结构与随机序列存在差异，但不足以单独确认可交易回归优势。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2969和0.2974，overnight_var_ratio分别为0.3212和0.3202；小时线标记无夜盘，night_open_gap_share为0，不能将隔夜方差归因于夜盘开盘跳空。日线与小时线wick_ratio_med分别为0.5764和0.5672，影线占比较高，需防范盘中毛刺与假突破。
- **量仓博弈与投机度**：日线和小时线spec_ratio_med分别为0.9131和0.1421，周期口径不同，不宜直接比较；corr_ret_doi分别为0.0586和0.0701，corr_doi_next_ret为0.0147和-0.01，量仓对方向及下一期收益的线性关系较弱；corr_vol_absret为0.1946和0.2108，成交量与绝对收益存在一定正相关，但不代表方向预测力。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=35` ｜ `mean_reversion=30` ｜ `breakout=20` ｜ `volume_combo=30`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂不建议日线实盘；研究上可优先复核正向BBI@ShortOnly及经典RSI@LS。静态候选Sharpe分别为0.999和1.32，但RSI虽归入均值回归类，其behavior为trend_like，不能据此证明回归有效。实际WF首选DKX_Rev@ShortOnly的OOS Sharpe为-0.6533、开发期盈亏平衡费率为0 bps；Holdout Sharpe仅0.0771、10笔交易，不能支撑优先部署。
- **应避开类型**：避免将DKX_Rev@ShortOnly作为首选或依据静态候选排名直接实盘：其开发期OOS为负，Holdout虽略正但表现接近持平。开发期0 bps的盈亏平衡费率低于6 bps，按摩擦筛选仅适合低手续费/极低滑点账户，但该结果本身无正向费率缓冲，仍不建议交易；避免把经典RSI交叉误判为均值回归。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps / Valid_OOS_Positive`）
- **四大类适配分 (0-100)**：`trend=40` ｜ `mean_reversion=45` ｜ `breakout=65` ｜ `volume_combo=40`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先模拟复核最新折OutsideBar_Rev@ShortOnly，按指标库归入breakout，交易行为更接近假突破后的均值回归。整体WF OOS Sharpe为0.2133、开发期盈亏平衡费率8.35 bps；最新折策略Holdout Sharpe为0.4767、Calmar为0.6311，52笔交易、胜率0.6346、盈亏平衡费率10.7365 bps。静态OutsideBar_Rev@LS的Sharpe为0.818，仅作为同类旁证，不等同于ShortOnly的开发期表现。
- **应避开类型**：避免直接采用开发期众数策略DMI@LongOnly：其对应Holdout mode Sharpe为-0.0526、盈亏平衡费率为0 bps，与最新折策略表现不一致，存在选择及过拟合风险。静态ADTM_Rev@LS的盈亏平衡费率为5.54 bps，仅适合低手续费/极低滑点账户；该反向版本的behavior为trend_like，不应按名称直接视为回归。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待回测，建议先将小时线OutsideBar_Rev@ShortOnly列为优先复核与模拟跟踪对象，核查分折稳定性、交易成本及实际滑点；通过后再考虑提拔，暂不直接实盘。日线保留BBI及经典RSI作为研究候选，待独立验证后再决定是否纳入；不以当前日线WF结果提拔。
- **风险提示**：小时线整体WF OOS Sharpe仅0.2133，HAC p值0.696，统计证据较弱；最新折Holdout Sharpe 0.4767不能代表策略已稳定。
- **风险提示**：小时线最新折与开发期众数策略不一致：OutsideBar_Rev@ShortOnly的Holdout Sharpe为0.4767，而DMI@LongOnly对应mode Sharpe为-0.0526、盈亏平衡费率为0 bps，存在策略选择及过拟合风险；该0 bps低于6 bps，按摩擦筛选仅适合低手续费/极低滑点账户，但无正向费率缓冲，不建议交易。
- **风险提示**：小时线开发期整体盈亏平衡费率8.35 bps、最新折Holdout为10.7365 bps，成本缓冲有限；静态ADTM_Rev@LS仅5.54 bps，仅适合低手续费/极低滑点账户。
- **风险提示**：日线DKX_Rev@ShortOnly开发期OOS Sharpe为-0.6533、3 bps净损益为-4919.87，Holdout仅10笔、Sharpe 0.0771，样本不足以推翻开发期弱势。
- **风险提示**：日线和小时线零成交占比分别为4.76%和5.64%，虽无质量警报，仍需核查停盘或无成交时段对信号与成交假设的影响。
- **风险提示**：小时线无夜盘但overnight_var_ratio为0.3202，且wick_ratio_med为0.5672；隔夜价格变化与盘中毛刺可能使实际成交偏离回测。

---

# 碳酸锂主连（KQ.m@GFEX.lc）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`高波动与波动聚集` · `温和趋势持续` · `量价联动明显` · `小时级多头候选占优` · `策略表现跨样本不稳定`
- **一句话总结**：碳酸锂日线存在温和持续性但开发期主策略表现偏弱，小时线趋势与突破候选更有优势；两周期 Holdout 均有亮眼的单策略结果，但策略切换与样本差异要求实盘谨慎验证。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 301514.45、平均收盘持仓量 265989.27；小时线均成交量 60333.36、平均收盘持仓量 270581.56。两个周期 zero_vol_ratio 均为 0，has_quality_alert 均为 false，且测试数据质量为 Clean，未见输入标记的零成交或质量异常；但均成交量本身不能替代盘口深度与实际滑点评估。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa 为 0.5118，vr_5 为 1.0338、vr_20 为 1.2039，er_20_mean 为 0.2705，runs_z 为 1.3933；小时线 hurst_dfa 为 0.5117，vr_5 为 1.0239、vr_20 为 1.1278，er_20_mean 为 0.2753，runs_z 为 2.1694（runs_p 为 0.0301）。两周期 DFA Hurst 略高于 0.5、VR 尤其 20 阶段大于 1，显示温和持续性而非强趋势；小时线 runs 检验也提示序列结构性，但低 ER 表明趋势效率有限，不能据此排除回归策略。回测候选中日线均值回归与趋势均有入榜策略，小时线趋势候选数量和代表性表现更突出。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann 为 0.4586、vol_intraday_ann 为 0.4456、vol_gap_ann 为 0.1986，overnight_var_ratio 为 0.1658，wick_ratio_med 为 0.5377；小时线 vol_yz_ann 为 0.4723、vol_intraday_ann 为 0.4078、vol_gap_ann 为 0.2029，overnight_var_ratio 为 0.1984，wick_ratio_med 为 0.5868。两周期波动较高且 ARCH 检验 p 值均为 0.0，存在波动聚集；影线比例不低，提示需防范盘中反复与毛刺。小时线明确 has_night_session=false、night_open_gap_share=0.0；日线未提供 night_open_gap_share，不能据此判断夜盘开盘跳空占比。
- **量仓博弈与投机度**：日线 spec_ratio_med 为 0.9622，corr_ret_doi 为 0.0854，corr_doi_next_ret 为 0.0071，corr_vol_absret 为 0.3382；小时线 spec_ratio_med 为 0.1692，corr_ret_doi 为 0.0884，corr_doi_next_ret 为 -0.0286，corr_vol_absret 为 0.449。同期收益与持仓变化相关性偏弱，持仓变化对下一期收益的相关性也接近零，未显示稳定的持仓领先信号；成交量与绝对收益的正相关在小时线更强，量能可辅助识别波动放大，但不应单独作为方向依据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（开发期 OOS 弱；Holdout 独立数据质量 Clean）`）
- **四大类适配分 (0-100)**：`trend=49` ｜ `mean_reversion=47` ｜ `breakout=39` ｜ `volume_combo=36`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：开发期首选 BBI@ShortOnly，但 2-fold OOS Sharpe 为 -1.231、Calmar 为 -0.813，evidence_grade 为 D_No_Edge，且 3bps 净 PnL 为 -53346.36；不可将其视为已验证优势。该策略在 2026-05-06 至 2026-10-29 的 120 根 Holdout 上 Sharpe 为 3.07、Calmar 为 11.1003、最大回撤 3.292%、7 笔交易胜率 0.5714，且 Buy&Hold Sharpe 为 -3.3065，说明该段空头策略相对适配，但交易数少且开发期与 Holdout 胜率/表现反差明显，应仅小规模观察。日线开发期其他候选包括 DPO_Rev@LongOnly（SR 2.69）及 WR@LongOnly（SR 1.85），但属于静态候选而非已确认的跨样本优势。
- **应避开类型**：避免将 BBI@ShortOnly 直接作为日线首选实盘扩仓：开发期 OOS Sharpe -1.231、21 笔交易胜率 0.1429，与 Holdout 7 笔交易的正收益表现反差明显，存在样本不稳定风险。突破和量价共振类在 top20 中分别仅 3 个候选，暂不宜仅凭静态榜单升级为主策略。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps（开发期 OOS Positive；Holdout 数据质量 Clean）`）
- **四大类适配分 (0-100)**：`trend=76` ｜ `mean_reversion=55` ｜ `breakout=68` ｜ `volume_combo=65`
- **优先大类**：trend, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线开发期主策略 Donchian_Filtered_Rev@LS 的 OOS Sharpe 为 0.7502、Calmar 为 0.9452，3bps 净 PnL 为 48238.31，evidence_grade 为 B_Survive_3bps；但最新 fold 策略已切换为 GUPPYMA@LS。Holdout 中 last 策略 Sharpe 为 2.1923、Calmar 为 5.808、最大回撤 4.568%、20 笔交易胜率 0.55，盈亏平衡单边费率为 106.9422 bps；不过 hold_mode Sharpe 为 -1.7551，且 is_consistent_last_eq_mode=false，说明较好结果集中于 last 策略而非整体模式。优先继续小规模验证趋势/突破方向，重点复核 GUPPYMA@LS、DMI@LongOnly（开发候选 SR 2.296）及 OutsideBar@LongOnly（SR 2.094），不宜把不同策略的 Holdout 结果混为同一稳定优势。
- **应避开类型**：避免把均值回归作为小时线唯一主类，或把 Donchian_Filtered_Rev@LS 的开发期优势直接等同于 Holdout 验证；开发主策略与最新 fold 的 GUPPYMA@LS 不同，且 hold_mode Sharpe 为 -1.7551。量价共振候选虽有 OBV@LongOnly（SR 1.902）及 RSI_ADX@LongOnly（SR 1.843），仍属静态候选，需独立验证交易成本与方向稳定性。

## 三、行动建议与风险提示
- **实盘台账建议**：该品种台账状态为已实盘，小时策略已有 SAR多空、反BOLL多空。建议暂不因短期 Holdout 高收益直接扩仓；优先对现有小时策略与趋势/突破候选做并行模拟或小规模实盘对照，特别核验 GUPPYMA@LS、Donchian_Filtered_Rev@LS 与现有策略的成本后表现。日线 BBI@ShortOnly 可作为空头观察候选，但开发 OOS 为负、Holdout 仅 7 笔交易，不宜直接提拔为主策略。
- **风险提示**：日线 BBI@ShortOnly 开发期 OOS Sharpe 为 -1.231、Calmar 为 -0.813、21 笔交易胜率为 0.1429，而 Holdout Sharpe 为 3.07、仅 7 笔交易；跨样本反差与小样本偶然性风险突出。
- **风险提示**：小时线 Holdout last 策略 Sharpe 为 2.1923，但 hold_mode Sharpe 为 -1.7551，且 last 与 mode 不一致；不可将单一策略的优异结果外推为整个策略模式稳定有效。
- **风险提示**：日线 dev_be_bps 为 0.0，低于 6 bps；该开发期盈亏平衡指标仅适合低手续费/极低滑点账户的解读，且开发期策略净收益为负，不代表存在可交易优势。日线 Holdout 盈亏平衡单边费率为 387.128 bps，小时线 Holdout last 为 106.9422 bps；仍需按真实账户费率、滑点与换月处理核算。
- **风险提示**：小时线 hold_mode_be_bps 为 0.0，但对应 hold_mode Sharpe 为 -1.7551；该数值不能被解读为成本承受能力强或策略可交易。
- **风险提示**：日线和小时线 vol_yz_ann 分别为 0.4586、0.4723，arch_lm5_p 均为 0.0；同时 wick_ratio_med 分别为 0.5377、0.5868，需防范波动聚集、盘中反复与滑点放大。
- **风险提示**：两个周期的 Walk-Forward 均只有 2 folds；当前候选排名与短期 Holdout 结果均不足以替代更长时间的滚动实盘验证。

---

# 粳稻主连（KQ.m@CZCE.JR）AI 定量画像与策略适配卡

- **台账状态**：`未分类` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`成交稀疏与零成交主导型` · `短周期反转倾向` · `厚尾跳变与波动聚集型` · `日线隔夜波动占比较高` · `实证质量告警型`
- **一句话总结**：粳稻主连虽在开发期候选中呈现反转型策略优势，但日线与小时线均触发 Severe Test_Quality_Alert、非空仓折数为0且无有效Holdout实测，当前应以避雷和模拟观察为主。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为11.44、平均收盘持仓量为47.88，但零成交量占比72.13%、零收益占比73.42%；小时线平均成交量仅2.29、平均收盘持仓量48.08，零成交量占比82.30%、零收益占比84.07%。两个周期的stat_profile均未标记has_quality_alert，但V3.1的test_validity均为Test_Quality_Alert且test_dq_alert为Severe，Walk-Forward主策略均为Cash_NoStrategy、非空仓折数为0，说明有效可交易样本不足，流动性和回测有效性均需优先核验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.3117、vr_20为0.4920且p值为0.0199、er_20_mean为0.3905、runs_z为2.1038且p值为0.0354，显示较明显的中期反持久性和均值回归倾向；小时线hurst_dfa为0.3725、vr_5为0.8527、vr_20为0.7947、er_20_mean为0.3616、runs_z为6.8718且p值为0，短周期反转特征更明显。两周期hurst_rs分别为0.5068和0.5103，接近0.5，未显示稳定的长记忆趋势。开发期候选也与此一致：日线均值回归类进入Top20数量为10，小时线反转型KDJ_Rev@LS的Sharpe为1.254；但这些结果均受Test_Quality_Alert影响，不能直接转化为实盘结论。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2068，vol_intraday_ann为0.1134，vol_gap_ann为0.1585，overnight_var_ratio为0.6614，jump_flag_count为84，wick_ratio_med为0.4977，tail_kurt_winsor为13.8552，表现为隔夜或开收跳变贡献较高、厚尾和长影线明显；日线输入未提供night_open_gap_share。小时线vol_yz_ann为0.2105，vol_intraday_ann为0.1452，vol_gap_ann为0.1606，overnight_var_ratio为0.5503，jump_flag_count为86，wick_ratio_med为0.1485，tail_kurt_winsor为18.7757；该周期明确标记has_night_session为false、night_cc_var_share和night_open_gap_share均为0，因此不能将其波动解释为夜盘交易主导。两个周期arch_lm5_p均为0，均存在显著波动聚集迹象。
- **量仓博弈与投机度**：日线spec_ratio_med为0.0236，ret与doi相关系数为0.1953，doi与下一期收益相关系数为-0.0477，成交量与绝对收益相关系数为0.4097，说明量仓变化与当期收益存在弱正相关，但对下一期收益的预测关系很弱，成交量对波动放大的关联更明显。小时线spec_ratio_med为0，corr_ret_doi为0.1319，corr_doi_next_ret为-0.0066，corr_vol_absret为0.3742，量仓对未来收益的解释力更弱，同样主要体现为成交量随绝对波动增加而变化。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert / Test_Quality_Alert(Severe)`）
- **四大类适配分 (0-100)**：`trend=7` ｜ `mean_reversion=9` ｜ `breakout=5` ｜ `volume_combo=3`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅作为开发期研究方向，优先复核反转型候选而非实盘启用。开发期均值回归类Top20数量为10，代表候选RSI_Rev@LS的Sharpe为0.773、Calmar为0.804、盈亏平衡单边费率为47.17bps；趋势类GUPPYMA_Rev@LS的Sharpe为0.716、盈亏平衡单边费率为100.94bps；突破类HCL_Rev@LongOnly的Sharpe为0.864、Calmar为1.019，但仅有6笔交易。上述均为开发期候选表现，当前V3.1主策略仍为Cash_NoStrategy，OOS Sharpe为0、OOS交易数为0、HAC p值为1.0，且holdout_to_2026_10_29为null，因此只能先模拟跟踪和核查数据质量，不应提拔为实盘策略。
- **应避开类型**：避开所有直接实盘启用的趋势、突破、均值回归和量价组合策略，尤其避免依据HCL_Rev@LongOnly、RSI_Rev@LS等低交易次数开发期结果进行提拔。日线test_validity为Test_Quality_Alert且test_dq_alert为Severe，primary_strategy_full与latest_fold_strategy_full均为Cash_NoStrategy，非空仓折数为0；同时候选样本交易数仅为6至20笔，缺少独立Holdout检验，存在样本不足和过拟合风险。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert / Test_Quality_Alert(Severe)`）
- **四大类适配分 (0-100)**：`trend=7` ｜ `mean_reversion=10` ｜ `breakout=2` ｜ `volume_combo=2`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若仅作为模拟研究，优先观察带_Rev且behavior为mr_like的反转型候选。开发期均值回归类KDJ_Rev@LS的Sharpe为1.254、Calmar为1.933、交易数64、盈亏平衡单边费率23.28bps；趋势类DMA_Rev@LS的Sharpe为1.214、Calmar为1.209、交易数37、盈亏平衡单边费率34.89bps，MA_Cross_Rev@LS的Sharpe为1.051、盈亏平衡单边费率22.99bps。由于小时线breakout和volume_combo进入Top20数量均为0，且V3.1主策略为Cash_NoStrategy、OOS Sharpe为0、OOS交易数为0、holdout_to_2026_10_29为null，当前不建议实盘执行，只建议模拟跟踪并重新验证有效成交数据。
- **应避开类型**：避开所有突破类和量价共振类策略的实盘启用，因小时线breakout与volume_combo进入Top20数量均为0；同时不要将KDJ_Rev或DMA_Rev开发期高Sharpe直接视为已验证优势，test_validity为Test_Quality_Alert且test_dq_alert为Severe，非空仓折数为0，小时线零成交量占比82.30%、零收益占比84.07%，缺少独立Holdout检验，存在明显数据质量和过拟合风险。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为未分类，建议暂不执行扩指标、替换指标或提拔策略。日线和小时线均应标记为P3暂缓/避雷：先核查停盘、零成交和主连拼接有效性，再对开发期反转候选进行模拟跟踪；在获得有效独立Holdout结果、非空仓Walk-Forward折数和可解释的交易成本后，才考虑重新分类为待回测或待实盘。
- **风险提示**：两个周期的test_validity均为Test_Quality_Alert，test_dq_alert均为Severe；primary_strategy_full和latest_fold_strategy_full均为Cash_NoStrategy，non_cash_fold_ratio均为0.0，OOS Sharpe均为0.0，OOS交易数均为0，OOS HAC p值均为1.0。
- **风险提示**：日线零成交量占比72.13%、零收益占比73.42%，小时线零成交量占比82.30%、零收益占比84.07%；小时线平均成交量仅2.29，显著低于日线平均成交量11.44，实盘成交和滑点假设存在较大不确定性。
- **风险提示**：holdout_to_2026_10_29在两个周期均为null，不能将开发期候选Sharpe、Calmar或胜率视为Holdout验证结果。日线代表候选交易数为6至20笔，小时线代表候选交易数为25至64笔，仍需独立样本验证。
- **风险提示**：V3.1主策略的dev_be_bps为0.0，但该数值对应Cash_NoStrategy空仓结果，不能解释为策略具备零成本或低摩擦盈利能力。候选代表策略的盈亏平衡单边费率日线约为35.32至100.94bps，小时线约为22.99至34.89bps。
- **风险提示**：日线overnight_var_ratio为0.6614、vol_gap_ann为0.1585且jump_flag_count为84；小时线vol_gap_ann为0.1606、jump_flag_count为86，叠加日线tail_kurt_winsor为13.8552和小时线为18.7757，跳变、厚尾与波动聚集可能导致回测收益对成交时点和成本极其敏感。
- **风险提示**：小时线开发期最优候选KDJ_Rev@LS属于带_Rev且behavior为mr_like的反做版本，不能按经典KDJ交叉动量策略理解；同理，趋势类别中的DMA_Rev、MA_Cross_Rev和HULLMA_Rev均为反转行为，需避免因策略分类名称误判其交易逻辑。

---

# 粳米主连（KQ.m@DCE.rr）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`低效率均值回归倾向` · `小时线反转候选较多` · `夜盘开盘跳空占比高` · `量仓相关性偏弱` · `低费率敏感型`
- **一句话总结**：统计结构偏均值回归且小时线反转候选较集中，但开发期证据偏薄、开发与Holdout策略表现不完全一致，当前更适合低成本条件下继续验证而非直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量5835.08、平均收盘持仓量13571.72；小时线均成交量849.09、平均收盘持仓量13688.41。两个周期均无质量告警，日线零成交占比0.0%，小时线为0.0012%，数据质量整体干净；小时线成交量相对日线较小，实盘需重点核验手续费与滑点承受力。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4123，vr_5为0.841、vr_20为0.6234，er_20_mean为0.2319，runs_z为2.2427；小时线hurst_dfa为0.4408，vr_5为0.8876、vr_20为0.8333，er_20_mean为0.231、runs_z为15.9461。两周期VR均低于1且效率比偏低，支持均值回归倾向；小时线runs_z显著为正，提示收益序列存在较强交替特征。开发期候选分布也以均值回归类为主，但小时线趋势类反转版本同样有较多优胜候选。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.0978，overnight_var_ratio为0.3479，wick_ratio_med为0.6228；小时线vol_yz_ann为0.1001，overnight_var_ratio为0.3388，night_cc_var_share为0.4983、night_open_gap_share为0.8722，wick_ratio_med为0.5455。小时线夜盘开盘跳空贡献占比高，且两周期arch_lm5_p分别为0.0和0.0001，波动存在聚集；需防范开盘跳空和影线毛刺对短周期信号的干扰。
- **量仓博弈与投机度**：日线spec_ratio_med为0.3258，corr_ret_doi为0.0718、corr_doi_next_ret为-0.0468、corr_vol_absret为0.2865；小时线对应为0.037、0.051、-0.0029和0.32。量仓变化与当期收益的相关性均较弱，持仓变化对下一期收益的线性指示也弱；成交量与绝对收益的相关性为正但不强，量价共振策略缺乏明显的统计优势证据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / C_Thin_or_ZeroCost；OOS有效但证据偏薄`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=73` ｜ `breakout=48` ｜ `volume_combo=45`
- **优先大类**：均值回归, 趋势跟踪（反转版本） ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期主策略ATRBandGrid@LS的OOS Sharpe为0.1511、Calmar为0.108，21笔交易；但Holdout末折DMI@LongOnly的Sharpe为-1.0451、Calmar为-0.8276，且与开发主策略不一致。静态候选中ZScore_Fixed3@LongOnly/LS的Sharpe为1.476/1.464，均值回归类入围12个。可将ZScore_Fixed3及单手区间网格作为优先复核对象，但需重新做滚动与成本压力测试；dev_be_bps为4.53，低于6 bps，仅适合低手续费/极低滑点账户。
- **应避开类型**：不宜直接提拔开发期ATRBandGrid@LS或末折DMI@LongOnly：末折Holdout亏损且与开发主策略不一致。避免未经验证的高换手趋势追突破；当前Holdout末折仅12笔交易，日线证据不足以确认稳定方向优势。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost；Holdout末折较强但开发成本证据偏弱`）
- **四大类适配分 (0-100)**：`trend=63` ｜ `mean_reversion=76` ｜ `breakout=62` ｜ `volume_combo=53`
- **优先大类**：均值回归, 趋势跟踪（反转版本） ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期主策略DMA@LS的OOS Sharpe为0.5602、Calmar为0.4247，141笔交易；最新折为ZScore_Fixed3@LS。Holdout末策略Sharpe为2.2022、Calmar为4.4807，73笔交易，但开发主策略与末策略不同，且hold_mode Sharpe为-1.6437，不能将末折结果视为已验证的整体稳定性。优先继续验证ZScore_Fixed3@LS，并对HULLMA_Rev、ATR_Breakout_Rev作对照；dev_be_bps为2.5、hold_last_be_bps为4.074，均低于6 bps，仅适合低手续费/极低滑点账户，且开发期3bps净PnL为-49.64。
- **应避开类型**：避免直接采用开发期默认模式或仅凭Holdout末策略高Sharpe提拔；hold_mode表现为负且策略模式不一致，存在模式选择与样本偶然性风险。高摩擦账户应避开成本盈亏平衡空间不足的高换手候选，量价组合类也缺少强量仓相关性支撑。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测且尚无已记录策略。建议暂不直接提拔为实盘策略，先以1h的ZScore_Fixed3@LS为核心候选，配合DMA@LS、HULLMA_Rev及ATR_Breakout_Rev做一致口径的滚动复核和手续费、滑点压力测试；日线ZScore_Fixed3与ATRBandGrid作为次级对照。通过独立复核后再决定是否提拔，当前仅列低费率备选。
- **风险提示**：日线开发主策略ATRBandGrid@LS的OOS Sharpe为0.1511，而末折DMI@LongOnly的Holdout Sharpe为-1.0451、Calmar为-0.8276，开发与Holdout方向表现不一致。
- **风险提示**：小时线Holdout末策略Sharpe为2.2022，但开发期主策略为DMA@LS、末折为ZScore_Fixed3@LS，且hold_mode Sharpe为-1.6437；末折高收益尚不能代表模式稳定。
- **风险提示**：小时线dev_be_bps为2.5、hold_last_be_bps为4.074，日线dev_be_bps为4.53；这些盈亏平衡费率均低于6 bps，仅适合低手续费/极低滑点账户。小时线开发期3bps净PnL为-49.64。
- **风险提示**：开发期evidence_grade均为C_Thin_or_ZeroCost，日线OOS仅21笔交易、小时线OOS为141笔；需避免根据少量交易或单一Holdout末折结果过度外推。
- **风险提示**：小时线night_open_gap_share为0.8722，夜盘开盘跳空贡献高；开盘附近的成交与滑点可能削弱回测收益。

---

# 红枣主连（KQ.m@CZCE.CJ）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`低效率偏反转` · `空头方向偏好` · `尖峰跳跃与长影线` · `量仓当期相关但次日预测弱` · `开发期无稳定超额`
- **一句话总结**：红枣日线与小时线均呈弱持续、低效率和偏反转特征，空头候选在Holdout阶段占优但开发期无稳定边际且前后期不一致，当前宜维持实盘观察而非扩仓提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量72211.39、平均收盘持仓量65245.33，小时线平均成交量14445.46、平均收盘持仓量66392.37；两个周期zero_vol_ratio均为0.0且has_quality_alert均为false，Holdout数据质量均为Clean，基础成交与持仓数据完整。小时级成交量明显低于日线，且小时zero_ret_ratio为0.0557、高于日线的0.022，短周期有效价格变动更稀疏，但尚未出现停盘或零成交质量警报。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.528、vr_5为0.9343、vr_20为0.9774，vr_5_p为0.2879、vr_20_p为0.8642，er_20_mean为0.2414，runs_z为2.8318且runs_p为0.0046；小时线hurst_dfa为0.5269、vr_5为0.9959、vr_20为0.9721，vr_5_p为0.8851、vr_20_p为0.6767，er_20_mean为0.2548，runs_z为8.2116且runs_p为0.0。两周期Hurst仅略高于0.5、VR整体接近或低于1、ER偏低，说明持续趋势不强，短线反转、交替和震荡磨损更突出；小时线runs_z更高，反转或交替特征尤为明显。dev20_adf_p两个周期均为0.0，也支持价格序列存在较强的均值回归约束。需要注意KDJ和DPO、RSI经典交叉版本不应仅按指标名称归入均值回归：本样本中KDJ@LS被标记为trend_like，而KDJ_Rev、RSI_Rev才表现为mr_like。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3017、vol_intraday_ann为0.2376、vol_gap_ann为0.1756、overnight_var_ratio为0.3533、natr_14_med为0.021、wick_ratio_med为0.6027，并有26个jump_flag；小时线vol_yz_ann为0.306、vol_intraday_ann为0.2325、vol_gap_ann为0.1763、overnight_var_ratio为0.3651、natr_14_med为0.0085、wick_ratio_med为0.6，同样有26个jump_flag。日线ret_skew为4.6278、小时线ret_skew为10.275，显示收益分布存在明显右偏尖峰和跳跃风险；长影线比例约0.60，信号容易受到毛刺影响。小时线has_night_session为false，night_cc_var_share为0.0、night_open_gap_share为0.0，因此小时数据不体现独立夜盘贡献，但整体gap波动仍占有一定比重。
- **量仓博弈与投机度**：日线spec_ratio_med为0.8124，小时线为0.1277，说明日线层面投机持仓成分明显高于小时统计口径。日线corr_ret_doi为0.1534、corr_doi_next_ret为-0.0121，小时线分别为0.1663和-0.0099，收益与持仓变化存在弱正向同步关系，但持仓变化对下一期收益几乎没有方向预测力。corr_vol_absret日线为0.2222、小时线为0.3354，成交量与绝对收益的关联在小时线更强，量能更多反映波动放大而非明确方向。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=63` ｜ `breakout=15` ｜ `volume_combo=29`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先研究KDJ_Rev@ShortOnly或KDJ_Rev@LS、RSI_Rev@LS等反做型候选，而不是直接扩展所有日线趋势策略。开发期top20中mean_reversion有11个、trend有8个，KDJ_Rev@LS的Sharpe为1.309、Calmar为1.552、盈亏平衡单边费率为39.1bps，RSI_Rev@LS的Sharpe为1.003、Calmar为1.323、盈亏平衡单边费率为25.11bps；但Walk-Forward OOS Sharpe为-0.2892、Calmar为-0.1776、HAC p值为0.6428，证据等级为D_No_Edge。Holdout中与dev_last_strategy对应的KDJ_Rev@ShortOnly阶段Sharpe为1.5109、Calmar为2.5638、年化收益率为40.76%、最大回撤为15.9%、胜率为75%、盈亏平衡单边费率为54.005bps，且相对Holdout Buy&Hold的Sharpe为-2.2734明显占优，但is_consistent_last_eq_mode为false，故只能作为空头方向候选观察，不能视为已验证的稳定边际。开发期dev_be_bps为0.0且dev_net_pnl_3bps为-2359.39，按抗摩擦规则仅适合低手续费、极低滑点账户进行模拟或小规模验证。
- **应避开类型**：避开无开发期支持的breakout类策略，日线breakout在top20中count_in_top20为0；同时谨慎使用volume_combo，唯一代表SAR_EMA120@LS虽然Sharpe为0.867、Calmar为1.367，但盈亏平衡单边费率高达308.18bps、样本交易仅10笔。DMI@LS和TRIX@LS等正向趋势候选开发期表现为正，但当前Walk-Forward OOS整体为负，不能仅凭开发期Sharpe提拔。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=67` ｜ `breakout=51` ｜ `volume_combo=18`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先观察KDJ@ShortOnly和ATRBandGrid@ShortOnly等正向空头候选，同时将反做型DMA、OutsideBar和Donchian策略作为次级对照，而不应直接按AROON_Rev的开发期主策略执行。开发期mean_reversion有10个候选进入top20，breakout有5个；ATRBandGrid@ShortOnly的Sharpe为1.382、Calmar为1.878、胜率为0.745，KDJ@LS的Sharpe为1.067、Calmar为0.919、盈亏平衡单边费率为7.64bps。与dev_last_strategy KDJ@ShortOnly对应的Holdout last阶段Sharpe为1.3528、Calmar为1.7386、年化收益率为36.34%、最大回撤为20.9%、交易107笔、胜率为0.3832、盈亏平衡单边费率为10.7824bps；Holdout mode仍为正，Sharpe为0.3788、Calmar为0.4983，且相对Buy&Hold的Sharpe为-2.3631占优。由于开发期Walk-Forward OOS Sharpe为-0.5342、Calmar为-0.2885、HAC p值为0.3628、证据等级为D_No_Edge，当前仅适合低仓位验证和持续跟踪。
- **应避开类型**：避开volume_combo，小时线该类在top20中count_in_top20为0；不要把AROON_Rev@ShortOnly作为已验证首选，因为它是开发期primary_strategy_full，但开发期OOS Sharpe为-0.5342且Holdout并未证明其稳定延续。对高频率经典交叉策略也需控制交易摩擦，KDJ@LS交易486笔、开发期盈亏平衡单边费率为7.64bps，虽然尚未低于6bps红线，但对实际滑点和手续费已经较敏感。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为已实盘，建议暂不因Holdout阶段的高Sharpe直接扩展指标或扩大仓位。日线现有反DMA多头、反ADTM多头、反MACD空头、反TRIX多头、反HCL多头、反MA多头、反RSI多头和WR空头应拆分评估，不宜继续按多头反做策略批量加仓；日线优先保留KDJ_Rev/RSI_Rev空头方向作为观察候选。小时线可将KDJ@ShortOnly作为低仓位实盘观察对象，并把ATRBandGrid@ShortOnly列为待回测提拔候选；所有新策略先进行含真实手续费和滑点的模拟跟踪。由于两个周期均为D_No_Edge且Walk-Forward OOS为负，当前不建议升级为P0或P1。
- **风险提示**：两个周期证据等级均为D_No_Edge且test_validity均为Valid_OOS_Weak；日线Walk-Forward OOS Sharpe为-0.2892、Calmar为-0.1776，小时线OOS Sharpe为-0.5342、Calmar为-0.2885，开发期3bps净收益分别为-2359.39和-3378.3。
- **风险提示**：日线Holdout last阶段Sharpe为1.5109，但hold_mode Sharpe为-1.7145；小时线Holdout last阶段Sharpe为1.3528，而hold_mode Sharpe仅为0.3788，且两个周期is_consistent_last_eq_mode均为false，存在策略选择偏差、时段偶然性或过拟合风险。
- **风险提示**：日线Holdout最大回撤为15.9%，小时线为20.9%；小时线Holdout胜率仅为0.3832，不能因Sharpe为正而忽略较低胜率和较高回撤。
- **风险提示**：开发期dev_be_bps两个周期均为0.0，低于6bps红线，且开发期3bps净收益均为负，开发期结果仅适合低手续费、极低滑点账户；日线Holdout last的盈亏平衡单边费率为54.005bps，小时线为10.7824bps，前后期摩擦承受能力差异较大。
- **风险提示**：日线jump_flag_count和小时线jump_flag_count均为26，ret_skew分别为4.6278和10.275，wick_ratio_med分别为0.6027和0.6，跳跃、尖峰和长影线可能造成止损滑移及信号失真。
- **风险提示**：corr_doi_next_ret日线为-0.0121、小时线为-0.0099，持仓变化对下一期收益缺乏预测力；小时线corr_vol_absret为0.3354，量能更偏向波动放大信号，不能直接当作方向确认。
- **风险提示**：小时线平均成交量为14445.46，低于日线72211.39；虽然zero_vol_ratio两个周期均为0.0且数据质量为Clean，但小时zero_ret_ratio为0.0557，短周期信号可能面临成交稀疏和有效变动不足问题。

---

# 纤板主连（KQ.m@DCE.fb）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`零成交与零收益时段偏多` · `隔夜波动贡献高` · `日线持续性弱且近随机` · `小时线短周期反转与序列聚集并存` · `开发候选尚未通过策略级盲测`
- **一句话总结**：纤板统计上呈现高跳空波动与较多不活跃时段，开发期虽有均值回归及反向候选，但日线、小时线 WF 均选择空仓且 Holdout 无交易，现阶段不宜据静态候选直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为 2754.37、平均收盘持仓量为 1659.55；小时线均成交量为 550.96、平均收盘持仓量为 1732.73。两周期均无质量告警且 Holdout 数据质量为 Clean，但零成交占比分别为 20.07% 和 24.4%，零收益占比分别为 20.8% 和 30.87%，显示存在较多不活跃观测；仅凭这些绝对量不能断言实际可成交容量充裕。
- **趋势持续性 vs 均值回归**：日线 Hurst DFA 为 0.522，VR_5 为 0.9836（p=0.6039）、VR_20 为 0.8971（p=0.1076），ER_20 均值为 0.2768，runs_z 为 1.5328（p=0.1253），整体持续性证据偏弱，短中期反转倾向也未达到显著。小时线 Hurst DFA 为 0.541，VR_5 为 0.9822（p=0.0169）、VR_20 为 0.96（p=0.127），ER_20 均值为 0.3053；短周期 VR 显示反转倾向，但 runs_z 为 9.4069（p=0.0）提示序列结构显著，不能简单视作稳定均值回归。开发期候选的 mean_reversion 类数量较多，但 WF 主策略仍为 Cash_NoStrategy。
- **波动、夜盘跳空与毛刺**：日线年化 Yang-Zhang 波动率为 0.9964，年化日内波动率为 0.2386、年化缺口波动率为 0.966，overnight_var_ratio 为 0.9425；小时线对应数值为 1.0006、0.2458、0.9662 和 0.9392。两周期毛刺比例分别为 0.5909 和 0.5779，跳跃标记数分别为 201 和 202，说明波动和缺口风险突出。小时线标记无夜盘交易，night_open_gap_share 为 0.0；日线未提供该指标，不作推断。
- **量仓博弈与投机度**：日线 spec_ratio_med 为 0.8936，corr_ret_doi 为 0.0119、corr_doi_next_ret 为 -0.0072、corr_vol_absret 为 0.0412；小时线对应为 0.125、0.0232、0.0044 和 0.0668。收益与持仓变动、持仓变动与下一期收益的相关性均接近零，成交量与绝对收益的相关性也较弱，当前统计未显示明确的量仓领先信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；DQ Clean；WF 与 Holdout 均为 Cash_NoStrategy`）
- **四大类适配分 (0-100)**：`trend=36` ｜ `mean_reversion=47` ｜ `breakout=30` ｜ `volume_combo=27`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪（仅反向候选） ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂以空仓观察为主，不把静态候选当作已验证策略。开发期默认候选包括 ZScore_Revert@ShortOnly（SR=1.659，Calmar=3.102，14 笔，be_bps=105.3）及 PercentStepGrid@ShortOnly（SR=1.303，49 笔，be_bps=39.58），但 3 个 WF 折均未选出非空仓策略；Holdout 394 根、0 笔交易，Sharpe 和年化收益均为 0，不能据此确认候选有效。
- **应避开类型**：避免将开发期高 Sharpe 的 ZScore_Revert@ShortOnly、PercentStepGrid@ShortOnly 或 AROON_Rev@LS 直接提拔实盘；当前没有这些策略各自的 Holdout 验证，WF 主策略为空仓，候选排名不能替代独立实证。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；DQ Clean；WF 与 Holdout 均为 Cash_NoStrategy`）
- **四大类适配分 (0-100)**：`trend=37` ｜ `mean_reversion=51` ｜ `breakout=31` ｜ `volume_combo=43`
- **优先大类**：均值回归与单手区间网格, 量价与共振 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：研究优先级可放在 ADTM@LS 与 OBV_Rev@LS 等开发候选，但目前仍建议空仓观察。ADTM@LS 开发候选 SR=1.19、Calmar=1.9、830 笔，be_bps=5.26；OBV_Rev@LS SR=0.75、425 笔，be_bps=6.37。WF 3 折均为 Cash_NoStrategy；Holdout 1969 根、0 笔交易，Sharpe 和年化收益均为 0，尚无候选策略级别的盲测通过证据。
- **应避开类型**：避免把 ADTM、KDJ 或 OBV 的静态榜单表现视为已经验证的趋势或量价优势；其中 KDJ 候选 behavior_type 为 trend_like，不能仅凭指标名称将其归为反转策略。ATR_Breakout_Rev 等开发候选也缺少策略级 Holdout 验证。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测。暂不提拔为实盘指标，保留 Cash_Observe；可将日线 ZScore_Revert、PercentStepGrid 与小时线 ADTM、OBV_Rev 列为后续复核对象，先做逐策略、含成本的滚动回测及模拟跟踪，再评估是否进入实盘候选。当前为 Standard_Holdout 而非短历史样本，但 WF 与 Holdout 均未产生非空仓交易，故没有可确认的策略级优势。
- **风险提示**：日线与小时线 evidence_grade 均为 D_No_Edge，non_cash_fold_ratio 均为 0.0；各自 WF 主策略与最近折策略均为 Cash_NoStrategy，Holdout 交易数均为 0。
- **风险提示**：Holdout 买入持有 Sharpe 分别为 -0.3975（日线）和 -0.385（小时线），只能说明对应持有基准表现为负，不能代替候选策略的 Holdout 验证。
- **风险提示**：零成交占比为 20.07%（日线）和 24.4%（小时线），零收益占比为 20.8% 和 30.87%；同时日线与小时线 overnight_var_ratio 分别为 0.9425 和 0.9392，需关注不活跃时段及缺口风险。
- **风险提示**：小时线静态候选 ADTM@LS、ADTM@ShortOnly、KDJ@LS 的 be_bps 分别为 5.26、5.41、5.53，均低于 6 bps；这些候选仅适合低手续费/极低滑点账户，且其费用敏感表现并不构成 Holdout 通过证据。
- **风险提示**：日线 ret_skew 为 38.7612、小时线 ret_skew 为 84.3457；两周期 tail_kurt_winsor 分别为 5.6715 和 9.5668，需防范尾部收益结构对有限交易样本和回测指标的影响。

---

# 纯碱主连（KQ.m@CZCE.SA）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`日线开发期弱、Holdout反转改善` · `小时线趋势候选集中` · `空头候选偏多` · `夜盘开盘跳空占比高` · `手续费敏感的小时线策略`
- **一句话总结**：纯碱日线 DMA_Rev 在独立 Holdout 表现转正但开发期证据偏弱，小时线趋势类候选较集中却存在开发与 Holdout 分化，整体宜先回测复核而非直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量 1004632.95、均收盘持仓量 695063.11；小时线均成交量 146220.76、均收盘持仓量 707014.17。两周期 has_quality_alert 均为 false，Walk-Forward 与 Holdout 的数据质量标记均为 Clean；未见输入所示停盘或零成交质量告警。小时线 zero_vol_ratio 为 0.0002，日线为 0.0。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa 为 0.5084，vr_5 为 0.9932、vr_20 为 1.0369，er_20_mean 为 0.2606，runs_z 为 1.6889；小时线 hurst_dfa 为 0.5139，vr_5 为 1.0228、vr_20 为 1.03，er_20_mean 为 0.2569，runs_z 为 2.6377（runs_p 为 0.0083）。两周期 Hurst 均仅略高于 0.5，VR 接近 1，ER 偏低，显示持续性与均值回归信号都不强；小时线 runs 统计提示序列结构值得关注，但不能单凭该值断言趋势优势。静态候选中小时线趋势类占 top20 的 14 个，日线四类各占 5 个；KDJ、RSI 等候选的 behavior 标为 trend_like，不应因库分类而误判为均值回归证据。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann 为 0.3814、vol_intraday_ann 为 0.3301、vol_gap_ann 为 0.2015，overnight_var_ratio 为 0.2715，natr_14_med 为 0.0284，wick_ratio_med 为 0.5532。小时线对应 vol_yz_ann 为 0.3864、vol_intraday_ann 为 0.3096、vol_gap_ann 为 0.2039，overnight_var_ratio 为 0.3027，natr_14_med 为 0.0101，wick_ratio_med 为 0.5833；夜盘方差占比 night_cc_var_share 为 0.4882，night_open_gap_share 为 0.9082，显示小时线夜盘开盘跳空贡献突出，且影线占比不低，需防范毛刺与跳空导致的进出场偏差。
- **量仓博弈与投机度**：日线 spec_ratio_med 为 1.4808，corr_ret_doi 为 0.0145、corr_doi_next_ret 为 -0.0222、corr_vol_absret 为 0.229；小时线 spec_ratio_med 为 0.1824，corr_ret_doi 为 0.0424、corr_doi_next_ret 为 -0.0212、corr_vol_absret 为 0.3222。同期收益与持仓变化相关性均较弱，持仓变化对下一期收益的相关性也略为负；成交量与绝对收益的相关性小时线高于日线，但仍不足以单独证明稳定的量价优势。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak；Holdout Clean）`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=56` ｜ `breakout=49` ｜ `volume_combo=48`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先将 DMA_Rev@LS 作为待复核候选：开发期 OOS Sharpe 为 -0.0501、Calmar 为 -0.0369，证据等级 D_No_Edge；但同策略 Holdout Sharpe 为 1.0593、Calmar 为 1.391，年化收益为 5.87%，最大回撤为 4.22%，19 笔交易胜率 68.42%，且 is_consistent_last_eq_mode 为 true。该结果支持进入进一步滚动复核，不足以直接视为稳定优势。静态候选可对照 MA_Cross@ShortOnly（Sharpe 0.847、Calmar 0.864）及 SAR_EMA120_Rev@LS（Sharpe 0.862），但其样本表现不能替代独立验证。
- **应避开类型**：避免把开发期 top 候选直接当作已验证首选：SAR_EMA120_Rev@LS、MA_Cross@ShortOnly、ATR_Breakout_Rev@LS 的默认候选 Sharpe 分别为 0.86、0.85、0.81，但整体开发期 OOS Sharpe 为负且 HAC p 值为 0.9428。尤其突破类反做候选 ATR_Breakout_Rev@LS 仅 9 笔交易、盈亏平衡单边费率 472.14 bps，样本有限，不能据此推广。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost（Valid_OOS_Positive；Holdout Clean）`）
- **四大类适配分 (0-100)**：`trend=58` ｜ `mean_reversion=48` ｜ `breakout=25` ｜ `volume_combo=36`
- **优先大类**：趋势跟踪, 均值回归与单手区间网格 ｜ **正反向**：`正向` ｜ **方向模式**：`LS`
- **大致推荐策略**：趋势类静态候选最集中，BBI@LS、KDJ@LS、HULLMA@LS 的开发期 Sharpe 分别为 1.179、1.172、1.149；但主策略 BBI@ShortOnly 的开发期总体 OOS Sharpe 仅 0.0125，且 is_consistent_last_eq_mode 为 false。Holdout 最后一策略 OutsideBar@LS Sharpe 为 -0.5182、Calmar 为 -0.567，年化收益为 -2.89%；Holdout mode Sharpe 为 0.6039、Calmar 为 0.7469，但盈亏平衡单边费率仅 3.2883 bps。可把趋势类作为低成本条件下的研究候选，先做滚动复核，不宜直接实盘提拔。
- **应避开类型**：避免将 OutsideBar@LS 作为首选：开发期最新折策略与 Holdout 最后一策略对应的 Holdout Sharpe 为 -0.5182，存在开发与 Holdout 分化风险。突破类 top20 中没有候选（count_in_top20 为 0），暂不优先配置。开发期 dev_be_bps 为 0.15 bps、Holdout 最后一策略 hold_last_be_bps 为 0.0、Holdout mode 为 3.2883 bps，均低于 6 bps，仅适合低手续费/极低滑点账户；实际交易摩擦可能改变结果。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，建议维持待回测：优先针对日线 DMA_Rev@LS 做扩展滚动验证，并核对 Holdout 结果对参数与样本区间的敏感性；小时线趋势候选仅作为低成本研究备选，暂不提拔为实盘策略。
- **风险提示**：日线开发期 OOS Sharpe 为 -0.0501、Calmar 为 -0.0369、HAC p 值为 0.9428，尽管 DMA_Rev@LS 的 Holdout Sharpe 为 1.0593、Calmar 为 1.391，开发期与 Holdout 表现反差明显，需警惕样本区间依赖。
- **风险提示**：小时线开发期 OOS Sharpe 为 0.0125、Calmar 为 0.0053，Holdout 最后一策略 Sharpe 为 -0.5182；Holdout mode Sharpe 虽为 0.6039，但 is_consistent_last_eq_mode 为 false，不能据较好的 mode 结果忽略不一致性。
- **风险提示**：小时线 dev_be_bps 为 0.15、hold_last_be_bps 为 0.0、hold_mode_be_bps 为 3.2883，均低于 6 bps，仅适合低手续费/极低滑点账户。
- **风险提示**：小时线 night_open_gap_share 为 0.9082，night_cc_var_share 为 0.4882，夜盘开盘跳空相关波动突出，需重点复核跳空时段的信号执行与回撤表现。
- **风险提示**：日线 MA_Cross@ShortOnly 等空头候选表现较好，但日线主策略 Holdout 为 LS；不应仅依据偏空候选或 Buy-and-Hold 表现决定方向，需按策略自身的独立验证结果评估。

---

# 纯苯主连（KQ.m@DCE.bz）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`短历史未盲测型` · `日线温和持续与反转并存` · `小时线反持续震荡型` · `夜盘跳空主导型` · `量仓弱领先与波动聚集`
- **一句话总结**：纯苯日线开发期对LongOnly反做及部分经典动量策略较友好，但仅有探索性样本且无独立Holdout；小时线静态趋势候选与Walk-Forward实际亏损明显背离，当前应以日线模拟跟踪、小时线观望为主。

## 一、微观统计画像归因
- **流动性与数据质量**：1day均成交量26464.43、均持仓量18771.27，1h均成交量3814.91、均持仓量19045.45；两个周期zero_vol_ratio均为0.0，has_quality_alert均为false，数据连续性正常。日线单bar成交量相对更充足，小时线单bar成交量较低但持仓量较高，实际容量与滑点仍需结合账户成本验证。两个周期均为ShortHistory_Exploratory，尚缺独立Holdout盲测。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5684，略高于0.5；vr_5为0.931、vr_20为1.277，但对应p值为0.6654和0.4379，持续性证据不显著；er_10_mean为0.326、er_20_mean为0.2659，表明方向效率有限，runs_z为0.3971且runs_p为0.6913，未显示明显连续运行。日线dev20_adf_p为0.0075，存在一定均值回归倾向。1h的hurst_dfa为0.4693，vr_5为0.8379、vr_20为0.8008，短中周期均偏反持续；er_10_mean为0.3553、er_20_mean为0.2487，runs_z为1.8159、runs_p为0.0694，显示小时线更易出现反持续与震荡磨损，但统计显著性仍有限。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.4097、vol_intraday_ann为0.3387、vol_gap_ann为0.2065，overnight_var_ratio为0.2709，jump_flag_count为16，wick_ratio_med为0.5504，且arch_lm5_p为0.0001，表现为波动聚集、跳跃和较明显上下影线。1h vol_yz_ann为0.4177、vol_intraday_ann为0.2987、vol_gap_ann为0.2724，overnight_var_ratio为0.4541，night_cc_var_share为0.3234、night_open_gap_share为0.5631、jump_flag_count为29，wick_ratio_med为0.5652，ret_skew为-2.3748且arch_lm5_p为0.0；小时线夜盘开盘跳空贡献超过半数，且存在明显负偏尾部与跳空风险。
- **量仓博弈与投机度**：日线spec_ratio_med为0.9753，corr_ret_doi为-0.2326，corr_doi_next_ret为0.0255，corr_vol_absret为0.3934；小时线spec_ratio_med为0.1128，corr_ret_doi为-0.1551，corr_doi_next_ret为0.0181，corr_vol_absret为0.4607。两个周期收益与持仓变化均呈负相关，但下一期收益与持仓变化相关性接近零，未形成稳定领先信号；成交量与绝对收益的相关性为正，小时线的0.4607高于日线的0.3934，说明放量更多对应波动放大而非明确方向预测。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert；Valid_OOS_Positive；仅有开发期探索样本，尚缺独立Holdout检验`）
- **四大类适配分 (0-100)**：`trend=75` ｜ `mean_reversion=72` ｜ `breakout=38` ｜ `volume_combo=30`
- **优先大类**：趋势跟踪, 均值回归与单手区间网格 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：日线优先模拟BBI_Rev@LongOnly：V3.1 primary策略oos Sharpe为2.009、oos Calmar为4.6928、oos年化收益为0.0078、最大回撤为0.0017、胜率为0.7143，但仅有7笔交易且HAC p值为0.2761；其dev_be_bps为124.31，dev_net_pnl_3bps为1335.96。可将MA_Cross_Rev@LongOnly作为次级对照，开发期Sharpe为2.245、Calmar为5.92；KDJ@LongOnly开发期Sharpe为2.484，但其behavior为trend_like，不能简单视作纯均值回归。Buy_and_Hold开发期外样本Sharpe为1.507、Calmar为4.766、total_pnl为1949.0，说明LongOnly方向本身具有一定收益背景。以上仅适合先模拟跟踪，不能因开发期正收益直接扩展实盘。
- **应避开类型**：避免优先使用突破与量价共振类策略：breakout仅有2个候选进入top20，代表性OutsideBar_Rev@LongOnly仅3笔交易；volume_combo仅有1个候选进入top20，OBV@LongOnly开发期Sharpe为1.35且仅5笔交易。也不要把KDJ经典交叉版当作纯反转策略，其behavior为trend_like；日线所有候选均缺少独立Holdout验证，需警惕少交易数造成的过拟合。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert；Valid_OOS_Weak；仅有开发期探索样本，尚缺独立Holdout检验`）
- **四大类适配分 (0-100)**：`trend=54` ｜ `mean_reversion=32` ｜ `breakout=15` ｜ `volume_combo=43`
- **优先大类**：趋势跟踪, 量价与共振 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：小时线不建议当前提拔任何策略。虽然静态候选中趋势类占top20的15个，MA_Cross@LS开发期Sharpe为3.362、Calmar为8.748，HULLMA@LS开发期Sharpe为2.527；但Walk-Forward primary为HCL_Rev@LongOnly，实际oos Sharpe为-1.4933、oos Calmar为-1.3431、年化收益为-0.0085、最大回撤为0.0063、胜率为0.3103，29笔交易且HAC p值为0.3784，dev_net_pnl_3bps亦为-1813.06。latest_fold切换为OBV@LS，进一步说明策略选择不稳定。建议将MA_Cross、HULLMA和OBV仅作为后续重新分层回测对象，当前保持Cash_Observe。
- **应避开类型**：避开当前直接实盘的HCL_Rev、OBV以及静态开发期高Sharpe趋势候选，原因是静态候选强、Walk-Forward实际表现弱且无Holdout，存在明显过拟合或市场状态切换风险；breakout类top20数量为0，不应优先配置。DPO虽属于均值回归大类，但其behavior为trend_like，且小时线均值回归大类仅2个候选进入top20，不宜将其作为稳定反转策略。小时线dev_be_bps为0.0，而dev_net_pnl_3bps为负，不能把零盈亏平衡成本视作真实抗摩擦能力。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为已实盘，已有日线MACD多头和DMA多头记录。由于两个周期均为ShortHistory_Exploratory且没有独立Holdout，暂不建议直接扩充或替换实盘指标；日线可将BBI_Rev@LongOnly、MA_Cross_Rev@LongOnly及KDJ@LongOnly列为待回测提拔和模拟跟踪对象，其中BBI_Rev优先级最高但仅有7笔Walk-Forward交易；小时线因Walk-Forward oos Sharpe为-1.4933、oos Calmar为-1.3431，建议暂缓实盘并将HCL_Rev、OBV及静态高Sharpe趋势策略列为待回测淘汰或重检对象。短期以日线观察、小时线Cash_Observe为主。
- **风险提示**：两个周期均为ShortHistory_Exploratory：日线仅318根K线、1个Walk-Forward fold，小时线2206根K线、2个fold，且holdout_to_2026-10-29均为null；所有正负结论均仅来自开发期探索或Walk-Forward样本，尚缺独立Holdout检验。
- **风险提示**：日线primary BBI_Rev@LongOnly虽然oos Sharpe为2.009、oos Calmar为4.6928，但仅有7笔交易，HAC p值为0.2761；正收益证据不足以支持立即扩展实盘。
- **风险提示**：小时线Walk-Forward实际结果为oos Sharpe -1.4933、oos Calmar -1.3431、oos年化收益 -0.0085、胜率0.3103，且dev_net_pnl_3bps为-1813.06；静态MA_Cross@LS的开发期Sharpe为3.362与实际WFO结果背离，需重点防范过拟合。
- **风险提示**：小时线dev_be_bps为0.0，低于6bps阈值，按成本约束仅适合低手续费/极低滑点账户；同时其3bps成本下净盈亏为负，说明该盈亏平衡值不具备可靠的实盘抗摩擦解释。
- **风险提示**：日线dev_be_bps为124.31，虽然显著高于6bps阈值，但该数值来自仅1个fold和7笔primary交易，仍需用真实手续费、滑点和成交容量重新验证。
- **风险提示**：小时线night_open_gap_share为0.5631、overnight_var_ratio为0.4541、ret_skew为-2.3748，且jump_flag_count为29；夜盘开盘跳空与负偏尾部可能造成止损跳过和回撤放大。
- **风险提示**：日线corr_doi_next_ret为0.0255、小时线为0.0181，量仓变化没有显示稳定的下一期收益领先关系；corr_vol_absret分别为0.3934和0.4607，更偏向波动放大信号而非方向预测信号。

---

# 纸浆主连（KQ.m@SHFE.sp）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`低效率弱趋势型` · `小时夜盘跳空敏感型` · `反向均值回归候选型` · `短空候选偏多型` · `开发期无稳健边际`
- **一句话总结**：纸浆日线与小时线均缺乏显著趋势持续性，开发期Walk-Forward均为D_No_Edge，但Holdout对反向策略均转正且小时线模式一致，适合低仓位模拟跟踪而非直接放量实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1920根，均成交量253554.83、均收盘持仓量159859.54，zero_vol_ratio为0.0；小时线13207根，均成交量36861.15、均收盘持仓量162357.96，zero_vol_ratio为0.0002，数据质量均为Clean且无quality_alert，整体成交与持仓数据连续性尚可。日线zero_ret_ratio为0.0224，小时线为0.0545，小时级别存在一定不变价或低活跃时段，实盘仍需关注成交时段与滑点。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5509，vr_5为0.9616且p值0.5036，vr_20为1.0071且p值0.9566，er_20_mean为0.2368，runs_z为-0.1381且p值0.8901，说明长期持续性偏弱，价格扩散基本接近随机，趋势与回归信号均不强但反向回归候选略占优势。小时线hurst_dfa为0.5241，vr_5为1.016且p值0.4877，vr_20为1.0006且p值0.9914，er_20_mean为0.2538；runs_z为4.1363、p值0.0，显示小时序列存在显著的连续段结构，但VR仍接近1，尚不足以证明稳定方向趋势。两周期dev20_adf_p均为0.0，结合较低ER和V31中大量反向且mr_like的候选，优先考虑反向均值回归或反向趋势库，而非经典正向趋势追踪。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2136，vol_intraday_ann为0.1977，vol_gap_ann为0.0787，overnight_var_ratio为0.1369，jump_flag_count为16，wick_ratio_med为0.5903，波动中等且日线隔夜方差占比不高，存在一定上下影线毛刺。小时线vol_yz_ann为0.2153，vol_intraday_ann为0.1901，vol_gap_ann为0.0801，overnight_var_ratio为0.1507，night_cc_var_share为0.443，night_open_gap_share为0.7769，说明小时级收益显著受夜盘开盘跳空影响；同时ret_skew为-0.6735、tail_kurt_winsor为2.2069，小时线下行尾部与尖峰风险高于日线。
- **量仓博弈与投机度**：日线spec_ratio_med为1.4619，小时线为0.1782，量仓结构在不同周期下差异明显，不宜用单一周期的投机度判断交易行为。日线corr_ret_doi为-0.0122、corr_doi_next_ret为-0.0255，均接近零，仅有很弱的当期负向量仓关系；小时线分别为-0.0453和-0.006，持仓变化对下一期收益几乎没有方向预测力。corr_vol_absret日线为0.3135、小时线为0.4471，成交量与绝对收益的联动在小时线更强，放量更多体现波动放大而非明确方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak，Clean）`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=64` ｜ `breakout=36` ｜ `volume_combo=31`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先复核RSI_Rev@LS与KDJ_Rev@LS这类反向均值回归候选；开发期top1为RSI_Rev@LS，SR为1.66，top2为RSI_Rev@ShortOnly，SR为1.51，且mean_reversion类别进入top20的策略数为7。Holdout中dev_last_strategy为RSI_Rev@LS，hold_last_sharpe为0.8815、hold_last_calmar为1.3056、hold_last_trades为53、hold_last_win_rate为0.6792，且相对holdout买入持有的Sharpe为-0.7208和Calmar为-0.523表现更好；但hold_last_be_bps仅为14.9608，hold_mode_be_bps为34.8112，且is_consistent_last_eq_mode为false，开发期OOS Sharpe为-0.5451、dev_net_pnl_3bps为-1491.07，因此只能作为低仓位候选观察，不能据此直接确认稳定边际。
- **应避开类型**：避开未经反做验证的经典正向趋势追踪、低频突破以及高换手量价组合。趋势类别虽然有8个策略进入top20，但代表性策略BBI_Rev@ShortOnly、HULLMA_Rev@ShortOnly和DMA_Rev@ShortOnly的behavior均为mr_like，实际优势更像反向回归而非正向趋势；breakout类别仅3个进入top20，Turtle@ShortOnly仅8笔交易且be_bps为120.24，OutsideBar_Rev@ShortOnly的be_bps也为90.94。ADTM_Rev@ShortOnly是WF primary，但与最新fold的RSI_Rev@LS不一致，且开发期整体无边际，不应作为首选实盘策略。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge（Valid_OOS_Weak，Clean）`）
- **四大类适配分 (0-100)**：`trend=58` ｜ `mean_reversion=54` ｜ `breakout=45` ｜ `volume_combo=47`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：小时线优先作为待实盘替换指标的模拟观察周期，首选GUPPYMA_Rev@LS，并与MA_Cross_Rev@LS做并行复核。GUPPYMA_Rev@LS既是WF primary也是latest fold策略，Holdout中is_consistent_last_eq_mode为true，hold_last_sharpe和hold_mode_sharpe均为0.3794，hold_last_calmar和hold_mode_calmar均为0.3889，hold_last_trades为67，hold_last_win_rate为0.7164；相对holdout买入持有的Sharpe为-0.6013、Calmar为-0.433仍有相对优势。开发期trend类别有10个策略进入top20，MA_Cross_Rev@ShortOnly、MA_Cross_Rev@LS的开发期Sharpe分别为1.268和1.135，但整体开发期OOS Sharpe为-1.0178、dev_net_pnl_3bps为-3175.5，Holdout收益强度有限，宜先模拟而非直接实盘放量。
- **应避开类型**：避开未经过反向验证的强趋势假设、仅依赖夜盘跳空追涨杀跌的突破策略，以及没有量价确认的高频组合。小时线night_open_gap_share为0.7769、night_cc_var_share为0.443，夜盘开盘跳空对收益影响显著，直接使用正向趋势或突破容易遭遇跳空反转。volume_combo虽然有OBV@ShortOnly和OBV@LS进入top20，但其behavior为trend_like，且OBV@ShortOnly胜率仅0.315，不能仅凭Sharpe为0.907就确认稳健。已有台账中的反SAR多空尚未提供独立Holdout表现，不应在缺少实证对照时直接提拔为实盘主策略。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘，小时线已有反SAR多空记录，但该策略缺少输入中的独立Holdout验证。建议暂不直接放量实盘，先以小时线GUPPYMA_Rev@LS作为待实盘替换指标，与MA_Cross_Rev@LS及现有反SAR多空进行并行模拟跟踪；日线RSI_Rev@LS可作为低频备选。只有在后续滚动窗口中改善开发期OOS表现、维持Holdout一致性并通过手续费与滑点压力测试后，才考虑提拔。
- **风险提示**：日线与小时线V31 evidence_grade均为D_No_Edge，开发期OOS Sharpe分别为-0.5451和-1.0178，且3bps成本下dev_net_pnl分别为-1491.07和-3175.5，开发期没有可确认的稳健边际。
- **风险提示**：日线Holdout表现较好但is_consistent_last_eq_mode为false，hold_last_sharpe为0.8815而开发期OOS Sharpe为-0.5451，存在开发期与盲测期状态切换及样本偶然性风险。
- **风险提示**：小时线Holdout模式一致，但hold_last_sharpe仅为0.3794、hold_last_calmar为0.3889、hold_last_max_dd_pct为0.1624，收益强度有限且回撤不低，不能因hold_last_win_rate为0.7164而忽略尾部风险。
- **风险提示**：小时线hold_last_be_bps为5.5173，低于6bps，相关策略仅适合低手续费/极低滑点账户；日线开发期dev_be_bps为0.0、小时线开发期dev_be_bps为0.0，也不能将开发期零值盈亏平衡结果视为真实摩擦保护。
- **风险提示**：小时线night_open_gap_share为0.7769、night_cc_var_share为0.443，且ret_skew为-0.6735、tail_kurt_winsor为2.2069，夜盘跳空与负向尾部可能使止损和成交执行显著偏离回测。
- **风险提示**：日线breakout类别的代表性策略be_bps为53.21至120.24，volume_combo代表性策略be_bps最高为159.02；这些候选对手续费、滑点和成交质量高度敏感。
- **风险提示**：两周期corr_doi_next_ret分别为-0.0255和-0.006，持仓变化对下一期收益预测力接近于零，不应将持仓变化单独作为方向信号。
- **风险提示**：日线与小时线holdout买入持有Sharpe分别为-0.7208和-0.6013，策略的正收益主要体现为相对弱势买入持有的改善，不能据此推断绝对收益环境稳定。

---

# 线材主连（KQ.m@SHFE.wr）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率反转倾向` · `间歇性成交偏稀` · `空头候选较多但未获验证` · `WF与Holdout均选择空仓`
- **一句话总结**：统计特征呈反转倾向且静态候选中空头策略较多，但日线与小时线的开发期Walk-Forward和Holdout均选择空仓，当前缺乏可实证推进的策略优势。

## 一、微观统计画像归因
- **流动性与数据质量**：数据质量为Clean，两个周期has_quality_alert均为false，但成交间歇性明显：日线均成交量188.88、平均收盘持仓量188.35，zero_vol_ratio为0.2835；小时线均成交量37.78、平均收盘持仓量191.49，zero_vol_ratio为0.3729。未触发质量告警，但成交量偏低且零成交比例较高，实盘需谨慎评估滑点与成交可得性。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4569，vr_5为0.8858、vr_20为0.8377，er_20_mean为0.299，runs_z为2.3466；小时线hurst_dfa为0.4516，vr_5为0.7692、vr_20为0.6967，er_20_mean为0.283，runs_z为7.6218。两周期VR均低于1、DFA Hurst低于0.5且ER偏低，整体偏向反转或低持续性；小时线VR统计显著（vr_5_p为0.0、vr_20_p为0.0001），但两周期WF均选择空仓，统计反转倾向尚未转化为稳健的Walk-Forward优势。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3165，vol_intraday_ann为0.1967，vol_gap_ann为0.2166，overnight_var_ratio为0.5479，wick_ratio_med为0.561；隔夜方差占比较高，且影线比例显示较明显的毛刺特征。小时线vol_yz_ann为0.3257，vol_intraday_ann为0.2188，vol_gap_ann为0.2178，overnight_var_ratio为0.4978，wick_ratio_med为0.4444。小时线has_night_session为false，night_open_gap_share为0.0；日线night_open_gap_share未提供，不能据此判断夜盘开盘跳空占比。
- **量仓博弈与投机度**：日线spec_ratio_med为0.7949，corr_ret_doi为0.0678，corr_doi_next_ret为-0.023，corr_vol_absret为0.289；小时线spec_ratio_med为0.1099，corr_ret_doi为0.0622，corr_doi_next_ret为-0.0161，corr_vol_absret为0.3063。两周期当期收益与持仓变化的相关性均较弱，持仓变化对下一期收益的相关性也接近零；成交量与绝对收益呈弱正相关。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=18` ｜ `mean_reversion=16` ｜ `breakout=12` ｜ `volume_combo=8`
- **优先大类**：趋势跟踪, 均值回归 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：目前不建议提拔具体策略：3折WF的primary_strategy_full与latest_fold_strategy_full均为Cash_NoStrategy，non_cash_fold_ratio为0.0，OOS Sharpe为0.0且证据等级为D_No_Edge；截至2026-10-29的387根Holdout bar仍为空仓，Holdout Sharpe为0.0。静态候选以ShortOnly为主，例如TRIX@ShortOnly Sharpe为0.809、SAR@ShortOnly为0.809，但这些开发期候选表现未得到WF及Holdout选用结果的支持。
- **应避开类型**：避免将静态候选直接当作可交易首选，尤其不应仅凭ADTM_Rev@ShortOnly开发期Sharpe 0.82、Calmar 0.973便提拔；该候选虽有88笔交易、盈亏平衡单边费率28.62 bps，但当前WF与Holdout均为空仓，尚无独立策略实测确认。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=28` ｜ `mean_reversion=30` ｜ `breakout=17` ｜ `volume_combo=13`
- **优先大类**：均值回归, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若进入下一轮验证，优先复核RSI_Rev、BBI_Rev等反转行为候选及其ShortOnly与LS版本；静态榜中RSI_Rev@ShortOnly Sharpe为1.01、Calmar为0.937、439笔交易，但盈亏平衡单边费率仅8.44 bps。当前3折WF仍为Cash_NoStrategy、non_cash_fold_ratio为0.0、证据等级D_No_Edge；截至2026-10-29的1936根Holdout bar同样为空仓，因此不能据开发期候选直接实盘。
- **应避开类型**：避免无成本假设下直接采用高换手反转策略；RSI_Rev@LS的盈亏平衡单边费率为5.46 bps，低于6 bps，仅适合低手续费/极低滑点账户。其他候选如BBI_Rev@LS为6.67 bps、ADTM@ShortOnly为6.99 bps，也对交易摩擦敏感；此外，BOLL_RSI_Rev@ShortOnly虽有静态正表现但盈亏平衡单边费率为114.78 bps，不宜因其入榜而忽视摩擦风险。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，当前没有已记录策略。建议暂不提拔至实盘或实盘指标替换；保留小时线反转候选进入后续验证，并先做含手续费与滑点的模拟跟踪。日线和小时线开发期WF及Holdout均由Cash_NoStrategy胜出，需等待候选策略取得稳定的滚动样本与独立检验支持后再调整台账。
- **风险提示**：日线与小时线的non_cash_fold_ratio均为0.0、OOS Sharpe均为0.0，证据等级均为D_No_Edge；不能把静态分类榜中的Sharpe视为WF或Holdout实证收益。
- **风险提示**：两周期Holdout策略均为空仓且Holdout Sharpe为0.0；这表示策略未交易，并不构成候选策略的独立盈利验证。
- **风险提示**：日线zero_vol_ratio为0.2835、小时线为0.3729，均成交量分别为188.88与37.78，存在成交间歇及滑点风险，尤其小时线静态策略的交易成本敏感性较高。
- **风险提示**：小时线RSI_Rev@LS的盈亏平衡单边费率为5.46 bps，低于6 bps，仅适合低手续费/极低滑点账户；RSI_Rev@ShortOnly为8.44 bps，仍需严格成本压力测试。
- **风险提示**：静态榜的ShortOnly候选较多，但当前两周期WF均选择空仓；空头倾向只能作为后续研究假设，不能据此认定为已验证方向优势。

---

# 聚乙烯主连（KQ.m@DCE.l）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1h`
- **性格标签**：`小时级反持续` · `低效率震荡` · `影线磨损明显` · `量增伴随波动` · `静态亮眼滚动失效`
- **一句话总结**：聚乙烯的小时线均值回归特征比日线更明确，但两周期开发期滚动策略均为D_No_Edge；目前仅宜模拟跟踪小时线VWAP_Revert多头及复核偏空回归候选，不宜依据静态排名直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线16579根，均为Standard_Holdout，has_quality_alert均为false，开发期及Holdout质量标记均为Clean；Valid_OOS_Weak反映收益证据弱，并非数据质量异常。日线均成交量319601.66、均持仓量315111.56，小时线分别为50622.71和326936.66；开发期均成交量分别为297878.69和47978.69，历史平均成交较活跃。日线零成交比例0.0，小时线0.0001，未触发质量红线；但平均成交量不能替代盘口深度与实际滑点检验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4311，vr_5为0.9352、vr_20为0.8951，但对应p值0.3001和0.4337，不能确认显著反持续；er_20_mean仅0.2273，runs_z为-0.8786、p值0.3796，更接近低效率震荡而非稳定趋势。小时线hurst_dfa为0.4547，vr_5为0.9341、p值0.0097，vr_20为0.8641、p值0.0198，runs_z为2.6077、p值0.0091，支持收益反持续与方向交替；er_20_mean为0.2428，同样缺乏高效率单边运动。两周期hurst_rs分别为0.5595和0.5351，与DFA方向并不完全一致，不能仅凭单一Hurst认定趋势。策略库类别不等于实际行为：趋势类、突破类的_Rev候选多数标为mr_like；日线KDJ_Rev为mr_like，而ADTM_Rev仍为trend_like，不能将所有反做版本统一解释为回归。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2127和0.2131，overnight_var_ratio分别为0.2015和0.2583，跳空风险不可忽略，但并非全部波动的主导来源。小时线存在夜盘，night_cc_var_share为0.1967，night_open_gap_share为0.2755，须区分夜盘收盘到收盘方差份额与夜盘开盘跳空份额。两周期wick_ratio_med分别为0.5522和0.5556，结合较低ER，提示追价突破容易受到影线与反复穿越磨损。两周期arch_lm5_p均为0.0，提示波动聚集；小时线收益偏度-0.9041、缩尾峰度2.3397，还需防范回归持仓遭遇向下尾部冲击。
- **量仓博弈与投机度**：日线spec_ratio_med为0.9475，小时线为0.127，周期口径不同，不宜据此直接推断日内投机强度显著下降。日线corr_ret_doi为-0.0472、corr_doi_next_ret为-0.007，小时线分别为-0.0369和0.0029，量仓变化对收益方向的线性指示均很弱，不支持将增仓简单视为趋势信号。corr_vol_absret日线为0.3405、小时线为0.4763，成交量与波动幅度的关联强于持仓与方向的关联，量能更适合作为波动或执行过滤条件，而非单独预测涨跌。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=25` ｜ `mean_reversion=30` ｜ `breakout=24` ｜ `volume_combo=35`
- **优先大类**：volume_combo, mean_reversion ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前无可推荐直接实盘的日线策略。开发期3折WF选择ATRBandGrid@ShortOnly，OOS Sharpe为-0.0025、Calmar为-0.0013，29笔交易，HAC p值0.996；截至2026-10-29的394根Holdout中，同策略Sharpe为-0.1707、Calmar为-0.0986，仅15笔，开发期及Holdout盈亏平衡单边费率均为0.0 bps，未形成可交易优势。若继续研究，优先复核量价共振类SAR_EMA120_Rev@LS，静态候选Sharpe为0.874、Calmar为0.723、44笔、be_bps为59.52；均值回归类可对照KDJ_Rev@LS，静态Sharpe为0.669、168笔、be_bps为12.01。这些是静态候选证据，并非已获独立Holdout确认，评分仅表示相对研究适配度。
- **应避开类型**：暂缓ATRBandGrid@ShortOnly及未经验证的日线单手区间网格实盘：滚动开发期近零、Holdout继续为负，不应因胜率分别为0.5517和0.5333而忽略盈亏结构。避免把DKX_Rev、AROON_Rev或反向突破候选解释为正向趋势有效。ATR_Breakout_Rev@LS虽静态Sharpe为0.723、be_bps为272.84，但只有8笔交易，不能据此判定稳健抗摩擦。单边空头不因未跑赢Buy&Hold而被否定；本周期暂缓的依据是策略自身跨样本缺乏正收益优势。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=53` ｜ `breakout=40` ｜ `volume_combo=47`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`LongOnly`
- **大致推荐策略**：仅建议优先模拟跟踪最新折VWAP_Revert@LongOnly，正向指策略原生均值回归逻辑，不代表追涨。该策略在2487根Holdout中Sharpe为0.3228、Calmar为0.2835、38笔交易、胜率0.6053、盈亏平衡单边费率9.7238 bps，具有有限的后续观察价值。但开发期滚动序列OOS Sharpe为-0.4657、日聚合Sharpe为-0.497、Calmar为-0.1597，267笔交易，不能把最新折的正Holdout当作整套流程已被验证，也不能把滚动序列亏损全部归因于该单一策略。第二研究方向为BOLL_RSI@ShortOnly及VWAP_Revert@ShortOnly，静态Sharpe分别为1.172和0.932，Calmar分别为1.109和0.875，be_bps分别为39.5和24.25；偏空结构可以独立成立，但两者均未提供对应独立Holdout结果，尚不能替代当前模拟主线。
- **应避开类型**：避免直接部署开发期主策略OBV_Rev@LongOnly或照搬静态第一名BOLL_RSI@ShortOnly。主策略与最新折VWAP_Revert@LongOnly不一致，is_consistent_last_eq_mode为false；Holdout众数模式Sharpe仅0.1908、be_bps仅1.8996，不能与最新折9.7238 bps的结果混用。SAR_Rev@ShortOnly静态be_bps为5.63，仅适合低手续费/极低滑点账户；BollingerGrid@LS静态be_bps为6.19，也需严格做摩擦压力测试。趋势类TRIX_Rev、突破类Turtle_Rev的候选实际均为mr_like，不应据其排名推广正向追趋势或追突破。

## 三、行动建议与风险提示
- **实盘台账建议**：台账维持“待回测”，暂不提拔为待实盘；P3针对当前实盘推进优先级，并非数据质量避雷。优先模拟跟踪小时线VWAP_Revert@LongOnly，分别记录其与OBV_Rev@LongOnly众数模式的真实费用、滑点及收益表现；BOLL_RSI@ShortOnly、VWAP_Revert@ShortOnly列为独立后续验证候选。既有Holdout已经揭示，不宜反复挑选其最优结果再视作盲测，应以锁定规则后的新增样本检验能否持续。日线ATRBandGrid@ShortOnly退出优先研究队列，反向共振与回归候选仅保留研究观察。小时线是相对更值得跟踪的周期，不代表已达到实盘门槛。
- **风险提示**：两周期均为D_No_Edge：日线WF OOS Sharpe为-0.0025、HAC p值0.996，小时线为-0.4657、HAC p值0.361，尚无充分的开发期滚动优势证据。
- **风险提示**：日线ATRBandGrid@ShortOnly的Holdout Sharpe为-0.1707，众数模式为-0.3199；开发期与最新策略Holdout的be_bps均为0.0。若仍试验，仅适合低手续费/极低滑点账户，但低成本本身也不能修复未证实的收益优势。
- **风险提示**：小时线开发期滚动组合be_bps为0.0，3 bps下净损益为-2887.08；Holdout众数模式be_bps为1.8996，仅适合低手续费/极低滑点账户。最新折9.7238 bps不能外推为整个滚动流程的成本承受力。
- **风险提示**：小时线最新折Holdout Sharpe为0.3228，但仅38笔交易，且开发期滚动流程长期表现为负，存在阶段偶然性、策略切换和选择偏差风险，不能据此确认稳定可复制。
- **风险提示**：日线SAR_EMA120_Rev@LS静态Sharpe为0.874、小时线BOLL_RSI@ShortOnly为1.172，但均未提供各自独立Holdout成绩；静态筛选与实际WF表现差距明显，直接推广存在过拟合风险。
- **风险提示**：日线ATR_Breakout_Rev@LS仅8笔静态交易，较高Sharpe及272.84 bps盈亏平衡费率可能由少数交易主导，不能作为容量或稳健性的充分证据。
- **风险提示**：小时线vr_5和vr_20显著低于1支持回归倾向，但overnight_var_ratio为0.2583、night_open_gap_share为0.2755，回归和网格仍可能在跳空及波动聚集中承受尾部损失。
- **风险提示**：Holdout买入持有Sharpe日线为0.4813、小时线为0.6528，仅作为同期背景；不能据此否定偏空或低敞口策略，是否推进仍应依据各策略自身跨样本收益、回撤与成本稳定性。

---

# 胶板主连（KQ.m@DCE.bb）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`零成交与零收益占比高` · `高波动厚尾与跳跃` · `小时线短时方向效率高于日线` · `开发期空头候选占优` · `严重质量告警暂不交易`
- **一句话总结**：胶板两周期均存在严重测试质量告警并被Walk-Forward选择为空仓，虽然开发期空头趋势与反做均值回归策略出现较高Sharpe，但缺乏有效Holdout确认，当前应P3暂缓。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量17.37、平均收盘持仓量21.79，但零成交量占比0.665、零收益占比0.5943；小时线平均成交量仅3.47、平均收盘持仓量21.93，零成交量占比0.8108、零收益占比0.8086。两周期均标记test_validity=Test_Quality_Alert且test_dq_alert=Severe，说明名义持仓存在但有效连续成交性较差，策略交易性与回测可靠性均不足。
- **趋势持续性 vs 均值回归**：日线Hurst_RS=0.5075接近0.5、Hurst_DFA=0.3851，VR_5=0.9098（p=0.2229）、VR_20=0.7027（p=0.0459），ER_10_mean=0.4512降至ER_20_mean=0.3369，结合runs_z=3.4176（p=0.0006）和dev20_adf_p=0.0，表现为低效率、反持续和均值回归或频繁切换特征，稳定趋势证据较弱。小时线Hurst_RS=0.514、Hurst_DFA=0.4187，VR_5=0.8626（p=0.0）、VR_20=0.8354（p=0.0134），ER_10_mean=0.5787降至ER_20_mean=0.4672，runs_z=9.7966（p=0.0）；小时线短期方向效率高于日线，但VR仍低于1且runs_z显著，更多体现短时方向线索与高频反转并存，而非稳定单边趋势。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann=0.6051、vol_intraday_ann=0.2549、vol_gap_ann=0.5550，overnight_var_ratio=0.8259，wick_ratio_med=0.4189，tail_kurt_winsor=7.5618且jump_flag_count=378，缺口和跳跃波动贡献较高；日线输入未提供night_open_gap_share。小时线vol_yz_ann=0.6099、vol_intraday_ann=0.3140、vol_gap_ann=0.5553、overnight_var_ratio=0.7577，wick_ratio_med=0.2474，tail_kurt_winsor=16.4472且jump_flag_count=382，尾部风险更突出；同时has_night_session=false、night_cc_var_share=0.0、night_open_gap_share=0.0，不能按夜盘策略逻辑进行解释。
- **量仓博弈与投机度**：日线spec_ratio_med=0.1111，corr_ret_doi=-0.0869，corr_doi_next_ret=-0.0085，corr_vol_absret=0.1798；小时线spec_ratio_med=0.0，corr_ret_doi=-0.1175，corr_doi_next_ret=0.0078，corr_vol_absret=0.2163。量仓变化与当期收益呈弱负相关，但OI变化对下一期收益的相关性接近零，说明持仓变化缺乏明确的方向预测力；成交量与绝对收益存在弱正相关，更像波动放大而非方向确认。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert（Severe）`）
- **四大类适配分 (0-100)**：`trend=10` ｜ `mean_reversion=12` ｜ `breakout=7` ｜ `volume_combo=3`
- **优先大类**：均值回归, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不作实盘推荐；若完成数据质量修复并重新回测，可优先复核开发期空头候选RSI@ShortOnly（SR=1.141、Calmar=2.853、be_bps=303.1）和ADTM@ShortOnly（SR=1.088、Calmar=1.819、be_bps=202.32），同时保留MA_Cross@ShortOnly（SR=0.933、Calmar=1.042）作为趋势类对照。上述结果均仅为开发期线索，因为primary_strategy_full=Cash_NoStrategy、non_cash_fold_ratio=0.0、oos_n_trades=0且holdout_to_2026-10-29为null；当前dev_be_bps=0.0来自空仓策略而非抗摩擦证据，若后续有效候选的盈亏平衡费率低于6bps，则仅适合低手续费/极低滑点账户。
- **应避开类型**：应避开将开发期高分策略直接部署，尤其是RSI@ShortOnly和ADTM@ShortOnly；输入将RSI标记为trend_like、ADTM标记为mr_like，不能仅按指标名称将RSI视为经典均值回归。趋势、突破及量价组合策略也不应因开发期Sharpe为正而提拔，原因是质量告警为Severe、Walk-Forward最终选择空仓且没有独立Holdout确认。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert（Severe）`）
- **四大类适配分 (0-100)**：`trend=14` ｜ `mean_reversion=11` ｜ `breakout=7` ｜ `volume_combo=3`
- **优先大类**：趋势跟踪, 均值回归 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不作实盘推荐；若完成数据质量修复并重新回测，可优先复核趋势类DMI@ShortOnly（SR=1.379、Calmar=1.835、be_bps=122.55）和DMI@LS（SR=1.267、Calmar=1.148、be_bps=98.45），并将KDJ_Rev@ShortOnly（mr_like，SR=0.966、Calmar=0.971、be_bps=75.26）作为均值回归对照。以上均为开发期结果，因primary_strategy_full=Cash_NoStrategy、non_cash_fold_ratio=0.0、oos_n_trades=0且holdout_to_2026-10-29为null，不能直接提拔；当前dev_be_bps=0.0来自空仓策略而非抗摩擦证据，若后续有效候选的盈亏平衡费率低于6bps，则仅适合低手续费/极低滑点账户。
- **应避开类型**：应避开将DMI@ShortOnly、DMI@LS或KDJ_Rev直接实盘化；虽然小时线趋势类进入top20的数量为10且DMI开发期Sharpe较高，但测试质量为Severe且没有Holdout确认。KDJ_Rev虽标记为mr_like，CCI_Rev却标记为trend_like，反做版本也必须以输入中的behavior_type和复测结果判断，不能按名称默认归类。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，不应提拔任何指标进入实盘。两周期均出现Test_Quality_Alert且test_dq_alert=Severe，Walk-Forward非现金折占比均为0，建议先核验停盘、零成交及小时线有效成交问题，重新完成数据清洗、Walk-Forward与独立Holdout检验；在此之前仅模拟跟踪，待复测后再决定指标提拔或淘汰。
- **风险提示**：日线与小时线均为test_validity=Test_Quality_Alert、test_dq_alert=Severe；两周期primary_strategy_full均为Cash_NoStrategy、oos_n_trades均为0、oos_sharpe均为0.0，不能将空仓输出或0.0 Sharpe视为策略盈利能力。
- **风险提示**：两周期holdout_to_2026-10-29均为null，开发期的日线RSI@ShortOnly（SR=1.141）和小时线DMI@ShortOnly（SR=1.379）均缺乏独立Holdout确认，存在开发样本过拟合或质量异常导致的虚高风险。
- **风险提示**：日线zero_vol_ratio=0.665、zero_ret_ratio=0.5943，小时线zero_vol_ratio=0.8108、zero_ret_ratio=0.8086；开发期平均成交量分别为6.48和1.29，小时线尤其存在有效成交不足与交易成本失真的风险。
- **风险提示**：两周期primary的dev_be_bps均为0.0，但这是Cash_NoStrategy无交易的结果，不代表策略具备抗摩擦能力；若后续有效候选的be_bps低于6bps，则仅适合低手续费/极低滑点账户。
- **风险提示**：日线vol_yz_ann=0.6051、tail_kurt_winsor=7.5618、jump_flag_count=378，小时线vol_yz_ann=0.6099、tail_kurt_winsor=16.4472、jump_flag_count=382，尾部与跳跃风险较高，低成交环境下滑点和价格跳变可能显著放大回撤。
- **风险提示**：category_breakdown中的buy_and_hold_oos表现为日线Sharpe=-0.395、Calmar=-0.195、total_pnl=-156.15，小时线Sharpe=-0.417、Calmar=-0.171、total_pnl=-181.55；基准偏弱只能说明持有风险较高，不能反向证明开发期候选策略有效。

---

# 胶版纸主连（KQ.m@SHFE.op）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`空头结构占优` · `日线低效率均值回归` · `小时线反转与序列结构并存` · `夜盘开盘跳空主导` · `小时策略低费率敏感`
- **一句话总结**：胶版纸整体呈收益偏空、日线与小时线均偏反转但存在序列结构的性格，开发期最突出的是反向空头策略，不过两周期均仅有一折探索样本，暂宜实盘观察与模拟跟踪而非直接扩仓。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为4039.05、平均收盘持仓量为11536.75，零成交占比0.0%；小时线平均成交量为583.13、平均收盘持仓量为11591.13，零成交占比0.0011%。两周期has_quality_alert均为false且test_validity为Valid_OOS_Positive，数据质量未触发停盘或零成交警报；但小时线零收益占比为0.1221，说明部分小时K线价格变化有限，流动性判断仍需结合成交成本，不能仅凭持仓量视为流动性充裕。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.3873、vr_5为0.9629、vr_20为0.4944、er_20_mean为0.1945，runs_z为-0.0505且runs_p为0.9597，显示长期方向效率偏低、20期收益具有反转倾向，未形成稳定趋势；hurst_rs为0.5676与dev20_adf_p为0.0003说明价格序列仍存在结构性特征，但不足以单独支持趋势跟随。小时线hurst_dfa为0.4827、vr_5为0.8671、vr_20为0.8656、er_20_mean为0.2424，结合acf_1为-0.0832偏向短周期反转；runs_z为4.1135且runs_p为0.0，说明收益符号排列显著偏离随机，属于反转特征与序列结构并存的混合状态。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1346、vol_gap_ann为0.0419、overnight_var_ratio为0.0949、wick_ratio_med为0.5591且jump_flag_count为0，波动水平中等，隔夜方差占比不高但日内影线比例不可忽略。小时线vol_yz_ann为0.1443、vol_gap_ann为0.0429、overnight_var_ratio为0.0962、wick_ratio_med为0.5179，同样没有jump_flag；但夜盘收益方差占比night_cc_var_share为0.3038，night_open_gap_share为0.9121，夜盘开盘跳空在夜盘波动中占据主要贡献，小时策略需特别防范开盘滑点与跳空反转风险。
- **量仓博弈与投机度**：日线spec_ratio_med为0.3181，小时线为0.0392，日线投机度指标明显高于小时线。corr_ret_doi分别为0.0951和0.0604，收益与持仓变化仅弱正相关；corr_doi_next_ret分别为-0.0335和-0.021，持仓变化对下一期收益的方向性预测很弱且略偏负。corr_vol_absret日线为0.1726、小时线为0.3233，小时成交量与绝对收益的联动更强，量能更多体现波动放大而非明确方向确认。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert / Valid_OOS_Positive（1折开发期样本，无独立Holdout）`）
- **四大类适配分 (0-100)**：`trend=78` ｜ `mean_reversion=70` ｜ `breakout=53` ｜ `volume_combo=74`
- **优先大类**：trend, volume_combo ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：日线开发期WF主策略为HULLMA_Rev@ShortOnly，OOS Sharpe为1.5594、Calmar为2.8723，但仅3笔交易、win rate为1.0、HAC p值为0.4406，证据强度有限。静态候选中优先模拟跟踪趋势类库中的BBI_Rev@ShortOnly（Sharpe 4.213、Calmar 15.641、7笔交易、be_bps 49.44）以及量价类OBV_Rev@ShortOnly（Sharpe 3.116、Calmar 7.154、9笔交易、be_bps 38.21）；KDJ_Rev@ShortOnly和RSI_Rev@ShortOnly可作为均值回归补充，但不宜直接替代现有实盘策略，方向以ShortOnly为主。
- **应避开类型**：避免将BBI_Rev@ShortOnly、HULLMA_Rev@ShortOnly等高Sharpe结果直接视为稳健结论，因日线只有1个fold且交易次数为3至9笔、尚无独立Holdout；同时不优先采用突破类和全向LS策略，OutsideBar_Rev@LS虽Sharpe为2.611但仅3笔交易且be_bps为142.35，统计稳定性和执行效率均不足。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert / Valid_OOS_Positive（1折开发期样本，无独立Holdout）`）
- **四大类适配分 (0-100)**：`trend=67` ｜ `mean_reversion=78` ｜ `breakout=76` ｜ `volume_combo=64`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：小时线WF主策略为DMA@ShortOnly，OOS Sharpe为0.5628、日化Sharpe为0.6322、Calmar为0.9431、16笔交易、win rate为0.4375，表现为正但强度一般。静态候选更集中于反向空头：HCL_Rev@ShortOnly的Sharpe为4.415、Calmar为13.499、19笔交易，BBI_Rev@ShortOnly的Sharpe为4.030、Calmar为10.065、61笔交易，RSI_Rev@ShortOnly的Sharpe为3.136、Calmar为10.867、63笔交易；建议先对上述均值回归/突破类反向空头组合进行模拟跟踪。WF主策略dev_be_bps为5.03，低于6bps，仅适合低手续费或极低滑点账户；BBI_Rev@LS的be_bps为5.07、ADTM_Rev@ShortOnly为5.9，也应采用同样的成本约束。
- **应避开类型**：避免把DMA@ShortOnly的正OOS结果直接当作强趋势信号，其Sharpe仅0.5628且HAC p值为0.7268；避免在一般手续费和滑点条件下直接使用be_bps低于6bps的小时策略。现有台账中的TRIX空头缺少输入提供的独立Holdout或单独实盘绩效，不宜仅凭开发期类别表现直接扩仓或淘汰。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为已实盘，日线已有反MACD多空、反HULLMA多空、反BBI多头和反TRIX多头，小时已有TRIX空头。两周期均为ShortHistory_Exploratory，仅有开发期探索样本，尚缺独立 Holdout 检验；因此不建议立即大幅替换或扩仓。日线可优先将HULLMA_Rev@ShortOnly、BBI_Rev@ShortOnly和OBV_Rev@ShortOnly列入模拟跟踪，小时可将HCL_Rev@ShortOnly、BBI_Rev@ShortOnly和RSI_Rev@ShortOnly与现有TRIX空头并行回测，待更长样本或独立Holdout后再决定扩指标、替换或淘汰。
- **风险提示**：两周期data_tier均为ShortHistory_Exploratory，n_folds均为1，holdout_to_2026-10-29均为空，evidence_grade均为U_Short_or_Alert；所有高Sharpe结果都存在明显样本不足和过拟合风险。
- **风险提示**：日线WF主策略仅有3笔交易，oos_sharpe为1.5594但oos_hac_pval为0.4406；小时WF主策略有16笔交易，oos_sharpe为0.5628且oos_hac_pval为0.7268，正收益结果尚未获得统计显著性支持。
- **风险提示**：小时线dev_be_bps为5.03，低于6bps，意味着仅适合低手续费/极低滑点账户；BBI_Rev@LS的be_bps为5.07、ADTM_Rev@ShortOnly为5.9，同样对手续费和滑点高度敏感。
- **风险提示**：日线ret_mean_ann为-0.1456、小时线为-0.1323，且Buy-and-Hold的日线Sharpe为-2.221、total_pnl为-282，小时Sharpe为-2.027、total_pnl为-300；这支持ShortOnly作为候选方向，但不代表所有反向空头策略均已验证有效。
- **风险提示**：小时线zero_ret_ratio为0.1221，night_open_gap_share为0.9121、night_cc_var_share为0.3038，且corr_vol_absret为0.3233；夜盘开盘跳空和成交量放大可能显著影响成交价格、反转信号和实际滑点。
- **风险提示**：静态候选中的高收益结果多为反向空头且交易次数有限，例如日线BBI_Rev@ShortOnly仅7笔、OutsideBar_Rev@LS仅3笔；在缺少Holdout的情况下，不应把开发期Sharpe和Calmar直接等同于可复制的实盘收益。

---

# 花生仁主连（KQ.m@CZCE.PK）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`低持续性震荡` · `小时级回归占优` · `空头回归更稳` · `无夜盘但隔夜跳空显著` · `高影线易假突破`
- **一句话总结**：花生仁主连缺乏稳定的趋势持续性，小时线正向BOLL空头回归在开发期与Holdout中保持正收益证据，优先于日线反向指标扩容；日线静态高分尚未转化为可靠盲测表现。

## 一、微观统计画像归因
- **流动性与数据质量**：日线1389根、小时线6943根，均为Standard_Holdout，开发期与Holdout数据均标记Clean，has_quality_alert均为false，零成交比例均为0。日线均成交量86205.93、平均收盘持仓120307.4；小时线均成交量17246.15、平均收盘持仓121532.73，具备开展策略验证的成交与持仓基础。开发期均成交量分别为84325.61和16895.18，但这些均值不能替代实盘盘口深度及容量测试。
- **趋势持续性 vs 均值回归**：日线与小时线hurst_dfa分别为0.4966、0.4967，均接近随机游走；日线VR_5/VR_20为0.9705/0.944，小时线为0.9955/0.9639，对应检验p值均未显示显著偏离1，不能仅据VR断言存在强均值回归。日线ER_20均值0.2322、小时线0.2637，路径效率偏低。日线runs_z为1.8912、p=0.0586，小时线为3.252、p=0.0011，小时线收益符号交替更显著。两周期dev20_adf_p均为0.0，结合静态候选多为mr_like及小时BOLL的独立验证，支持围绕价格偏离做回归，而非追逐持续单边趋势。日线年化收益均值为-0.0527，小时线为-0.0488，空头适配具有样本背景，但不能据此推定未来必然下跌。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.1823、0.1836，overnight_var_ratio分别为0.329、0.3359，隔夜缺口是不可忽视的波动来源。小时线明确无夜盘，night_cc_var_share与night_open_gap_share均为0，因此不能将隔夜风险解释为夜盘交易主导。两周期wick_ratio_med分别为0.5781、0.6，影线较多，追价突破容易遭遇回撤；小时线ret_skew为4.3691、tail_kurt_winsor为3.015，提示空头回归仍需防范向上跳变。日线与小时线均有10次jump_flag，不能将两周期计数简单相加。
- **量仓博弈与投机度**：日线spec_ratio_med为0.6486，小时线为0.1052，存在周期聚合差异，不宜直接解释为参与者结构变化。日线corr_ret_doi/corr_doi_next_ret为0.0606/-0.0355，小时线为0.1011/-0.0132，增仓对后续收益的线性指示均弱，不能据量仓关系建立强方向判断。corr_vol_absret日线为0.2896、小时线为0.4213，小时级成交放大与价格振幅的联系更明显，量能更适合辅助波动识别和入场过滤，而不是单独预测涨跌。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps；数据Clean，但Holdout未确认开发期优势`）
- **四大类适配分 (0-100)**：`trend=49` ｜ `mean_reversion=61` ｜ `breakout=42` ｜ `volume_combo=35`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前以观察和独立验证为主，不把日线作为新增实盘首选。WF主策略DMI@ShortOnly，最新折为OBV_Rev@ShortOnly；开发期组合OOS Sharpe为0.3583、Calmar为0.4652，26笔交易，HAC p值0.6217，证据偏弱。Holdout最新策略Sharpe为-0.0342、Calmar为-0.0357，仅10笔交易，模式口径Sharpe为-0.7423，且最新策略与模式不一致。后续可优先验证正向单手BollingerGrid@ShortOnly及HULLMA_Rev、MA_Cross_Rev：其静态Sharpe分别为2.402、2.341、2.245，但均不能视作已获相同策略的独立Holdout确认。trend类别的相对适配主要来自反做后的mr_like行为，不代表正向趋势跟踪占优；该周期类别评分仅表示后续研究优先级。
- **应避开类型**：避免把OBV_Rev@ShortOnly继续列为日线首选：静态Sharpe为1.578，但最新策略Holdout Sharpe为-0.0342、盈亏平衡单边费率为0 bps，存在样本内优势衰减及过拟合风险。模式口径Holdout Sharpe为-0.7423，也不支持直接追随开发期主策略扩仓。避免仅凭静态高Sharpe推广正向趋势或正向突破；突破类入榜案例OutsideBar_Rev、HCL_Rev实际为mr_like。BollingerGrid@ShortOnly的15笔交易、100%胜率及SAR_EMA120_Rev@ShortOnly的12笔交易、100%胜率均不足以证明稳定性。现有反BBI多空、反超级趋势多头未提供各自独立回测与Holdout结果，不能据类别相似性确认有效或判定失效。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps；数据Clean，开发期与Holdout同策略同方向保持为正`）
- **四大类适配分 (0-100)**：`trend=57` ｜ `mean_reversion=84` ｜ `breakout=43` ｜ `volume_combo=71`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先小规模验证BOLL@ShortOnly，沿用最新折参数(20,2.0)(def)，其正向定义下的实际行为为mr_like。WF主策略与最新折一致，开发期OOS Sharpe为1.0197、按日Sharpe为1.0248、Calmar为1.8356，49笔交易，胜率0.6327；开发期盈亏平衡单边费率16.35 bps、3 bps净收益1113.78。Holdout策略与模式一致，Sharpe为0.8626、Calmar为1.0489，12笔交易、胜率0.75，盈亏平衡单边费率17.304 bps，具备跨阶段一致性及一定摩擦余量。第二梯队可研究BOLL_RSI@LS或ShortOnly，静态Sharpe分别为2.538、2.214，但尚无这些候选的独立Holdout结果，不应压过已验证的BOLL空头回归。
- **应避开类型**：避免将静态最优BOLL_RSI@LS直接替换已验证BOLL@ShortOnly，也避免把BOLL@LS、VWAP_Revert@LS的静态Sharpe 2.321、2.14当作独立盲测结论。趋势类7个Top20席位不等于趋势性强，代表候选GUPPYMA_Rev实际为mr_like；DMA@LS虽为trend_like且静态Sharpe为1.551，但未提供对应Holdout。突破类仅2个Top20席位，且代表候选均为Turtle_Rev，不支持优先开展正向追突破。不得将未列示的KDJ、DPO、RSI经典交叉版一概视作均值回归，应按具体版本与behavior另行验证。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账已实盘，记录为日线反BBI多空、反超级趋势多头。建议先逐项核对这两项实际策略的成交、费用与独立样本表现，未获验证前不新增日线指标或扩仓，也不因缺少对应产物而直接认定其失效。新增研究与小规模实盘验证优先转向小时BOLL@ShortOnly，先做真实费率及滑点压力测试，再与现有组合并行小规模跟踪；BOLL_RSI仅列为模拟候选。日线BollingerGrid及反向均线策略保留研究资格，须补做独立前瞻检验后再考虑替换台账策略。
- **风险提示**：开发期两周期均仅2折WF。日线OOS HAC p值0.6217，小时线0.1293，均未达到常用5%显著性水平；B_Survive_3bps不能解释为高置信度稳定盈利。
- **风险提示**：小时线Holdout虽有1041根K线，但BOLL@ShortOnly仅12笔交易；Sharpe 0.8626、胜率0.75仍有较大估计不确定性，应控制试运行规模，继续积累独立交易样本。
- **风险提示**：日线最新策略Holdout Sharpe为-0.0342，模式口径为-0.7423，均未延续开发期正收益证据，存在选择偏差、过拟合或市场状态变化风险；不能用静态候选Sharpe超过2来覆盖该问题。
- **风险提示**：日线开发期盈亏平衡单边费率为12.13 bps，但Holdout最新策略与模式均为0 bps：仅适合低手续费/极低滑点账户，且即便如此也不能据此认定可盈利，当前不宜新增部署。小时线开发期16.35 bps、Holdout 17.304 bps相对更稳，但仍需以实际成交核验成本。
- **风险提示**：日线与小时线隔夜方差占比分别为0.329、0.3359，且小时线没有夜盘；空头策略无法依靠夜盘连续交易消除跳空暴露，小时收益偏度4.3691尤其提示向上跳变风险。
- **风险提示**：静态候选与WF组合的样本、筛选及策略口径不同，不能将日线OBV_Rev@ShortOnly静态盈亏平衡29.88 bps或小时BOLL@ShortOnly静态42.1 bps替代相应WF及Holdout成本指标。
- **风险提示**：ShortOnly是可独立成立的方向约束，不应因其单边属性而否定；但两周期历史收益均值为负，仍需检验空头优势对行情方向的依赖，避免把样本期下行结构误认为永久规律。

---

# 苯乙烯主连（KQ.m@DCE.eb）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线弱持续性、反转候选突出` · `小时线趋势与突破候选占优` · `夜盘开盘跳空影响明显` · `波动聚集且量价相关` · `开发期与盲测表现分化`
- **一句话总结**：苯乙烯日线开发候选偏反转但主策略与盲测均弱，小时线开发候选偏趋势和突破却在盲测中明显走弱，当前不宜直接提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量303194.08、均收盘持仓量177768.47；小时线均成交量44125.27、均收盘持仓量181924.26。两个周期均无质量告警，日线零成交占比0.0%，小时线为0.0002%，数据质量整体干净；小时线零收益占比1.56%，高于日线的0.41%。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.5341，vr_5为1.0525、vr_20为1.2095，er_20_mean为0.2406，runs_z为0.1064；小时线对应为0.5187、0.9431、0.9949、0.2538、0.2601。两周期持续性指标仅略高于0.5，VR未显示显著持续或反转证据；小时线短周期VR略低于1，整体更接近弱趋势与区间混合，而非稳定单边或强均值回归。日线静态候选中MACD_Rev、DMA_Rev表现较突出，须结合其mr_like行为理解为反转型信号，不能仅按策略名称归为趋势证据。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3135，overnight_var_ratio为0.2301，vol_gap_ann为0.1446，wick_ratio_med为0.5565；小时线分别为0.3181、0.3286、0.1786、0.5641。小时线夜盘方差占比为0.3499、night_open_gap_share为0.4079，说明夜盘及开盘跳空对小时级风险管理较重要；两周期上影线与下影线占比中位数均较高，且arch_lm5_p均为0.0，提示波动聚集。日线jump_flag_count为45，小时线为80。
- **量仓博弈与投机度**：日线spec_ratio_med为1.5138，corr_ret_doi为-0.0498，corr_doi_next_ret为-0.0394，corr_vol_absret为0.2067；小时线对应为0.1904、-0.0545、-0.007、0.3992。收益与持仓变化的同期及领先相关性均弱负，未显示持仓变化对后续收益有明显方向预测力；小时线成交量与绝对收益的相关性较日线更高，量能更可能伴随波动放大。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak，数据质量Clean`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=58` ｜ `breakout=34` ｜ `volume_combo=18`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪（仅反转变体候选） ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：仅保留小规模模拟验证：开发期静态候选中MACD_Rev@LS、DMA_Rev@LS的Sharpe分别为1.675、1.272，盈亏平衡单边费率分别为66.13、62.39 bps；但开发期Walk-Forward主策略BBI@LS的OOS Sharpe为-0.4694，Holdout对应末策略Sharpe为-0.3926、Calmar为-0.2644，方向与表现均未形成稳定验证。Holdout mode Sharpe为1.2173、盈亏平衡单边费率68.8302 bps，但不能据此替代主策略失败的证据。dev_be_bps与hold_last_be_bps均为0.0，按输入口径低于6 bps，若评估相关结果仅适合低手续费/极低滑点账户。
- **应避开类型**：避免将BBI@LS或MACD_Rev@LS直接作为实盘首选：Walk-Forward与Holdout主策略均为负，且holdout末策略与开发期主策略不一致；静态候选中的高Sharpe反转策略尚不能证明跨期稳健。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；Valid_OOS_Weak，数据质量Clean`）
- **四大类适配分 (0-100)**：`trend=61` ｜ `mean_reversion=38` ｜ `breakout=58` ｜ `volume_combo=18`
- **优先大类**：趋势跟踪, 突破与波动 ｜ **正反向**：`正向` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：趋势与突破类仅值得进入模拟筛选：静态候选DMA@LS、DKX@LS、Donchian_Filtered@LS的Sharpe分别为1.452、1.329、1.295，盈亏平衡单边费率为15.5、17.42、11.33 bps；但Walk-Forward主策略BOLL_RSI@LS的Sharpe仅0.1743，Holdout同一末策略Sharpe为-1.3768、Calmar为-0.8375，Holdout mode Sharpe也为-0.6083。开发期dev_be_bps为1.87，低于6 bps，相关表现仅适合低手续费/极低滑点账户，且Holdout末策略盈亏平衡单边费率为0.0。
- **应避开类型**：避免实盘使用BOLL_RSI@LS；其开发期与Holdout均未提供可靠正向证据，且Holdout末策略显著亏损。不要因静态候选中DMA、DKX或Donchian表现较好而直接提拔，须先独立复测并纳入夜盘开盘跳空风险。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待实盘，日线已记录ADX多头。建议暂不转入实盘，也不直接替换为开发期静态榜单策略；维持模拟跟踪，分别复核日线反转候选与小时线趋势/突破候选，并要求后续独立样本及成本压力测试通过后再提拔。现有Walk-Forward证据等级均为D_No_Edge，Holdout表现亦未支持直接实盘。
- **风险提示**：日线Walk-Forward主策略BBI@LS的OOS Sharpe为-0.4694、Calmar为-0.1874；Holdout末策略Sharpe为-0.3926、Calmar为-0.2644，开发与盲测均未验证稳定优势。
- **风险提示**：日线Holdout mode Sharpe为1.2173，但其与末策略表现差异明显；该结果不能消除主策略及Walk-Forward的负向证据。
- **风险提示**：小时线Holdout末策略Sharpe为-1.3768、年化收益率为-0.9913，Holdout mode Sharpe为-0.6083；同期Buy-and-Hold Sharpe为0.8217，说明该策略盲测阶段明显落后于持有基准。
- **风险提示**：小时线dev_be_bps为1.87，日线dev_be_bps及两个周期hold_last_be_bps均为0.0；盈亏平衡单边费率低于6 bps的结果仅适合低手续费/极低滑点账户。
- **风险提示**：小时线night_open_gap_share为0.4079、night_cc_var_share为0.3499，夜盘跳空及夜盘波动占比不可忽略；小时线corr_vol_absret为0.3992，需防范放量伴随波动放大的交易成本与回撤风险。

---

# 苹果主连（KQ.m@CZCE.CZCE.AP）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`日线弱趋势偏均值回归` · `短空结构占优` · `隔夜风险贡献显著` · `负偏度跳跃尾部` · `量价波动联动强于量仓方向`
- **一句话总结**：苹果日线开发期反转与均值回归候选较强但截至2026-10-29的Holdout明显失效，小时线正空头布林网格保持一致但收益边际很弱，仅适合作为低费率条件下的待回测候选。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2144根，均成交量175887.41、均收盘持仓量131777.62；小时线10718根，均成交量35184.06、均收盘持仓量131489.92。两个周期zero_vol_ratio均为0，has_quality_alert均为false，Holdout均为Clean，数据完整性良好。小时线单根均量明显低于日线，但持仓量接近，流动性需结合实际下单时段与滑点进一步复核。
- **趋势持续性 vs 均值回归**：日线hurst_rs=0.5804但hurst_dfa=0.5056，vr_5=0.9306、vr_20=0.9756，er_10_mean=0.3493、er_20_mean=0.2588，runs_z=3.2514且runs_p=0.0011；整体不是强持续趋势，短中期存在反转与路径交替特征。小时线hurst_rs=0.5531、hurst_dfa=0.4994，vr_5=1.0087、vr_20=0.9797，er_10_mean=0.3642、er_20_mean=0.2724，runs_z=4.2271且runs_p=0.0，短周期持续性接近随机，较长窗口仍偏向均值回归。两个周期的WF胜出策略也均标记为mr_like。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann=0.3169、vol_intraday_ann=0.2327、vol_gap_ann=0.2204，overnight_var_ratio=0.4728，jump_flag_count=36，ret_skew=-4.429，natr_14_med=0.0214、wick_ratio_med=0.5908，说明隔夜及跳跃风险贡献较高且左尾明显。日线未提供night_open_gap_share字段。小时线vol_yz_ann=0.3172、vol_intraday_ann=0.2239、vol_gap_ann=0.2204，natr_14_med=0.0084、wick_ratio_med=0.6，同样存在明显负尾与毛刺；该周期has_night_session=false，night_cc_var_share=0.0、night_open_gap_share=0.0，不能将小时线波动归因于夜盘。
- **量仓博弈与投机度**：日线spec_ratio_med=1.1042，corr_ret_doi=-0.0553、corr_doi_next_ret=0.0226，量仓变化对当期及下一期方向收益的线性解释力较弱；corr_vol_absret=0.2592，成交量与绝对收益存在一定联动。小时线spec_ratio_med=0.186，corr_ret_doi=-0.0066、corr_doi_next_ret=-0.0061，量仓方向关系更接近零；但corr_vol_absret=0.3649，高于日线，表明小时成交量更能反映波动强弱而非方向预测。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=62` ｜ `mean_reversion=76` ｜ `breakout=55` ｜ `volume_combo=25`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期WF显示BBI_Rev@LS为primary_strategy_full，oos_sharpe=0.8254、oos_calmar=0.7197、oos_n_trades=75，静态候选中TRIX_Rev@LS的Sharpe=1.576、BollingerGrid@ShortOnly的Sharpe=1.514且均为mr_like，说明反转型趋势指标与均值回归网格更匹配。但最新折为ZScore_Fixed3@ShortOnly，Holdout中hold_last_sharpe=-0.5297、hold_last_calmar=-0.3653、hold_last_ann_ret_pct=-0.0685、hold_last_max_dd_pct=0.1874，且is_consistent_last_eq_mode=false，因此当前不应直接提拔；仅建议将BBI_Rev@LS、BollingerGrid@ShortOnly及PercentStepGrid@LS作为重新回测和稳健性复核候选。
- **应避开类型**：避免直接实盘采用ZScore_Fixed3@ShortOnly及开发期高Sharpe反转候选；最新折策略Holdout已转负，存在明显过拟合或状态失配风险。volume_combo开发期top20数量为0，不宜作为日线优先方向。日线hold_last_be_bps=0.0低于6bps，若将该数值作为摩擦门槛解读，则仅适合低手续费/极低滑点账户，但由于Holdout实际亏损，不能将其视为抗摩擦优势。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=62` ｜ `mean_reversion=80` ｜ `breakout=54` ｜ `volume_combo=58`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先复核BollingerGrid@ShortOnly，开发期primary_strategy_full与latest_fold_strategy_full一致，oos_sharpe=0.555、oos_calmar=0.3892、oos_n_trades=106、oos_win_rate=0.7642，且Holdout is_consistent_last_eq_mode=true。Holdout仍仅为hold_last_sharpe=0.0634、hold_last_calmar=0.0532、hold_last_ann_ret_pct=0.0133、hold_last_max_dd_pct=0.25、hold_last_trades=39、hold_last_win_rate=0.5897，属于一致但非常微弱的正边际；可继续作为正向空头低频网格候选，不宜按开发期Sharpe直接放大仓位。Holdout相对Buy_and_Hold的sharpe为-0.7693，说明空头方向相对基准有一定防守价值，但绝对收益质量仍不足。
- **应避开类型**：避免将MA_Cross_Rev、HCL_Rev、SAR_EMA120_Rev或OBV_Rev等仅凭开发期排名的候选替代为首选，当前没有对应的独立Holdout优势证据；也不宜优先采用LS模式，因为稳定的WF与Holdout主线均为BollingerGrid@ShortOnly。hold_last_be_bps=1.3185低于6bps，实际只适合低手续费/极低滑点账户；若手续费和滑点上升，0.0634的Holdout Sharpe很容易被侵蚀。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，暂不进入实盘。建议将1h BollingerGrid@ShortOnly列为低费率条件下的重点回测与模拟跟踪候选，先复核交易成本、滑点、参数扰动和分段收益，再决定是否提拔；日线BBI_Rev@LS及均值回归网格虽有较好的开发期证据，但Holdout已失效，应暂缓提拔并进行参数稳健性重测，必要时淘汰当前最新折ZScore_Fixed3@ShortOnly。
- **风险提示**：日线开发期primary_strategy_full为BBI_Rev@LS，oos_sharpe=0.8254、oos_calmar=0.7197，但Holdout的dev_last_strategy为ZScore_Fixed3@ShortOnly，hold_last_sharpe=-0.5297、hold_last_calmar=-0.3653、hold_last_ann_ret_pct=-0.0685、hold_last_max_dd_pct=0.1874，且is_consistent_last_eq_mode=false，存在开发期过拟合和状态切换风险。
- **风险提示**：日线hold_mode_sharpe=-1.0412、hold_mode_calmar=-0.7038，Buy_and_Hold的hold_bh_sharpe=-0.7604、hold_bh_calmar=-0.3375；虽然不能仅因跑输Buy_and_Hold否定空头或反转策略，但当前日线策略自身也未在Holdout中形成有效绝对收益。
- **风险提示**：小时线dev oos_sharpe=0.555、oos_calmar=0.3892，而Holdout仅hold_last_sharpe=0.0634、hold_last_calmar=0.0532，且hold_last_max_dd_pct=0.25，说明策略方向和模式保持一致但收益衰减显著，不能按开发期表现配置较高风险预算。
- **风险提示**：小时线Holdout仅39笔交易、胜率0.5897，统计证据有限；holdout_bh_sharpe=-0.7693、holdout_bh_calmar=-0.3139，空头策略相对弱势基准的优势不能等同于强绝对收益。
- **风险提示**：日线ret_skew=-4.429、小时线ret_skew=-8.91，两个周期jump_flag_count均为36；同时日线overnight_var_ratio=0.4728、wick_ratio_med=0.5908，需防范负向跳跃、隔夜波动和毛刺造成的止损滑移。
- **风险提示**：小时线hold_last_be_bps=1.3185、日线hold_last_be_bps=0.0，均低于6bps；按盈亏平衡门槛口径仅适合低手续费/极低滑点账户，但日线该数值对应的是亏损Holdout，不能作为可交易性的正面证明。

---

# 菜油主连（KQ.m@CZCE.OI）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率震荡型` · `小时局部回归型` · `静态趋势候选占优` · `夜盘缺口敏感型` · `滚动选模稳定性不足`
- **一句话总结**：菜油流动性基础较好、小时线存在局部回归而静态趋势候选更突出，但双周期动态WF均为负、末折策略Holdout继续为负，主模式Holdout走强尚不足以证明稳定可交易，当前应暂缓实盘并优先模拟验证小时正向趋势策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线19047根，平均成交量分别为289680.2和39938.06，平均收盘持仓量分别为182246.96和181933.09；开发期平均成交量分别为290570.08和39479.44，具有一定流动性基础，但均值不能替代盘口深度与实际滑点检验。日线零成交占比0.0，小时线0.0004，两个周期has_quality_alert均为false，开发期及Holdout质量均为Clean。两周期均为Standard_Holdout，当前降级原因是交易优势证据不足，而非短历史或数据质量报警。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.475，vr_5为1.0162、p值0.7419，vr_20为1.0087、p值0.9367，runs_z为0.2013、p值0.8405，没有显著的单向持续或回归证据；er_20_mean仅0.2303，路径效率偏低。小时线hurst_dfa为0.5，vr_5为0.9614、p值0.0495，提示短尺度存在较弱回归，但vr_20为0.9566、p值0.3348，不能外推为稳定的中尺度回归；runs_z为2.6779、p值0.0074，提示符号切换较频繁，er_20_mean为0.2463。统计上的低效率与局部回归不等于回归策略必然赚钱：小时静态前20中趋势类占13席，而动态回归选模未形成正收益证据。
- **波动、夜盘跳空与毛刺**：日线和小时线vol_yz_ann分别为0.2073和0.2054，overnight_var_ratio分别为0.1676和0.2136；小时线隔夜或跨时段缺口风险不可忽略，但并非全部波动均由夜盘主导。小时线有夜盘，night_cc_var_share为0.3643，night_open_gap_share为0.5715，后者是夜盘开盘缺口相关占比，不应与夜盘收益方差占比混同。两周期wick_ratio_med分别为0.575和0.5714，影线占比较高，追突破和紧止损容易受毛刺干扰；arch_lm5_p均为0.0，需考虑波动聚集下的仓位和止损适应性。
- **量仓博弈与投机度**：日线spec_ratio_med为1.2681，小时线为0.1494，周期口径不同，不宜直接解释成投机活跃程度骤降。日线corr_ret_doi为0.0625、corr_doi_next_ret为-0.0028，小时线分别为0.0022和0.0053，增仓与收益方向的线性关系较弱，尤其缺乏增仓预测下一期方向的证据。corr_vol_absret日线为0.2713、小时线为0.3867，成交放大更适合辅助识别波动活跃程度，不能据此推导明确多空方向；量价共振类在两个周期静态前20均无席位，现有证据不足以支持优先部署。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=38` ｜ `breakout=22` ｜ `volume_combo=8`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前仅给研究排序，不给实盘放行：优先复核均值回归类ADTM@LS，其静态Sharpe为0.969、Calmar为0.834、151笔交易、盈亏平衡单边费率28.49bps；趋势类以SAR@LS作为对照，静态Sharpe为0.919、Calmar为0.713、82笔、48.34bps。上述为静态候选表现，不能替代动态WF验证。动态WF主模式为AROON_Rev@LongOnly，按策略库归入trend，但实际行为为mr_like；整体WF Sharpe为-0.1571、Calmar为-0.0476、HAC p值0.7795，未形成优势。Holdout主模式Sharpe为1.2859、Calmar为1.1257、盈亏平衡费率73.9912bps，值得单独模拟核验，但与末折策略不一致，不能据此直接转为实盘推荐。本周期执行优先级为P3暂缓/避雷。
- **应避开类型**：暂不将末折SAR@ShortOnly列为首选：其静态Sharpe为0.819，但Holdout Sharpe为-0.0745、Calmar为-0.0807、17笔交易、胜率0.3529，存在静态筛选优势未能外推及过拟合风险；该判断来自自身样本外表现，而非是否跑赢Buy&Hold。AROON_Rev@LongOnly虽主模式Holdout较好，但未提供其独立固定策略的开发期OOS序列，不能将动态WF整体负收益直接归因于它，也不能忽略选模不稳定。突破类Keltner@LS和Keltner@ShortOnly仅11笔及6笔，样本不足；volume_combo无前20候选，暂不优先。开发期及末折Holdout盈亏平衡费率均为0.0bps，抗摩擦层面仅适合低手续费/极低滑点账户，但即使零费率也不代表已建立正优势。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=25` ｜ `breakout=36` ｜ `volume_combo=8`
- **优先大类**：trend, breakout ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：小时线是后续模拟研究的优先周期，但暂不进入实盘。研究方向优先正向LS趋势策略：MACD@LS静态Sharpe为0.987、Calmar为0.847、474笔、盈亏平衡费率9.59bps；DMI@LS分别为0.97、1.131、499笔、8.27bps；TRIX@LS分别为0.969、0.854、295笔、15.38bps。TRIX在所列趋势候选中摩擦余量相对更大，可与MACD、DMI并行核验。突破类备选OutsideBar@LS，静态Sharpe为0.815、Calmar为0.796、302笔、12.52bps。以上均缺乏输入内对应固定候选的独立Holdout结果，不能视为已通过盲测。动态WF整体Sharpe为-0.3919、Calmar为-0.1481、HAC p值0.456；主模式Donchian_Filtered_Rev@LongOnly的Holdout模式Sharpe为1.6899、Calmar为2.3777、盈亏平衡费率15.5452bps，仅适合冻结规则后继续模拟复核。本周期执行优先级为P3暂缓/避雷。
- **应避开类型**：避开直接上线末折RSI_Rev@ShortOnly：Holdout Sharpe为-0.1248、Calmar为-0.1092，306笔交易即使胜率达到0.6863仍未形成正收益优势，存在选模失配、收益结构不佳及过拟合风险。不得因vr_5略低于1就全面采用反做或网格。ZScore_Fixed3@LS虽静态Sharpe为0.659，但盈亏平衡费率仅3.46bps，仅适合低手续费/极低滑点账户。CCI_Rev@LS虽然按策略库归入mean_reversion，输入行为却为trend_like，不能把其Sharpe 0.708解释为纯回归有效；同理Donchian_Filtered_Rev属于breakout库但行为为mr_like，应区分库分类与实际交易行为。volume_combo没有前20候选，不宜优先。动态WF及末折Holdout盈亏平衡费率均为0.0bps，低费用也不能修复当前缺乏优势的问题。

## 三、行动建议与风险提示
- **实盘台账建议**：台账当前为待实盘，记录的小时SAR做多应延期上线：输入未提供该精确策略的独立WF及Holdout结果，不能借用日线SAR或小时MACD等候选成绩为其背书。当前不直接替换实盘指标，先将小时正向LS的TRIX、MACD、DMI及OutsideBar作为模拟对照，固定参数、方向和交易成本口径后积累新的未参与筛选样本；同时单独跟踪Donchian_Filtered_Rev@LongOnly，检验其Holdout高表现能否延续。日线ADTM@LS与AROON_Rev@LongOnly列为次级模拟观察。四类评分是现有证据下的研究优先度，不是收益概率；双周期均为D_No_Edge，当前不提拔为可实盘策略。
- **风险提示**：双周期动态WF均缺乏正优势：日线Sharpe为-0.1571、HAC p值0.7795，小时线Sharpe为-0.3919、HAC p值0.456；3bps成本下开发期净利润分别为-1154.68和-4643.91，不能用静态候选排名替代滚动样本外结论。
- **风险提示**：静态优秀与实际外推存在落差：日线SAR@ShortOnly静态Sharpe为0.819，而末折Holdout为-0.0745；小时末折RSI_Rev@ShortOnly的Holdout Sharpe为-0.1248。需要警惕候选筛选过拟合与市场状态失配，不应继续作为首选。
- **风险提示**：主模式与末折结果明显分化：日线主模式Holdout Sharpe为1.2859、末折为-0.0745，小时线分别为1.6899和-0.1248，且两个周期is_consistent_last_eq_mode均为false。主模式较高的Holdout结果可能具有样本偶然性；输入未提供这些固定主模式各自完整的开发期OOS收益，无法证明跨阶段稳定性。
- **风险提示**：高胜率不等于可交易：小时末折Holdout共306笔、胜率0.6863，但Sharpe仍为-0.1248、盈亏平衡费率为0.0bps，应检查盈亏分布与尾部损失，不能仅按胜率选策略。
- **风险提示**：抗摩擦存在硬约束：双周期动态WF及末折Holdout盈亏平衡费率均为0.0bps；小时ZScore_Fixed3@LS仅3.46bps，低于6bps，仅适合低手续费/极低滑点账户。0.0bps且表现为负的策略不能仅靠降费获得实盘放行。
- **风险提示**：小时MACD@LS和DMI@LS静态盈亏平衡费率分别为9.59bps和8.27bps，虽高于6bps，仍需覆盖真实手续费、滑点与换月执行损耗；平均成交量39479.44不能保证任何规模均可低冲击成交。
- **风险提示**：小时night_cc_var_share为0.3643、night_open_gap_share为0.5715，且wick_ratio_med为0.5714，需防范夜盘开盘缺口与影线造成的触发偏差；日线Keltner候选仅11笔和6笔，不能因盈亏平衡费率较高就忽略小样本风险。
- **风险提示**：均值回归库与实际行为不完全一致：小时CCI_Rev标记为trend_like，而Donchian_Filtered_Rev和日线AROON_Rev标记为mr_like；不得仅按指标名称、正反向后缀或策略库标签判断交易逻辑。

---

# 菜籽主连（KQ.m@CZCE.RS）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日线反持续均值回归倾向` · `小时线强反持续但稀疏` · `高波动与跳空并存` · `量仓方向信号弱` · `小时线数据质量告警`
- **一句话总结**：菜籽日线与小时线统计上均偏反持续和均值回归，但日线Walk-Forward最终选择空仓、小时线存在严重质量告警，当前不具备可直接实盘的稳健策略优势。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量82.0、平均收盘持仓量225.81，但零成交量占比29.70%、零收益占比30.67%，流动性可交易但稀疏性明显；小时线平均成交量仅16.4、平均收盘持仓量222.83，零成交量占比52.17%、零收益占比54.16%，且V3.1测试有效性为Test_Quality_Alert、test_dq_alert为Severe，小时级成交可得性与数据质量不足。日线无质量告警，整体上明显优于小时线，但仍需谨慎评估滑点与实际成交容量。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4462、vr_5为0.8211、vr_20为0.6354、er_20_mean为0.2669、runs_z为4.8926且runs_p为0.0，显示收益持续性偏弱、不同周期存在显著反持续与均值回归特征；小时线hurst_dfa进一步降至0.4327，vr_5为0.7009、vr_20为0.6048、er_20_mean为0.3283、runs_z为12.101且runs_p为0.0，反持续特征更强，但部分强信号可能受零成交和停牌样本影响。日线hurst_rs为0.5255、小时线为0.501，未形成足以支持稳定趋势跟踪的明确证据。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.3482、vol_intraday_ann为0.2324、vol_gap_ann为0.2303，overnight_var_ratio为0.4955，night-related波动贡献较高；jump_flag_count为153、wick_ratio_med为0.5，且tail_kurt_winsor为5.2243、arch_lm5_p为0.0，表现为高波动、跳变和波动聚集并存。小时线vol_yz_ann为0.3575、vol_intraday_ann为0.2673、vol_gap_ann为0.2318，overnight_var_ratio为0.4291、wick_ratio_med为0.3233、tail_kurt_winsor为7.5419、arch_lm5_p为0.0；但小时线has_night_session为false、night_cc_var_share和night_open_gap_share均为0.0，因此不能将小时线波动简单归因于实际夜盘交易。
- **量仓博弈与投机度**：日线spec_ratio_med为0.3506，corr_ret_doi为0.0092、corr_doi_next_ret为-0.014，量仓变化对当期及下一期收益的线性方向解释力很弱；corr_vol_absret为0.3384，成交量变化与绝对收益有一定同步关系。小时线spec_ratio_med仅为0.0061，corr_ret_doi为0.0402、corr_doi_next_ret为-0.007，同样缺乏稳定的量仓方向预测关系，而corr_vol_absret为0.3755，显示放量更多对应波动放大而非明确方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=35` ｜ `mean_reversion=46` ｜ `breakout=22` ｜ `volume_combo=20`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：不建议直接实盘。若进行低风险模拟，优先观察mean_reversion中的RSI_Rev@LS和BollingerGrid@ShortOnly：开发期RSI_Rev@LS的Sharpe为0.926、Calmar为0.684、交易188笔、盈亏平衡单边费率19.21bps；BollingerGrid@ShortOnly的Sharpe为0.76、Calmar为0.82、交易27笔、盈亏平衡单边费率57.15bps。趋势类可作为次级观察对象，例如DMI@LS开发期Sharpe为0.646、Calmar为0.437，但V3.1主策略为Cash_NoStrategy，non_cash_fold_ratio为0.0，开发期与Holdout现金模式Sharpe均为0.0，证据等级为D_No_Edge，因此这些候选尚未形成可实盘的独立验证优势。
- **应避开类型**：避免将RSI_Rev、BollingerGrid或趋势反做候选直接升级为首选，也应回避仅有1个突破类候选进入Top20的突破策略和仅有2个量价共振候选进入Top20的量价策略。开发期top候选尚未经过独立策略Holdout验证，且dev_avg_volume为48.78，实际执行容量有限。Cash_NoStrategy的dev_be_bps与hold_last_be_bps均为0.0bps仅代表空仓基线，不代表交易策略具备低摩擦优势；若实际策略盈亏平衡低于6bps，仅适合低手续费/极低滑点账户。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert / Test_Quality_Alert`）
- **四大类适配分 (0-100)**：`trend=8` ｜ `mean_reversion=12` ｜ `breakout=5` ｜ `volume_combo=2`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前所有类别均不建议实盘，先修复和核验小时级成交数据。虽然开发期mean_reversion中的RSI_Rev@LS、DPO_Rev@LS以及trend映射下的BBI_Rev@LS表现突出，其中BBI_Rev@LS开发期Sharpe为3.123、Calmar为4.457、交易789笔，RSI_Rev@LS开发期Sharpe为2.639、Calmar为2.992、交易832笔，但该周期test_validity为Test_Quality_Alert、test_dq_alert为Severe，最终主策略为Cash_NoStrategy，non_cash_fold_ratio为0.0，且没有Holdout结果，开发期高Sharpe不能作为实盘依据。dev_avg_volume仅为10.14，执行摩擦风险也较高。
- **应避开类型**：避开当前小时线的全部实盘策略，尤其不要依据BBI_Rev@LS、RSI_Rev@LS或DPO_Rev@LS的高开发期Sharpe直接启用，也不要将BBI&RSI台账策略升级为实盘。小时线零成交量占比52.17%、零收益占比54.16%，质量告警为Severe，量价共振类Top20数量为0；在数据清洗、停牌处理和独立Holdout复测完成前，所有趋势、均值回归、突破和量价策略均只可作为研究候选。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态虽为待实盘，但不满足实盘替换指标或提拔条件。小时线BBI&RSI应暂缓启用，先处理零成交与质量告警并重新进行Walk-Forward和独立Holdout；日线保持Cash_Observe，仅对RSI_Rev@LS、BollingerGrid@ShortOnly等开发期候选做模拟跟踪，待获得稳定的独立Holdout正收益、风险调整收益和可承受交易摩擦后，再决定提拔或淘汰。
- **风险提示**：小时线V3.1为Test_Quality_Alert且test_dq_alert为Severe，零成交量占比52.17%、零收益占比54.16%，没有Holdout结果；开发期BBI_Rev@LS的Sharpe为3.123不能视为已验证优势。
- **风险提示**：日线V3.1主策略为Cash_NoStrategy，non_cash_fold_ratio为0.0，oos_sharpe为0.0、oos_n_trades为0，证据等级为D_No_Edge；Holdout沿用现金模式的Sharpe和年化收益均为0.0，说明当前没有被实证确认的非现金优势。
- **风险提示**：日线统计上反持续和均值回归特征较强，但日线RSI_Rev@LS开发期盈亏平衡单边费率为19.21bps，小时线RSI_Rev@LS为15.22bps；这些数值仅属于开发期候选结果，不能替代Holdout验证。
- **风险提示**：日线平均成交量为82.0、开发期均值为48.78，小时线平均成交量为16.4、开发期均值为10.14，小时级实际成交与滑点风险明显高于日线。
- **风险提示**：Cash_NoStrategy的dev_be_bps和hold_last_be_bps均为0.0bps，这是空仓基线而非可交易优势；若实际策略盈亏平衡低于6bps，仅适合低手续费/极低滑点账户。
- **风险提示**：日线overnight_var_ratio为0.4955、jump_flag_count为153、wick_ratio_med为0.5，小时线tail_kurt_winsor为7.5419且arch_lm5_p为0.0，跳变、厚尾和波动聚集可能造成止损滑移与回测执行偏差。

---

# 菜粕主连（KQ.m@CZCE.RM）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`弱回归低持续性` · `夜盘跳空敏感` · `影线磨损明显` · `量增伴随波动` · `静态优选难迁移`
- **一句话总结**：菜粕流动性基础较好，统计上偏低效率震荡与弱均值回归，但日线、小时线滚动策略均为D_No_Edge且末折策略Holdout亏损，宜保留回归与低频趋势研究线索，暂不提拔实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线19047根，均为Standard_Holdout，开发期及Holdout质量标记均为Clean，has_quality_alert均为false，不属于短历史探索样本或质量告警样本。日线均成交量608671.68、均持仓417941.82，小时线分别为83917.25和417796.75；开发期均成交量分别为624810.36和84807.59，说明具备较好的成交基础。日线零成交比例0，小时线0.0004，未见系统性停盘或零成交异常，但均量不能代替盘口深度、冲击成本与实际可成交容量验证。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4719，vr_5/vr_20为0.9297/0.8855，但对应p值0.1332/0.2849，方差比不足以单独确认显著回归；er_20_mean为0.2215，runs_z为2.3398、p值0.0193，体现低路径效率和方向切换偏多。小时线hurst_dfa为0.482，vr_5为0.9757、p值0.136，vr_20为0.9147、p值0.037，较支持20根尺度的弱回归；er_20_mean为0.2544，runs_z为4.4974、p值记录为0.0，同样存在较强交替特征。两周期均不支持稳定强趋势，也不能把弱回归统计直接等同于扣费后盈利能力。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2558和0.257，波动水平接近；overnight_var_ratio分别为0.2242和0.3069。小时线有夜盘，night_cc_var_share为0.4099、night_open_gap_share为0.592，表明夜盘及夜盘开盘跳空对风险贡献不可忽略，但不能将其表述为全部波动均由夜盘主导。两周期wick_ratio_med分别为0.5733和0.5714，影线占比较高，追价突破容易受到回摆干扰。日线收益偏度-0.955，小时线-3.2172，小时线负向尾部风险更突出，回归策略不能依赖高胜率替代尾部止损。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为1.378和0.1599，反映不同聚合周期下的成交持仓比，不宜直接将差异解释为参与者结构变化。corr_ret_doi分别为0.0049和-0.013，corr_doi_next_ret分别为0.0095和-0.0034，均接近零，持仓变化缺乏稳定方向预测依据。corr_vol_absret分别为0.2572和0.4158，小时线放量与绝对波动的联系更明显，量能更适合作为波动与执行风险过滤条件，而非未经验证的涨跌方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=36` ｜ `mean_reversion=42` ｜ `breakout=16` ｜ `volume_combo=20`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅保留研究优先级，不构成实盘推荐。回归方向可复核DPO_Rev@LongOnly与KDJ_Rev@LS：主策略口径DPO_Rev@LongOnly对应hold_mode_sharpe为0.9682、Calmar为1.0347、盈亏平衡单边费率48.2615bps，但滚动组合开发期Sharpe为-0.0579、HAC p值0.911、3bps净损益-225.79，尚不能认定已形成稳定优势。KDJ_Rev@LS静态Sharpe为0.794、交易172笔，属于mr_like。趋势类可将TRIX@LS作为低频复核备选，其静态Sharpe为1.159、Calmar为1.455、44笔交易、盈亏平衡费率145.92bps，但没有该候选对应的独立Holdout结果。推荐类别仅表示后续研究顺序。
- **应避开类型**：暂停Donchian_Filtered@ShortOnly作为首选：静态候选Sharpe为0.694、盈亏平衡费率90.3bps，但实际末折策略Holdout Sharpe为-1.2563、Calmar为-0.6336，19笔交易胜率仅0.2105，存在参数选择或阶段结构过拟合风险。不要将TRIX等静态排名直接升级为已验证策略，也不要把KDJ_Rev的回归表现外推到经典交叉版KDJ。量价共振仅RSI_ADX@LS进入前20，缺少足够跨期证据；网格类没有直接候选实证，不宜由震荡画像直接推导可盈利。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=23` ｜ `mean_reversion=39` ｜ `breakout=22` ｜ `volume_combo=8`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：仅优先模拟复核正向信号的回归型BOLL@LS及ZScore_Fixed3@LS，不将正向等同于趋势行为。BOLL@LS主策略口径的hold_mode_sharpe为0.5751、Calmar为0.6376、盈亏平衡费率14.7096bps，但滚动组合开发期Sharpe为-0.7806、日收益口径Sharpe为-0.7922、3bps净损益-3274.79，仍未建立稳定的开发期与盲测一致性。ZScore_Fixed3@LS静态Sharpe为1.033、Calmar为1.287、336笔交易，但盈亏平衡费率仅6.24bps且未提供该候选独立Holdout，需先核查真实滑点。ZScore_Fixed3@ShortOnly静态Sharpe为0.889，可作为单边复核支线，不因其仅做空而排除。
- **应避开类型**：暂停SAR_Rev@LS：虽归属trend策略库，其behavior为mr_like，静态Sharpe为0.953、550笔交易、盈亏平衡费率10.2bps，但实际末折Holdout Sharpe为-0.7446、Calmar为-0.4068，不能继续以静态优选结果推荐。MACD_Rev同样表现为回归行为，不能据此认定正向趋势类适配。ADTM_Rev@LS虽归属mean_reversion库，behavior却为trend_like，静态盈亏平衡费率仅4.48bps，仅适合低手续费/极低滑点账户，当前不优先。突破类仅OutsideBar的2个候选进入前20，量价共振类为0个，均不足以支持实盘扩展。

## 三、行动建议与风险提示
- **实盘台账建议**：台账维持“待回测”，暂不提拔至待实盘；本次暂缓来自收益证据不足，而非数据质量告警。下一轮优先对日线DPO_Rev@LongOnly、TRIX@LS及小时线BOLL@LS、ZScore_Fixed3@LS进行预先锁定规则的复核与模拟跟踪，分别记录主策略、末折策略和滚动组合，不混用其收益口径。现有Holdout已被查看，后续应使用新增未参与选择的数据检验，并完成手续费、滑点及夜盘跳空压力测试；在跨期净收益转为稳定正值前不部署实盘。
- **风险提示**：两周期均为D_No_Edge：日线开发期滚动Sharpe为-0.0579、HAC p值0.911；小时线为-0.7806、HAC p值0.127。静态候选排名不能替代滚动样本外有效性。
- **风险提示**：日线Donchian_Filtered@ShortOnly静态Sharpe为0.694，末折Holdout降至-1.2563；小时线SAR_Rev@LS静态Sharpe为0.953，末折Holdout为-0.7446，均显示明显跨样本失效与过拟合风险，不应作为首选。
- **风险提示**：两周期is_consistent_last_eq_mode均为false。日线及小时线hold_mode_sharpe虽分别为0.9682和0.5751，但不能用于覆盖末折策略亏损，也不能把主策略Holdout为正解释为开发期滚动选策已获验证，需警惕阶段偶然性。
- **风险提示**：两周期滚动开发期dev_be_bps及末折hold_last_be_bps均为0.0，低于6bps，按摩擦门槛仅适合低手续费/极低滑点账户；但这些口径本身已无正向盈利余量，低费率也不能自动修复负收益。
- **风险提示**：小时线ZScore_Fixed3@LS静态盈亏平衡费率仅6.24bps，ADTM_Rev@LS仅4.48bps，后者仅适合低手续费/极低滑点账户；均量充足不代表高换手策略能够按回测价格成交。
- **风险提示**：小时线night_open_gap_share为0.592、收益偏度为-3.2172；叠加两周期约0.57的影线比例，回归交易需防范跳空越过止损与短时反向波动，不能依赖胜率评估安全性。
- **风险提示**：不能因单边策略未跑赢Buy&Hold而直接否定；本次暂缓的依据是策略自身开发期与末折Holdout表现不足，而非LongOnly或ShortOnly形式。静态TRIX@ShortOnly的Sharpe为0.873、AROON@ShortOnly为0.813，仍可保留为后续独立验证候选。

---

# 螺纹主连（KQ.m@SHFE.rb）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`日线轻微持续但弱趋势` · `小时线短程反转倾向` · `小时夜盘开盘跳空占比高` · `量价联动强于量仓预测` · `开发期有效性与Holdout分化`
- **一句话总结**：螺纹流动性充裕、统计特征偏弱持续与短程反转并存，但日线主胜策略在Holdout转亏、小时线开发期无优势，宜以模拟跟踪和低成本复核为主。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量1,832,682.99、均收盘持仓量1,529,648.16；小时线均成交量262,999.37、均收盘持仓量1,534,296.21，成交与持仓规模较充足。日线零成交占比0、小时线0.0022，两个周期has_quality_alert均为false，回测数据质量标记为Clean；小时线仍有3.72%的零收益K线。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4671，vr_5为0.9851、vr_20为0.9685，er_20_mean为0.2367，runs_z为1.0766（runs_p为0.2816），显示整体持续性不强、均值回归证据有限。小时线hurst_dfa为0.4784，vr_5为0.9874、vr_20为0.9714，er_20_mean为0.2492；runs_z为3.2761（runs_p为0.0011），提示序列运行结构显著，但并非简单的强趋势证据。两周期vr均略低于1，结合低ER，适合检验反转与过滤型策略，不支持无条件趋势追随。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2506，overnight_var_ratio为0.1349，wick_ratio_med为0.5397，jump_flag_count为31；小时线vol_yz_ann为0.2486，overnight_var_ratio为0.1838，night_open_gap_share为0.6201，night_cc_var_share为0.3383，wick_ratio_med为0.5625，jump_flag_count为43。小时夜盘开盘跳空对夜盘波动贡献明显，且两周期ARCH检验p值均为0，波动存在聚集特征；小时策略需防开盘跳空与影线噪声。
- **量仓博弈与投机度**：日线spec_ratio_med为1.0877，corr_ret_doi为-0.0272，corr_doi_next_ret为-0.0296，corr_vol_absret为0.4232；小时线spec_ratio_med为0.1426，corr_ret_doi为-0.0198，corr_doi_next_ret为0.0063，corr_vol_absret为0.4111。两周期量仓变化与当期或下一期收益的线性相关均很弱，而成交量与绝对收益呈中等正相关，放量更像伴随波动扩张，单靠持仓变化方向信号的依据有限。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps；Holdout Clean但主策略实测转负`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=66` ｜ `breakout=54` ｜ `volume_combo=38`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期首选OutsideBar_Rev@LS，OOS Sharpe为0.2225、Calmar为0.225、38笔交易，dev_be_bps为18.62，证据等级B_Survive_3bps；但2025-03-17至2026-10-29 Holdout有14笔交易，Sharpe为-0.8545、年化收益-6.59%、最大回撤18.22%，因此不应直接提拔为实盘首选。静态候选中PercentStepGrid@LS（Sharpe 1.007、204笔、be_bps 16.22）可作为优先复核对象。报告的hold_last_be_bps为0.0，结合Holdout亏损不应解读为可交易成本优势；按该数值低于6 bps的门槛，相关结果仅适合低手续费/极低滑点账户评估。
- **应避开类型**：避免将OutsideBar_Rev@LS直接作为实盘核心：开发期OOS为正，但Holdout Sharpe -0.8545、年化收益-6.59%、最大回撤18.22%，存在明显样本外失效风险。对高换手网格策略也需核验成本；PercentStepGrid虽有204笔交易，开发期be_bps为16.22，不能忽略摩擦。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge；Holdout Clean但开发期与Holdout模式表现不一致`）
- **四大类适配分 (0-100)**：`trend=42` ｜ `mean_reversion=38` ｜ `breakout=40` ｜ `volume_combo=32`
- **优先大类**：趋势跟踪, 突破与波动 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：开发期整体Walk-Forward为弱且负：OOS Sharpe -0.4067、Calmar -0.1595、280笔交易，dev_net_pnl_3bps为-2140.59，证据等级D_No_Edge；Holdout中最近策略模式Sharpe为0.14、年化收益1.04%、71笔交易，但与dev_last_strategy不一致，且hold_mode Sharpe为-1.5011。只能将SAR_Rev@ShortOnly、OutsideBar@ShortOnly等候选作为模拟复核对象，不宜据单一Holdout正值提拔。hold_last_be_bps为1.8979，低于6 bps，相关结果仅适合低手续费/极低滑点账户。
- **应避开类型**：避免把小时线类别榜单中的单个高Sharpe候选视为稳健优势：整体OOS为负且D_No_Edge，Holdout最近策略与开发期最后策略不一致，Holdout模式表现也显著为负。尤其避免将全样本模式或短期Holdout收益外推为稳定收益；策略交易成本对低盈亏平衡空间敏感。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待实盘，已记录日线DKX多空。暂不建议直接实盘提拔或替换：日线OutsideBar_Rev@LS虽开发期OOS为正，但Holdout显著转负；小时线Holdout最近策略略正，但开发期无优势且策略模式不一致。建议保留现有记录作为待验证对象，优先模拟跟踪小时线候选及日线PercentStepGrid等复核策略，并在成本与滚动样本外表现稳定后再决定是否扩指标。
- **风险提示**：日线OutsideBar_Rev@LS开发期OOS Sharpe 0.2225、dev_be_bps 18.62，但Holdout Sharpe -0.8545、年化收益-6.59%、最大回撤18.22%，开发期与盲测表现明显背离。
- **风险提示**：日线Holdout仅14笔交易，证据有限；Buy-and-Hold在开发期OOS Sharpe为-0.625，不能仅以跑赢或跑输基准判断策略是否有稳定优势。
- **风险提示**：小时线开发期OOS Sharpe -0.4067、dev_net_pnl_3bps -2140.59、等级D_No_Edge；Holdout最近策略Sharpe 0.14但hold_mode Sharpe -1.5011，策略模式不一致，正收益存在样本偶然性风险。
- **风险提示**：小时线hold_last_be_bps为1.8979，低于6 bps，仅适合低手续费/极低滑点账户；日线hold_last_be_bps虽报告为0.0，但对应Holdout亏损，不能据此视为成本安全。
- **风险提示**：小时线night_open_gap_share为0.6201，夜盘开盘跳空对夜盘波动贡献较高；同时wick_ratio_med为0.5625，需重点防范跳空与影线噪声。

---

# 豆一主连（KQ.m@DCE.a）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率近随机型` · `夜盘开盘跳空占比高型` · `持仓方向预测弱型` · `量价波动联动型` · `开发期短空偏好但盲测未证实`
- **一句话总结**：豆一日线与小时线均表现为低效率、近随机并带有一定回归特征，小时线夜盘开盘跳空占比高；开发期短空及反做候选虽有正向表现，但Holdout均转负且显著弱于同期买入持有，当前四大类均无可直接提拔的稳定边际。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量为126662.82、平均收盘持仓量为128776.54，零成交占比为0.0%；小时线平均成交量为17617.4、平均收盘持仓量为128581.46，零成交占比仅0.0005%。两个周期均has_quality_alert=false、test_dq_alert=Clean，未见停盘或持续零成交异常，样本流动性在统计上具备回测基础；但小时线零收益占比为0.0412，高于日线的0.0099，部分小时级信号可能受到不变价或低活跃时段影响。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4624、vr_5为1.0425、vr_20为0.9279、er_20_mean为0.2453、runs_z为-1.3128且runs_p为0.1892，显示长期持续性偏弱、20期方差比略偏反持续，路径效率较低，但runs检验未达到显著；小时线hurst_dfa为0.4874、vr_5为0.9899、vr_20为1.0171、er_20_mean为0.2565，整体更接近随机游走，runs_z为4.1699且runs_p为0.0，存在显著的运行结构或状态聚集，但不能直接等同于稳定方向趋势。两周期dev20_adf_p均为0.0，开发样本具有一定平稳或回归检验信号，但V3.1的开发期正向候选未在Holdout中复现。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1824、vol_intraday_ann为0.1555、vol_gap_ann为0.077、overnight_var_ratio为0.197、natr_14_med为0.0149、wick_ratio_med为0.5849，并记录jump_flag_count为24；小时线vol_yz_ann为0.1828、vol_intraday_ann为0.1539、vol_gap_ann为0.082、overnight_var_ratio为0.2214、natr_14_med为0.0049、wick_ratio_med为0.5806，并记录jump_flag_count为27。小时线night_cc_var_share为0.3636，但night_open_gap_share达到0.6685，说明夜盘开盘跳空在小时级夜盘结构中占比较高，短周期策略需要重点防范开盘跳空、影线噪声和滑点放大。
- **量仓博弈与投机度**：日线spec_ratio_med为0.8972，corr_ret_doi为0.0559，corr_doi_next_ret为-0.0104，corr_vol_absret为0.3595；小时线spec_ratio_med为0.1069，corr_ret_doi为-0.0187，corr_doi_next_ret为-0.0，corr_vol_absret为0.4371。不同周期的投机度指标差异明显，但当期收益与持仓变化、下一期收益与持仓变化的相关性均接近零，持仓变化缺乏稳定方向预测力；成交量与绝对收益的相关性在日线和小时线分别为0.3595和0.4371，显示放量更多对应波动放大，而不是明确的涨跌方向。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / Valid_OOS_Weak / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=39` ｜ `mean_reversion=46` ｜ `breakout=37` ｜ `volume_combo=23`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若仅作为研究候选，日线优先复核ShortOnly方向的反做均值回归策略：RSI_Rev@ShortOnly开发期Sharpe为0.85、Calmar为0.826、92笔交易、盈亏平衡单边费率为17.25bps；DPO_Rev@ShortOnly开发期Sharpe为0.789、胜率为0.853。趋势类中GUPPYMA_Rev@ShortOnly虽属于trend大类但behavior为mr_like，开发期Sharpe为0.839；MA_Cross@ShortOnly则为trend_like，开发期Sharpe为0.798。上述结果仅能作为复核候选，不能直接提拔：V3.1主策略MACD@ShortOnly开发期OOS Sharpe为-1.1819、开发期3bps净损益为-2278.86，Holdout Sharpe为-0.6499、年化收益为-6.08%、最大回撤为19.48%，而同期Holdout买入持有Sharpe为1.2764、Calmar为2.0244。当前应保持Cash_Observe并重新做参数稳定性和滚动Holdout检验。日线dev_be_bps和hold_last_be_bps均为0.0，按该口径仅适合低手续费/极低滑点账户。
- **应避开类型**：避免直接采用MACD@ShortOnly及其同类未经再验证的单一短空趋势信号；该策略开发期与Holdout均为负，且Holdout胜率仅0.2727。也应避免仅依据开发期Top20提拔RSI_Rev、GUPPYMA_Rev、MA_Cross等候选，因为开发期Top20中trend有9个、均值回归和breakout各5个，但没有任何类别获得独立Holdout确认。volume_combo更应暂缓，日线仅有1个候选进入Top20，BOLL_RSI@ShortOnly仅8笔交易且盈亏平衡单边费率为115.79bps，样本稀疏且抗摩擦能力不足。

### 小时线 `1h`（`Standard_Holdout / Valid_OOS_Weak / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=41` ｜ `mean_reversion=45` ｜ `breakout=36` ｜ `volume_combo=28`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：若仅作为研究候选，小时线可优先复核具有mr_like行为的反做策略：BBI_Rev@ShortOnly位于trend大类但behavior为mr_like，开发期Sharpe为0.896、Calmar为1.023、541笔交易、盈亏平衡单边费率为3.32bps；HULLMA_Rev@ShortOnly同样为mr_like，开发期Sharpe为0.789、347笔交易、盈亏平衡单边费率为4.68bps；均值回归大类中的KDJ_Rev@ShortOnly为mr_like，开发期Sharpe为0.631、546笔交易、盈亏平衡单边费率为2.34bps。由于这些低盈亏平衡费率均低于6bps，仅适合低手续费/极低滑点账户。上述候选均为开发期结果，不能直接实盘：开发期主策略Donchian_Filtered_Rev@LongOnly的OOS Sharpe仅为-0.0301、HAC p值为0.9537、开发期3bps净损益为-656.11，Holdout中最后策略切换为TRIX_Rev@ShortOnly后Sharpe为-1.3804、年化收益为-14.21%、最大回撤为28.32%，且is_consistent_last_eq_mode=false。当前应保持Cash_Observe并先进行夜盘开盘跳空过滤、交易时段分层和独立Holdout复核。
- **应避开类型**：避免直接提拔TRIX_Rev@ShortOnly、Donchian_Filtered_Rev@LongOnly以及仅凭开发期Sharpe排序的BBI_Rev、HULLMA_Rev和KDJ_Rev；小时线开发期Top20虽有trend 9个、均值回归5个、breakout 4个和volume_combo 2个，但Holdout未验证稳定优势。特别是开发期主策略为LongOnly反做，而最新折叠策略变为ShortOnly反做，方向和策略均不稳定。CCI_Rev@ShortOnly虽位于均值回归大类，但behavior为trend_like，不能按经典均值回归逻辑直接使用；volume_combo中的OBV@ShortOnly开发期胜率仅0.275，且不宜在夜盘跳空占比高的小时结构中未经过滤运行。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测且recorded_strategies为空。虽然两个周期数据质量均为Clean、data_tier均为Standard_Holdout，但证据等级均为D_No_Edge，开发期候选与Holdout表现明显断裂，不建议扩指标、替换指标或直接进入实盘。应将日线RSI_Rev@ShortOnly、DPO_Rev@ShortOnly以及小时线BBI_Rev@ShortOnly、HULLMA_Rev@ShortOnly、KDJ_Rev@ShortOnly列为待回测提拔或淘汰的研究候选，并重新进行滚动参数稳定性、夜盘开盘过滤、实际费率和滑点压力测试；在此之前仅建议Cash_Observe或模拟跟踪。
- **风险提示**：日线V3.1主策略MACD@ShortOnly的OOS Sharpe为-1.1819、Calmar为-0.2424、HAC p值为0.0337，Holdout Sharpe为-0.6499、Calmar为-0.3121、年化收益为-6.08%、最大回撤为19.48%、胜率为0.2727；同期Holdout买入持有Sharpe为1.2764、Calmar为2.0244，说明问题不是单纯未跑赢基准，而是策略本身在盲测期失效。
- **风险提示**：小时线开发期主策略OOS Sharpe为-0.0301、Calmar为-0.0127、HAC p值为0.9537，Holdout最后策略Sharpe进一步降至-1.3804、Calmar为-0.5017、年化收益为-14.21%、最大回撤为28.32%；同期Holdout买入持有Sharpe为1.0821、Calmar为1.6648，且is_consistent_last_eq_mode=false，存在明显的开发期过拟合和策略切换风险。
- **风险提示**：两个周期dev_be_bps与hold_last_be_bps均为0.0，按该盈亏平衡口径仅适合低手续费/极低滑点账户；小时线开发期BBI_Rev、HULLMA_Rev和KDJ_Rev的盈亏平衡单边费率分别为3.32bps、4.68bps和2.34bps，也均低于6bps，实际摩擦稍有上升就可能侵蚀开发期优势。
- **风险提示**：小时线night_open_gap_share为0.6685、night_cc_var_share为0.3636、overnight_var_ratio为0.2214，且wick_ratio_med为0.5806；夜盘开盘跳空和影线噪声可能导致小时级反做信号出现开盘成交偏离、止损滑点和回测成交假设失真。
- **风险提示**：日线和小时线corr_doi_next_ret分别为-0.0104和-0.0，持仓变化对下一期收益几乎没有方向预测力；虽然corr_vol_absret分别为0.3595和0.4371，但这更多反映放量伴随绝对波动放大，不能据此将量价联动策略视为稳定的方向性优势。

---

# 豆二主连（KQ.m@DCE.b）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`日内反持续特征` · `轻度均值回归倾向` · `负偏度与跳空风险` · `量仓相关性偏弱` · `开发期候选未获Holdout确认`
- **一句话总结**：日线与小时线均呈现VR低于1的反持续倾向，但两周期WF主策略和Holdout表现均为负且证据等级为D，当前应观察而非提拔策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为64700.8、平均收盘持仓量为54810.95；小时线分别为9001.94和53809.34。两周期has_quality_alert均为false，Holdout数据质量均为Clean；但日线零成交占比为0.1109、小时线为0.1585，小时线零收益占比为0.1919，成交连续性仍需关注。开发期均成交量分别为50560.68和6901.08。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4759，vr_5/vr_20为0.9166/0.8973，er_20_mean为0.2725，runs_z为1.2961且runs_p为0.1949，整体偏反持续但显著性有限。小时线hurst_dfa为0.4783，vr_5/vr_20为0.9595/0.9006，er_20_mean为0.2795，runs_z为3.522且runs_p为0.0004；VR检验p值分别为0.0377和0.0161，反持续证据较日线更明显。两周期hurst_rs均略高于0.5，与DFA及VR信号并不完全一致，不宜据单一指标断言趋势性。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2369、overnight_var_ratio为0.3544、wick_ratio_med为0.5556，jump_flag_count为54；小时线对应vol_yz_ann为0.2361、overnight_var_ratio为0.4121、night_open_gap_share为0.576、night_cc_var_share为0.4481、wick_ratio_med为0.5455，jump_flag_count为62。小时线夜盘开盘跳空贡献值得重点监控；两周期收益偏度分别为-1.4372和-3.8769，均显示负向尾部风险。
- **量仓博弈与投机度**：日线spec_ratio_med为1.2384，corr_ret_doi为-0.0511、corr_doi_next_ret为0.0454、corr_vol_absret为0.2629；小时线spec_ratio_med为0.1331，对应相关性为-0.0636、0.0048和0.2829。收益与持仓变化的同期相关性较弱，持仓变化对下一期收益的相关性也较弱；成交量与绝对收益为正相关但幅度有限。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=40` ｜ `breakout=42` ｜ `volume_combo=18`
- **优先大类**：突破与波动, 均值回归与单手区间网格 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议实盘优先策略。WF主策略AMA@ShortOnly的OOS Sharpe为-0.7506、Calmar为-0.211，Holdout Sharpe为-0.5466、Calmar为-0.4388，年化收益为-0.0545；虽然开发期静态候选中TRIX@LS的Sharpe为0.975、Donchian_Filtered@ShortOnly为0.856，但这些候选表现未能证明当前主策略有效。可将突破与均值回归类候选留作重新回测对象；Holdout买入持有Sharpe为0.4147，仅作对照，不据此单独否定空头方向。
- **应避开类型**：暂避将AMA@ShortOnly作为实盘首选：其开发期OOS与Holdout均为负。开发期静态候选的正收益表现不能替代各候选自身的Holdout验证；volume_combo在Top20中计数为0，不宜优先配置。dev_be_bps与hold_last_be_bps均为0，按该盈亏平衡费率指标，若尝试交易则仅适合低手续费/极低滑点账户。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=39` ｜ `mean_reversion=45` ｜ `breakout=48` ｜ `volume_combo=30`
- **优先大类**：突破与波动, 均值回归与单手区间网格 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议实盘优先策略。WF主策略KDJ@LS的OOS Sharpe为-0.3263、Calmar为-0.0935，Holdout Sharpe为-0.416、Calmar为-0.2969，年化收益为-0.0568，最大回撤为0.1914。开发期静态候选中OutsideBar_Rev@LS的Sharpe为0.912、Donchian_Filtered_Rev@LS为0.817，可作为重新验证对象，但不能据此视为Holdout已证实；小时线VR及runs统计支持反持续观察，尚不足以覆盖主策略的负向实测。Holdout买入持有Sharpe为0.3992。
- **应避开类型**：暂避将KDJ@LS直接提拔实盘，其开发期OOS与Holdout均为负；Holdout mode Sharpe为-1.2812。RSI@LS、ADTM@LS等静态候选的dev_be_bps分别为2.74和2.76，且dev_be_bps与hold_last_be_bps均为0，相关低盈亏平衡费率指标意味着仅适合低手续费/极低滑点账户，必须先做含成本验证。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测，暂不提拔为实盘策略。冻结当前WF主策略作为实盘候选，优先复核突破与均值回归类静态候选的滚动稳定性、交易成本敏感性及独立Holdout表现；通过前仅做模拟跟踪，并据复核结果决定提拔或淘汰。
- **风险提示**：日线AMA@ShortOnly的OOS Sharpe为-0.7506、Holdout Sharpe为-0.5466；小时线KDJ@LS的OOS Sharpe为-0.3263、Holdout Sharpe为-0.416，两周期WF主策略与Holdout均未显示正向优势。
- **风险提示**：日线Holdout最大回撤为0.1242，小时线为0.1914；小时线Holdout年化收益为-0.0568，需重视实测亏损和回撤风险。
- **风险提示**：日线dev_be_bps与hold_last_be_bps均为0，小时线亦均为0；低于6 bps的盈亏平衡费率指标意味着仅适合低手续费/极低滑点账户，且实际成本仍须逐策略核验。
- **风险提示**：小时线零成交占比为0.1585、零收益占比为0.1919，night_open_gap_share为0.576；成交不连续和夜盘开盘跳空可能增加执行与止损风险。
- **风险提示**：开发期静态候选Sharpe为正不代表已通过Holdout：日线TRIX@LS开发期Sharpe为0.975、小时线OutsideBar_Rev@LS为0.912，但当前主策略Holdout均为负，候选须独立复测。

---

# 豆油主连（KQ.m@DCE.y）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1day`
- **性格标签**：`日线轻微持续但策略表现不稳定` · `小时线低效率震荡与反转信号并存` · `夜盘开盘跳空占比较高` · `量增伴随波动放大` · `开发期优势尚未通过Holdout确认`
- **一句话总结**：日线开发期趋势与反转策略均有一定证据，但主策略在Holdout显著亏损；小时线开发期与Holdout均偏弱，当前宜优先复核日线候选、小时线暂不提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量428651.56、均持仓量454968.74，小时线均成交量59620.71、均持仓量453709.44；两个周期has_quality_alert均为false，且零成交占比日线为0.0、小时线为0.0004，数据质量整体正常。小时线成交量明显低于日线口径，交易执行仍需结合实际账户滑点评估。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4783，vr_5为0.971、vr_20为0.9867，er_20_mean为0.2305，runs_z为1.1701且runs_p为0.242，整体接近弱持续与震荡混合、缺少显著方向性证据。小时线hurst_dfa为0.4931，vr_5为0.9747、vr_20为0.9789，er_20_mean为0.2517；runs_z为3.3516、runs_p为0.0008，显示序列游程结构显著，但VR仍略低于1，不能据此单独断言强趋势。统计画像与策略表现共同提示：反转类候选可研究，但需以Holdout稳定性筛选。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2059、overnight_var_ratio为0.2242、wick_ratio_med为0.5593；小时线vol_yz_ann为0.2055、overnight_var_ratio为0.3125、night_open_gap_share为0.5191、wick_ratio_med为0.5714。小时线夜盘开盘跳空贡献较突出，且两个周期arch_lm5_p均为0.0，波动具有聚集特征；策略需防范跳空和影线造成的反转信号失真。
- **量仓博弈与投机度**：日线spec_ratio_med为0.804、corr_ret_doi为-0.062、corr_doi_next_ret为-0.0372、corr_vol_absret为0.3641；小时线对应为0.0985、-0.1079、0.0022、0.4583。量仓变化与收益的同步及领先相关性整体偏弱，不能把持仓变化视为稳定方向确认信号；成交量与绝对收益正相关，小时线相关系数0.4583，量增时波动放大特征较明显。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=72` ｜ `mean_reversion=64` ｜ `breakout=57` ｜ `volume_combo=38`
- **优先大类**：趋势跟踪, 均值回归与单手区间网格 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：开发期Top20中趋势类占13个，TRIX@LS的Sharpe为0.942、Calmar为0.891，DMI@ShortOnly的Sharpe为0.765；反转类KDJ_Rev@LS的Sharpe为0.528、胜率为0.643。开发期主策略OutsideBar_Rev@LongOnly的OOS Sharpe为0.408，但Holdout该主策略Sharpe为-0.7501、年化收益率为-0.1161、最大回撤为0.2988，不能据此提拔。Holdout模式Sharpe仅0.0389、盈亏平衡单边费率4.1458bps，建议回测复核TRIX/DMI趋势候选及KDJ_Rev，并以独立滚动验证确认后再考虑实盘。
- **应避开类型**：避免直接采用OutsideBar_Rev@LongOnly作为首选：其开发期主策略OOS为正，但Holdout Sharpe为-0.7501且最大回撤为0.2988，存在明显样本外失效风险。不要将单一开发期高Sharpe的TRIX或DMI结果视为已验证优势；Holdout模式Sharpe仅0.0389，盈亏平衡单边费率4.1458bps，仅适合低手续费/极低滑点账户。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=38` ｜ `mean_reversion=48` ｜ `breakout=43` ｜ `volume_combo=40`
- **优先大类**：均值回归与单手区间网格, 突破与波动 ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：开发期静态候选中KDJ_Rev@LS的Sharpe为0.905、Calmar为0.943，ATR_Breakout_Rev@LS的Sharpe为0.993；但开发期Walk-Forward整体OOS Sharpe为-0.2315、Calmar为-0.0839、证据等级D_No_Edge，Holdout模式Sharpe为-0.1915，最后策略Sharpe为-1.2867、年化收益率为-0.1865、最大回撤为0.3258。静态候选的高表现未转化为稳定样本外优势，当前不建议提拔具体策略，可仅保留反转类候选作后续研究。
- **应避开类型**：暂避将开发期静态榜单中的KDJ_Rev、ATR_Breakout_Rev或DMA直接作为实盘首选：尽管其开发期静态Sharpe分别达到0.905、0.993和0.873，但整体Walk-Forward与Holdout均偏负，存在明显样本外失效及候选筛选偏差风险。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，建议先推进日线候选的独立复核，而非直接实盘；重点比较TRIX、DMI与KDJ_Rev在滚动样本及严格费用滑点假设下的稳定性。日线Holdout模式盈亏平衡单边费率为4.1458bps，仅适合低手续费/极低滑点账户。小时线Walk-Forward等级为D_No_Edge且Holdout为负，暂不提拔，维持观察。
- **风险提示**：日线开发期主策略OutsideBar_Rev@LongOnly的OOS Sharpe为0.408，但Holdout Sharpe为-0.7501、年化收益率为-0.1161、最大回撤为0.2988，开发期与Holdout不一致，存在过拟合或状态切换风险。
- **风险提示**：日线Holdout模式Sharpe仅0.0389、Calmar为0.0314，盈亏平衡单边费率为4.1458bps；低于6bps，仅适合低手续费/极低滑点账户。
- **风险提示**：小时线Walk-Forward OOS Sharpe为-0.2315、证据等级D_No_Edge；Holdout模式Sharpe为-0.1915，最后策略最大回撤为0.3258，目前缺乏可提拔的样本外证据。
- **风险提示**：小时线night_open_gap_share为0.5191，夜盘开盘跳空占比高；跳空、波动聚集及影线结构可能使小时级入场和止损执行偏离回测假设。

---

# 豆粕主连（KQ.m@DCE.m）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1day`
- **性格标签**：`高流动性低效率` · `小时反转频繁` · `夜盘跳空敏感` · `日线空头突破可观察` · `静态回归优势难兑现`
- **一句话总结**：豆粕双周期均缺乏显著长记忆趋势，小时线虽有反转统计特征但滚动与盲测均未兑现；实盘扩指标宜优先观察日线正向空头OutsideBar，均值回归候选仅作补充验证。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线18880根，均为Standard_Holdout，has_quality_alert均为false，开发与Holdout质量标记均为Clean，无短历史或异常停盘降级依据。日线平均成交量983662.99、平均收盘持仓1360195.72；小时线分别为136816.68和1349550.52，整体成交活跃。开发期平均成交量分别为956623.63和131380.61。日线零成交比例0.0，小时线0.0004，未触发质量警报；但成交活跃不能替代盘口深度、实际滑点与容量验证。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4983，vr_5/vr_20为0.9774/0.9745，对应p值0.5969/0.7965，不能据此认定显著均值回归；er_20_mean为0.2506，runs_z为1.5833、p值0.1133，体现路径效率有限但反转证据不强。小时线hurst_dfa为0.4977，vr_5/vr_20为0.9798/0.9647，对应p值0.2769/0.3909，同样接近随机游走；er_20_mean为0.2604，runs_z为4.7606、runs_p记录为0.0，显示涨跌符号交替较明显，但不等于存在可交易的净收益。两周期dev20_adf_p均为0.0，只支持该偏离序列的平稳性，不能直接推出所有回归策略有效。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.2168和0.2212，overnight_var_ratio分别为0.3331和0.4576，跳空贡献不可忽视。小时线存在夜盘，night_cc_var_share为0.4405、night_open_gap_share为0.5421，夜盘及其开盘跳空是重要风险来源。日线与小时线wick_ratio_med分别为0.5556和0.5714，影线占比偏高，追价突破和紧止损容易受到往返扰动。收益偏度分别为-1.6135和-3.6432，提示应特别防范负向尾部冲击。
- **量仓博弈与投机度**：日线spec_ratio_med为0.6792，小时线为0.082；周期聚合尺度不同，不宜据此直接判定哪个周期投机更强。corr_ret_doi分别为-0.071和-0.0885，收益与持仓变化仅呈弱负相关；corr_doi_next_ret分别为0.0088和-0.0051，未显示稳定的持仓变化领先方向优势。corr_vol_absret分别为0.2981和0.4249，放量更适合作为波动及执行风险提示，而非直接买卖方向信号。量价共振类仍需策略自身的样本外证据。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=63` ｜ `breakout=73` ｜ `volume_combo=40`
- **优先大类**：breakout, mean_reversion ｜ **正反向**：`正向` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：首选观察突破类OutsideBar@ShortOnly，而非泛化为所有趋势指标做空有效。其静态候选Sharpe为0.811、Calmar为1.063、21笔交易、be_bps为121.21；它也是最新折策略，Holdout Sharpe为0.2834、Calmar为0.2341、11笔交易、盈亏平衡单边费率25.4273 bps，方向上保持正收益且有一定摩擦空间。滚动WF整体Sharpe仅0.2268、Calmar为0.0922，主策略为mr_like的CCI@LS，因此不能把整段WF业绩全部归于OutsideBar。第二梯队为均值回归类KDJ_Rev@LS和ZScore_Revert@LongOnly，静态Sharpe分别为0.711和0.62，但缺少各自独立Holdout结果，只宜补做冻结参数验证。趋势库中的SAR_Rev实际为mr_like，不能作为正向趋势持续性的证据；各类评分为证据适配判断，并非收益预测。
- **应避开类型**：避免将静态OutsideBar@LS的Sharpe 0.898直接视为已完成独立盲测的首选，也不要照搬开发期主策略或众数路径：hold_mode_sharpe为-0.9723、Calmar为-0.4853，反映选择不稳定及过拟合风险；该模式路径与最新折策略路径并不一致，不能归因于OutsideBar@ShortOnly。现有DKX多头、TRIX多空、HCL多头、MACD多头缺少本次输入中的逐项WF与Holdout表现，既不直接否定，也不据此扩仓。OBV@ShortOnly仅有静态Sharpe 0.488，量价类证据较薄。经典KDJ、DPO、RSI交叉版不能与其_Rev版本混同；区间网格亦无直接候选证据，不宜自动推广。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge`）
- **四大类适配分 (0-100)**：`trend=23` ｜ `mean_reversion=34` ｜ `breakout=25` ｜ `volume_combo=8`
- **优先大类**：mean_reversion ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前不建议上线小时策略，仅保留均值回归方向的模拟研究。滚动WF以OutsideBar_Rev@LS为主、最新折为SAR_EMA120_Rev@LS，但整体OOS Sharpe为-0.3234、Calmar为-0.1303，3 bps净损益为-1546.57，dev_be_bps为0.0；最新折策略Holdout Sharpe进一步降至-1.4482、Calmar为-0.5038，hold_last_be_bps为0.0，缺乏可部署优势。若重新研究，可先模拟ZScore_Revert@LongOnly，其静态Sharpe为0.818、102笔交易、be_bps为10.35，但无该候选独立Holdout验证。KDJ_Rev@LS虽有静态Sharpe 1.029，却有1083笔交易且be_bps仅4.46，仅适合低手续费/极低滑点账户，不能凭静态排名提拔。趋势库Supertrend_Rev与突破库Donchian_Filtered_Rev、Turtle_Rev均属mr_like行为，不应解读为正向追趋势或追突破有效。
- **应避开类型**：优先避开SAR_EMA120_Rev@LS：静态Sharpe 0.748、胜率0.791，但最新折Holdout Sharpe为-1.4482，即便Holdout胜率0.625也未形成盈利，存在明显的静态筛选过拟合或样本外失效风险。OutsideBar_Rev@LS所属滚动路径整体为负，不宜凭回归性格强行上线。KDJ_Rev@LS及KDJ_Rev@ShortOnly的be_bps分别为4.46和5.3，仅适合低手续费/极低滑点账户；这一成本条件也不构成上线许可。开发与Holdout路径的盈亏平衡费率均为0.0，说明低成本本身无法挽救当前负收益。正向趋势、正向突破以及网格策略均缺少足够的独立正收益证据。

## 三、行动建议与风险提示
- **实盘台账建议**：当前已实盘，建议采用“日线小规模扩指标验证、小时线暂缓”的台账动作：对现有DKX多头、TRIX多空、HCL多头、MACD多头逐项补齐同口径滚动OOS、独立Holdout及实盘费用滑点核验，不能因本次未列出其成绩而直接淘汰。新增指标优先将日线OutsideBar@ShortOnly作为低权重影子组合或模拟跟踪候选，冻结规则后检验增量收益、与现有多头策略的相关性和夜盘风险，通过后再考虑实盘扩充；KDJ_Rev@LS与ZScore_Revert@LongOnly列入第二梯队复测。小时线按P3暂缓/避雷管理，不以静态高Sharpe替换现有实盘指标。
- **风险提示**：日线滚动WF仅20笔交易、Sharpe为0.2268，HAC p值0.6679，尚不足以证明统计显著优势；最新折策略Holdout也仅11笔交易，不能因费率余量较高就提高仓位。
- **风险提示**：日线最新折OutsideBar@ShortOnly的Holdout Sharpe为0.2834，低于同期Buy&Hold的0.3554，但不能仅据此否定空头策略；应结合方向限制、组合对冲价值和风险预算评估，而非要求所有单边策略跑赢持有多头。
- **风险提示**：日线hold_mode_sharpe为-0.9723，而hold_last_sharpe为0.2834；小时线对应为-0.0743和-1.4482，且两周期is_consistent_last_eq_mode均为false。策略选择路径差异显著，必须分别审计，不能挑选较优路径替代完整稳健性结论。
- **风险提示**：小时线SAR_EMA120_Rev@LS静态Sharpe为0.748，最新折Holdout Sharpe却为-1.4482，提示明显的过拟合或跨期失效风险；Holdout胜率0.625不足以抵消盈亏分布的不利影响。
- **风险提示**：小时线KDJ_Rev@LS与KDJ_Rev@ShortOnly的盈亏平衡单边费率仅4.46和5.3 bps，仅适合低手续费/极低滑点账户；当前滚动及最新折Holdout的盈亏平衡费率均为0.0，不能将低费率作为负收益策略的补救。
- **风险提示**：小时线night_open_gap_share为0.5421、overnight_var_ratio为0.4576，收益偏度为-3.6432；高成交量不消除跳空、止损滑点与负尾风险。
- **风险提示**：四大类候选表现属于静态筛选证据，不能替代每个候选的独立Holdout。尤其不能将KDJ_Rev、SAR_Rev或Donchian_Filtered_Rev的mr_like表现，泛化为同名正向版本或整类策略均有效。

---

# 郑煤主连（KQ.m@CZCE.ZC）AI 定量画像与策略适配卡

- **台账状态**：`未分类` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`零成交异常高占比` · `短周期反复震荡` · `夜盘跳空敏感` · `回归候选相对占优` · `双周期证据失效`
- **一句话总结**：郑煤日线与小时线均缺乏稳定趋势证据，静态候选更偏均值回归，但双周期均触发严重测试质量告警、最新折均空仓且无可用Holdout结果，当前应列为P3暂缓/避雷，而非依据历史均量或静态高Sharpe推进实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2625根，历史均成交量94205.16、平均持仓77807.36；小时线19042根，历史均成交量12986.48、平均持仓80475.78。开发期均成交量分别为111090.99和15282.65，但全样本零成交比例分别高达0.3794和0.383，零收益比例为0.3895和0.4166，不能据历史均值推断当前可成交性或实盘容量。虽然两周期stat_profile.has_quality_alert均为false，但实证测试均明确标记Test_Quality_Alert、test_dq_alert=Severe，应以该严重告警作为实盘准入否决项，优先排查零成交、停盘或价格停滞区间。
- **趋势持续性 vs 均值回归**：日线hurst_dfa=0.4539，vr_5=1.079、vr_20=1.1343，但对应p值0.4022和0.5271，不能确认显著趋势持续性；er_20_mean=0.2752，runs_z=0.3334、runs_p=0.7388，也不支持强方向规律。小时线hurst_dfa=0.4792，vr_5=0.9509、p=0.0534，仅接近短周期回归倾向，vr_20=1.0341、p=0.5957则接近随机；er_20_mean=0.277，runs_z=5.4067、runs_p=0.0提示符号切换偏多。两周期更适合提出回归研究假设，而非认定存在可靠回归收益；大量零成交与零收益可能扭曲这些统计特征。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.3129和0.3198，overnight_var_ratio分别为0.4332和0.4201，说明隔夜或跨时段价格变化不可忽视。小时线存在夜盘，night_cc_var_share=0.4179、night_open_gap_share=0.6，夜盘开盘跳空风险需要单独处理，但不能将0.6解释为总收益方差占比。日线与小时线wick_ratio_med分别为0.55和0.5714，结合跳跃标记71次和76次，提示影线与跳跃可能干扰追涨杀跌及止损成交；尾部峰度分别为5.4532和5.9884，不能以平滑净值或低历史回撤代替尾部风险评估。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为0.7826和0.0864，周期聚合口径不同，不宜直接据此比较投机强弱。corr_ret_doi分别为-0.097和-0.1121，收益与持仓变化仅呈弱负相关；corr_doi_next_ret分别为0.0067和0.0029，几乎不提供下一期方向信息。corr_vol_absret分别为0.3601和0.2981，成交活跃度与波动幅度有一定同向关系，但不足以证明OBV或量价共振策略具有独立方向优势。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert，Severe；P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=3` ｜ `mean_reversion=6` ｜ `breakout=4` ｜ `volume_combo=5`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：四类评分均为质量门控后的极低可部署适配分，列出的类别仅代表修复数据后的研究顺序，不构成交易推荐。3折WF主策略ADTM@LS的behavior为mr_like，Dev OOS Sharpe=-0.3771、Calmar=-0.1339，16笔交易，HAC p=0.5617，3bps净损益=-269.12，最新折为Cash_NoStrategy，当前应维持空仓。静态候选中BOLL@LongOnly的Sharpe=1.226、Calmar=1.984，但仅6笔交易；SAR_EMA120_Rev@LS的Sharpe=0.838、19笔交易，可留作数据修复后的回归研究对象。不能将这些候选的静态成绩视为WF主策略成绩，也不能因其为LongOnly而直接否定。Holdout结果为null，缺少独立盲测确认。
- **应避开类型**：当前暂停全部四类策略实盘。尤其避免将BOLL@LongOnly的6笔交易和459.05bps静态盈亏平衡费率解读为稳健高容量优势；避免继续部署Dev OOS为负的ADTM@LS。ATR_Breakout_Rev@LongOnly虽归属breakout库，但behavior=mr_like，不能据其Sharpe=0.758、仅7笔交易便推荐正向突破。SAR_EMA120_Rev同样主要体现反向回归，而非已经验证的量价趋势优势。未提供独立网格候选证据，不应由BOLL表现外推单手网格适配性。

### 小时线 `1h`（`Standard_Holdout / U_Short_or_Alert；Test_Quality_Alert，Severe；P3暂缓/避雷`）
- **四大类适配分 (0-100)**：`trend=7` ｜ `mean_reversion=10` ｜ `breakout=5` ｜ `volume_combo=2`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：四类评分均受严重质量告警压制，均值回归只是相对优先的修复后研究方向。3折WF主策略SAR@LS为trend_like，Dev OOS Sharpe=0.346、日收益口径Sharpe=0.3448、Calmar=0.1768，156笔交易，HAC p=0.5363，dev_be_bps=17.76、3bps净损益=401.07；虽有正收益，但显著性不足，且最新折为Cash_NoStrategy。静态ZScore_Fixed3@LongOnly的Sharpe=1.46、Calmar=1.142、55笔交易、be_bps=42.29，ZScore_Fixed3@LS的Sharpe=1.033、135笔交易，可作为数据修复后的第一组模拟候选；DMI@LS的Sharpe=0.686、203笔交易可作为趋势对照组。不能将静态回归候选的成绩归到WF胜出SAR上，Holdout为null亦不支持立即实盘。
- **应避开类型**：当前避开全部小时线实盘部署，以及根据静态排行榜直接切换到ZScore_Fixed3或StochRSI的做法。ATR_Breakout_Rev@LS与OutsideBar_Rev@LS的behavior均为mr_like，其Sharpe分别为0.74和0.724，只能支持反向回归候选研究，不能证明追突破有效。volume_combo仅1个Top20候选，SAR_EMA120_Rev@LongOnly的Sharpe=0.42、33笔交易，不足以支撑量价共振优先级。分类应服从具体behavior；经典KDJ、DPO、RSI交叉版不能自动解释为回归，亦不能由当前回归候选外推网格策略有效。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为未分类且无已记录策略，建议登记为数据质量待核验/P3暂缓，不进入待实盘或实盘扩指标名单。先排查双周期零成交、价格停滞及连续数据拼接问题，在可交易样本上重新计算画像、滚动WF与成本敏感性，并补足独立Holdout检验。修复期间仅做数据核验与模拟跟踪，优先观察小时线ZScore_Fixed3正向回归，日线BOLL与反向SAR_EMA120作为次级研究候选；在严重告警解除和盲测通过前保持Cash_Observe。
- **风险提示**：双周期test_validity均为Test_Quality_Alert且test_dq_alert=Severe，即使基础画像has_quality_alert=false，也必须执行P3暂缓/避雷，不能依据静态高Sharpe豁免。
- **风险提示**：日线零成交比例0.3794、小时线0.383，零收益比例分别为0.3895和0.4166。开发期均成交量111090.99和15282.65不能代表当前真实可成交规模，历史持仓均值亦不能消除成交风险。
- **风险提示**：两周期虽标记Standard_Holdout，但截至2026-10-29提供的holdout_to_2026_10_29均为null；不能声称已通过盲测，也不能评估Dev OOS与Holdout的一致性。U_Short_or_Alert在此不能直接解释为短上市历史。
- **风险提示**：日线WF dev_be_bps=0.0，低于6bps，按摩擦门槛仅适合低手续费/极低滑点账户；但其Dev OOS Sharpe=-0.3771且3bps净损益=-269.12，低费率也不足以构成推荐理由。
- **风险提示**：小时线WF dev_be_bps=17.76虽高于6bps，仍不能抵消严重数据告警；Dev OOS Sharpe=0.346、HAC p=0.5363，不构成显著稳健优势。
- **风险提示**：日线BOLL@LongOnly仅6笔、ATR_Breakout_Rev@LongOnly仅7笔交易；静态高Sharpe及高be_bps具有明显小样本和筛选偏差风险，缺少Holdout时不应将其认定为已验证优势。
- **风险提示**：两周期最新折均选择Cash_NoStrategy，non_cash_fold_ratio均为0.667；这不支持当前仍存在持续可部署信号。
- **风险提示**：日线与小时线oos_max_dd_pct分别为0.0011和0.0015，但在零成交高占比及严重质量告警背景下，不能把很小的记录回撤视作真实低风险。
- **风险提示**：小时线night_open_gap_share=0.6、night_cc_var_share=0.4179，夜盘开盘跳空与非连续成交可能使实际止损及滑点偏离回测假设；量仓下一期收益相关性仅0.0029，也不足以提供可靠方向过滤。

---

# 钯主连（KQ.m@GFEX.pd）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`短历史待验证` · `样本空头占优` · `隔夜跳空主导` · `低持续性多毛刺` · `反向信号有潜力`
- **一句话总结**：钯主连在当前短样本中呈现下行背景、隔夜方差占优与弱持续性，小时MACD正向空头及日线BBI反向空头具有开发期优势，但双周期均无独立Holdout，只宜优先模拟跟踪而非直接实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线222根、小时线1108根，样本均始于2025-11-27，历史不足1.5年。日线均成交量10861.17、平均收盘持仓8713.34；小时线均成交量2176.15、平均收盘持仓8794.19，具备一定交易活跃度，但缺少盘口深度和实际滑点数据，不能据此认定大资金容量充裕。双周期零成交比例均为0.0、has_quality_alert均为false，测试质量标记均为Clean；小时零收益比例0.0217，不构成输入所标记的数据质量警报。主要限制是短历史，而非停盘或零成交异常。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4828，vr_5为0.9703、p值0.8899，vr_20为0.64、p值0.3911，er_20_mean为0.2137，runs_z为1.1932、p值0.2328，显示路径效率偏低且有弱回归倾向，但不足以确认显著均值回归。小时hurst_dfa为0.502，vr_5为1.0067、p值0.9201，vr_20为0.9877、p值0.9515，er_20_mean为0.2807，runs_z为0.5168、p值0.6053，更接近弱可预测的随机波动，虽效率高于日线，也不支持强趋势定性。日线与小时年化收益均值分别为-0.5182和-0.5264，仅说明当前样本下行背景；空头策略有效性仍须逐项验证，不能等同于稳定的趋势持续性。
- **波动、夜盘跳空与毛刺**：日线与小时vol_yz_ann分别为0.5665和0.5692，overnight_var_ratio分别为0.6108和0.5974，表明隔夜或跨交易时段跳空是重要波动来源。小时明确无夜盘，night_cc_var_share和night_open_gap_share均为0.0，不能将高隔夜方差解释为夜盘交易主导；日线未提供夜盘开盘跳空占比。双周期wick_ratio_med分别为0.5703和0.5882，影线占比较高，追价突破与紧止损容易受到毛刺干扰。小时收益偏度-1.0096、缩尾尾部峰度4.1194，且记录75次跳跃标记，需重视向下尾部和跨时段止损滑移；两个周期ARCH检验p值均为0.0，提示波动聚集。
- **量仓博弈与投机度**：日线spec_ratio_med为0.6221，小时为0.1009，反映各自统计频率下的成交持仓周转特征，不宜将频率差异直接解释为投机者结构变化。日线corr_ret_doi为0.1663、corr_doi_next_ret为0.0372；小时分别为0.1372和-0.0169，量仓变化对下一期收益的线性指示较弱，不支持把增仓简单视作明确方向信号。corr_vol_absret日线为0.4556、小时为0.5541，成交放大更明显地伴随波动放大，但不等于OBV等量价方向策略已获验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert；Clean，非质量警报；仅有开发期探索样本，尚缺独立 Holdout 检验`）
- **四大类适配分 (0-100)**：`trend=56` ｜ `mean_reversion=59` ｜ `breakout=42` ｜ `volume_combo=28`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先模拟BBI_Rev@ShortOnly，参数(3,6,12,24)(def)：仅1折WF的OOS Sharpe为1.5627、Calmar为4.287、交易7笔、胜率0.7143，HAC p值0.4649，尚无显著性和跨阶段稳定性保障。dev_be_bps为62.35，dev_avg_volume为10861.17，开发期3bps净盈亏为26.18，账面摩擦容忍度并非主要短板。BBI按策略库归入trend，但该_Rev版本的behavior为mr_like，应按反向回归逻辑理解。均值回归类可并行模拟KDJ_Rev@ShortOnly，其静态候选Sharpe为5.874、Calmar为31.188，但仅7笔交易，不能以静态高分替代WF验证。趋势类AROON@LS静态Sharpe为4.568，但仅3笔交易，只作次级观察。上述评分已按短历史降级，不代表实盘置信度。
- **应避开类型**：暂不将台账中的GUPPYMA空头直接转为实盘：输入未提供该策略的独立业绩，不能确认其有效，也不能断言其失效。避免仅凭静态排名追逐AROON@LS、DMI@LS等极少交易的高Sharpe结果。DPO@ShortOnly虽归入mean_reversion库类，但behavior为trend_like，不能作为回归机制已获验证的证据。突破类前三例均为_Rev且behavior为mr_like，不支持据此推荐正向追突破；量价类仅有OBV_Rev@ShortOnly进入前20且仅4笔交易，不宜优先部署。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert；Clean，非质量警报；仅有开发期探索样本，尚缺独立 Holdout 检验`）
- **四大类适配分 (0-100)**：`trend=62` ｜ `mean_reversion=57` ｜ `breakout=43` ｜ `volume_combo=15`
- **优先大类**：trend, mean_reversion ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：以正向MACD@ShortOnly作为首位模拟基准，参数(12,26,9)(def)：仅1折WF的OOS Sharpe为2.07、OOS日频Sharpe为2.5266、Calmar为7.6081，交易10笔、胜率0.5，HAC p值0.194；dev_be_bps为75.62，dev_avg_volume为2176.15，开发期3bps净盈亏为43.21。其开发期表现强于日线WF主策略，但仍缺独立验证。反向AROON_Rev@ShortOnly可作对照，静态Sharpe为5.831、Calmar为28.939、交易9笔；它按库归属trend，实际behavior为mr_like，不能称作趋势追随成功。均值回归类可跟踪ATRBandGrid@ShortOnly，静态Sharpe为3.773、交易7笔；ZScore_Fixed3@LS可作双向对照，静态Sharpe为3.858、交易22笔、be_bps为22.09。正反皆可仅表示保留独立模拟分支，不表示两个方向均已得到稳健验证。
- **应避开类型**：避免用AROON_Rev、Supertrend_Rev或DMA_Rev的静态高Sharpe直接替换WF选出的MACD，它们主要是mr_like且交易样本有限。突破类入围例子均为反向版本，不应外推为正向追突破优势。volume_combo前20入围数为0，缺少优先配置依据，但也不能据此认定全部量价策略必然无效。避免无风控地扩大单手区间网格或逆势累积空头风险，当前下行样本不足以证明未来上涨阶段仍可生存。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待实盘，建议暂缓将日线GUPPYMA空头直接上线，先模拟跟踪小时MACD@ShortOnly与日线BBI_Rev@ShortOnly，并保留原GUPPYMA作为待补测对照，而非依据缺失数据直接淘汰。小时反向AROON与日线反向KDJ仅作为并行探索分支，区分WF主策略和事后静态候选，不因排行榜高分频繁换指标。双周期仅有开发期探索样本，尚缺独立 Holdout 检验；冻结参数与成本口径后积累新的样本外记录，再决定是否替换台账指标并进入小规模实盘。
- **风险提示**：双周期均为ShortHistory_Exploratory、U_Short_or_Alert，仅1折WF，Holdout均为null；日线222根、小时1108根不能替代跨市场状态的独立验证。当前没有Dev与Holdout一致性证据，也不能将Holdout缺失解释为通过盲测。
- **风险提示**：日线WF仅7笔交易、HAC p值0.4649；小时WF仅10笔交易、HAC p值0.194。正Sharpe尚不足以确认统计显著性，静态候选高分存在小样本和多重筛选过拟合风险。
- **风险提示**：日线KDJ_Rev@ShortOnly静态Sharpe为5.874但仅7笔交易，AROON@LS为4.568但仅3笔；小时AROON_Rev@ShortOnly为5.831但仅9笔，不能将这些成绩视为可持续收益承诺。
- **风险提示**：日线与小时Buy&Hold OOS Sharpe分别为-2.53和-2.665，提示样本有明显下行背景。ShortOnly不应因单边属性被否定，但也必须检验上涨阶段的停手机制与回撤，避免把阶段性空头暴露误判为稳定择时能力。
- **风险提示**：日线与小时隔夜方差占比分别为0.6108和0.5974，而小时无夜盘、夜盘开盘跳空占比为0.0；跨时段跳空风险无法靠盘中止损完全消除，不能误标为夜盘流动性优势。
- **风险提示**：主策略dev_be_bps分别为62.35和75.62，所列候选中最低为小时ZScore_Fixed3@LS的22.09，均未触发低于6bps的低费率账户限定；但这些是开发期估计，缺少Holdout成本验证和实际盘口冲击测试，不能据此承诺容量或真实抗滑点能力。
- **风险提示**：小时OOS最大回撤字段显示0.0，日线为0.0001，且基于500k口径的年化收益字段分别仅为0.0003和0.0002；不应将显示精度下的微小回撤或较高Calmar解释为近乎无风险，也不能忽略仓位与资金口径差异。

---

# 铁矿主连（KQ.m@DCE.i）AI 定量画像与策略适配卡

- **台账状态**：`待实盘` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`均暂不推荐`
- **性格标签**：`低效率交替震荡` · `夜盘开盘跳空集中` · `负偏尾部风险` · `日线回归偏空候选` · `小时趋势样本外衰减`
- **一句话总结**：铁矿双周期整体接近随机游走且符号交替明显，日线偏空回归候选相对占优、小时趋势候选开发期亮眼但独立检验未兑现，当前不宜将台账中的小时DKX做多直接转入实盘。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时18880根，平均成交量分别为724930.28和100829.82，平均持仓量分别为616992.05和610259.44，整体具备较好的成交与持仓基础，但均值不能替代具体时段盘口和容量检验。开发期平均成交量分别为802075.34和111100.4。日线零成交比例0.0、小时0.0004，两个周期has_quality_alert均为false，开发与Holdout质量均为Clean；均属Standard_Holdout，问题在于样本外优势不足，而非质量异常或历史过短。
- **趋势持续性 vs 均值回归**：日线与小时hurst_dfa分别为0.4891和0.4924，均接近0.5；日线VR5/VR20为1.0243/0.9744，对应p值0.6302/0.8254，小时为0.9823/1.0314，对应p值0.3326/0.4604，均未给出显著的持续或回归证据。ER20均值分别为0.2368和0.2519，路径效率偏低；runs_z分别为3.1163和5.305，结合p值0.0018和0.0，支持涨跌符号交替偏多，而不等于存在稳定可交易的均值回归。日线静态前20中均值回归类占10席，小时趋势类占12席，说明局部策略适配存在周期差异，但不能据此覆盖Walk-Forward弱证据。
- **波动、夜盘跳空与毛刺**：日线与小时vol_yz_ann分别为0.3738和0.3794，overnight_var_ratio分别为0.1856和0.2197，跳空风险不可忽略。小时夜盘收益方差占比night_cc_var_share为0.392，night_open_gap_share为0.6869，提示夜盘开盘跳空较集中，不能将后者解释为夜盘总方差占比。日线与小时wick_ratio_med为0.5376和0.5714，影线较多，追价和紧止损容易受到往返波动干扰。收益偏度分别为-0.8334和-1.8051，小时负偏更突出，做多及逆势回归均须防范下行尾部风险。
- **量仓博弈与投机度**：日线与小时spec_ratio_med分别为1.0656和0.1293，统计频率不同，不宜直接据此认定小时投机程度更低。corr_ret_doi分别为-0.0648和-0.0374，收益与增仓仅呈弱负相关；corr_doi_next_ret为0.0099和0.0002，未显示实用的下一期方向预测能力。corr_vol_absret分别为0.2485和0.4088，小时放量与绝对波动的同步性更强，量能更适合作为波动或执行风险过滤条件，而非直接解释为方向信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=48` ｜ `breakout=36` ｜ `volume_combo=30`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：仅作为模拟研究排序，优先检验正向ZScore_Fixed3@ShortOnly与ZScore_Revert@ShortOnly：静态开发候选Sharpe分别为1.171和1.121、Calmar为1.116和1.148、盈亏平衡单边费率为87.69和137.93 bps，但仅17笔和14笔交易，且未提供这些候选各自的独立Holdout结果。突破类只保留反做、实际行为为mr_like的Donchian_Filtered作为对照，不代表支持常规追突破。开发期WF主策略为Donchian_Filtered_Rev@LS，整体OOS Sharpe仅0.16、HAC p值0.765；Holdout mode口径Sharpe为1.1167、Calmar为0.9999、盈亏平衡费率48.2336 bps，但该口径与末折策略不一致，不能外推为偏空ZScore候选已获验证。ShortOnly是后续验证优先方向，不是立即实盘指令。
- **应避开类型**：避免仅凭静态排名直接上线偏空ZScore，亦避免把反做AROON或Donchian的收益解释为正向趋势、突破能力。AROON_Rev虽归trend库，输入行为是mr_like；Donchian_Filtered_Rev虽归breakout库，输入行为同为mr_like。末折OBV_Rev@LS的Holdout Sharpe仅0.3434、Calmar为0.3671，尚不足作为稳健首选；不因其弱于mode口径就临时切换策略，以免产生选择偏差。

### 小时线 `1h`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=30` ｜ `mean_reversion=21` ｜ `breakout=8` ｜ `volume_combo=25`
- **优先大类**：trend, volume_combo ｜ **正反向**：`正向` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：暂不实盘，正向趋势和量价组合仅保留为模拟对照。静态候选DKX@LS的Sharpe为0.879、Calmar为0.792、278笔交易，DKX@ShortOnly的Sharpe为0.772、139笔交易，但滚动WF整体OOS Sharpe为-0.1543、HAC p值0.7733、558笔交易，3 bps净收益为-414.08。末折DKX@LS在2832根小时Holdout中Sharpe降至-0.0022、Calmar为-0.0016、144笔交易、盈亏平衡费率0.0 bps，未兑现开发期优势。OBV@LS虽有静态Sharpe 0.699、599笔交易和8.76 bps费率空间，但缺少该候选独立Holdout证据，不宜替代DKX直接上线。
- **应避开类型**：暂停台账中的DKX做多：输入提供的是DKX@LS与DKX@ShortOnly证据，不能外推支持LongOnly；DKX@LS开发期静态优势在Holdout接近归零，存在选择过拟合或阶段失效风险。避免以ADTM@LS的Holdout mode Sharpe 0.617单独支持上线，因为WF整体为负，且mode盈亏平衡费率仅1.8488 bps，仅适合低手续费/极低滑点账户，仍不构成可交易证明。避免常规突破优先配置，该类未进入静态前20，但这也不等于全部突破策略已被证伪。均值回归库中的CCI_Rev和经典DPO在输入中均为trend_like，不能误当作区间回归证据，也不能据此推广单手网格。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账为待实盘，建议暂缓小时DKX做多转实盘，不直接扩指标或替换为静态排名更高的候选。两个周期均为D_No_Edge，此处P3源于交易优势不足而非数据质量异常。研究资源优先投向日线偏空ZScore回归候选，并以Donchian_Filtered_Rev@LS作跨方向对照；冻结规则后先模拟跟踪，再获取候选自身的新增独立样本与真实成本表现。小时DKX仅保留模拟对照，不将多空或空头结果迁移为做多结论。
- **风险提示**：两个周期均只有3折WF且证据等级为D_No_Edge；日线OOS Sharpe 0.16、HAC p值0.765，小时OOS Sharpe -0.1543、HAC p值0.7733，均缺乏稳健显著性。
- **风险提示**：小时DKX@LS静态开发Sharpe 0.879，但末折Holdout Sharpe为-0.0022，说明静态筛选优势未延续，须警惕选择过拟合与阶段失效；输入没有DKX@LongOnly的独立绩效。
- **风险提示**：小时WF dev_be_bps和末折hold_last_be_bps均为0.0；mode虽有Sharpe 0.617，但费率空间仅1.8488 bps，仅适合低手续费/极低滑点账户。零费率空间意味着尚无正向成本缓冲，而非零成本即可获利。
- **风险提示**：两个周期is_consistent_last_eq_mode均为false。日线末折Holdout Sharpe为0.3434，而mode为1.1167；小时末折为-0.0022，而mode为0.617。不同策略口径不能拼接为同一条稳定业绩，事后只挑较优口径会放大选择偏差。
- **风险提示**：日线偏空ZScore_Fixed3和ZScore_Revert静态交易数仅17和14，Sharpe 1.171和1.121仍受小样本影响；未提供其各自Holdout结果，不应视为已验证的首选实盘策略。
- **风险提示**：小时night_open_gap_share为0.6869、收益偏度为-1.8051，日线收益偏度为-0.8334；夜盘开盘跳空与负偏尾部可能使止损成交和模拟滑点假设失真。
- **风险提示**：日线与小时Holdout买入持有Sharpe分别为-0.4168和-0.6253，存在阶段性偏空背景。空头策略应按自身成本后收益与跨样本稳定性评价，不能仅因单边结构否定，也不能因战胜负收益基准就认定存在可靠优势。

---

# 铂主连（KQ.m@GFEX.pt）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`历史样本偏短` · `日线空头结构占优` · `小时线突破候选突出` · `跳空方差占比较高` · `量价波动关联明显`
- **一句话总结**：铂的日线开发期候选偏向空头与均值回归，小时线静态候选偏突破，但两周期均仅有开发期探索样本、缺乏独立 Holdout 检验，现阶段宜模拟跟踪而非直接提拔。

## 一、微观统计画像归因
- **流动性与数据质量**：日线均成交量为15616.96、平均收盘持仓量为16859.79；小时线均成交量为3129.03、平均收盘持仓量为16988.05。两周期 zero_vol_ratio 均为0且 has_quality_alert 均为false，输入未显示零成交质量告警；但样本均不足一年半，证据等级均为U_Short_or_Alert，不能据此视为已充分验证的流动性与交易性。
- **趋势持续性 vs 均值回归**：日线 hurst_dfa 为0.4852，vr_5为1.0227、vr_20为0.7349，er_20_mean为0.2025，runs_z为0.0923，整体未显示强趋势持续性，较长尺度有一定回归特征。小时线 hurst_dfa 为0.5104，vr_5为1.0515、vr_20为0.9994，er_20_mean为0.2786，runs_z为1.034；持续性指标略偏中性，小时线的静态候选中突破策略较突出，但单折开发样本不足以确认稳定趋势。
- **波动、夜盘跳空与毛刺**：日线 vol_yz_ann 为0.5881，overnight_var_ratio 为0.5829，vol_intraday_ann 为0.368、vol_gap_ann 为0.435，night_open_gap_share 未提供；wick_ratio_med 为0.5519。小时线 vol_yz_ann 为0.582，overnight_var_ratio 为0.602，vol_intraday_ann 为0.3556、vol_gap_ann 为0.4374，wick_ratio_med 为0.5741；小时线 has_night_session 为false，night_open_gap_share 为0.0。两周期 arch_lm5_p 均为0.0，波动聚集明显；小时线 jump_flag_count 为76，且 tail_kurt_winsor 为5.2221，需警惕尖峰与尾部风险。
- **量仓博弈与投机度**：日线 spec_ratio_med 为0.4702，corr_ret_doi 为0.2179，corr_doi_next_ret 为0.0325，corr_vol_absret 为0.5476；小时线对应为0.0763、0.1654、-0.0203、0.5765。量价绝对波动相关性在两周期均为正，小时线更高；持仓变动与当期收益呈正相关，但对下一期收益的相关性接近日线弱正、小时线弱负，尚无明显可据以确认的领先持仓信号。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert；仅有开发期探索样本，尚缺独立 Holdout 检验`）
- **四大类适配分 (0-100)**：`trend=48` ｜ `mean_reversion=62` ｜ `breakout=30` ｜ `volume_combo=35`
- **优先大类**：均值回归与单手区间网格, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：暂以模拟跟踪为主。开发期主策略为KDJ_Rev@ShortOnly，OOS Sharpe为2.2306、Calmar为6.5945、8笔交易、胜率0.625；但仅1个fold，HAC p值为0.1851，年化收益为0.0004，且无Holdout。静态候选中PercentStepGrid@ShortOnly Sharpe为2.813、盈亏平衡单边费率为69.04 bps；趋势类MA_Cross_Rev@ShortOnly与BBI@ShortOnly也进入前列，反映方向与行为并不单一。日线dev_be_bps为68.86，不属于低于6 bps的低费率红线。
- **应避开类型**：避免将单个fold的高Sharpe或少量交易直接视为稳定优势；暂不把单一正向趋势、反向均值回归或单边空头候选作为实盘定论。Buy-and-Hold开发期OOS Sharpe为-0.794、Calmar为-1.161，但这不能单独否定ShortOnly策略。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert；仅有开发期探索样本，尚缺独立 Holdout 检验`）
- **四大类适配分 (0-100)**：`trend=52` ｜ `mean_reversion=50` ｜ `breakout=60` ｜ `volume_combo=15`
- **优先大类**：突破与波动, 趋势跟踪 ｜ **正反向**：`正反皆可` ｜ **方向模式**：`LS`
- **大致推荐策略**：仅建议模拟观察OutsideBar@LS及同类突破候选，不建议直接提拔：开发期静态候选OutsideBar@LS Sharpe为3.851、Calmar为24.32、17笔交易，但盈亏平衡单边费率为105.02 bps；主Walk-Forward策略AROON_Rev@ShortOnly的OOS Sharpe仅0.1299、Calmar为0.1828，7笔交易，HAC p值为0.9506，且无Holdout。小时线dev_be_bps为5.89，低于6 bps，仅适合低手续费/极低滑点账户。
- **应避开类型**：避免依据OutsideBar等静态候选的开发期高Sharpe直接实盘化；其与主Walk-Forward结果缺少一致性验证，且成本盈亏平衡门槛较高。量价共振类在前20候选中为0个，暂不优先配置。

## 三、行动建议与风险提示
- **实盘台账建议**：台账状态为待回测。两个周期均属于ShortHistory_Exploratory，只有1个Walk-Forward fold且holdout_to_2026_10_29为空；建议先对日线KDJ_Rev@ShortOnly、PercentStepGrid@ShortOnly及小时线OutsideBar候选做模拟跟踪与后续独立检验，不提拔为实盘指标。
- **风险提示**：两个周期均缺少独立Holdout，开发期表现不能作为样本外稳定性的证据。
- **风险提示**：日线主策略仅8笔交易，OOS HAC p值为0.1851；小时线主策略仅7笔交易，OOS Sharpe为0.1299且HAC p值为0.9506，统计证据有限。
- **风险提示**：小时线OutsideBar@LS开发期Sharpe为3.851，但主Walk-Forward策略表现弱，存在候选筛选偏差或过拟合风险。
- **风险提示**：小时线dev_be_bps为5.89，低于6 bps，仅适合低手续费/极低滑点账户；静态OutsideBar@LS的be_bps为105.02，交易成本承受能力与主策略指标差异明显。
- **风险提示**：小时线jump_flag_count为76、tail_kurt_winsor为5.2221，且corr_vol_absret为0.5765，需关注跳跃与波动放大对回测和执行的影响。

---

# 铝合金主连（KQ.m@SHFE.ad）AI 定量画像与策略适配卡

- **台账状态**：`已实盘` ｜ **推进优先级**：`P2低费率备选` ｜ **优选周期**：`1h`
- **性格标签**：`短历史探索型` · `短周期均值回归倾向` · `夜盘开盘跳空主导型` · `量仓驱动较弱` · `反向策略占优`
- **一句话总结**：铝合金日线与小时线均呈低效率、偏反转的统计特征，当前开发期结果以_Rev策略占优，其中1h的RSI_Rev与OBV_Rev更具交易样本和成本优势，但因尚无独立Holdout应以扩指标和模拟跟踪为主。

## 一、微观统计画像归因
- **流动性与数据质量**：日线338根、小时线3004根，两个周期zero_vol_ratio均为0，说明样本内无零成交断层；日均成交量7144.22、平均收盘持仓量12828.12，小时均成交量803.84、平均收盘持仓量12917.17，小时线成交连续性较好但单根成交量明显低于日线。两个周期has_quality_alert均为false，test_validity均为Valid_OOS_Positive且test_dq_alert为Clean，但data_tier均为ShortHistory_Exploratory，当前仅有开发期探索样本，尚缺独立Holdout检验。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.4357、vr_5为0.8675、vr_20为0.5799，er_20_mean仅0.1791，runs_z为0.3657且runs_p为0.7146，整体不支持强趋势持续，20期尺度存在较明显反持续和均值回归倾向。小时线hurst_dfa为0.4462、vr_5为0.8726且p值为0.0256、vr_20为0.7618且p值为0.0812，er_20_mean为0.2170、acf_1为-0.0611；runs_z为4.48且runs_p为0，说明序列结构显著偏离随机，但结合VR低于1和负一阶自相关，更适合优先考察反转型策略而非直接追趋势。两个周期dev20_adf_p均为0.0，也支持价格偏离存在回归建模空间。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.1697，vol_intraday_ann为0.1315，vol_gap_ann为0.0565，overnight_var_ratio为0.1558，night_open_gap_share未提供且jump_flag_count为1，整体波动中日内波动占主导但仍存在跳空。日线wick_ratio_med为0.6066，存在一定上下影线和毛刺。小时线vol_yz_ann为0.1758、vol_intraday_ann为0.1488、vol_gap_ann为0.0672，overnight_var_ratio为0.1695；night_cc_var_share为0.4316而night_open_gap_share达到0.6227，说明夜盘开盘跳空对小时线风险贡献突出。小时线jump_flag_count为2、wick_ratio_med为0.5556，需防范夜盘开盘和影线造成的反向信号磨损；两个周期arch_lm5_p均为0.0，波动存在显著聚集性。
- **量仓博弈与投机度**：日线spec_ratio_med为0.4632，corr_ret_doi为0.1147、corr_doi_next_ret为0.1383，量仓变化与收益及下一期收益均为弱正相关；corr_vol_absret为0.4484，成交量变化与绝对收益的联动较明显。小时线spec_ratio_med仅为0.0423，corr_ret_doi为0.0882、corr_doi_next_ret为0.0016，量仓对下一期收益几乎没有预测关联，但corr_vol_absret为0.4963，成交量更像是波动放大器而非方向信号。综合看，日线量仓信息相对更有解释力，小时线不宜仅依靠持仓变化做方向判断。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`ShortHistory_Exploratory / U_Short_or_Alert`）
- **四大类适配分 (0-100)**：`trend=65` ｜ `mean_reversion=76` ｜ `breakout=67` ｜ `volume_combo=28`
- **优先大类**：mean_reversion, breakout ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先回测和小规模模拟SAR_Rev@LS，开发期primary_strategy_full即为该策略，OOS Sharpe为2.0951、Calmar为6.5155、胜率70%、交易10笔、dev_be_bps为42.42；分类结果中ATRBandGrid@LS的Sharpe为2.724、Calmar为7.485，Donchian_Filtered_Rev@LongOnly的Sharpe为3.081、Calmar为10.345，但对应交易数仅4至5笔，证据有限。日线Buy&Hold OOS Sharpe为-0.058、Calmar为-0.111、total_pnl为-55.0，不能据此否定反向或单边反转策略，但目前仅有1个Walk-Forward fold，且尚缺独立Holdout，建议先模拟跟踪。
- **应避开类型**：避免把正向趋势跟踪、正向突破和volume_combo作为日线首选；开发期Top20中trend虽有11个、mean_reversion有6个、breakout有3个，但高排名示例几乎均为behavior为mr_like的_Rev策略，volume_combo进入Top20数量为0。Donchian_Filtered_Rev@LongOnly和Turtle_Rev@LS虽然Sharpe分别为3.081和2.855，但交易数分别仅5笔和4笔，不宜直接据此实盘扩仓。

### 小时线 `1h`（`ShortHistory_Exploratory / U_Short_or_Alert`）
- **四大类适配分 (0-100)**：`trend=78` ｜ `mean_reversion=90` ｜ `breakout=68` ｜ `volume_combo=84`
- **优先大类**：mean_reversion, volume_combo ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`LS`
- **大致推荐策略**：优先围绕OBV_Rev@LS和RSI_Rev@LS扩指标。OBV_Rev@LS为primary_strategy_full，OOS Sharpe为2.3378、daily Sharpe为2.2584、Calmar为6.8589、交易94笔、胜率75.53%、最大回撤0.20%，dev_be_bps为6.54；category_top中RSI_Rev@LS开发期Sharpe为3.392、Calmar为8.827、交易218笔、胜率69.7%、be_bps为4.28，OBV_Rev@LS分类表现Sharpe为3.053、Calmar为10.106、交易107笔。RSI_Rev的be_bps低于6，明确仅适合低手续费/极低滑点账户。小时线Buy&Hold OOS Sharpe为-0.012、Calmar为-0.028、total_pnl为-15.0，反向LS方向仍有独立研究价值，但因仅有2个Walk-Forward folds且尚缺独立Holdout，当前仅有开发期探索样本，尚缺独立Holdout检验，建议先模拟跟踪。
- **应避开类型**：避免将普通正向趋势或正向突破作为默认首选，也避免仅凭少量交易的网格结果直接放大仓位。小时线Top20中trend有8个、mean_reversion有6个、breakout有3个、volume_combo有3个，代表性高分策略主要为behavior为mr_like的_Rev版本；PercentStepGrid@LS虽Sharpe为2.432，但仅8笔交易且be_bps为65.55。对于RSI_Rev@LS及RSI_Rev@LongOnly的be_bps分别为4.28和4.23，应避免在普通手续费或较高滑点账户中直接采用。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为已实盘，建议按“已实盘扩指标”处理而非立即替换。优先在1h保留并对照现有反BBI多空、反RSI多空，扩展OBV_Rev@LS和RSI_Rev@LS；其中OBV_Rev拥有94笔开发期OOS交易，RSI_Rev拥有218笔分类样本，但RSI_Rev的be_bps低于6，仅适合低手续费/极低滑点账户。日线SAR_Rev@LS、ATRBandGrid@LS及Donchian_Filtered_Rev可作为低频模拟候选，不宜因单个fold的高Sharpe直接提拔为实盘核心。两个周期均仅有开发期探索样本，尚缺独立Holdout检验，先模拟跟踪并等待更长历史或盲测结果。
- **风险提示**：1day和1h的data_tier均为ShortHistory_Exploratory，且holdout_to_2026-10-29均为空；当前仅有开发期探索样本，尚缺独立Holdout检验，不应将开发期Sharpe直接视为稳健实盘收益。
- **风险提示**：日线仅有1个Walk-Forward fold，SAR_Rev@LS OOS交易数为10、HAC p值为0.1279；日线分类高分策略也多仅有4至15笔交易，参数和方向稳定性不足。
- **风险提示**：小时线虽有2个Walk-Forward folds，OBV_Rev@LS OOS交易94笔、胜率75.53%，但HAC p值为0.0984，仍未形成强统计显著性证据。
- **风险提示**：小时线RSI_Rev@LS和RSI_Rev@LongOnly的开发期be_bps分别为4.28和4.23，低于6 bps，仅适合低手续费/极低滑点账户；OBV_Rev@LS的分类be_bps为7.52，成本优势也并非特别宽裕。
- **风险提示**：小时线night_open_gap_share为0.6227、night_cc_var_share为0.4316，且jump_flag_count为2；夜盘开盘跳空可能造成反向信号滑移和止损跳过，需单独评估夜盘执行。
- **风险提示**：两个周期arch_lm5_p均为0.0，波动聚集显著；小时线corr_vol_absret为0.4963，成交量放大常伴随绝对收益上升，极端波动阶段应控制仓位和交易频率。
- **风险提示**：两个周期主要胜出策略的behavior均为mr_like，若后续市场状态转为趋势持续，_Rev策略可能出现连续反向止损；不得仅依据当前反向策略占优就排除趋势和突破状态切换风险。
- **风险提示**：日线和小时线Buy&Hold OOS total_pnl分别为-55.0和-15.0，说明样本期单纯持有并不占优，但这不是放大反向策略仓位或忽略Holdout缺失的充分理由。

---

# 锰硅主连（KQ.m@CZCE.SM）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P1稳健观察` ｜ **优选周期**：`1h`
- **性格标签**：`日线中期持续性偏强` · `小时级反转与区间特征` · `空头结构偏占优` · `隔夜及跳空贡献较高` · `量仓领先关系偏弱`
- **一句话总结**：锰硅日线呈现中期持续但策略优势偏弱的空头结构，小时线则以反做型突破和反转策略最具实证优势，当前应优先推进1h而非直接提拔日线策略。

## 一、微观统计画像归因
- **流动性与数据质量**：日线平均成交量152382.62、平均收盘持仓量165153.05，零成交量占比0.0004、零收益占比0.0141；小时线平均成交量30481.17、平均收盘持仓量166799.16，零成交量占比0.0049、零收益占比0.044。两个周期均无质量告警，test_validity为Valid_OOS_Positive、holdout_dq为Clean，整体流动性和数据质量可支持回测，但小时线零收益占比更高，需注意稀疏小时柱对信号和交易成本估计的影响。
- **趋势持续性 vs 均值回归**：日线hurst_dfa为0.51，vr_5为1.0751且p值0.3154，vr_20为1.3303且p值0.0325，er_20_mean为0.2545、runs_z为1.7047且p值0.0883，说明短周期持续性有限，但20期尺度存在一定方向聚集。小时线hurst_dfa为0.5131，vr_5为1.0035且p值0.8964，vr_20为1.0605且p值0.418，er_20_mean为0.2656，经典方差比未显示显著趋势，但runs_z为3.0736且p值0.0021，表现为序列聚集与阶段性反转并存。因而日线更适合谨慎筛选方向策略，小时线的实际候选则明显偏向behavior_type为mr_like的反做策略。
- **波动、夜盘跳空与毛刺**：日线vol_yz_ann为0.2828、vol_intraday_ann为0.2387、vol_gap_ann为0.1392、overnight_var_ratio为0.2539、natr_14_med为0.0198、wick_ratio_med为0.5833，并有43个jump_flag；小时线vol_yz_ann为0.2835、vol_intraday_ann为0.2372、vol_gap_ann为0.1398、overnight_var_ratio为0.2579、natr_14_med为0.0079、wick_ratio_med为0.5714，并有57个jump_flag。两个周期均存在显著波动聚集，arch_lm5_p均为0.0，且收益偏度分别为-0.4885和-0.7979，小时线负偏和尾部风险更明显。小时线has_night_session为false、night_cc_var_share和night_open_gap_share均为0.0，因此其夜盘指标不能解读为实际夜盘交易贡献；日线未提供night_open_gap_share，但隔夜方差占比和跳空波动占比均不低。
- **量仓博弈与投机度**：日线spec_ratio_med为0.8531，corr_ret_doi为0.0259，corr_doi_next_ret为0.0571，corr_vol_absret为0.0742，量仓变化与当期及下一期收益的线性领先关系较弱。小时线spec_ratio_med为0.1377，corr_ret_doi为0.0172，corr_doi_next_ret为-0.0049，同样几乎没有量仓领先收益的证据，但corr_vol_absret为0.1827，明显高于日线，说明小时级成交量更能反映绝对波动冲击，而不是方向预测。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=80` ｜ `mean_reversion=48` ｜ `breakout=55` ｜ `volume_combo=65`
- **优先大类**：趋势跟踪, 量价与共振 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先复核ADTM_Rev@ShortOnly（反空头）：开发期OOS Sharpe为0.1706、Calmar为0.085、74笔交易，Holdout中同一策略Sharpe为0.153、Calmar为0.1417、年化收益2.49%、最大回撤17.56%、29笔交易、胜率62.07%，说明方向和模式具有一致性但收益强度有限。DMI@ShortOnly和DMI@LS在开发期Sharpe分别为0.856和0.87，TRIX@ShortOnly为0.852，可作为日线趋势候选复核，但不应仅凭开发期排名直接提拔。
- **应避开类型**：避免将DMI、TRIX等开发期高Sharpe策略直接视为已验证首选，因为Holdout未提供其单策略实测确认；同时谨慎使用高摩擦量价共振策略，例如RSI_ADX@LS开发期盈亏平衡单边费率为115.54 bps。ADTM_Rev@ShortOnly虽然Holdout保持正收益，但Holdout Sharpe仅0.153、HAC p值为0.7634且最大回撤17.56%，不宜过度加杠杆。

### 小时线 `1h`（`Standard_Holdout / B_Survive_3bps`）
- **四大类适配分 (0-100)**：`trend=77` ｜ `mean_reversion=76` ｜ `breakout=88` ｜ `volume_combo=12`
- **优先大类**：突破与波动, 趋势跟踪 ｜ **正反向**：`反做(_Rev)` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：优先推进AROON_Rev@ShortOnly作为主回测对象：开发期OOS Sharpe为0.3662、Calmar为0.2216、123笔交易，Holdout Sharpe提升至0.658、Calmar为0.6258、年化收益9.16%、最大回撤14.64%、49笔交易、胜率61.22%，且dev_last_strategy与Holdout模式一致。突破类别也较强，OutsideBar_Rev@LS开发期Sharpe为1.049、Calmar为0.83、255笔交易，ATR_Breakout_Rev@LS的Sharpe为0.869，可作为LS副方案复核，但当前Holdout直接支持仍以AROON_Rev@ShortOnly为主。
- **应避开类型**：应避开量价与共振类策略，因其top20计数为0且没有候选实例；也不宜优先使用未经Holdout确认的正向趋势模式，因为小时线开发期优势主要集中在behavior_type为mr_like的反做策略。OutsideBar_Rev和ATR_Breakout_Rev虽然开发期表现突出，但其Holdout单策略结果未直接提供，需防止仅凭开发期高Sharpe提拔。

## 三、行动建议与风险提示
- **实盘台账建议**：当前台账状态为待回测，尚未记录实盘策略。建议先将1h的AROON_Rev@ShortOnly提拔为重点回测对象，并同步复核OutsideBar_Rev@LS和ATR_Breakout_Rev@LS；日线仅保留ADTM_Rev@ShortOnly及DMI@ShortOnly作为低优先级方向候选，完成成本、滑点和分段稳定性复核后再决定提拔或淘汰，暂不直接进入实盘。
- **风险提示**：日线ADTM_Rev@ShortOnly开发期OOS Sharpe为0.1706、Holdout Sharpe为0.153，HAC p值为0.7634，统计显著性和收益强度均偏弱；其Holdout最大回撤为17.56%，需控制仓位。
- **风险提示**：日线Holdout盈亏平衡单边费率为5.7078 bps，低于6 bps，仅适合低手续费或极低滑点账户；日线开发期均成交量为136979.89，整体日均成交量为152382.62，仍需做实际成交冲击测试。
- **风险提示**：小时线AROON_Rev@ShortOnly的Holdout Sharpe为0.658、Calmar为0.6258，优于开发期OOS Sharpe 0.3662，但Holdout HAC p值仍为0.4432，且仅覆盖一个独立区间，不能据此保证未来持续。
- **风险提示**：小时线零收益占比为0.044，虽无质量告警且holdout_dq为Clean，但相较日线更容易受到稀疏小时柱、撮合时点和手续费估计误差影响。
- **风险提示**：小时线成交量绝对收益相关性为0.1827，而corr_doi_next_ret为-0.0049，说明量能更偏向波动确认而非方向领先，不宜将量仓变化作为独立方向预测信号。
- **风险提示**：日线Holdout中Buy_and_Hold Sharpe为-0.1826、Calmar为-0.1938，小时线Buy_and_Hold Sharpe为-0.264、Calmar为-0.2598；这支持对空头或反做结构保持关注，但不能替代策略本身的成本和稳定性检验。

---

# 鸡蛋主连（KQ.m@DCE.jd）AI 定量画像与策略适配卡

- **台账状态**：`待回测` ｜ **推进优先级**：`P3暂缓/避雷` ｜ **优选周期**：`1day`
- **性格标签**：`隔夜跳空主导` · `低效率交替震荡` · `反向空头候选占优` · `影线磨损明显` · `网格跨样本失稳`
- **一句话总结**：鸡蛋双周期呈弱回归、低趋势效率与隔夜跳空主导特征，静态候选偏向空头均值回归，但日线开发期无明确优势、小时线胜出网格在Holdout转亏，当前应暂缓实盘，仅保留日线空头回归方向的模拟验证。

## 一、微观统计画像归因
- **流动性与数据质量**：日线2626根、小时线13128根，平均成交量分别为168087.55和33622.63，平均持仓量分别为135718.5和139062.95；开发期平均成交量分别为135874.28和27167.36。两周期zero_vol_ratio均为0.0、has_quality_alert均为false，开发期及Holdout质量标记均为Clean，不存在输入已识别的停盘或零成交质量警报。历史成交规模提供了交易基础，但缺少盘口深度、价差与订单冲击数据，不能据此认定大容量或低滑点可实现。
- **趋势持续性 vs 均值回归**：日线与小时线hurst_dfa分别为0.4723和0.4909，均未显示强持续性；hurst_rs分别为0.5523和0.5425，估计方法之间存在差异，不宜仅凭Hurst判定趋势。日线vr_5/vr_20为0.963/0.9791，对应p值0.2976/0.832；小时线为0.9723/0.9502，对应p值0.053/0.1501，整体偏回归但VR证据不强。er_20_mean分别为0.2745和0.2834，路径效率偏低；runs_z分别为3.9253和6.0037，配合runs_p为0.0001和0.0，支持涨跌符号交替较多。综合更适合研究回归而非无过滤追趋势，但统计回归倾向不等同于扣费后可交易优势。
- **波动、夜盘跳空与毛刺**：日线与小时线vol_yz_ann分别为0.3068和0.3071，vol_gap_ann为0.2441和0.2443，高于vol_intraday_ann的0.183和0.1806；overnight_var_ratio分别为0.6401和0.6465，隔夜缺口是主要风险来源。小时线明确has_night_session=false，night_cc_var_share与night_open_gap_share均为0.0，因此不能将隔夜风险描述为夜盘主导。wick_ratio_med分别为0.5763和0.6，影线占比较高，追突破及紧止损容易受到往返波动影响。jump_flag_count分别为60和63，跳空风险不能由常规盘中止损完全覆盖。
- **量仓博弈与投机度**：日线与小时线spec_ratio_med分别为0.977和0.1566，反映不同聚合周期下的换手强度差异，不宜直接解释为参与者身份。corr_ret_doi分别为0.0838和0.0957，仅有弱正相关；corr_doi_next_ret为-0.0187和-0.0092，增仓对下一期收益几乎没有线性预测信息。corr_vol_absret分别为0.2072和0.3079，成交放大与波动增强有一定关联，但不足以证明量价指标具有稳定方向优势，量价共振类仍需独立验证。

## 二、分周期四大类策略适配与大致推荐
### 日线 `1day`（`Standard_Holdout / D_No_Edge / Valid_OOS_Weak`）
- **四大类适配分 (0-100)**：`trend=36` ｜ `mean_reversion=45` ｜ `breakout=23` ｜ `volume_combo=18`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`正反皆可` ｜ **方向模式**：`ShortOnly`
- **大致推荐策略**：仅作为模拟研究排序，优先检查均值回归类空头策略，不建议直接实盘。开发期WF主策略为ATRBandGrid@ShortOnly，末折为PercentStepGrid@ShortOnly，OOS Sharpe为-0.0333、Calmar为-0.0133、HAC p值为0.9484，82笔交易尚未形成可确认优势；dev_be_bps为0.0，3bps净损益为-282.94。末折PercentStepGrid在394根Holdout上Sharpe为0.8031、Calmar为0.9061、52笔交易、盈亏平衡单边费率13.6153bps，可保留模拟跟踪，但与开发期弱表现尚不一致。主策略对应hold_mode_sharpe仅0.0714，且is_consistent_last_eq_mode=false，不能把末折改善推广到整个网格体系。静态候选中，KDJ_Rev@ShortOnly的Sharpe为1.407、79笔交易，BBI_Rev@ShortOnly为1.174、73笔交易，可列入下一轮预注册验证。KDJ_Rev属于均值回归类；BBI_Rev虽归trend库，behavior为mr_like，并非支持正向追趋势。
- **应避开类型**：避免将开发期无优势的ATRBandGrid直接作为首选，也避免仅凭PercentStepGrid的Holdout Sharpe为0.8031便认定优势稳定，存在单段样本偶然性。避免把KDJ经典交叉版与KDJ_Rev混为同一行为，或把BBI_Rev、HULLMA_Rev的静态成绩解释为正向趋势证据。ATR_Breakout_Rev@ShortOnly虽有Sharpe 0.909及be_bps 206.87，但仅8笔交易；SAR_EMA120_Rev@ShortOnly仅20笔，均不足以支持优先部署。开发期WF的dev_be_bps为0.0，仅适合低手续费/极低滑点账户，且低成本本身仍不能使其成为已证实有效策略。

### 小时线 `1h`（`Standard_Holdout / C_Thin_or_ZeroCost / Valid_OOS_Positive；Holdout失效`）
- **四大类适配分 (0-100)**：`trend=32` ｜ `mean_reversion=36` ｜ `breakout=29` ｜ `volume_combo=20`
- **优先大类**：mean_reversion, trend ｜ **正反向**：`暂不推荐` ｜ **方向模式**：`Cash_Observe`
- **大致推荐策略**：当前空仓观察，四类评分仅表示后续研究相对顺序。WF主策略与末折均为BollingerGrid@ShortOnly，开发期OOS Sharpe为0.4601、日度Sharpe为0.471、Calmar为0.2477，516笔交易，但HAC p值为0.3682，dev_be_bps仅3.08，3bps净损益仅34.19。相同策略在1969根Holdout中Sharpe降至-0.8017、Calmar为-0.3046，47笔交易，hold_last_be_bps为0.0，不能继续作为推荐首选。替代研究可考察CCI@ShortOnly、WR@ShortOnly及BBI_Rev@ShortOnly：其静态Sharpe分别为1.136、1.094和1.108，be_bps分别为25.64、30.17和8.36；但输入没有这些候选的独立Holdout结果，不能视作已验证替代品。CCI和WR在本输入中behavior为mr_like，BBI_Rev同样为mr_like；指标库归属不等于实际趋势行为。
- **应避开类型**：明确回避BollingerGrid@ShortOnly直接实盘或加仓：开发期正收益未延续至Holdout，存在过拟合或状态依赖风险，hold_mode与hold_last结果一致，不能归因于主策略和末折口径不同。该网格dev_be_bps为3.08、Holdout为0.0，仅适合低手续费/极低滑点账户，且盲测亏损并非降低手续费即可解决。BBI_Rev@LS的静态be_bps仅5.6，同样仅适合低手续费/极低滑点账户。避免将HCL_Rev的反向回归成绩当作正向突破有效证据，也不应把尚无独立Holdout的CCI、WR、BBI_Rev或OBV_Rev直接替换上线。

## 三、行动建议与风险提示
- **实盘台账建议**：台账维持“待回测”，暂不提拔为待实盘；P3源于策略证据不足及小时线Holdout失效，而非数据质量异常。日线仅作为相对优先的研究周期，先模拟跟踪PercentStepGrid@ShortOnly，并对KDJ_Rev@ShortOnly、BBI_Rev@ShortOnly等候选固定规则、冻结参数后收集新的独立样本。小时线暂停BollingerGrid上线，CCI、WR及反向BBI仅进入后续验证队列。既有Holdout已经被观察，不能在其上反复筛选替代策略后仍宣称独立盲测。单边空头候选不因未跑赢Buy&Hold而被否定，但必须自身满足跨样本稳定性与真实摩擦约束。
- **风险提示**：日线WF Sharpe为-0.0333、HAC p值为0.9484、证据等级为D_No_Edge；末折Holdout Sharpe虽为0.8031，但仅52笔交易，且主策略hold_mode_sharpe仅0.0714，不能用单段改善覆盖开发期无优势结论。
- **风险提示**：小时线BollingerGrid开发期OOS Sharpe为0.4601，Holdout降至-0.8017，Calmar为-0.3046、最大回撤字段hold_last_max_dd_pct为0.257，体现明显跨样本失稳与过拟合或状态依赖风险。
- **风险提示**：抗摩擦不足：日线WF dev_be_bps为0.0；小时线WF为3.08，Holdout为0.0；小时线静态BBI_Rev@LS为5.6。上述低于6bps的方案仅适合低手续费/极低滑点账户，其中零盈亏平衡费率方案仍缺乏正收益基础。
- **风险提示**：静态高分不等于独立样本有效：日线KDJ_Rev@ShortOnly Sharpe为1.407，小时线CCI@ShortOnly为1.136，但输入未提供它们各自的独立Holdout检验，存在筛选偏差风险。
- **风险提示**：两周期overnight_var_ratio为0.6401和0.6465，wick_ratio_med为0.5763和0.6；隔夜缺口与影线往返会削弱止损可控性，并增加追价及网格策略的执行偏差。
- **风险提示**：日线ATR_Breakout_Rev@ShortOnly仅8笔交易，即使be_bps为206.87，也不能将稀疏样本下的高容错外推为稳定容量或持续盈利。
- **风险提示**：ShortOnly在静态候选中占优只能说明样本内方向偏好；corr_doi_next_ret为-0.0187和-0.0092，量仓关系没有提供足以确认持续空头优势的预测证据。
