# Econ Atlas · 经济图谱

在本机查询世界、5 个区域及 13 个经济体的世界银行数据。同步后可离线使用。「地区概览」支持 16 项指标，其中 5 项仅适用于经济体。「经济体比较」可选最多 5 个经济体。进入「经济体画像」选择中国、2024 年，查看增长、价格与就业，点击公布指标查看历史，或进入就业和汇率专题核对证据。

升级到 v0.5：先停 API、备份旧库，再在项目根目录执行 `python -m backend.sync`，重启 API 并刷新页面。同步前仍可按旧目录查询。详见[升级与恢复](docs/operations.md)。

## 初次运行

需要 Conda、Node.js 22.12+ 和 npm。在仓库根目录运行：

```bash
conda create -n econ-atlas --override-channels -c conda-forge python=3.12 pip -y
conda activate econ-atlas
python -m pip install -r requirements.txt
npm --prefix frontend ci
python -m backend.sync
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
