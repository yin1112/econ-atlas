# 经济周期发布档案

核对日期 2026-12-18。本地个人研究按原件 SHA-256 记录版本，数据再分发权限需分别核实。每个来源独立刷新，未取得带日期的历史版本时只参与最新修订重算。

- [IMF QNEA](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/QNEA/~/*.B1GQ.Q.NSA.XDC.Q)：季度国内生产总值，数量口径、本币、未季调；同一基准年序列与去年同季相比，不能比较各国本币金额。
- [IMF CPI](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/CPI/~/*.CPI._T.YOY_PCH_PA_PT.M)：全项目月同比，三个完整月算术平均；不以季度末单月代替。
- [圣路易斯联储 FRED](https://fred.stlouisfed.org/)：按字典代码查 `https://fred.stlouisfed.org/series/代码`。美国新订单、新开工、工业生产、实际消费、失业率、核心 CPI 作为实验分组；库存销售比不是库存余额。非美经济体不借用美国信号。
- 美国 BEA 2025-Q1 实际 GDP 季调环比折年率 `GDP_SAAR_Q`：[4 月 30 日初值](https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-advance-estimate)和[5 月 29 日第二次估计](https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-second-estimate-and-corporate-profits-preliminary)，均于美东夏令时 08:30 发布。仅用于核对修订，不替代实际 GDP 同比。

## 2026-12-19 核对的覆盖矩阵

| 经济体 | IMF 季度 GDP / 月度 CPI | 2025-Q4 时钟 | 三组指数 / 历史采样 |
| --- | --- | --- | --- |
| 中国 | 均有 | 可计算 | 国家统计局初步核算、CPI 和制造业 PMI；仅领先组 |
| 日本、韩国、印度、印度尼西亚、德国、法国、英国、俄罗斯、巴西、墨西哥 | 均有 | 10 国可计算 | 未取得连续国别档案 |
| 加拿大 | [季调 GDP](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/QNEA/~/CAN.B1GQ.Q.SA.XDC.Q) / 有 CPI | 单国可计算，未季调比较留空 | 未接入 |
| 美国 | 均有，2025 年 10 月 CPI 缺失 | 不判断 | 最新版有三组指数；历史仅领先组 |

实际覆盖随刷新变化。其他维度复用 BIS 政策利率、私人非金融信贷占比、实际住宅价格。中国年度社融增量不能拆成八个季度计算信用脉冲。美国信用脉冲使用 [企业](https://fred.stlouisfed.org/series/BOGZ1FA144104005Q)和[家庭及非营利组织](https://fred.stlouisfed.org/series/BOGZ1FA154104005Q)债券与贷款净交易，将百万美元换成十亿美元后除以[名义 GDP](https://fred.stlouisfed.org/series/GDP)，分子分母均为季调折年率，滚动四季后与一年前对比。库存阶段按季末[实际库存](https://fred.stlouisfed.org/series/INVCMRMTSPL)和季度[实际销售](https://fred.stlouisfed.org/series/CMRMTSPL)合计的同比方向判别。

2025-Q2 单国时钟 13/13，未季调同季比较 12/13。新增 IMF [季度失业率](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/LS/~/*.U.PT.Q)和[实际最终消费支出](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/QNEA/~/*.P3.Q.NSA.XDC.Q)（含政府，加拿大单用 `P3.Q.SA.XDC.Q`）。同季中美八维有读数；印尼和巴西缺就业与库存，余下九国缺库存。失业率为国别口径，未纳入跨国排名。

## 中国历史公报

核对[国家统计局发布页](https://www.stats.gov.cn/sj/zxfb/) 75 份公报：14 份季度 GDP 初步核算、42 份全国 CPI 和 19 份制造业 PMI。按正文北京时间入库，不按网址日期。例：[2025 年二季度](https://www.stats.gov.cn/sj/zxfb/202507/t20250716_1960426.html)当季同比 5.2%，不用上半年累计 5.3%；[六月 CPI](https://www.stats.gov.cn/sj/zxfb/202507/t20250709_1960370.html) 取全国列同比；[六月 PMI](https://www.stats.gov.cn/sj/zxfb/202506/t20250630_1960283.html) 按当时可见的历史表逐月取数。公报公布值与 IMF 重算精度不同，分模式计算，不逐期拼接。

制造业新订单、采购量的季度均值按各自前 20 季标准化后等权形成实验 LEI。从业人员和产成品库存仅作调查证据；缺实际库存水平时不分类补库或去库。未验证中国 CEI、LAG。2023-Q4 至 2026-Q3 有 12 季可重建，排除零方向等不可评估情形，领先命中 4/8、延续基准 3/8，扩展窗口样本外 1/4。

## 美国历史采样与解释

[ALFRED](https://alfred.stlouisfed.org/) 的 GDPC1、CPIAUCNS、AMTMNO、HOUST 自 2018 年起取每年 2、5、8、11 月 15 日的存档，见[指标字典](indicators.md)。只有日期，按芝加哥次日零时起可用。采样日证明当日已知，不是原始首发日。以季度结束后下一季采样重算当季信号，缺期不跨越，按相邻三季评估领先指数的方向变化。历史使用季调实际 GDP 折年值计算同比，CPI 从未季调指数计算月同比。最新 IMF 口径与其不同，不把全部差异归因于修订。

2015-Q1 至 2026-Q3 查询窗口内有 32 季可重建、26 次有效评估：领先规则命中 14 次，延续增长动能方向命中 16 次。前四次仅积累样本，此后按过去表现选规则，同分取领先；样本外 11/22。中美结果均未证明预测有效。
