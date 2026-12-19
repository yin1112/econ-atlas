# 操作手册

## v1.2 年度评价

沿用年度库。重启 API 和界面后，从 `/api/v2/regions` 获取 `snapshot_id`，请求 `/api/v2/indicator-states/CHN?snapshot_id=…`。只支持当前快照，旧标识返回 409，历史时点返回 422，汇总地区返回 404。用所选点的批次和同一快照核对 `/api/v2/lineage/CPI_INFLATION/CHN/2024`。

更新数据后在原页面点「重新核对」并重新打开评价。按经济体比较最近成功结果；整页重载清空对照。无旧结果时仅报告当前快照，不推测修订。分档版本与应用版本独立，详见 [ADR 013](architecture/decisions/013-indicator-states.md)。

## v1.1 扩展来源

更新 `requirements.txt` 依赖，停 API，备份 `data/` 和目录配置。先完成已有年度、BIS、画像及周期同步。`python -m backend.source_sync` 逐文件同步扩展来源，贸易默认尝试 13 国 2024 年。可指定 `--source OECD`、`--source PBOC`、`--source BoJ` 或 `--source Comtrade --economy CHN --year 2024`。`--economy`、`--year` 只限定贸易；其他来源的固定报告期见[覆盖矩阵](data/research-sources.md)。

失败返回非零并写 `data/atlas.<任务>.sync-failed`，已成功批次保留。按来源重试，限流时按服务端提示稍后再试。运行 `python -m backend.store --verify` 核对原件，重启 API，刷新目录。若需撤销，停 API 并整体恢复备份。本次沿用 `cycle.duckdb`，无需修改表结构。

接口示例：`/api/v2/sources/CHN/2024`、`/api/v2/trade/CHN?year=2024&flow=X&partner=0&chapter=85`、`/api/v2/series/GOLD/WLD`。使用目录 `snapshot_id` 锁定版本；`mode=as_of` 另传含时区的 `as_of`。明细 `indicator` 用于 `/api/v2/lineage/{indicator}/{economy}/{period}`。

在项目根目录激活 `econ-atlas`。API 监听 8000，Vite 监听 5173，文档站监听 8001。运行命令见仓库 README。

## 日常使用

首次安装按 README 的「初次运行」同步并校验。已完成同步的本机可直接启动服务；首次使用扩展来源需先运行 `backend.source_sync`。打开「国家研究」，选择对象和年份；详情按实际观测期标注。查看[导航与举例](product/navigation.md)。

刷新失败时检查「数据覆盖」和各来源的最近成功时间；缺期不补零。遇到快照变化请点击「重新核对」；历史时点模式重新选择截止时间，缺少档案不改用最新结果。若同步破坏本地数据，停服务后成组恢复三库、原件、匹配目录与代码，再校验重启。

## 刷新年度 WDI 与恢复

