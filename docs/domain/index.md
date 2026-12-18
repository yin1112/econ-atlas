# 领域模型

研究者问：“中国 2023 年的 GDP 是多少？和前几年相比，经济规模怎样变化？”这句话里，**中国**确定地区，**GDP**还需明确统计口径，**2023 年**指定观测时期。要看趋势，就固定地区和指标，沿年份读取一条时间序列。

## 五个领域，十八个主题

基础领域定义一条观测如何被识别和追溯。其余四个领域从不同角度解释同一个经济体。当前可查[经济规模、增长、人口、人均 GDP、价格、汇率、就业和金融](../data/indicators.md)。下列领域主题中的算例为假设，真实数据案例见 [SC-008](../scenarios/finance.md)。

| 领域 | 研究问题 | 主题 |
| --- | --- | --- |
| 基础领域 | 在哪里、量什么、何时、谁发布？ | [地区与经济体](geography.md) · [经济指标](indicator.md) · [时间序列](observation.md) · [数据来源](source.md) |
| 宏观经济 | 生产多少，增长是否伴随涨价和就业改善？ | [国民经济核算](macro/accounts.md) · [经济增长](macro/growth.md) · [人口与人均产出](macro/population.md) · [物价与通货膨胀](macro/prices.md) · [就业与失业](macro/labour.md) |
| 国际经济 | 与外部世界交换什么，如何计价和结算？ | [国际贸易](international/trade.md) · [国际收支](international/payments.md) · [汇率](international/exchange.md) · [购买力平价](international/ppp.md) |
| 货币与金融 | 资金以什么形式持有，价格和借贷规模如何变化？ | [货币供应](finance/money.md) · [利率](finance/rates.md) · [信贷](finance/credit.md) |
| 财政 | 政府收支如何形成，债务如何变化？ | [财政收入与支出](fiscal/balance.md) · [政府债务](fiscal/debt.md) |

## 跨领域追问

- **美元 GDP 下降，经济一定萎缩了吗？** 从[核算口径](macro/accounts.md)出发，检查[汇率](international/exchange.md)和价格变化，再用[实际增速](macro/growth.md)判断产出。
- **利率下降，企业融资一定增加了吗？** 区分[政策与贷款利率](finance/rates.md)，再看[信贷](finance/credit.md)的借款部门、净交易和期末余额。
- **政府出现赤字，债务率一定上升吗？** 先核对[财政余额](fiscal/balance.md)，再分解[债务余额和名义 GDP](fiscal/debt.md)的变化。

## 从问题到数据

| 研究者的操作 | 对应的业务概念 |
| --- | --- |
| 从世界进入东亚与太平洋，再选择中国 | [地区与经济体](geography.md)：切换统计范围 |
| 选择现价美元 GDP，核对来源和单位 | [经济指标](indicator.md)：明确衡量什么、如何计量 |
| 查看某年数值，或沿折线回看历年变化 | [时间序列](observation.md)：从一条记录到一组记录 |
| 发现同一年数值在两份报告中不同 | [数据来源](source.md)：核对发布机构、版本与修订 |
| 遇到折线断点或更新失败 | [业务规则](business-rules.md)：判断哪些结论仍然成立 |

一个地区可以观察多个指标，一个指标也可以用于多个地区。对同一份数据快照，**地区 + 指标**选定一条年度序列，再加上**年份**就能定位一个观测位置。这个位置可能没有数值。

## 开发时如何使用

跨领域专题：[经济周期与发布版本](cycle.md)把增长、物价、金融与劳动放在同一研究截止时点下核对。

需求、界面和测试沿用[统一术语](glossary.md)。讨论具体行为时引用规则编号，例如：“切换到中国后，缺失年份仍按 BR-001 显示断点。”指标代码、单位和来源查[指标字典](../data/indicators.md)，实现方式查[总体设计](../architecture/overview.md)。
