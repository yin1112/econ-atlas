# 路线图

按[产品愿景](docs/product/vision.md)组织数据查询和专题研究。每个版本用[业务场景](docs/scenarios/index.md)检验新增能力。下表为研究顺序，候选范围在对应迭代规格中确定。

| 版本 | 研究目标 | 能力与范围 |
| --- | --- | --- |
| v0.1 已实现 | [SC-001 经济规模](docs/scenarios/economic-scale.md) | 世界 → 东亚与太平洋 → 中国的现价美元 GDP 查询，见[实施记录](docs/superpowers/plans/2026-12-18-v0.1.md) |
| v0.2 已实现 | [SC-002 实际增长](docs/scenarios/economic-growth.md) | 双指标概览、独立趋势图、按年对照金额与增速，见[实施记录](docs/superpowers/plans/2026-12-18-v0.2.md) |
| v0.3 已实现 | [SC-003 人均产出](docs/scenarios/per-capita-output.md)、[SC-004 经济体比较](docs/scenarios/comparison.md) | 13 个经济体、6 个指标、同图比较与共同年份，见[实施记录](docs/superpowers/plans/2026-12-18-v0.3.md) |
| v0.4 已实现 | SC-002、[SC-005](docs/scenarios/inflation.md)、[SC-007](docs/scenarios/exchange.md) | 首个增长、价格与汇率专题，支持变化分解和证据核对，见[实施记录](docs/superpowers/plans/2026-12-18-v0.4.md) |
| v0.5 已实现 | [SC-006 增长与就业](docs/scenarios/employment.md) | 经济体画像、三种年份策略、跨入口核对就业证据，见[实施记录](docs/superpowers/plans/2026-12-18-v0.5.md) |
| v0.6 已实现 | [SC-008 货币与金融](docs/scenarios/finance.md) | 六项年度指标、金融共同年与数据覆盖，见[实施记录](docs/superpowers/plans/2026-12-18-v0.6.md)及[第二来源评估](docs/data/finance-sources.md) |
| v0.6.1 已实现 | SC-008 多来源证据 | [BIS 季度信贷和月度政策利率](docs/superpowers/plans/2026-12-18-bis.md)，独立于 WDI 年度快照 |
| v0.7 已实现 | SC-001 至 SC-008 统一数据服务 | [原件回放、标准观测、按优先级补位和统一计算](docs/superpowers/plans/2026-12-18-v0.7.md) |
| 已实现 | SC-008 国别金融来源 | [中国报告、IMF 两条序列与画像](docs/superpowers/plans/2026-12-18-country-finance.md) |
| 后续候选 | SC-009 财政分析 | 联系财政余额、债务和估值调整 |
| v0.8 候选 | SC-010 国际经济 | 考察贸易依赖程度，扩展至国际收支 |

地图按研究反馈安排。双边贸易需单独设计伙伴国和商品维度，不能直接套用地区年度序列。