1. 停止 API 和其他占用数据库的程序。备份整个 `data/` 和 `catalog/atlas.yml`，标注日期及对应代码版本。
2. 执行 `python -m backend.sync`，等待 388 个适用组合通过校验。按指标下载 CSV，超时后尝试同指标 JSON。失败时 `data/atlas.sync-failed` 标记最近尝试失败，不删除旧库；下次同步成功自动清除。
3. 执行 `python -m backend.store --verify` 核对原件。通过后启动 `python -m uvicorn backend.main:app`，刷新浏览器。检查[目录](http://127.0.0.1:8000/api/v2/regions)中 `update_available` 和 `sync_failed` 均为 `false`，在专题核对[日本年均汇率](http://127.0.0.1:8000/api/v2/series/FX_LCU_USD/JPN)及上游版本。
4. 若官方修订造成异常，停 API，把现有库另存后恢复备份，重启并比对同步时间。无备份只能重新下载最新官方版本。

同步时间是本机入库时间；截止年份取最后一条非空观测。来源修订可能影响历年数值。空库提示同步，服务不可达时检查 8000 端口后点击重试。

## 核对来源空白

打开「数据覆盖」或[德国 2024 年覆盖接口](http://127.0.0.1:8000/api/v2/coverage/DEU/2024)，核对有效年数、首末年与指定年状态。2026-12-16 版 WDI 中德国贷款利率未覆盖，私人部门信贷仍有历史值。不要用最近有效年冒充研究年。

`allow_empty` 仅用于已核实的来源空白。若提示已覆盖序列丢失，先保留原库并比对上游版本、地区行和口径，确认来源恢复后重试。不要删除旧库绕过检查。

## 独立刷新 BIS

停止 API，备份已有的 `data/bis.duckdb`，在仓库根目录运行 `python -m backend.bis`。重启 API 并刷新页面，通过[韩国金融数据](http://127.0.0.1:8000/api/v2/group/finance/KOR)检查 `status`、同步时间、原始时期和两个 CSV 的 SHA-256。`python -m backend.sync` 只刷新 WDI。

失败时 `data/bis.sync-failed` 标记上次尝试，原快照继续可用，下次成功自动清除。若旧观测消失，先核对上游是否修订、变更统计口径或截断响应。需回退时，停服务、另存当前 BIS 库后恢复备份，再重启。年度库无须替换。

## 国别来源刷新

停 API 并备份 `data/` 和 `catalog/atlas.yml`。已有 WDI 库后执行 `python -m backend.country`；单独重试用 `python -m backend.country --source IMF_IR`，来源可选 `PBOC`、`NBS`、`IMF_MA`、`IMF_IR`。各来源独立提交到年度库，失败保留此前批次并标记 `atlas.<来源>.sync-failed`。执行 `python -m backend.store --verify`，重启后查[国别组合](http://127.0.0.1:8000/api/v2/group/finance/CHN)的 `annual`、`policy`、`failed_sources` 与 [M2 血缘](http://127.0.0.1:8000/api/v2/lineage/CN_M2/CHN/2025)。恢复时停服务还原备份。

`catalog/atlas.yml` 的 `finance.policies` 按经济体配置。`order` 只对适用来源排序；可在单个经济体下写 `overrides: {CN_M2: [PBOC, NBS]}`。已通过下文等价检查并导入的补充来源也可指定如 `overrides: {LENDING_RATE: [EXAMPLE_LENDING, WDI]}`，仅列出的来源参加该项选择。调整后生成字典，新增覆盖时重新同步，重启服务。中国解析器限定 2025 年两份报告，新增年份需接入相应报告并保留历史。其他经济体参考机构名称不代表已直连。

## 经济周期与历史时点

停 API，备份 `data/atlas.duckdb`、`data/bis.duckdb`、`data/cycle.duckdb`、`data/raw/` 和 `catalog/atlas.yml`。运行 `python -m backend.cycle_sync`（当前月季数据及两份 BEA 公报）、`python -m backend.cycle_sync --archives`（中国公报和美国历史采样）。独立文件分事务入库，失败时命令报告 URL，已通过的文件保留；重试后运行 `python -m backend.store --verify`，重启 API，刷新页面。恢复时停服务还原整套备份。

按国执行 `python -m backend.cycle_sync --archives --economy CHN` 或 `USA`。中国早期公报由 Chromium 打开，归档原始 HTTP 响应；运行前执行 `npm --prefix frontend ci`、`npm --prefix frontend exec -- playwright install chromium`。中国公报按目录 `cycle.nbs_documents` 的已核验清单同步，补新期需增加文号。历史模式下选中国 2025-Q2，UTC 2025-07-16 01:30 可见当季初步核算值，前一分钟不可见。

在[周期接口](http://127.0.0.1:8000/api/v2/cycle/CHN/2025-Q4)查看证据，按返回的 `snapshot_id` 查询[历史](http://127.0.0.1:8000/api/v2/cycle-history/USA?start=2023-Q4&end=2025-Q2)与[同季比较](http://127.0.0.1:8000/api/v2/cycle-compare?economies=CHN,USA&quarter=2025-Q2)。跨服务重启若批次或策略变化，旧标识返回 409，需重查。时点参数使用 URL 查询串，包括 POST 计算。`mode=as_of&as_of=2025-05-16T06:00:00Z` 要求有时区；不可用时返回空值和原因，不能从同步时间推断发布时间。

例：[美国 2025-Q1 GDP 折年率初值](http://127.0.0.1:8000/api/v2/series/GDP_SAAR_Q/USA?start=2025-Q1&end=2025-Q1&mode=as_of&as_of=2025-04-30T13:00:00Z)。只收录两版，最新指本地最近收录版。历史档案不是每日连续快照，见[采样范围](data/cycle-sources.md)。

## 统一数据 API

查阅[指标字典](data/indicators.md)取得统一编码。`/api/v2/regions` 的 `metrics` 包含全部频率，`indicators` 是年度子集。以中国为例：

- [月度政策利率](http://127.0.0.1:8000/api/v2/series?indicator=POLICY_RATE&economy=CHN&frequency=M&start=2025-01&end=2025-12)：按期返回来源、批次、口径、时期起止和补位标记。频率须匹配目录，`start`、`end` 包含端点。
- [原始记录与指纹](http://127.0.0.1:8000/api/v2/lineage/POLICY_RATE/CHN/2025-12)：默认查当前选中的记录，追加 `?batch=批次号` 核对历史。按 `sha256` 在原件目录定位文件。
- [月度覆盖](http://127.0.0.1:8000/api/v2/coverage/CHN/2025?frequency=M)：`present` 是指定年有效期数，`count` 是全部有效期数。

```bash
curl -H 'Content-Type: application/json' http://127.0.0.1:8000/api/v2/calculate \
  -d '{"indicator":"GDP_CONSTANT_LCU","economy":"CHN","operation":"CAGR","start":"2020","end":"2025"}'
```

`YOY`、`POP` 按日历同比、环比；`CHANGE`、`CAGR` 按区间端点；`PP_CHANGE` 为百分点；`SHARE` 以 `reference` 为分母（默认 WLD）；`REBASE` 基期为 100。`MOVING_AVG` 要求窗口完整，`RESAMPLE` 只接受 12 月或第四季度转年末。`GDP_DECOMPOSITION` 用 `GDP_CURRENT_USD`，以汇率同比参与分解。`undefined` 表示输入缺失或无法计算。页面通过 `/api/v2/analysis/{economy}/{year}/{base}/{reference}` 批量读取同一套公式的结果。

## 配置等价年度补充来源

假设一个已核实的年度来源与 WDI 贷款利率完全等价，准备 UTF-8 CSV（表头 `area,period,value`，地区使用 `CHN` 等统一代码，年份四位，数值为原单位）及如下映射 JSON：

```json
{"source":"EXAMPLE_LENDING","code":"LOAN","indicator":"LENDING_RATE","definition":"LENDING_RATE:1","frequency":"A","unit":"%","priority":20}
```

停服务并备份后执行 `python -m backend.store --supplement data/loan.csv --mapping data/loan.json`，再校验、重启。每个补充序列使用独立来源 ID，重复导入须包含此前所有观测。数字越小优先级越高，补充来源须排在 WDI（10）之后。此例只是格式说明，未引入新的在线机构。口径由接入者核实，程序校验声明、范围、时期和单位。政策利率不能用来补贷款利率。

## 修改字典

地区按父级在前排列。修改 `catalog/atlas.yml` 后执行 `python -m scripts.dictionary`，重建并提交字典；同步成功并重启后，应用才会采用新的快照口径。执行 `python -m mkdocs build --strict`，断链须在提交前修复。
