# Econ Atlas · 经济图谱

Econ Atlas 是面向个人研究者的本地经济研究平台。从国家基本面开始，逐步追踪货币、商品与服务、资产与财富之间的联系。

[产品愿景](docs/product/vision.md) · [当前能力](docs/product/capabilities.md) · [研究场景](docs/scenarios/index.md) · [路线图](ROADMAP.md)

## 从一次选择开始研究

**v1.2 年度经济评价**：在「国家研究 → 国家经济画像 → 周期」或「经济增长、价格与汇率」点击「经济评价」。选中国 2024 年，点下一年查看 CPI 连续期数、平减指数和实际增速。展开「判断依据」「阶段记录」，点击色格切换指标，点「核对原始记录」查看来源。示例阈值不代表政策目标。已有年度数据无需重新同步，重启 API 和界面即可。见[评价范围](docs/domain/evaluation.md)。

打开「国家研究」，默认中国、2024 年（固定示例年）。先看体量、结构、周期、风险和潜力，再展开「维度详情」或「年度指标与国际比较」。点「经济增长、价格与汇率 → 核对 GDP 原始记录」，查当年原值、来源和批次；按 Esc 回到原问题。

- 「数据探索」提供世界、5 个区域及 13 个经济体的 22 项年度指标，其中 5 项仅适用于经济体。最多比较 5 国，点「应用到国家研究」才把首个对象和所选区间带回首页。
- 「专题研究」沿用研究对象和年份。季度在展开周期分析后选择。查看「数据覆盖」不会改变研究条件。详见[入口和时间规则](docs/product/navigation.md)。
- 「景气、贸易与商品价格」按研究年查看月季读数、全球商品基准、伙伴及商品章份额。日本可核对短观预期；周期比较可查看 OECD CLI。见[实际覆盖](docs/data/research-sources.md)。

同步后可离线查询。快照变化时点「重新核对」获取新目录和读数。各专题的证据范围见[国家画像](docs/scenarios/profile.md)、[周期档案](docs/data/cycle-sources.md)和[国别金融来源](docs/data/indicators.md#国别金融来源)。

## 初次运行

已有数据时先停 API、备份 `data/` 和 `catalog/atlas.yml`，按[操作手册](docs/operations.md)更新对应来源。首次安装按以下顺序同步；`source_sync` 负责景气、贸易等扩展数据，可加 `--economy CHN --year 2024` 限定贸易请求，其他来源不受这两个参数影响。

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
python -m backend.source_sync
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
