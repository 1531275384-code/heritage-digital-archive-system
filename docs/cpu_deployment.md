# CPU 部署与性能复现

## Windows 运行

从项目根目录打开 PowerShell，使用 Python 3.12 或更新版本。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/init_db.py --db instance/heritage.db
.\.venv\Scripts\python.exe scripts/seed_data.py --db instance/heritage.db --size small
.\.venv\Scripts\python.exe scripts/build_search_index.py --db instance/heritage.db --output instance/public-search.json.gz
$env:HERITAGE_DATABASE = (Resolve-Path 'instance/heritage.db').Path
$env:HERITAGE_INDEX_FILE = (Resolve-Path 'instance/public-search.json.gz').Path
.\.venv\Scripts\python.exe wsgi.py --host 127.0.0.1 --port 5000 --threads 4
```

没有 `py` 时使用已验证版本的 `python -m venv .venv`。已含业务数据的数据库执行初始化命令完成增量迁移，示例生成用于新建实验库。另开 PowerShell 可访问 `/health`、打开 [本机登录页](http://127.0.0.1:5000/login) 或运行测试。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`python app.py` 继续用于本地开发。正式入口 `wsgi.py` 使用 Waitress 单进程线程池，并在开始接收请求前预热公开加权索引。已有索引仅在版本与 SQLite 快照匹配时加载。可用 `HERITAGE_MEDIA_ROOT` 设置受控媒体目录，`HERITAGE_INSTANCE` 设置本地持久化配置目录，`HERITAGE_SECRET_KEY` 设置跨重启稳定的签名密钥。HTTPS 入口使用 `HERITAGE_HTTPS=1` 启用安全 Cookie，公开部署的 TLS 由入口代理处理。[Waitress 部署指南](https://werkzeug.palletsprojects.com/en/stable/deployment/waitress/)

## Docker

镜像使用同一 Python、SQLite 与 Waitress 代码，以 UID 10001 运行，端口 5000，将数据库、WAL、写入密钥、媒体和派生索引保存在独立卷。初次运行以下命令。

```powershell
docker build -t heritage-archive .
docker volume create heritage-archive-data
docker run --rm -v heritage-archive-data:/var/lib/heritage heritage-archive python scripts/init_db.py --db /var/lib/heritage/heritage.db
docker run --rm -v heritage-archive-data:/var/lib/heritage heritage-archive python scripts/seed_data.py --db /var/lib/heritage/heritage.db --size small
docker run --rm -v heritage-archive-data:/var/lib/heritage heritage-archive python scripts/build_search_index.py --db /var/lib/heritage/heritage.db --output /var/lib/heritage/public-search.json.gz
docker run --rm --name heritage-archive -p 127.0.0.1:5000:5000 -v heritage-archive-data:/var/lib/heritage heritage-archive
```

媒体文件可放入卷内受控 `media` 子目录。演示口令存于卷内的本地凭据文件，由卷管理人员读取。系统以一个 SQLite 写者为并发边界。数据库卷用于同机持久化，写事务与文件的组合备份按运维窗口管理。[Dockerfile 指令参考](https://docs.docker.com/reference/dockerfile/)

## 查询与缓存

版本 7 以增量 SQL 增加运行版本表和三个实测索引。主题检索在冷启动构建稀疏倒排表，热查询先读短版本键，只回表补齐 Top-K。网页筛选通过参数绑定取候选 ID；角色和可见范围与原 API 一致。公开落盘索引是受控目录内的 Gzip JSON Lines，按特征逐条加载。服务端缓存最多保留四个权限范围和算法组合，同一范围有新版本时替换旧结构。SQL 触发器将版本更新和实际数据变化纳入同一事务，文件失效后通过当前快照重建。

图缓存按角色保留邻接表，BFS 首次访问记录前驱，达到深度或结果上限即停止扩张。授权核验的 SQL 读取结束后释放读快照，再分块核对媒体文件。批次导入把成功的外键编号查找保留到本批结束，仍由 SQLite 在写入时执行参照检查。详细设计见[第六章](upgrade_report.md#cpu-architecture)。

## 基准命令与计量口径

各命令独立建库。默认 Large 包含 99,327 条核心记录，也可传 `--size small` 或 `--size medium`。脚本生成 JSON 到标准输出。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m benchmarks.benchmark_sql --size large
.\.venv\Scripts\python.exe -X utf8 -m benchmarks.benchmark_retrieval --size large
.\.venv\Scripts\python.exe -X utf8 -m benchmarks.benchmark_graph --size large
.\.venv\Scripts\python.exe -X utf8 -m benchmarks.benchmark_concurrency --size large
```

| 指标 | 口径 |
| --- | --- |
| 数据规模 | 从相同种子重建后实际统计 13 张核心表，附业务指纹。运行版本表、媒体、索引均独立计量。 |
| 平均及 P95 | 请求或 SQL 结果消费完成时结束计时。平均为算术平均，P95 为升序样本中第 ceil(0.95 × n) 个值。预热次数随各项结果给出。 |
| 吞吐量 | 样本数 ÷ 计时窗口的总墙钟秒数。批导入另乘每批实际行数。 |
| CPU | process_time 增量覆盖进程各线程的用户态与系统态 CPU 时间。CPU 时间 ÷ 墙钟时间 × 100 表示单个逻辑核的等效占用，可能超过 100。并发脚本的 HTTP 客户端和 Waitress 位于同一进程。短样本可能低于系统计时粒度。 |
| 峰值内存 | 计时后独立重放，用 tracemalloc 报该次运行的 Python 分配峰值。热请求在索引已驻留时开始跟踪，数值表示额外 Python 分配。SQLite 原生分配、已有索引和操作系统页缓存另计。 |
| 文件大小 | SQLite 主文件、WAL、SHM 按采样时实存字节计量，已关闭连接时旁文件可能为零。SQL 组用整理后的两个独立副本比较新增索引页；检索组报告实际生成的 Gzip 索引文件大小。 |

SQL 组先核对行和顺序，再保存 `EXPLAIN QUERY PLAN`。作品分页同时比较索引及延后 JOIN 的改写，其他 SQL 用同一语句。检索单进程脚本的热 API 使用 Flask 测试客户端，真实并发脚本通过本机 HTTP 访问 Waitress，结果在各自口径下解释。阶段 6 将进行带人工相关性判断的正式算法对照。[阶段 5 原始输出](../data/evaluation/stage5)
