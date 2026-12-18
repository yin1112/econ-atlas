# SC-007 · 汇率如何影响美元 GDP？

**研究目标**：解释本币经济规模上升、美元规模却下降的情形。v0.4 在「专题研究」中提供同一经济体的折算对照。

## 日本 2022 年实例

来源：世界银行 WDI，2026-12-16 更新，2026-12-18 引用。以下结果保留两位小数，原始值与链接可在专题底部核对。

1. **公布值**：[实际增速](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG)为 1.33%，[GDP 平减指数通胀率](https://data.worldbank.org/indicator/NY.GDP.DEFL.KD.ZG)为 0.64%。[每美元兑换的日元](https://data.worldbank.org/indicator/PA.NUS.FCRF)从 109.75 增至 131.50。
2. **计算值**：按两年的[本币现价 GDP](https://data.worldbank.org/indicator/NY.GDP.MKTP.CN)计算，若两年都用上年汇率，增幅为 1.98%。改用各年平均汇率后，变化率为 −14.89%，与[美元金额](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD)算出的同比在显示精度内一致。
3. **解读**：每美元兑换日元数上升 19.81%，折算效应足以改变方向。这个百分数并非日元以美元计价的跌幅，折算关系也不能说明汇率为何变化。

遵循 [BR-010](../domain/business-rules.md#br-010) 和 [BR-013](../domain/business-rules.md#br-013)。其他经济体可能采用不同折算因子，需保留并核对残差。
