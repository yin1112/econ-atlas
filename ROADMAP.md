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
| v0.8 已实现，部分数据受限 | 国家经济画像深化，SC-001 至 SC-013 | [专项规格](docs/superpowers/specs/2026-12-18-v0.8-design.md) · [八阶段实施计划](docs/superpowers/plans/2026-12-18-v0.8.md) |
| v0.9 已实现，国别覆盖受限 | [SC-014 国家经济周期](docs/scenarios/cycle.md) | [方案 C 专项规格](docs/superpowers/specs/2026-12-18-v0.9-design.md) · [十阶段实施记录](docs/superpowers/plans/2026-12-18-v0.9.md) |

v0.8 从综合概览进入增长、产业、人口、消费与金融研究。[研究边界](docs/scenarios/profile.md)：财政统计状态未知，实际收入限美国，支出结构不等于增长贡献。

v0.9 国家画像支持季度时钟、三组实验指数、八维证据、历史转向、中美回测和多国比较。2025-Q2 可做 13 国单国判断，加拿大季调 GDP 单列。[实际覆盖与缺口](docs/data/cycle-sources.md)。

**v1.0 全面整合**：国家研究、数据探索、专题研究共享对象与年份，按快照核对证据。SC-001～014 的覆盖和限制见[八阶段实施记录](docs/superpowers/plans/2026-12-19-v1.0.md)。

**v1.1 来源扩展**：景气同季对照、日本短观、全球商品和指定贸易伙伴及商品章已接入。后续补国别直连和发布档案，详见[覆盖矩阵](docs/data/research-sources.md)。地图按研究反馈安排。
