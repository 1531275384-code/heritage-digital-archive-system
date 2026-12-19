# 面向非遗数字资源的智能档案检索、数据治理与授权溯源系统

系统已提供多字段 TF-IDF 检索、可见档案的关联路径以及授权证据核验。SQLite 支持项目来源、CSV/JSON 目录交换、媒体版本和文件指纹。[运行接口](docs/algorithms.md) · [需求规格](docs/requirements.md) · [应用案例](docs/application_scenarios.md) · [技术报告](docs/upgrade_report.md) · [Word 初稿](docs/upgrade_report.docx)

关系数据库课程设计项目。系统管理非遗项目、传承人、技艺、数字作品元数据和传承活动。普通用户对已发布作品提交授权申请，专家作出最终决定，审核通过时在同一 SQLite 事务发放许可。用户按权限查询授权历史。项目名称、人物及授权资料均为教学模拟数据。

## 技术栈与功能

- Python 3.12+、Flask 3.1、Werkzeug 3.1、Jinja2。
- SQLite 3.37+、Python `sqlite3`、原生参数化 SQL、外键、视图、索引和触发器。
- 原生 HTML、CSS、JavaScript 和 Canvas。作品展示本地占位封面。

| 模块 | 已实现功能 |
| --- | --- |
| 档案 | 项目筛选分页和详情，传承人、技艺及活动管理，作品草稿、发布和归档 |
| 授权 | 申请、撤回、专家审核、发证、有效期和历史查询 |
| 账号 | 登录、退出、个人资料、角色及记录归属控制。管理员账号管理和日志查询通过接口访问 |
| 统计 | 档案总览、类别与地区分布、年度活动和授权统计 |

公开样本、三档模拟库及实际操作命令见[数据使用说明](data/README.md)。[报告第四章](docs/upgrade_report.md#data-design)说明交换边界、完整性与规模实测。

登录后可在智能检索、作品详情和授权记录中完成“检索—申请—审核—证据核对”。管理员在数据管理页提交交换包，并可审阅发布新增作品。[启动、API 与验收](docs/web_integration.md) · [第七章 系统功能实现](docs/upgrade_report.md#web-implementation) · [实机截图](docs/report_assets/stage4/README.md)

## 数据库与项目目录

版本 7 数据库含 13 张核心表、3 张扩展表和 1 张运行元数据表，共有 6 个视图、23 个显式索引和 53 个触发器。项目传承人与活动项目采用联合主键。作品的联合外键核验项目与创作者配对，审核的延迟外键保证通过时存在许可。[数据库设计摘要](docs/database_design_summary.md)

```text
heritage_system/
├── app.py / config.py / db.py    Flask 工厂、配置和 SQLite 连接
├── routes/                      页面和 API 蓝图
├── services/                    业务逻辑、参数化 SQL 与事务
├── utils/                       权限装饰器与数据校验
├── sql/                         表、约束、视图、索引、触发器和迁移
├── scripts/                     初始化、模拟数据、导出和查询计划
├── templates/ / static/         页面模板、样式、交互与本地插图
├── tests/                       数据库、事务、权限、备份与接口测试
├── benchmarks/                SQL、检索、关系与本机并发基准
├── docs/                        课程报告、数据库设计和测试记录
└── instance/                    本机数据库及本机演示账号文件
```

[Waitress 正式启动、Docker 与性能复现](docs/cpu_deployment.md) · [第三章 系统总体设计](docs/upgrade_report.md#system-design) · [第六章 技术架构与算力设计](docs/upgrade_report.md#cpu-architecture)

## 在 Windows 上运行

先安装 Python 3.12 或更新版本。访问私有仓库需要仓库权限。已将源码下载到本机时，直接打开项目根目录的 PowerShell。

```powershell
git clone https://github.com/1531275384-code/heritage-digital-archive-system.git
cd heritage-digital-archive-system
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import sqlite3; print(sqlite3.sqlite_version)"
.\.venv\Scripts\python.exe scripts/init_db.py
.\.venv\Scripts\python.exe scripts/seed_data.py
.\.venv\Scripts\python.exe scripts/build_search_index.py
$env:HERITAGE_INDEX_FILE = (Resolve-Path 'instance/public-search.json.gz').Path
.\.venv\Scripts\python.exe wsgi.py
```

如果系统未提供 `py`，在确认 `python --version` 为 3.12 或更新后运行 `python -m venv .venv`。上文直接调用虚拟环境解释器，适用于 PowerShell 禁止运行激活脚本的机器。

打开[本机登录页](http://127.0.0.1:5000/login)。生成脚本会打印本机账号文件的路径。默认管理员用户名为 `demo_admin01`，其口令对应文件中的 `DEMO_ADMIN01`。使用其他角色时按文件中的用户名与口令对应登录。[账号获取说明](docs/demo_accounts.example.md)

`scripts/init_db.py` 可重入并在必要时迁移已有项目库。模拟数据生成保留已有业务数据，已有数据时会提示退出。验证初始模拟数据、重置完整原始模拟库或实验不同数据时，使用以下命令并选择新的本机实验库。业务操作后的演示库应继续使用原有记录。

```powershell
.\.venv\Scripts\python.exe scripts/init_db.py --db instance/heritage-experiments.db
.\.venv\Scripts\python.exe scripts/seed_data.py --db instance/heritage-experiments.db
.\.venv\Scripts\python.exe scripts/seed_data.py --db instance/heritage-experiments.db --verify-only
.\.venv\Scripts\python.exe scripts/export_data.py --db instance/heritage-experiments.db
```

模拟业务使用固定种子 2026。需要验证可重复生成时，可对内容仍与生成标记一致的原始实验库使用 `--reset`。新账号口令独立生成，以重置时报告的本机文件为准。指定 Flask 使用实验库时，启动前运行 `$env:HERITAGE_DATABASE = 'instance/heritage-experiments.db'`。导出的 CSV 默认进入本机 `exports/`。

## 测试与课程材料

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/analyze_query_plans.py
```

测试使用隔离数据库。课程知识点覆盖 E-R 建模、关系模型、候选码与外键、函数依赖及 3NF、SQL 查询与更新、视图、索引、触发器、事务、并发、安全与备份恢复。[课程报告 Markdown](docs/course_design_report.md) · [课程报告 Word](docs/course_design_report.docx) · [测试报告](docs/test_report.md) · [后端接口](docs/backend.md)

正式课程报告贯通应用需求、数据库、算法、部署及系统实测。第八章记录独立标注检索对照、关联和授权核验、数据质量与三种规模的容量实验。第九章汇集单元、接口、数据库与浏览器测试。[正式报告 PDF](docs/course_design_report.pdf) · [实验报告](docs/experiment_report.md) · [原始结果与复现](benchmarks/results/stage6/README.md)

报告正文以 Markdown 为编辑源。安装 python-docx 和 Pillow 后运行 `python -m scripts.build_course_report` 生成 Word。在安装 WPS 的 Windows 环境运行 `scripts/export_course_report.ps1` 可更新自动目录和页码，导出同一版 PDF。

## GitHub 版本管理

主分支为 `main`。阶段任务各自验收后明确暂存、提交并推送，本地与远程 SHA 通过 `git rev-parse HEAD` 和 `git ls-remote origin refs/heads/main` 核对。演示库、备份、会话密钥、账号文件、导出数据和虚拟环境留在本机。[私有 GitHub 仓库](https://github.com/1531275384-code/heritage-digital-archive-system) · [阶段提交记录](docs/development_progress.md)
