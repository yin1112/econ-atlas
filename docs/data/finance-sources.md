# 第二来源评估：BIS 与 IMF

2026-12-18 核对。已接入 BIS 两条数据流、WDI 22 项年度指标、IMF 两条年度序列和中国两份报告。BIS API v1 返回 SDMX 2.1 结构，未取得独立修订号，应用按下载文件指纹和本地同步时间追溯。

## 中国 2025 年

[人民银行金融统计数据报告（中国经济网转载，2026-01-15）](https://finance.ce.cn/bank12/scroll/202601/t20260115_2703216.shtml)公布年末 M2 余额 340.29 万亿元、同比增长 8.5%。[统计局公报（2026-02-28）](https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html)列为 340.3 万亿元，注明货币金融数据来自人民银行。按 BR-020 优先采用前者的精度，后者可补位。增速直接使用报告公布值，M1 采用修订口径。

## BIS：已接入

- [WS_TC 季度信贷样本](https://stats.bis.org/api/v1/data/WS_TC/Q..P.A.M.770.A?format=csv&startPeriod=2024&endPeriod=2024)：2024 年当前 13 个经济体各有 4 个非空季度。口径为所有部门对私人非金融部门的信贷，市场价值、占 GDP 比重、断点调整。贷款人和借款人范围不同于 WDI，不能填补 WDI 缺口。该序列本身仍不能回答净发放问题。
- [WS_CBPOL 月度政策利率](https://stats.bis.org/api/v1/data/WS_CBPOL/M.?format=csv&startPeriod=2024&endPeriod=2024)：11 个经济体各有 12 个月；德国和法国按各自国家代码无值。需单独建模欧元区政策适用关系，不能标成两国贷款利率。

当前按 [ADR 007](../architecture/decisions/007-bis.md) 固定部门、估值和断点调整方式，保留季度与月份。德国、法国引用欧元区 XM 的月末利率。政策工具可能变化，参考 BIS 原始 CSV 的 `COMPILATION` 和 `SUPP_INFO_BREAKS` 字段。四季度占比不相加，月末利率不充当年度均值。

## IMF：先核对序列映射

[MFS_IR 9.0.0](https://api.imf.org/external/sdmx/3.0/structure/dataflow/IMF.STA/MFS_IR) 和 [MFS_MA 10.0.1](https://api.imf.org/external/sdmx/3.0/structure/dataflow/IMF.STA/MFS_MA) 元数据可读。[韩国年度利率探测](https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/MFS_IR/~/KOR.*.A?startPeriod=2024&format=csvfile) 返回 SDMX JSON，结构含 7 个指标代码和 1964—2025 年时间维度。不能假定请求的格式和年份筛选已生效，需按响应维度解码、校验并过滤。

自 2000 年起按响应时期取值：[字典和取数地址](indicators.md)。`BM_MAI.XDC.A` 为本币原值，不再乘显示倍率；2025 年覆盖日本、印度尼西亚、巴西、墨西哥。`MMRT_RT_PT_A_PT.A` 为百分数，2025 年覆盖韩国、巴西、墨西哥。两条序列合计 328 条，含美国、加拿大、俄罗斯等历史观测。未核实等价的贷款品种不参与补位。
