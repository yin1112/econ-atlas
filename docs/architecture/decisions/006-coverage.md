# ADR 006：来源序列与覆盖

覆盖接口已由 [ADR 008](008-standard.md) 替代。

2026-12-18 · 已采纳，扩展 [ADR 004](004-research.md) 和 [ADR 005](005-profile.md)。

金融序列不一定覆盖每个经济体。全量强制有值会拒绝合法来源空白，放弃完整性检查会掩盖故障；同时接入多个来源还需处理非年度频率和不同定义。

采用年度 WDI 单来源、显式来源序列元数据和逐组合空白许可。沿用原指标代码作为 WDI 来源代码，旧快照按默认年度字段读取。`allow_empty` 只允许已收到记录的空序列；有值时照常接入，若上次有值本次全空则拒绝更新。代价是范围变化需人工核实。详见 [BR-016](../../domain/business-rules.md#br-016)。

`GET /api/coverage/{region}/{year}` 从成功快照统计非空首末年、年数和研究年状态：`available`、`missing`、`uncovered`、`not_applicable`、`not_synced`。最近尝试失败由 `sync_failed` 独立表示。画像将金融组单独求交集；专题只使用明确选择的年份。
