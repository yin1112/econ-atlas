# v1.1 研究扩展来源

2026-12-19 核对本地快照 `2a782525732f`（前缀）。新增 55 份原件、16,776 条观测。以下计数按实际入库统计，不保证每期均有值。原始 URL 和 SHA-256 由统一接口随观测返回；依赖和重试见[操作手册](../operations.md)。原件仅供本地核对，未随代码分发。

## 跨国序列

| 来源 | 已入库 | 核对与边界 |
| --- | ---: | --- |
| [OECD](https://sdmx.oecd.org/public/rest/v1/dataflow) | 6,811 | 2015 年起，CLI 12 国（缺俄罗斯），消费及商业信心各 13 国，季调工业生产 11 国。CLI 仅整季均值参与同季对照，不合成 LEI。 |
| [Eurostat](https://ec.europa.eu/eurostat/) | 1,260 | 德法工业生产、零售量、实际 GDP 同比、HICP 同比、库存调查；国内就业人数仅取得一国。德国工业生产 2025-01 为 93.0（2021=100）。 |
| [ILOSTAT](https://ilostat.ilo.org/) | 1,638 | 固定国别调查编号、总性别和 15 岁及以上人口。失业率 13 国、参与率及就业人口比各 12 国；美国 2025-Q1 失业率 4.364%。平均名义月收入为年度本币序列，8 国。 |
| [UN Comtrade](https://comtradeplus.un.org/) | 479 | 2024 年 12 国；俄罗斯缺有效全球总额。取进出口、全球和指定三伙伴、总计与第 27、84、85、87 章；缺格不补零。中国出口总额 3,576,543,293,842 美元，85 章占 25.92%。 |
| [世界银行 Pink Sheet](https://www.worldbank.org/en/research/commodity-markets) | 4,015 | 全球 WLD，2026-11 止。2025-01 布伦特 79.2 美元/桶，黄金 2,710 美元/金衡盎司，玉米 214.4 美元/吨。另有美国天然气、铜。 |

## 国别证据

| 经济体 | 本次核实的入口与限制 |
| --- | --- |
| 中国 | [人民银行](https://www.pbc.gov.cn/diaochatongjisi/116219/116319/5570903/index.html) 2025 年月表 72 条：M0/M1/M2 余额、社融存量及其中人民币贷款、同业拆借加权利率。M1 仅新口径；社融中贷款与全部金融机构贷款不混用。年度报告及统计局历史公报分列。 |
| 美国 | [美联储](https://www.federalreserve.gov/monetarypolicy/openmarket.htm) 2015 年起目标区间调整月末次上限；既有 BEA 公报，BLS 请求被拒。 |
| 日本 | [日本银行](https://www.boj.or.jp/en/statistics/tk/gaiyo/index.htm) 短观 2023-Q1 至 2026-Q4 共 16 份，东京发布日次日零时生效。大型制造业实际及下季预期、大型全行业当财年含土地投资计划。总务省未接入。 |
| 德国 | [ifo](https://www.ifo.de/en/facts/2026-12-17/ifo-business-climate-rises-slightly-december-2026) 2026-12-17 公报含 13 个月，均按该期公报日期生效；[ZEW](https://www.zew.de/fileadmin/FTP/div/konjunktur.xls) 预期 412 条，截至 2026-03，无逐期版本。[联邦银行](https://api.statistiken.bundesbank.de/) 转发 ECB 欧元兑美元月末价，非德国独有。Destatis 试查页失效。 |
| 韩国 | [韩国银行](https://www.bok.or.kr/eng/singl/baseRate/progress.do?dataSeCd=01&menuNo=400016) 基准利率调整月，不补无调整月份。统计局未接入。 |
| 加拿大 | [加拿大银行](https://www.bankofcanada.ca/valet/observations/V39079/json) 隔夜目标月内末次观测；统计局未接入。 |
| 法国 | [INSEE](https://api.insee.fr/melodi/data/DS_IPC_PRINC) 2025 基期未季调 CPI，1996-01 至 2026-11。法兰西银行未接入。 |
| 英国 | [ONS](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23/data) CPI 同比。英格兰银行未接入。 |
| 俄罗斯 | [俄罗斯银行](https://www.cbr.ru/hd_base/KeyRate/) 2020—2026 关键利率月内末次观测；Rosstat 未接入。 |
| 印度 | [RBI](https://www.rbi.org.in/) 页面更新月回购利率快照，仅 2026-12，不推断决议日。MoSPI 未取得观测。 |
| 巴西 | [IBGE](https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all) IPCA 指数；BCB 请求被拒。 |
| 印尼 | BI 连接中断，BPS 入口受限，暂无直连读数。 |
| 墨西哥 | Banxico、INEGI 的 TLS 连接未完成，暂无直连读数。 |

## 历史检验

按 BR-021，最新修订表不当历史档案。日本短观以本季预期减本季实际的方向，对照下季实际减本季实际；相邻期缺数或任一方向持平则排除。2023-Q1 到 2026-Q4 命中 6/12，延续基准另需前季，命中 7/11。分母不同，小样本不证明预测有效。2024-Q1 的 11 点从 UTC 2024-04-01 15:00 可见；7 月第二次公报可见 Q2 的 13 点，Q1 仍为 11 点。
