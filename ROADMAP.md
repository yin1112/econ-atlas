# 路线图

按[产品愿景](docs/product/vision.md)用九个维度描述活动，按[计量与核算方法](docs/domain/index.md)核对变化，逐步连接货币、商品与服务、资产与财富三张网络。每个版本用[研究场景](docs/scenarios/index.md)检验新增能力。

## 已有基础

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

**v1.1 来源扩展**：景气同季对照、日本短观、全球商品价格和指定贸易伙伴及商品章已接入。详见[覆盖矩阵](docs/data/research-sources.md)。

## v1.2 经济评价体系（规划中）

按[原型与规格](docs/superpowers/specs/2026-12-19-v1.2-design.md)和[实施计划](docs/superpowers/plans/2026-12-19-v1.2.md)，先用中国 CPI（SC-005）验证能从状态回查原值和规则、缺年中断连续区间、修订与真实变化可区分。再用增长专题（SC-002）验证方法能否复用。

## 从国家基本面到全球经济图谱（候选）

**下一项建议：SC-015 中美广义货币月度对照。** 现有资料已包含两国 M2，适合先验证“总量怎样变”，再为“钱流向哪里”寻找交易证据。以下是候选研究顺序，尚未排入发布版本。

| 顺序 | 研究样本 | 进入下一步前应能核对什么 |
| --- | --- | --- |
| 1 · SC-015 | 中国 `CN_MM2` 与美国 `M2SL` | 列出各自币种、单位、月末或月均、季调、来源和可用月份。选共同月份，分别用本币余额复算同比；缺上年同月或口径断裂时说明原因，不跨期补值。 |
| 2 · SC-016 | 一组交易对手、一类证券、一个报告期 | 先验证来源是否披露双方、买卖方向与净额口径。只有持仓时仅展示持仓；交易对手所在地不推作最终受益人所在地。 |
| 3 · SC-017 | 一个进口经济体、一个伙伴、一种商品 | 同一商品编码、计量单位与时期下核对金额、数量和单位价值；缺数量时仅报告金额，不用全球基准价代替进口单价。 |
| 4 · SC-018 | 一个经济体的居民部门、两个相邻期末 | 用资产减负债核对净财富，再与净交易、重估和其他调整对账。缺项和未解释差额分别列示。 |

[SC-015 的首要缺口](docs/domain/finance/money.md)：已核实的中国月表仅覆盖 2025 年。先补齐至少一个可比的上年同月，核实美国同期覆盖，再交付一个可复算月份和一个证据不足的月份，均能追到[指标字典](docs/data/indicators.md)及来源。两国余额不直接相加。扩大覆盖后，再评估按当期与固定汇率估算样本总量，列明覆盖范围、重叠地区和缺口。

最后用同一经济体、部门、对象和时期串联三张网络，逐项标出能证实的关系与仍未知的去向。每日更新先列出新发布和修订的证据，再按数据实际频率解释变化。
