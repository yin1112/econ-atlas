# 经济图谱

Econ Atlas 帮助个人研究者查询经济数据，围绕研究问题核对证据。

- **从数据出发**：在[指标字典](data/indicators.md)核对单位和来源，再进入本地应用查数。
- **从问题出发**：在[研究场景清单](scenarios/index.md)选择问题，查看分析步骤和当前缺少的证据。

## 经济增长和失业率下降是否意味着就业改善？

进入[经济体画像](http://127.0.0.1:5173)，选择中国、2024 年。从「经济增长与就业」核对三项比率的分母与变化，参阅 [SC-006](scenarios/employment.md)。

## 为什么日本 2022 年美元 GDP 下降，实际产出却增长？

打开[研究界面](http://127.0.0.1:5173)的「专题研究」，选择日本、2022 年。先看美元金额与实际产出的方向，再对照固定汇率和各年平均汇率下的变化。下方原始证据表列出各序列的来源、上游版本和计算输入。参阅[案例与解读](scenarios/exchange.md)。

## 如何比较中国、美国、日本的人均产出？

在[研究界面](http://127.0.0.1:5173)选择「经济体比较」，勾选中国、美国、日本，选用人均 GDP（购买力平价 PPP）。限定起止年份后查看图例中的最近共同年份，再核对下方高亮行。参阅 [SC-004](scenarios/comparison.md) 了解比较局限。

## 从世界到一个国家，经济规模怎样变化？

打开[研究界面](http://127.0.0.1:5173)，依次切换世界、东亚与太平洋和中国。分别查看现价美元 GDP 和实际增速，在下方表格按同一年对照。比较地区时使用相同年份；区域已包含成员，不能将三条序列相加。

先按 [SC-001](scenarios/economic-scale.md) 描述现价美元规模。若发现规模下降，转到 [SC-002](scenarios/economic-growth.md) 了解如何判断实际产出变化；若关心平均每人的变化，参阅 [SC-003](scenarios/per-capita-output.md)。

## 查阅

- [产品愿景](product/vision.md) · [能力地图](product/capabilities.md) · [信息架构](product/navigation.md)：了解产品定位、现有能力和规划入口。
- [领域模型](domain/index.md)：从基础领域进入宏观经济、国际经济、货币与金融、财政，查阅 18 个主题的概念、案例与规则。
- [指标字典](data/indicators.md)：来源、单位、统计口径。
- [操作手册](operations.md)：同步、恢复、更新字典。
- [总体设计](architecture/overview.md)及[架构决策](architecture/decisions/001-snapshot.md)：产品范围和技术取舍。
- [v0.5 规格](superpowers/specs/2026-12-18-v0.5-design.md)与[实施记录](superpowers/plans/2026-12-18-v0.5.md)：验收条件、任务和结果。
