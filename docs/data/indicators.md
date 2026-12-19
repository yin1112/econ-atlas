# 指标字典

<!-- 由 catalog/atlas.yml 生成，请勿手改。 -->

## 国内生产总值（现价美元）

统一编码：`GDP_CURRENT_USD`。

[世界银行 WDI · NY.GDP.MKTP.CD](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD)

频率：年度。适用范围：世界、区域及经济体。原始单位：USD。图表单位：万亿美元（原值除以 10¹²）。

按当年价格和汇率折算，数值变化受物价和汇率影响，不代表实际经济增速。

## 实际 GDP 增速

统一编码：`GDP_REAL_GROWTH`。

[世界银行 WDI · NY.GDP.MKTP.KD.ZG](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

世界银行公布的不变价 GDP 年度增长率，比较上年实际产出。负值表示收缩，零表示持平。

## 总人口

统一编码：`POPULATION`。

[世界银行 WDI · SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL)

频率：年度。适用范围：世界、区域及经济体。原始单位：人。图表单位：百万人（原值除以 10⁶）。

年中人口估计，按常住人口口径统计。人口规模影响总产出与人均产出的关系。

## 人均 GDP（现价美元）

统一编码：`GDP_PC_CURRENT_USD`。

[世界银行 WDI · NY.GDP.PCAP.CD](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD)

频率：年度。适用范围：世界、区域及经济体。原始单位：现价美元/人。图表单位：现价美元/人。

按当年价格和汇率计价，适合观察名义水平。汇率变化会影响比较结果。

## 人均 GDP（不变价）

统一编码：`GDP_PC_CONSTANT_USD`。

[世界银行 WDI · NY.GDP.PCAP.KD](https://data.worldbank.org/indicator/NY.GDP.PCAP.KD)

频率：年度。适用范围：世界、区域及经济体。原始单位：2015年不变美元/人。图表单位：2015年不变美元/人。

剔除价格变化，适合观察同一经济体人均实际产出的长期变化。跨经济体比较优先查看购买力平价。

## 人均 GDP（购买力平价 PPP）

统一编码：`GDP_PC_PPP`。

[世界银行 WDI · NY.GDP.PCAP.PP.KD](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD)

频率：年度。适用范围：世界、区域及经济体。原始单位：2021年不变国际元/人。图表单位：2021年不变国际元/人。

按购买力平价调整不同经济体的价格水平，适合比较同期人均实际产出。国际元不是可兑换美元，人均产出不代表家庭收入。

## 本币现价 GDP

统一编码：`GDP_CURRENT_LCU`。

[世界银行 WDI · NY.GDP.MKTP.CN](https://data.worldbank.org/indicator/NY.GDP.MKTP.CN)

频率：年度。适用范围：仅经济体。原始单位：现价本币。图表单位：万亿现价本币。

当年价格计量的国内生产总值。不同币种的金额不可直接比较。

## 本币不变价 GDP

统一编码：`GDP_CONSTANT_LCU`。

[世界银行 WDI · NY.GDP.MKTP.KN](https://data.worldbank.org/indicator/NY.GDP.MKTP.KN)

频率：年度。适用范围：仅经济体。原始单位：不变价本币。图表单位：万亿不变价本币。

剔除价格变化的本币产出，各经济体基年可能不同，适合观察自身趋势。

## GDP 平减指数

统一编码：`GDP_DEFLATOR`。

[世界银行 WDI · NY.GDP.DEFL.ZS](https://data.worldbank.org/indicator/NY.GDP.DEFL.ZS)

频率：年度。适用范围：仅经济体。原始单位：指数（基年各异）。图表单位：指数（基年各异）。

覆盖国内生产的最终产品和服务，指数水平不能跨不同基年直接比较。

## GDP 平减指数通胀率

统一编码：`GDP_DEFLATOR_INFLATION`。

[世界银行 WDI · NY.GDP.DEFL.KD.ZG](https://data.worldbank.org/indicator/NY.GDP.DEFL.KD.ZG)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

GDP 平减指数相对上年的变化率，衡量国内产出价格变化，允许负值。

## 消费者价格指数（CPI）

统一编码：`CPI`。

[世界银行 WDI · FP.CPI.TOTL](https://data.worldbank.org/indicator/FP.CPI.TOTL)

频率：年度。适用范围：仅经济体。原始单位：指数（2010=100）。图表单位：指数（2010=100）。

居民消费篮子的价格指数。不同经济体的指数高低不表示生活成本高低。

## CPI 通胀率

统一编码：`CPI_INFLATION`。

[世界银行 WDI · FP.CPI.TOTL.ZG](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

居民消费价格相对上年的变化率。通胀放缓不等于价格下降，不能替代 GDP 平减指数通胀率。

## 官方年平均汇率

统一编码：`FX_LCU_USD`。

[世界银行 WDI · PA.NUS.FCRF](https://data.worldbank.org/indicator/PA.NUS.FCRF)

频率：年度。适用范围：仅经济体。原始单位：本币/美元。图表单位：本币/美元。

一美元兑换的本币数量。数值上升表示本币对美元贬值，官方年均汇率可能与 GDP 实际折算因子不同。

## 失业率

统一编码：`UNEMPLOYMENT`。

[世界银行 WDI · SL.UEM.TOTL.ZS](https://data.worldbank.org/indicator/SL.UEM.TOTL.ZS)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

ILO 模型估计。失业者占劳动力的百分比，分母不包括非劳动力。与各国调查公布口径可能不同。

## 劳动参与率

统一编码：`PARTICIPATION`。

[世界银行 WDI · SL.TLF.CACT.ZS](https://data.worldbank.org/indicator/SL.TLF.CACT.ZS)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

ILO 模型估计。15 岁及以上人口中就业或失业的人口占比。

## 就业人口比率

统一编码：`EMPLOYMENT_RATIO`。

[世界银行 WDI · SL.EMP.TOTL.SP.ZS](https://data.worldbank.org/indicator/SL.EMP.TOTL.SP.ZS)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

ILO 模型估计。15 岁及以上人口中就业者的占比，比率变化不能直接解释为人数变化。

## 贷款利率

统一编码：`LENDING_RATE`。

[世界银行 WDI · FR.INR.LEND](https://data.worldbank.org/indicator/FR.INR.LEND)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

银行满足私人部门短中期融资需求的贷款利率，贷款条件和统计方法因经济体而异。不是央行政策利率。

经核实允许来源未覆盖的地区：WLD、EAS、ECS、NAC、SAS、LCN、DEU、FRA。实际覆盖以快照为准。

## 实际利率

统一编码：`REAL_RATE`。

[世界银行 WDI · FR.INR.RINR](https://data.worldbank.org/indicator/FR.INR.RINR)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

按 GDP 平减指数通胀调整的贷款利率，采用 WDI 公布值。可为负值，不是预期实际利率。

经核实允许来源未覆盖的地区：WLD、EAS、ECS、NAC、SAS、LCN、DEU、FRA。实际覆盖以快照为准。

## 广义货币增长率

统一编码：`BROAD_MONEY_GROWTH`。

[世界银行 WDI · FM.LBL.BMNY.ZG](https://data.worldbank.org/indicator/FM.LBL.BMNY.ZG)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

广义货币余额的年度增长率，可为负值。覆盖的金融工具因经济体而异，不能直接当作新增贷款。

经核实允许来源未覆盖的地区：WLD、EAS、ECS、NAC、SAS、LCN、DEU、FRA。实际覆盖以快照为准。

## 广义货币占 GDP 比重

统一编码：`BROAD_MONEY_GDP`。

[世界银行 WDI · FM.LBL.BMNY.GD.ZS](https://data.worldbank.org/indicator/FM.LBL.BMNY.GD.ZS)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

WDI 公布的广义货币相对 GDP 的规模，可超过 100%。货币存量与年度产出流量的比值不是增长率。

经核实允许来源未覆盖的地区：ECS、DEU、FRA。实际覆盖以快照为准。

## 私人部门国内信贷占 GDP 比重

统一编码：`PRIVATE_CREDIT_GDP`。

[世界银行 WDI · FS.AST.PRVT.GD.ZS](https://data.worldbank.org/indicator/FS.AST.PRVT.GD.ZS)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

金融机构向私人部门提供的金融资源相对于 GDP 的规模，可含非贷款工具，部分经济体含公共企业。比重变化不等于余额变化。

## 银行对私人部门信贷占 GDP 比重

统一编码：`BANK_PRIVATE_CREDIT_GDP`。

[世界银行 WDI · FD.AST.PRVT.GD.ZS](https://data.worldbank.org/indicator/FD.AST.PRVT.GD.ZS)

频率：年度。适用范围：世界、区域及经济体。原始单位：%。图表单位：%（原值，不再乘 100）。

除中央银行外的其他存款性公司向私人部门提供的金融资源占 GDP 的比重，与广义信贷口径重叠，不能相加。

## 私人非金融部门信贷占 GDP 比重

统一编码：`PRIVATE_NFC_CREDIT_GDP`。

[国际清算银行 BIS · WS_TC](https://stats.bis.org/api/v1/data/WS_TC/Q..P.A.M.770.A?format=csv&startPeriod=2000)

频率：季度。适用范围：经济体。单位：%（原值）。

季末，所有部门向私人非金融部门提供的信贷，按市场价值计量并调整统计断点。与 WDI 私人部门国内信贷口径不同。

## 央行政策利率

统一编码：`POLICY_RATE`。

[国际清算银行 BIS · WS_CBPOL](https://stats.bis.org/api/v1/data/WS_CBPOL/M.?format=csv&startPeriod=2000)

频率：月度。适用范围：经济体。单位：%（原值）。

月末政策利率，不是银行贷款利率。德国、法国使用欧元区（XM）政策利率；具体政策工具可能随时期变化。

## 广义货币 M2 余额

统一编码：`CN_M2`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · 万亿元。

中国年末人民币口径。

## M2 同比增长率

统一编码：`CN_M2_GROWTH`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · %。

国内年末同比，与 WDI 口径分列。

## 狭义货币 M1 余额

统一编码：`CN_M1`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · 万亿元。

2025 年起采用人民银行修订口径。

## M1 同比增长率

统一编码：`CN_M1_GROWTH`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · %。

来源公布的可比口径增速。

## 流通中货币 M0 余额

统一编码：`CN_M0`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · 万亿元。

年末流通中货币。

## M0 同比增长率

统一编码：`CN_M0_GROWTH`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · %。

年末同比。

## 社会融资规模存量

统一编码：`CN_TSF`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · 万亿元。

年末存量，不限于银行信贷。

## 社会融资规模存量增速

统一编码：`CN_TSF_GROWTH`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · %。

来源公布的年末可比口径同比。

## 社会融资规模增量

统一编码：`CN_TSF_FLOW`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · 万亿元。

全年累计融资增量。

## 人民币各项贷款余额

统一编码：`CN_LOANS`。来源：[NBS](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)、[PBOC](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)。年度 · 万亿元。

金融机构年末余额，不限于私人部门。

## 广义货币余额

统一编码：`IMF_BROAD_MONEY`。来源：[IMF_MA](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/MFS_MA/~/*.BM_MAI.XDC.A)。年度 · 现价本币。

IMF MFS_MA，XDC 本币原值，不能跨币种比较金额。

## 货币市场利率

统一编码：`MONEY_MARKET_RATE`。来源：[IMF_IR](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/MFS_IR/~/*.MMRT_RT_PT_A_PT.A)。年度 · %。

IMF MFS_IR 年度货币市场利率，不是政策利率或贷款利率。

## 美国实际 GDP 季调折年值（历史版本）

`ARCH_GDPC1` · [ALFRED](https://alfred.stlouisfed.org/series?seid=GDPC1) · Q · 十亿链式美元 · SA。

## 美国城市消费者 CPI（历史版本）

`ARCH_CPIAUCNS` · [ALFRED](https://alfred.stlouisfed.org/series?seid=CPIAUCNS) · M · 指数 · NSA。

## 美国制造业新订单（历史版本）

`ARCH_AMTMNO` · [ALFRED](https://alfred.stlouisfed.org/series?seid=AMTMNO) · M · 百万美元 · SA。

## 美国新屋开工折年率（历史版本）

`ARCH_HOUST` · [ALFRED](https://alfred.stlouisfed.org/series?seid=HOUST) · M · 千套 · SA。

## 季度实际 GDP（周期）

`GDP_REAL_Q` · IMF · Q · 不变价本币 · NSA。见[发布档案](cycle-sources.md)。

## 月度居民消费价格同比（周期）

`CPI_YOY_M` · IMF · M · % · NSA。见[发布档案](cycle-sources.md)。

## 季调季度实际 GDP（周期）

`GDP_REAL_SA_Q` · IMF · Q · 不变价本币 · SA。见[发布档案](cycle-sources.md)。

## 季调实际最终消费支出（含政府）（周期）

`FINAL_CONSUMPTION_SA_Q` · IMF · Q · 不变价本币 · SA。见[发布档案](cycle-sources.md)。

## 实际最终消费支出（含政府）（周期）

`FINAL_CONSUMPTION_Q` · IMF · Q · 不变价本币 · NSA。见[发布档案](cycle-sources.md)。

## 季度失业率（周期）

`UNEMPLOYMENT_Q` · IMF · Q · % · 各国口径。见[发布档案](cycle-sources.md)。

## 中国季度实际 GDP 同比初步核算（周期）

`CN_GDP_YOY` · 中国国家统计局 · Q · % · NSA。见[发布档案](cycle-sources.md)。

## 中国全国居民消费价格同比（周期）

`CN_CPI_YOY` · 中国国家统计局 · M · % · NSA。见[发布档案](cycle-sources.md)。

## 制造业 PMI 新订单（周期）

`CN_ORDERS` · 中国国家统计局 · M · % · SA。见[发布档案](cycle-sources.md)。

## 制造业 PMI 采购量（周期）

`CN_PURCHASES` · 中国国家统计局 · M · % · SA。见[发布档案](cycle-sources.md)。

## 制造业 PMI 从业人员（周期）

`CN_JOBS` · 中国国家统计局 · M · % · SA。见[发布档案](cycle-sources.md)。

## 制造业 PMI 产成品库存（周期）

`CN_STOCK` · 中国国家统计局 · M · % · SA。见[发布档案](cycle-sources.md)。

## 工商业实际库存（周期）

`INVCMRMTSPL` · FRED · 美国 · M · 百万2017年链式美元 · SA。见[发布档案](cycle-sources.md)。

## 工商业实际销售（周期）

`CMRMTSPL` · FRED · 美国 · M · 百万2017年链式美元 · SA。见[发布档案](cycle-sources.md)。

## 非金融企业债券与贷款负债净交易折年率（周期）

`BOGZ1FA144104005Q` · FRED · 美国 · Q · 百万美元 · SA。见[发布档案](cycle-sources.md)。

## 家庭及非营利组织债券与贷款负债净交易折年率（周期）

`BOGZ1FA154104005Q` · FRED · 美国 · Q · 百万美元 · SA。见[发布档案](cycle-sources.md)。

## 名义 GDP 季调折年率（周期）

`GDP` · FRED · 美国 · Q · 十亿美元 · SA。见[发布档案](cycle-sources.md)。

## 制造业新订单（周期）

`AMTMNO` · FRED · 美国 · M · 百万美元 · SA。见[发布档案](cycle-sources.md)。

## 新屋开工折年率（周期）

`HOUST` · FRED · 美国 · M · 千套 · SA。见[发布档案](cycle-sources.md)。

## 工业生产（周期）

`INDPRO` · FRED · 美国 · M · 指数 · SA。见[发布档案](cycle-sources.md)。

## 实际个人消费支出折年率（周期）

`PCECC96` · FRED · 美国 · Q · 十亿链式美元 · SA。见[发布档案](cycle-sources.md)。

## 失业率（周期）

`UNRATE` · FRED · 美国 · M · % · SA。见[发布档案](cycle-sources.md)。

## 核心 CPI（周期）

`CPILFESL` · FRED · 美国 · M · 指数 · SA。见[发布档案](cycle-sources.md)。

## 工商业库存销售比（周期）

`ISRATIO` · FRED · 美国 · M · 比率 · SA。见[发布档案](cycle-sources.md)。

## 实际零售销售（周期）

`RRSFS` · FRED · 美国 · M · 百万不变价美元 · SA。见[发布档案](cycle-sources.md)。

## M2 余额（周期）

`M2SL` · FRED · 美国 · M · 十亿美元 · SA。见[发布档案](cycle-sources.md)。

## 全交易住房价格（周期）

`USSTHPI` · FRED · 美国 · Q · 指数 · NSA。见[发布档案](cycle-sources.md)。

## 研究扩展（以实际快照为准）

|编码|来源|口径|频率|单位|
|---|---|---|---|---|
|DE_EURUSD|Bundesbank|欧洲央行欧元兑美元参考价（月末）|M|美元/欧元|
|IN_REPO|RBI|政策回购利率（官网更新日快照）|M|%|
|US_UPPER|Fed|联邦基金目标区间上限（调整月末次）|M|%|
|FR_CPI|INSEE|法国 CPI 总指数未季调|M|2025=100|
|CLI|OECD|综合领先指标（振幅调整）|M|指数|
|CCICP|OECD|消费者信心|M|指数|
|BCICP|OECD|商业信心|M|指数|
|PRVM|OECD|工业生产 B–E 季调|M|2015=100|
|EU_IP|Eurostat|工业生产 B–D 季节日历调整|M|2021=100|
|EU_RETAIL|Eurostat|零售量 G47 季节日历调整|M|2021=100|
|EU_GDP|Eurostat|实际 GDP 季节日历调整同比|Q|%|
|EU_EMP|Eurostat|国内就业人数季节日历调整|Q|千人|
|EU_HICP|Eurostat|HICP 总指数同比|M|%|
|EU_STOCK|Eurostat|工业产成品库存调查季调|M|余额点|
|ILO_UN|ILOSTAT|15 岁及以上失业率|Q|%|
|ILO_EMP|ILOSTAT|15 岁及以上就业人口比率|Q|%|
|ILO_LF|ILOSTAT|15 岁及以上劳动参与率|Q|%|
|ILO_PAY|ILOSTAT|雇员平均名义月收入|A|本币|
|CA_RATE|BoC|隔夜目标利率（月内末次观测）|M|%|
|RU_RATE|CBR|关键利率（月内末次观测）|M|%|
|KR_RATE|BoK|基准利率（调整月末次）|M|%|
|UK_CPI|ONS|CPI 同比|M|%|
|BR_IPCA|IBGE|IPCA|M|1993-12=100|
|CN_MM0|PBOC|M0 月末余额|M|亿元|
|CN_MM1|PBOC|M1 月末余额（2025 新口径）|M|亿元|
|CN_MM2|PBOC|M2 月末余额|M|亿元|
|CN_SOC|PBOC|社融存量|M|万亿元|
|CN_LOAN_M|PBOC|社融中人民币贷款余额|M|万亿元|
|CN_RATE_M|PBOC|同业拆借加权平均利率|M|%|
|ZEW_DE|ZEW|德国经济预期|M|余额点|
|IFO_DE|ifo|德国商业景气季调|M|2015=100|
|TANKAN|BoJ|短观大型制造业景气|Q|DI点|
|TANKAN_NEXT|BoJ|短观大型制造业下季预期（按调查季）|Q|DI点|
|TANKAN_CAPEX|BoJ|大型全行业当财年含土地固定投资计划同比|Q|%|
|TRADE|Comtrade|全球及指定伙伴货物进出口与 HS 章|A|美元|
|BRENT|PinkSheet|布伦特原油|M|美元/桶|
|GAS_US|PinkSheet|美国天然气|M|美元/百万英热单位|
|GOLD|PinkSheet|黄金|M|美元/金衡盎司|
|COPPER|PinkSheet|铜|M|美元/吨|
|MAIZE|PinkSheet|玉米|M|美元/吨|

## 制造业增加值/GDP

统一编码：`MANUFACTURING`。[NV.IND.MANF.ZS](https://api.worldbank.org/v2/en/indicator/NV.IND.MANF.ZS?downloadformat=csv) · A · %。

已包含在工业中，不重复累计。

## 服务业增加值/GDP

统一编码：`SERVICES`。[NV.SRV.TOTL.ZS](https://api.worldbank.org/v2/en/indicator/NV.SRV.TOTL.ZS?downloadformat=csv) · A · %。

现价产业结构，不表示实际增长贡献。

## 居民消费/GDP

统一编码：`CONSUMPTION`。[NE.CON.PRVT.ZS](https://api.worldbank.org/v2/en/indicator/NE.CON.PRVT.ZS?downloadformat=csv) · A · %。

含为住户服务的非营利机构。

## 政府最终消费/GDP

统一编码：`PUBLIC_CONSUMPTION`。[NE.CON.GOVT.ZS](https://api.worldbank.org/v2/en/indicator/NE.CON.GOVT.ZS?downloadformat=csv) · A · %。

不等于全部财政支出。

## 资本形成/GDP

统一编码：`CAPITAL`。[NE.GDI.TOTL.ZS](https://api.worldbank.org/v2/en/indicator/NE.GDI.TOTL.ZS?downloadformat=csv) · A · %。

包含存货变动。

## 出口/GDP

统一编码：`EXPORTS`。[NE.EXP.GNFS.ZS](https://api.worldbank.org/v2/en/indicator/NE.EXP.GNFS.ZS?downloadformat=csv) · A · %。

货物与服务。

## 进口/GDP

统一编码：`IMPORTS`。[NE.IMP.GNFS.ZS](https://api.worldbank.org/v2/en/indicator/NE.IMP.GNFS.ZS?downloadformat=csv) · A · %。

货物与服务。

## 65 岁及以上人口占比

统一编码：`AGE65`。[SP.POP.65UP.TO.ZS](https://api.worldbank.org/v2/en/indicator/SP.POP.65UP.TO.ZS?downloadformat=csv) · A · %。

分母为总人口。

## 美国实际个人可支配收入

统一编码：`DISPOSABLE`。[A067RX1A020NBEA](https://fred.stlouisfed.org/graph/fredgraph.csv?id=A067RX1A020NBEA) · A · 十亿链式美元。

BEA 经 FRED 发布，年度总量，不是人均值。其他经济体尚未接入。

## 私人非金融部门偿债比率

统一编码：`DSR`。[WS_DSR](https://stats.bis.org/api/v1/data/WS_DSR/Q..P?format=csv&startPeriod=2000) · Q · %。

还本付息占收入比重，非 GDP 占比。

## 一般政府财政余额/GDP

统一编码：`BALANCE`。[GGXCNL_NGDP](https://www.imf.org/external/datamapper/api/v1/GGXCNL_NGDP) · A · %。

IMF DataMapper，正为盈余、负为赤字；实绩与估计状态未知，可能含预测。

## 一般政府总债务/GDP

统一编码：`GOV_DEBT`。[GGXWDG_NGDP](https://www.imf.org/external/datamapper/api/v1/GGXWDG_NGDP) · A · %。

IMF DataMapper，实绩与估计状态未知，可能含预测。

## 贸易开放度

统一编码：`OPENNESS`。[NE.TRD.GNFS.ZS](https://api.worldbank.org/v2/en/indicator/NE.TRD.GNFS.ZS?downloadformat=csv) · A · %。

货物与服务进出口总额/GDP，可超过 100%。

## 经常账户余额/GDP

统一编码：`CURRENT_ACCOUNT`。[BN.CAB.XOKA.GD.ZS](https://api.worldbank.org/v2/en/indicator/BN.CAB.XOKA.GD.ZS?downloadformat=csv) · A · %。

还包含初次和二次收入。

## 储备进口覆盖月数

统一编码：`RESERVES`。[FI.RES.TOTL.MO](https://api.worldbank.org/v2/en/indicator/FI.RES.TOTL.MO?downloadformat=csv) · A · 月。

含黄金的总储备相对月均进口支出，不等同外债偿付保证。

## 银行不良贷款率

统一编码：`NPL`。[FB.AST.NPER.ZS](https://api.worldbank.org/v2/en/indicator/FB.AST.NPER.ZS?downloadformat=csv) · A · %。

不良贷款占贷款总额比重，认定标准因国而异。

## 实际住宅价格指数

统一编码：`HOUSE_INDEX`。[WS_SPP](https://stats.bis.org/api/v1/data/WS_SPP/Q..R?format=csv&startPeriod=2000) · Q · 指数。

BIS 选定住宅价格系列，2010=100，地域与房型覆盖因国而异。

## 国别金融来源

仅在相同指标内按下列顺序取值。参考机构不代表直接接入。

| 经济体 | 本地参考机构 | 已配置来源 |
| --- | --- | --- |
| CHN | 中国人民银行 | PBOC → NBS → BIS → WDI |
| USA | 美联储 | BIS → IMF_IR → WDI |
| JPN | 日本银行 | IMF_MA → BIS → WDI → IMF_IR |
| KOR | 韩国银行 | IMF_IR → BIS → IMF_MA → WDI |
| IDN | 印度尼西亚银行 | IMF_MA → BIS → WDI → IMF_IR |
| CAN | 加拿大银行 | BIS → WDI → IMF_IR → IMF_MA |
| DEU | 德意志联邦银行及欧洲央行 | BIS → WDI |
| FRA | 法兰西银行及欧洲央行 | BIS → WDI |
| GBR | 英格兰银行 | BIS → WDI |
| RUS | 俄罗斯银行 | BIS → IMF_IR → WDI → IMF_MA |
| IND | 印度储备银行 | BIS → WDI |
| BRA | 巴西中央银行 | IMF_MA → IMF_IR → BIS → WDI |
| MEX | 墨西哥银行 | IMF_MA → IMF_IR → BIS → WDI |

## 地区口径

| 代码 | 地区 | 上级 | 说明 |
| --- | --- | --- | --- |
| WLD | 世界 | — | — |
| EAS | 东亚与太平洋 | WLD | 世界银行区域口径，含所有收入组 |
| CHN | 中国 | EAS | — |
| JPN | 日本 | EAS | — |
| KOR | 韩国 | EAS | — |
| IDN | 印度尼西亚 | EAS | — |
| NAC | 北美洲 | WLD | — |
| USA | 美国 | NAC | — |
| CAN | 加拿大 | NAC | — |
| ECS | 欧洲与中亚 | WLD | — |
| DEU | 德国 | ECS | — |
| FRA | 法国 | ECS | — |
| GBR | 英国 | ECS | — |
| RUS | 俄罗斯 | ECS | — |
| SAS | 南亚 | WLD | — |
| IND | 印度 | SAS | — |
| LCN | 拉丁美洲与加勒比 | WLD | — |
| BRA | 巴西 | LCN | — |
| MEX | 墨西哥 | LCN | — |
