# 经济周期发布档案

核对日期 2026-12-18。本地个人研究按原件 SHA-256 记录版本，数据再分发权限需分别核实。每个来源独立刷新，未取得带日期的历史版本时只参与最新修订重算。

- [IMF QNEA](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/QNEA/~/*.B1GQ.Q.NSA.XDC.Q)：季度国内生产总值，数量口径、本币、未季调；同一基准年序列与去年同季相比，不能比较各国本币金额。
- [IMF CPI](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/CPI/~/*.CPI._T.YOY_PCH_PA_PT.M)：全项目月同比，三个完整月算术平均；不以季度末单月代替。
- [圣路易斯联储 FRED](https://fred.stlouisfed.org/)：按字典代码查 `https://fred.stlouisfed.org/series/代码`。美国新订单、新开工、工业生产、实际消费、失业率、核心 CPI 作为实验分组；库存销售比不是库存余额。非美经济体不借用美国信号。
- 美国 BEA 2025-Q1 实际 GDP 季调环比折年率 `GDP_SAAR_Q`：[4 月 30 日初值](https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-advance-estimate)和[5 月 29 日第二次估计](https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-second-estimate-and-corporate-profits-preliminary)，均于美东夏令时 08:30 发布。仅用于核对修订，不替代实际 GDP 同比。
