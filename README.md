# Econ Atlas · 经济图谱

## v1.1 研究数据扩展

在「国家研究」展开「景气、贸易与商品价格」，按所选年查看月季读数、全球商品基准、伙伴及商品章份额。日本可核对短观预期；周期比较新增 OECD CLI。已有 v1.0 用户更新依赖 `python -m pip install -r requirements.txt`，停 API 并备份后执行 `python -m backend.source_sync --economy CHN --year 2024`，校验后重启。经济体和年份仅限定贸易请求。详见[同步与恢复](docs/operations.md)和[实际覆盖](docs/data/research-sources.md)。

## v1.0 从一次选择开始研究

打开「国家研究」，默认中国、2024 年（固定示例年）。先看体量、结构、周期、风险和潜力，再展开「维度详情」或「年度指标与国际比较」。点「经济增长、价格与汇率 → 核对 GDP 原始记录」，查当年原值、来源和批次；按 Esc 回到原问题。

- 「数据探索」提供世界、5 个区域及 13 个经济体的 22 项年度指标，其中 5 项仅适用于经济体。最多比较 5 国，点「应用到国家研究」才把首个对象和所选区间带回首页。
- 「专题研究」沿用研究对象和年份。季度在展开周期分析后选择。查看「数据覆盖」不会改变研究条件。详见[入口和时间规则](docs/product/navigation.md)。
- 已完成上一版同步的本机直接重启前后端即可，无需迁移数据库。同步后可离线查询。快照变化时点「重新核对」获取新目录和读数。

v0.7 统一查询 WDI 年度指标和国际清算银行 BIS 季末信贷占比、月末政策利率。所有业务调用使用 `/api/v2` 和[统一编码](docs/data/indicators.md)。首次升级先停 API，备份并移走两份原库，按下方命令重新同步。详见[升级、补位与恢复](docs/operations.md)。

## 周期档案与旧版升级

打开「国家研究 → 经济周期分析 → 展开周期分析」后选择季度。中国 2025-Q4 可核对动能象限与证据，美国 2025-Q2 可查八维、指数和历史采样回测。逐项最新不生成联合判断。数据缺口及采样限制见[来源说明](docs/data/cycle-sources.md)。

已有数据时停 API，备份 `data/` 中三份数据库及 `raw/`（首次接入时没有 `cycle.duckdb`）。运行下方两条 `cycle_sync` 命令，校验后重启 API。按国重试可用 `python -m backend.cycle_sync --economy CHN`。中美历史档案可单独加 `--archives` 同步。中国早期公报需要前端 Playwright 和 Chromium，先执行 `npm --prefix frontend ci` 和 `npm --prefix frontend exec -- playwright install chromium`。

## v0.8 国家经济画像

已有 v0.7 库：停止本机 API，备份 `data/atlas.duckdb`、`data/bis.duckdb` 和 `data/raw/`，运行 `python -m backend.profile_sync`、`python -m backend.store --verify`，重启 API。画像页选择中国 2024，展开「贸易与收支」核对开放度，点击读数查看窗口趋势、同期参照和原始输入。详见[覆盖与限制](docs/scenarios/profile.md)。

## 初次运行

已有 v0.7 数据时，停 API、备份后运行 `python -m backend.country`，再校验并重启。选择「国家研究 → 中国 → 2025 → 货币、利率与信贷」查人民银行和统计局指标；切换韩国查 IMF 市场利率。13 个经济体的[来源策略](docs/data/indicators.md#国别金融来源)按指标生效。

需要 Conda、Node.js 22.12+ 和 npm。在仓库根目录运行：

```bash
conda create -n econ-atlas --override-channels -c conda-forge python=3.12 pip -y
conda activate econ-atlas
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend exec -- playwright install chromium
python -m backend.sync
python -m backend.bis
python -m backend.country
python -m backend.profile_sync
python -m backend.cycle_sync
python -m backend.cycle_sync --archives
python -m backend.store --verify
```

在三个终端从根目录分别启动，Python 命令前都执行 `conda activate econ-atlas`。

| 服务 | 命令 | 地址 |
| --- | --- | --- |
| 数据 API | `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000` | [API 文档](http://127.0.0.1:8000/docs) |
| 研究界面 | `npm --prefix frontend run dev` | [经济图谱](http://127.0.0.1:5173) |
| 项目文档 | `python -m mkdocs serve -a 127.0.0.1:8001` | [文档站](http://127.0.0.1:8001) |

每个终端按 Ctrl+C 停止对应服务。再次启动无需联网同步。更新前先停 API，详见[操作手册](docs/operations.md)。

## 验证

```bash
python -m pytest -q
python -m scripts.dictionary --check
python -m mkdocs build --strict
npm --prefix frontend run build
cd frontend
npx playwright install chromium --only-shell
npm test
```

测试使用离线样本及独立端口 5174；Linux 缺少浏览器系统库时参照 CI 的 `--with-deps`。

[文档首页](docs/index.md) · [协作规范](AGENTS.md) · [路线图](ROADMAP.md) · [变更记录](CHANGELOG.md)
