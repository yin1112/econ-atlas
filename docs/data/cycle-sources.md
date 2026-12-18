# 经济周期发布档案

核对日期 2026-12-18。本地个人研究按原件 SHA-256 记录版本，数据再分发权限需分别核实。每个来源独立刷新，未取得带日期的历史版本时只参与最新修订重算。

- [IMF QNEA](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/QNEA/~/*.B1GQ.Q.NSA.XDC.Q)：季度国内生产总值，数量口径、本币、未季调；同一基准年序列与去年同季相比，不能比较各国本币金额。
- [IMF CPI](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/CPI/~/*.CPI._T.YOY_PCH_PA_PT.M)：全项目月同比，三个完整月算术平均；不以季度末单月代替。
- [圣路易斯联储 FRED](https://fred.stlouisfed.org/)：按字典代码查 `https://fred.stlouisfed.org/series/代码`。美国新订单、新开工、工业生产、实际消费、失业率、核心 CPI 作为实验分组；库存销售比不是库存余额。非美经济体不借用美国信号。
- 美国 BEA 2025-Q1 实际 GDP 季调环比折年率 `GDP_SAAR_Q`：[4 月 30 日初值](https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-advance-estimate)和[5 月 29 日第二次估计](https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-second-estimate-and-corporate-profits-preliminary)，均于美东夏令时 08:30 发布。仅用于核对修订，不替代实际 GDP 同比。

## 2026-12-18 核对的覆盖矩阵

| 经济体 | IMF 季度 GDP / 月度 CPI | 2025-Q4 时钟 | 三组指数 / 历史采样 |
| --- | --- | --- | --- |
| 中国、日本、韩国、印度、印度尼西亚、德国、法国、英国、俄罗斯、巴西、墨西哥 | 均有 | 11 国可计算 | 未取得连续国别输入 |
| 加拿大 | 缺本次未季调 GDP 序列 / 有 CPI | 不判断 | 未接入 |
| 美国 | 均有，2025 年 10 月 CPI 缺失 | 不判断 | 最新版有三组指数；历史仅领先组 |

实际覆盖随刷新变化。其他维度复用 BIS 政策利率、私人非金融信贷占比、实际住宅价格。中国年度社融增量不能拆成八个季度计算信用脉冲。美国信用脉冲使用 [企业](https://fred.stlouisfed.org/series/BOGZ1FA144104005Q)和[家庭及非营利组织](https://fred.stlouisfed.org/series/BOGZ1FA154104005Q)债券与贷款净交易，将百万美元换成十亿美元后除以[名义 GDP](https://fred.stlouisfed.org/series/GDP)，分子分母均为季调折年率，滚动四季后与一年前对比。库存阶段按季末[实际库存](https://fred.stlouisfed.org/series/INVCMRMTSPL)和季度[实际销售](https://fred.stlouisfed.org/series/CMRMTSPL)合计的同比方向判别。

## 美国历史采样与解释

[ALFRED](https://alfred.stlouisfed.org/) 的 GDPC1、CPIAUCNS、AMTMNO、HOUST 取 2024—2026 年 2、5、8、11 月 15 日的存档，见[指标字典](indicators.md)。只有日期，按芝加哥次日零时起可用。采样日证明当日已知，不是原始首发日。以季度结束后下一季采样重算当季信号，缺期不跨越，按相邻三季评估领先指数的方向变化。历史使用季调实际 GDP 折年值计算同比，CPI 从未季调指数计算月同比。最新 IMF 口径与其不同，不把全部差异归因于修订。

2023-Q4 至 2026-Q3 只有 5 次有效评估：领先规则命中 2 次，延续增长动能方向命中 3 次。前四次仅积累样本，此后按过去表现选规则，同分取领先；样本外 0/1。未证明预测有效，不据此调高可靠程度。
