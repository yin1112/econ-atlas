# Econ Atlas · 经济图谱

在本机浏览世界、东亚与太平洋、中国的 GDP 年度走势。数据取自世界银行，支持同步后离线查询。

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
