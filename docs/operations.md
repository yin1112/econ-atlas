# 操作手册

在项目根目录激活 `econ-atlas`。API 监听 8000，Vite 监听 5173，文档站监听 8001。运行命令见仓库 README。

## 刷新与恢复

v0.2 可以只读打开 v0.1 快照，页面会提示升级。首次升级请务必备份；升级成功后旧版程序不能直接读取新库。新前端需配套 v0.2 API。

1. 停止 API 和其他占用数据库的程序。需要保留旧版时复制 `data/atlas.duckdb` 到仓库外并标注日期。
2. 执行 `python -m backend.sync`，等待三个地区的两项指标全部通过校验。网络错误或校验失败时不要删除旧文件。首次同步失败可稍后重试。
3. 启动 `python -m uvicorn backend.main:app`，刷新浏览器。检查[目录](http://127.0.0.1:8000/api/regions)中 `legacy` 为 `false`，核对中国的[金额](http://127.0.0.1:8000/api/series/NY.GDP.MKTP.CD/CHN)与[增速](http://127.0.0.1:8000/api/series/NY.GDP.MKTP.KD.ZG/CHN)同步时间一致。
4. 若官方修订造成异常，停 API，把现有库另存后恢复备份，重启并比对同步时间。无备份只能重新下载最新官方版本。

同步时间是本机入库时间；截止年份取最后一条非空观测。来源修订可能影响历年数值。空库提示同步，服务不可达时检查 8000 端口后点击重试。

## 修改字典

地区按父级在前排列。修改 `catalog/atlas.yml` 后执行 `python -m scripts.dictionary`，重建并提交字典；同步成功并重启后，应用才会采用新的快照口径。执行 `python -m mkdocs build --strict`，断链须在提交前修复。
