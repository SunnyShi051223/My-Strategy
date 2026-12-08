# 全市场 88 品种专属关联品种组记录表（严格 Dev-Only）

> **生成方式**：基于各自目标品种 Dev 窗口 `[:dev_end]` 内剔除换月跳空后的收益相关性、`>=85%` 区间覆盖、`1h >=85%` 时段同步、流动性过滤及 `corr >= 0.86` 正交贪心去冗余生成。绝不触碰 Holdout。

## 一、 分级汇总统计

* **日线 (`1day`, 共 `88` 品种)**：`Strong_Sector_Group`: 35 ｜ `Moderate_Pair_Or_Group`: 25 ｜ `Independent_No_Group`: 18 ｜ `Weak_Pair_Observe`: 9 ｜ `Excluded_Quality_Alert`: 1
* **小时线 (`1h`, 共 `88` 品种)**：`Moderate_Pair_Or_Group`: 29 ｜ `Strong_Sector_Group`: 25 ｜ `Independent_No_Group`: 22 ｜ `Weak_Pair_Observe`: 9 ｜ `Excluded_Quality_Alert`: 3

## 二、 88 品种逐一匹配明细表

| # | 目标品种 | 代码 | 日线层级 | `1day` 推荐正交辅助组（去冗余 ≤4） | `1day` 原始高相关池 | 日线最大相关 / PC1 | `1h` 层级 | `1h` 推荐正交辅助组（含时段同步校验） |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **20号胶主连** | `KQ.m@INE.nr` | `Moderate_Pair_Or_Group` | 橡胶主连 | 橡胶主连(0.91) | 0.908 / 95.4% | `Moderate_Pair_Or_Group` | 橡胶主连 |
| 2 | **IM主连** | `KQ.m@CFFEX.IM` | `Strong_Sector_Group` | 中证主连、沪深主连 | 中证主连(0.94)、沪深主连(0.74)、上证主连(0.58) | 0.941 / 89.2% | `Strong_Sector_Group` | 中证主连、沪深主连 |
| 3 | **LPG主连** | `KQ.m@DCE.pg` | `Moderate_Pair_Or_Group` | 原油主连、PTA主连、PP主连、低硫燃料油主连 | 原油主连(0.48)、PTA主连(0.47)、PP主连(0.45)、低硫燃料油主连(0.44)、短纤主连(0.44)、沥青主连(0.43) | 0.482 / 62.4% | `Weak_Pair_Observe` | 低硫燃料油主连、PTA主连、短纤主连、PP主连 |
| 4 | **PP主连** | `KQ.m@DCE.pp` | `Strong_Sector_Group` | 聚乙烯主连、甲醇主连、PVC主连、PTA主连 | 聚乙烯主连(0.86)、甲醇主连(0.63)、PVC主连(0.58)、PTA主连(0.46)、沥青主连(0.43) | 0.858 / 63.8% | `Strong_Sector_Group` | 聚乙烯主连、PVC主连、甲醇主连、PTA主连 |
| 5 | **PTA主连** | `KQ.m@CZCE.TA` | `Moderate_Pair_Or_Group` | 沥青主连、甲醇主连、PP主连、聚乙烯主连 | 沥青主连(0.57)、甲醇主连(0.47)、PP主连(0.46)、聚乙烯主连(0.45) | 0.57 / 62.5% | `Strong_Sector_Group` | 沥青主连、甲醇主连 |
| 6 | **PVC主连** | `KQ.m@DCE.v` | `Strong_Sector_Group` | 聚乙烯主连、PP主连、甲醇主连、螺纹主连 | 聚乙烯主连(0.59)、PP主连(0.58)、甲醇主连(0.45)、螺纹主连(0.43)、焦煤主连(0.42) | 0.587 / 62.5% | `Strong_Sector_Group` | 聚乙烯主连、PP主连、甲醇主连 |
| 7 | **丁橡胶主连** | `KQ.m@SHFE.br` | `Strong_Sector_Group` | 橡胶主连、PP主连、甘醇主连、对二甲苯主连 | 橡胶主连(0.62)、20号胶主连(0.60)、PP主连(0.53)、聚乙烯主连(0.52)、甘醇主连(0.52)、对二甲苯主连(0.50) | 0.623 / 61.7% | `Strong_Sector_Group` | 橡胶主连、聚乙烯主连 |
| 8 | **上证主连** | `KQ.m@CFFEX.IH` | `Strong_Sector_Group` | 沪深主连、中证主连 | 沪深主连(0.93)、中证主连(0.67) | 0.931 / 87.4% | `Strong_Sector_Group` | 沪深主连、中证主连 |
| 9 | **不锈钢主连** | `KQ.m@SHFE.ss` | `Moderate_Pair_Or_Group` | 沪镍主连 | 沪镍主连(0.60) | 0.605 / 80.2% | `Moderate_Pair_Or_Group` | 沪镍主连 |
| 10 | **丙烯主连** | `KQ.m@CZCE.PL` | `Strong_Sector_Group` | PP主连、甲醇主连、LPG主连、短纤主连 | PP主连(0.95)、聚乙烯主连(0.91)、甲醇主连(0.82)、LPG主连(0.81)、短纤主连(0.79)、纯苯主连(0.79) | 0.952 / 84.4% | `Strong_Sector_Group` | PP主连、瓶片主连、纯苯主连、对二甲苯主连 |
| 11 | **中证主连** | `KQ.m@CFFEX.IC` | `Moderate_Pair_Or_Group` | 沪深主连 | 沪深主连(0.82)、上证主连(0.67) | 0.824 / 91.2% | `Moderate_Pair_Or_Group` | 沪深主连 |
| 12 | **低硫燃料油主连** | `KQ.m@INE.lu` | `Strong_Sector_Group` | 原油主连、沥青主连、PTA主连、短纤主连 | 原油主连(0.84)、沥青主连(0.63)、PTA主连(0.60)、短纤主连(0.54)、LPG主连(0.44)、苯乙烯主连(0.44) | 0.837 / 72.0% | `Strong_Sector_Group` | PTA主连、短纤主连 |
| 13 | **债三十主连** | `KQ.m@CFFEX.TL` | `Strong_Sector_Group` | 债十主连、债二主连 | 债十主连(0.87)、债五主连(0.76)、债二主连(0.60) | 0.871 / 82.9% | `Strong_Sector_Group` | 债十主连、债二主连 |
| 14 | **债二主连** | `KQ.m@CFFEX.TS` | `Moderate_Pair_Or_Group` | 债五主连 | 债五主连(0.78)、债十主连(0.71) | 0.78 / 89.0% | `Moderate_Pair_Or_Group` | 债五主连 |
| 15 | **债五主连** | `KQ.m@CFFEX.TF` | `Moderate_Pair_Or_Group` | 债十主连 | 债十主连(0.87) | 0.87 / 93.5% | `Moderate_Pair_Or_Group` | 债十主连 |
| 16 | **债十主连** | `KQ.m@CFFEX.T` | `Moderate_Pair_Or_Group` | 债五主连 | 债五主连(0.87) | 0.87 / 93.5% | `Moderate_Pair_Or_Group` | 债五主连 |
| 17 | **原木主连** | `KQ.m@DCE.lg` | `Independent_No_Group` | （无 / 独立） | — | 0.26 / — | `Independent_No_Group` | （无 / 独立） |
| 18 | **原油主连** | `KQ.m@INE.sc` | `Strong_Sector_Group` | 沥青主连、PTA主连 | 沥青主连(0.65)、PTA主连(0.57) | 0.65 / 73.2% | `Independent_No_Group` | （无 / 独立） |
| 19 | **国际铜主连** | `KQ.m@INE.bc` | `Strong_Sector_Group` | 沪铜主连、沪锌主连、沪铝主连、沪镍主连 | 沪铜主连(0.97)、沪锌主连(0.62)、沪铝主连(0.58)、沪镍主连(0.51)、沪锡主连(0.49)、沪银主连(0.45) | 0.968 / 67.1% | `Strong_Sector_Group` | 沪铜主连、沪铝主连、沪锡主连、沪镍主连 |
| 20 | **多晶硅主连** | `KQ.m@GFEX.ps` | `Weak_Pair_Observe` | 工业硅主连 | 工业硅主连(0.41) | 0.408 / 70.4% | `Moderate_Pair_Or_Group` | 工业硅主连 |
| 21 | **对二甲苯主连** | `KQ.m@CZCE.PX` | `Strong_Sector_Group` | PTA主连、苯乙烯主连、PP主连、原油主连 | PTA主连(0.96)、短纤主连(0.89)、苯乙烯主连(0.68)、PP主连(0.67)、原油主连(0.65)、甘醇主连(0.64) | 0.959 / 74.3% | `Strong_Sector_Group` | PTA主连、PP主连、甘醇主连、苯乙烯主连 |
| 22 | **尿素主连** | `KQ.m@CZCE.UR` | `Independent_No_Group` | （无 / 独立） | — | 0.334 / — | `Independent_No_Group` | （无 / 独立） |
| 23 | **工业硅主连** | `KQ.m@GFEX.si` | `Weak_Pair_Observe` | 硅铁主连、PVC主连、焦煤主连 | 硅铁主连(0.40)、PVC主连(0.39)、焦煤主连(0.35) | 0.397 / 57.2% | `Independent_No_Group` | （无 / 独立） |
| 24 | **强麦主连** | `KQ.m@CZCE.WH` | `Excluded_Quality_Alert` | （无 / 独立） | — | — | `Excluded_Quality_Alert` | （无 / 独立） |
| 25 | **早稻主连** | `KQ.m@CZCE.RI` | `Independent_No_Group` | （无 / 独立） | — | 0.054 / — | `Independent_No_Group` | （无 / 独立） |
| 26 | **晚稻主连** | `KQ.m@CZCE.LR` | `Independent_No_Group` | （无 / 独立） | — | 0.056 / — | `Independent_No_Group` | （无 / 独立） |
| 27 | **普麦主连** | `KQ.m@CZCE.PM` | `Independent_No_Group` | （无 / 独立） | — | 0.067 / — | `Independent_No_Group` | （无 / 独立） |
| 28 | **棉纱主连** | `KQ.m@CZCE.CY` | `Moderate_Pair_Or_Group` | 棉花主连 | 棉花主连(0.80) | 0.8 / 90.0% | `Moderate_Pair_Or_Group` | 棉花主连 |
| 29 | **棉花主连** | `KQ.m@CZCE.CF` | `Weak_Pair_Observe` | 橡胶主连、PTA主连 | 橡胶主连(0.38)、PTA主连(0.37) | 0.384 / 58.4% | `Weak_Pair_Observe` | 橡胶主连 |
| 30 | **棕榈主连** | `KQ.m@DCE.p` | `Strong_Sector_Group` | 豆油主连、菜油主连 | 豆油主连(0.86)、菜油主连(0.70) | 0.859 / 85.5% | `Excluded_Quality_Alert` | （无 / 独立） |
| 31 | **橡胶主连** | `KQ.m@SHFE.ru` | `Moderate_Pair_Or_Group` | 沪铜主连 | 沪铜主连(0.42) | 0.422 / 71.1% | `Weak_Pair_Observe` | 铁矿主连、PP主连、PTA主连、焦炭主连 |
| 32 | **欧线集运主连** | `KQ.m@INE.ec` | `Independent_No_Group` | （无 / 独立） | — | 0.266 / — | `Independent_No_Group` | （无 / 独立） |
| 33 | **氧化铝主连** | `KQ.m@SHFE.ao` | `Weak_Pair_Observe` | 焦炭主连、PVC主连、玻璃主连 | 焦炭主连(0.38)、PVC主连(0.37)、焦煤主连(0.37)、玻璃主连(0.36) | 0.377 / 59.3% | `Weak_Pair_Observe` | 沪铝主连 |
| 34 | **沥青主连** | `KQ.m@SHFE.bu` | `Strong_Sector_Group` | PTA主连、PP主连 | PTA主连(0.57)、PP主连(0.43) | 0.57 / 65.9% | `Moderate_Pair_Or_Group` | PTA主连、甲醇主连 |
| 35 | **沪深主连** | `KQ.m@CFFEX.IF` | `Strong_Sector_Group` | 上证主连、中证主连 | 上证主连(0.93)、中证主连(0.82) | 0.931 / 87.4% | `Strong_Sector_Group` | 上证主连、中证主连 |
| 36 | **沪金主连** | `KQ.m@SHFE.au` | `Moderate_Pair_Or_Group` | 沪银主连 | 沪银主连(0.72) | 0.721 / 86.1% | `Moderate_Pair_Or_Group` | 沪银主连 |
| 37 | **沪铅主连** | `KQ.m@SHFE.pb` | `Moderate_Pair_Or_Group` | 沪锌主连 | 沪锌主连(0.51) | 0.508 / 75.4% | `Weak_Pair_Observe` | 沪铜主连 |
| 38 | **沪铜主连** | `KQ.m@SHFE.cu` | `Strong_Sector_Group` | 沪锌主连、沪镍主连、沪铝主连、沪锡主连 | 沪锌主连(0.63)、沪镍主连(0.54)、沪铝主连(0.52)、沪锡主连(0.47)、热卷主连(0.43)、橡胶主连(0.42) | 0.625 / 57.7% | `Strong_Sector_Group` | 沪铝主连、沪镍主连、沪锡主连 |
| 39 | **沪铝主连** | `KQ.m@SHFE.al` | `Moderate_Pair_Or_Group` | 沪铜主连、沪锌主连 | 沪铜主连(0.52)、沪锌主连(0.47) | 0.52 / 69.3% | `Moderate_Pair_Or_Group` | 沪铜主连 |
| 40 | **沪银主连** | `KQ.m@SHFE.ag` | `Moderate_Pair_Or_Group` | 沪金主连 | 沪金主连(0.72) | 0.721 / 86.1% | `Moderate_Pair_Or_Group` | 沪金主连 |
| 41 | **沪锌主连** | `KQ.m@SHFE.zn` | `Strong_Sector_Group` | 沪铜主连、沪铅主连、沪铝主连、沪镍主连 | 沪铜主连(0.63)、沪铅主连(0.51)、沪铝主连(0.48)、沪镍主连(0.44)、沪锡主连(0.42) | 0.625 / 56.3% | `Excluded_Quality_Alert` | （无 / 独立） |
| 42 | **沪锡主连** | `KQ.m@SHFE.sn` | `Moderate_Pair_Or_Group` | 沪镍主连、沪铜主连、沪锌主连 | 沪镍主连(0.48)、沪铜主连(0.47)、沪锌主连(0.42) | 0.483 / 62.4% | `Moderate_Pair_Or_Group` | 沪镍主连、沪铜主连 |
| 43 | **沪镍主连** | `KQ.m@SHFE.ni` | `Moderate_Pair_Or_Group` | 沪铜主连、沪锡主连、沪锌主连 | 沪铜主连(0.54)、沪锡主连(0.48)、沪锌主连(0.44) | 0.536 / 62.4% | `Strong_Sector_Group` | 沪铜主连、沪锡主连 |
| 44 | **淀粉主连** | `KQ.m@DCE.cs` | `Moderate_Pair_Or_Group` | 玉米主连 | 玉米主连(0.76) | 0.758 / 87.9% | `Moderate_Pair_Or_Group` | 玉米主连 |
| 45 | **烧碱主连** | `KQ.m@CZCE.SH` | `Weak_Pair_Observe` | PVC主连 | PVC主连(0.40) | 0.403 / 70.2% | `Weak_Pair_Observe` | 纯碱主连、PVC主连 |
| 46 | **热卷主连** | `KQ.m@SHFE.hc` | `Strong_Sector_Group` | 螺纹主连、铁矿主连、焦炭主连、焦煤主连 | 螺纹主连(0.93)、铁矿主连(0.69)、焦炭主连(0.64)、焦煤主连(0.56)、玻璃主连(0.44)、沪铜主连(0.43) | 0.932 / 74.4% | `Strong_Sector_Group` | 螺纹主连、铁矿主连、焦炭主连、焦煤主连 |
| 47 | **焦炭主连** | `KQ.m@DCE.j` | `Strong_Sector_Group` | 焦煤主连、螺纹主连、铁矿主连 | 焦煤主连(0.83)、螺纹主连(0.67)、热卷主连(0.64)、铁矿主连(0.60) | 0.834 / 74.6% | `Strong_Sector_Group` | 焦煤主连、螺纹主连、铁矿主连 |
| 48 | **焦煤主连** | `KQ.m@DCE.jm` | `Strong_Sector_Group` | 焦炭主连、螺纹主连、铁矿主连、PVC主连 | 焦炭主连(0.83)、螺纹主连(0.58)、热卷主连(0.56)、铁矿主连(0.54)、PVC主连(0.42) | 0.834 / 65.6% | `Strong_Sector_Group` | 焦炭主连、螺纹主连、铁矿主连 |
| 49 | **燃油主连** | `KQ.m@SHFE.fu` | `Strong_Sector_Group` | 沥青主连、PTA主连 | 沥青主连(0.55)、PTA主连(0.52) | 0.553 / 69.9% | `Moderate_Pair_Or_Group` | PTA主连 |
| 50 | **玉米主连** | `KQ.m@DCE.c` | `Moderate_Pair_Or_Group` | 淀粉主连 | 淀粉主连(0.76) | 0.758 / 87.9% | `Moderate_Pair_Or_Group` | 淀粉主连 |
| 51 | **玻璃主连** | `KQ.m@CZCE.FG` | `Moderate_Pair_Or_Group` | 螺纹主连、铁矿主连 | 螺纹主连(0.45)、热卷主连(0.44)、铁矿主连(0.43) | 0.453 / 69.6% | `Moderate_Pair_Or_Group` | 螺纹主连、铁矿主连 |
| 52 | **瓶片主连** | `KQ.m@CZCE.PR` | `Strong_Sector_Group` | 短纤主连、PP主连、甘醇主连、甲醇主连 | 短纤主连(0.91)、PTA主连(0.91)、对二甲苯主连(0.89)、PP主连(0.76)、甘醇主连(0.76)、聚乙烯主连(0.75) | 0.913 / 82.3% | `Strong_Sector_Group` | PTA主连、甘醇主连、PP主连、甲醇主连 |
| 53 | **甘醇主连** | `KQ.m@DCE.eg` | `Strong_Sector_Group` | 甲醇主连、PTA主连、PP主连、苯乙烯主连 | 甲醇主连(0.56)、PTA主连(0.55)、PP主连(0.55)、聚乙烯主连(0.53)、苯乙烯主连(0.52)、PVC主连(0.43) | 0.561 / 62.4% | `Strong_Sector_Group` | 甲醇主连、PTA主连、PP主连、聚乙烯主连 |
| 54 | **生猪主连** | `KQ.m@DCE.lh` | `Independent_No_Group` | （无 / 独立） | — | 0.15 / — | `Independent_No_Group` | （无 / 独立） |
| 55 | **甲醇主连** | `KQ.m@CZCE.MA` | `Strong_Sector_Group` | PP主连、聚乙烯主连、PTA主连、PVC主连 | PP主连(0.63)、聚乙烯主连(0.56)、PTA主连(0.47)、PVC主连(0.45) | 0.626 / 63.8% | `Moderate_Pair_Or_Group` | PTA主连、沥青主连 |
| 56 | **白糖主连** | `KQ.m@CZCE.SR` | `Independent_No_Group` | （无 / 独立） | — | 0.294 / — | `Independent_No_Group` | （无 / 独立） |
| 57 | **短纤主连** | `KQ.m@CZCE.PF` | `Strong_Sector_Group` | PTA主连、甘醇主连、沥青主连、PP主连 | PTA主连(0.86)、甘醇主连(0.64)、沥青主连(0.57)、PP主连(0.57)、原油主连(0.56)、聚乙烯主连(0.55) | 0.858 / 66.7% | `Strong_Sector_Group` | PTA主连、甘醇主连、低硫燃料油主连、苯乙烯主连 |
| 58 | **硅铁主连** | `KQ.m@CZCE.SF` | `Moderate_Pair_Or_Group` | 锰硅主连 | 锰硅主连(0.62) | 0.625 / 81.2% | `Moderate_Pair_Or_Group` | 锰硅主连 |
| 59 | **碳酸锂主连** | `KQ.m@GFEX.lc` | `Weak_Pair_Observe` | 沪镍主连 | 沪镍主连(0.36) | 0.355 / 67.8% | `Independent_No_Group` | （无 / 独立） |
| 60 | **粳稻主连** | `KQ.m@CZCE.JR` | `Independent_No_Group` | （无 / 独立） | — | 0.059 / — | `Independent_No_Group` | （无 / 独立） |
| 61 | **粳米主连** | `KQ.m@DCE.rr` | `Independent_No_Group` | （无 / 独立） | — | 0.122 / — | `Independent_No_Group` | （无 / 独立） |
| 62 | **红枣主连** | `KQ.m@CZCE.CJ` | `Independent_No_Group` | （无 / 独立） | — | 0.211 / — | `Independent_No_Group` | （无 / 独立） |
| 63 | **纤板主连** | `KQ.m@DCE.fb` | `Independent_No_Group` | （无 / 独立） | — | 0.071 / — | `Independent_No_Group` | （无 / 独立） |
| 64 | **纯碱主连** | `KQ.m@CZCE.SA` | `Moderate_Pair_Or_Group` | 玻璃主连、螺纹主连、焦炭主连、焦煤主连 | 玻璃主连(0.59)、螺纹主连(0.46)、焦炭主连(0.46)、热卷主连(0.46)、焦煤主连(0.46)、PVC主连(0.44) | 0.588 / 63.6% | `Moderate_Pair_Or_Group` | 玻璃主连、螺纹主连、焦煤主连、焦炭主连 |
| 65 | **纯苯主连** | `KQ.m@DCE.bz` | `Strong_Sector_Group` | 苯乙烯主连、PP主连、对二甲苯主连、甲醇主连 | 苯乙烯主连(0.91)、PP主连(0.81)、对二甲苯主连(0.80)、短纤主连(0.79)、丙烯主连(0.79)、聚乙烯主连(0.78) | 0.915 / 82.9% | `Strong_Sector_Group` | 苯乙烯主连、对二甲苯主连、PP主连、瓶片主连 |
| 66 | **纸浆主连** | `KQ.m@SHFE.sp` | `Independent_No_Group` | （无 / 独立） | — | 0.283 / — | `Independent_No_Group` | （无 / 独立） |
| 67 | **线材主连** | `KQ.m@SHFE.wr` | `Weak_Pair_Observe` | 螺纹主连 | 螺纹主连(0.40)、热卷主连(0.37) | 0.401 / 70.0% | `Independent_No_Group` | （无 / 独立） |
| 68 | **聚乙烯主连** | `KQ.m@DCE.l` | `Strong_Sector_Group` | PP主连、PVC主连、甲醇主连、PTA主连 | PP主连(0.86)、PVC主连(0.59)、甲醇主连(0.56)、PTA主连(0.45) | 0.858 / 63.8% | `Strong_Sector_Group` | PP主连、PVC主连、甲醇主连、PTA主连 |
| 69 | **胶板主连** | `KQ.m@DCE.bb` | `Independent_No_Group` | （无 / 独立） | — | 0.038 / — | `Independent_No_Group` | （无 / 独立） |
| 70 | **胶版纸主连** | `KQ.m@SHFE.op` | `Weak_Pair_Observe` | 纸浆主连 | 纸浆主连(0.37) | 0.375 / 68.7% | `Weak_Pair_Observe` | 纸浆主连 |
| 71 | **花生仁主连** | `KQ.m@CZCE.PK` | `Independent_No_Group` | （无 / 独立） | — | 0.304 / — | `Independent_No_Group` | （无 / 独立） |
| 72 | **苯乙烯主连** | `KQ.m@DCE.eb` | `Strong_Sector_Group` | PTA主连、甘醇主连、PP主连、沥青主连 | PTA主连(0.54)、甘醇主连(0.52)、PP主连(0.50)、聚乙烯主连(0.48)、沥青主连(0.44)、低硫燃料油主连(0.44) | 0.543 / 61.2% | `Moderate_Pair_Or_Group` | 甘醇主连、PTA主连、PP主连、聚乙烯主连 |
| 73 | **苹果主连** | `KQ.m@CZCE.AP` | `Independent_No_Group` | （无 / 独立） | — | 0.146 / — | `Independent_No_Group` | （无 / 独立） |
| 74 | **菜油主连** | `KQ.m@CZCE.OI` | `Strong_Sector_Group` | 豆油主连、棕榈主连 | 豆油主连(0.79)、棕榈主连(0.70) | 0.788 / 85.5% | `Moderate_Pair_Or_Group` | 豆油主连 |
| 75 | **菜籽主连** | `KQ.m@CZCE.RS` | `Independent_No_Group` | （无 / 独立） | — | 0.129 / — | `Independent_No_Group` | （无 / 独立） |
| 76 | **菜粕主连** | `KQ.m@CZCE.RM` | `Moderate_Pair_Or_Group` | 豆粕主连 | 豆粕主连(0.87) | 0.866 / 93.3% | `Moderate_Pair_Or_Group` | 豆粕主连 |
| 77 | **螺纹主连** | `KQ.m@SHFE.rb` | `Strong_Sector_Group` | 热卷主连、铁矿主连、焦炭主连、焦煤主连 | 热卷主连(0.93)、铁矿主连(0.73)、焦炭主连(0.67)、焦煤主连(0.58)、玻璃主连(0.45)、PVC主连(0.43) | 0.932 / 74.4% | `Strong_Sector_Group` | 热卷主连、铁矿主连、焦炭主连、焦煤主连 |
| 78 | **豆一主连** | `KQ.m@DCE.a` | `Weak_Pair_Observe` | 豆粕主连 | 豆粕主连(0.39) | 0.386 / 69.3% | `Weak_Pair_Observe` | 豆粕主连、菜粕主连 |
| 79 | **豆二主连** | `KQ.m@DCE.b` | `Strong_Sector_Group` | 豆粕主连、豆油主连、棕榈主连、菜油主连 | 豆粕主连(0.66)、菜粕主连(0.60)、豆油主连(0.56)、棕榈主连(0.46)、菜油主连(0.44) | 0.663 / 64.9% | `Strong_Sector_Group` | 豆粕主连、菜粕主连、豆油主连 |
| 80 | **豆油主连** | `KQ.m@DCE.y` | `Strong_Sector_Group` | 棕榈主连、菜油主连 | 棕榈主连(0.86)、菜油主连(0.79) | 0.859 / 85.5% | `Moderate_Pair_Or_Group` | 菜油主连 |
| 81 | **豆粕主连** | `KQ.m@DCE.m` | `Moderate_Pair_Or_Group` | 菜粕主连 | 菜粕主连(0.87) | 0.866 / 93.3% | `Moderate_Pair_Or_Group` | 菜粕主连 |
| 82 | **郑煤主连** | `KQ.m@CZCE.ZC` | `Moderate_Pair_Or_Group` | 焦煤主连 | 焦煤主连(0.43) | 0.426 / 71.3% | `Weak_Pair_Observe` | 焦煤主连、焦炭主连 |
| 83 | **钯主连** | `KQ.m@GFEX.pd` | `Strong_Sector_Group` | 铂主连、沪银主连、国际铜主连、沪金主连 | 铂主连(0.85)、沪银主连(0.66)、国际铜主连(0.58)、沪铜主连(0.57)、沪金主连(0.54)、沪锡主连(0.53) | 0.846 / 72.3% | `Moderate_Pair_Or_Group` | 铂主连 |
| 84 | **铁矿主连** | `KQ.m@DCE.i` | `Strong_Sector_Group` | 螺纹主连、焦炭主连、焦煤主连、玻璃主连 | 螺纹主连(0.73)、热卷主连(0.69)、焦炭主连(0.60)、焦煤主连(0.54)、玻璃主连(0.43) | 0.729 / 65.8% | `Strong_Sector_Group` | 螺纹主连、焦炭主连、焦煤主连、玻璃主连 |
| 85 | **铂主连** | `KQ.m@GFEX.pt` | `Strong_Sector_Group` | 钯主连、沪银主连、沪金主连、沪锡主连 | 钯主连(0.85)、沪银主连(0.77)、沪金主连(0.59)、沪锡主连(0.57)、沪铜主连(0.56)、国际铜主连(0.56) | 0.846 / 71.5% | `Moderate_Pair_Or_Group` | 钯主连 |
| 86 | **铝合金主连** | `KQ.m@SHFE.ad` | `Strong_Sector_Group` | 沪铜主连、沪锌主连、沪镍主连、沪锡主连 | 沪铜主连(0.62)、国际铜主连(0.60)、沪锌主连(0.58)、沪镍主连(0.54)、沪锡主连(0.53)、沪银主连(0.52) | 0.625 / 64.4% | `Moderate_Pair_Or_Group` | 沪铜主连、沪镍主连、沪锡主连 |
| 87 | **锰硅主连** | `KQ.m@CZCE.SM` | `Moderate_Pair_Or_Group` | 硅铁主连 | 硅铁主连(0.62) | 0.625 / 81.2% | `Moderate_Pair_Or_Group` | 硅铁主连 |
| 88 | **鸡蛋主连** | `KQ.m@DCE.jd` | `Independent_No_Group` | （无 / 独立） | — | 0.207 / — | `Independent_No_Group` | （无 / 独立） |