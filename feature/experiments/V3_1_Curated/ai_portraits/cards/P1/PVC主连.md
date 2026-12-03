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
