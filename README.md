# 面向非遗数字资源的智能档案检索、数据治理与授权溯源系统

一个基于 Python、Flask 和 SQLite 的本科综合课程设计项目。系统管理非遗项目、传承人、技艺、活动及数字作品，将主题检索、关联浏览、授权办理与证据核验连成完整业务流程。仓库中的项目、人物、媒体和授权均为课程模拟资源。

[正式报告 PDF](docs/course_design_report.pdf) · [Word](docs/course_design_report.docx) · [Markdown](docs/course_design_report.md) · [快速开始](#环境配置与快速开始) · [实验复现](#数据重建与实验复现)

## 应用背景与价值

档案资料需要跨格式归集，使用者常常先知道一种材料或技艺，再寻找相关作品。作品选定后，申请人和审核人员还需要查明项目、创作者、许可范围及办理过程。系统以稳定业务编号和关系约束保存这些事实，以排序和关系路径帮助发现资源，以授权记录和文件指纹支持分项复核。

## 核心功能与实机界面

| 功能 | 实际操作 |
| --- | --- |
| 档案管理 | 按地区、类别筛选项目，维护人物、技艺、活动和作品，按角色管理草稿、发布与归档 |
| 智能检索 | 按业务编号精确定位，用主题词排序，查看字段贡献并按地区、类别和媒体类型筛选 |
| 关系浏览 | 从档案发起有限深度查询，查看可见实体及带类型的关联路径 |
| 授权办理 | 普通用户申请或撤回，专家终审，审核通过时同一事务生成许可 |
| 证据核验 | 查看申请、审核、许可、审计和文件版本的分项状态，核对实际文件字节 |
| 数据治理 | 管理员导入目录、查阅批次诊断、登记文件版本，发布后刷新检索索引 |

![实机检索结果与字段贡献](docs/report_assets/stage4/04-search-results.png)

![实机授权证据链与核验结果](docs/report_assets/stage4/08-evidence.png)

[关联关系图、目录导入、专家审核及完整实机截图](docs/report_assets/stage4/README.md)

## 问题、算法、数据与算力

| 维度 | 系统实现 |
| --- | --- |
| 问题 | 针对目录分散、主题发现、实体关联和授权复核，建立按角色办理的业务场景 |
| 算法 | 多字段加权 TF-IDF、带类型邻接表 BFS、分项授权核验 |
| 数据 | SQLite 保存核心业务事实，CSV 与嵌套 JSON 交换目录，媒体按文件登记版本 |
| 算力 | CPU 执行 SQL、稀疏累加和图遍历，版本化缓存减少重复构建，分块读取文件 |

![四维技术框架](docs/report_assets/application/framework.png)

## 系统技术架构

浏览器经 Flask 路由访问业务服务。服务在 SQLite 快照内读取可见档案并调用算法。写事务提交业务数据与缓存版本。正式运行由 Waitress 提供 WSGI 服务，公开检索索引可离线构建并在启动时装载。

![六层系统技术架构](docs/report_assets/stage5/architecture.png)

## 核心算法

- **智能检索**使用 Unicode 规范化、字符一元和二元特征、稀疏倒排及归一化余弦。名称、技艺、摘要和关联信息独立评分。基准脚本可执行 SQL 字面匹配、标题 TF-IDF 和加权 TF-IDF。
- **关联分析**以外键及桥表构建带类型邻接表。BFS 入队去重并记录前驱，输出可核对的最少跳数路径。图和查询遵守现有可见范围。
- **授权证据链**按角色及归属读取办件，分别核对档案关系、期限、日志和媒体字节。SHA-256 用于文件完整性。历史许可关联作品，签发时的具体文件版本在证据中标为未绑定。

## 多形式数据管理

数据库 v7 有 **13 张核心表、3 张治理扩展表和 1 张运行元数据表**，包括 6 个视图、23 个显式索引和 53 个触发器。作品项目与创作者通过复合外键约束，审核与许可通过延迟外键和事务实现一致性。

公开样本提供四份 CSV、两种版本的 JSON 目录、两个 JSON Schema，以及自制图片、音频、视频和文本各一件。目录导入保留批次诊断，异常时回滚整批业务记录。SQLite 数据库、密钥与本机演示账号口令由运行环境生成。[样本及媒体清单](data/README.md) · [数据库设计](docs/database_design_summary.md)

## 实际实验与测试

48 条课程模拟查询按六类意图拆分，12 条用于权重选择，36 条用于独立测试。每种方法记录 108 次热请求计时。以下为测试集宏平均指标。

| 方法 | P@5 | R@10 | MRR | NDCG@10 | P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SQL 字面匹配 | 0.033 | 0.167 | 0.167 | 0.167 | 10.337 ms |
| 单字段 TF-IDF | 0.406 | 0.619 | 0.625 | 0.598 | 11.078 ms |
| 多字段加权 TF-IDF | 0.556 | 0.924 | 0.873 | 0.861 | 12.167 ms |

容量实验覆盖 **1,317、9,787 和 99,327 条核心业务记录**，每档三轮。Large 授权历史 SQL 的 P95 中位数由 2.643 ms 降至 0.031 ms，按相同数据及明确索引条件对照。85 项自动化测试及三个浏览器工作流通过。指标对应课程模拟语料、本机单进程和报告所列参数。

[原始 CSV、JSON 和运行命令](benchmarks/results/stage6/README.md) · [实验图表](docs/report_assets/stage6/README.md) · [测试报告](docs/test_report.md)

## 技术栈

Python 3.12+、Flask、Werkzeug、Jinja2、SQLite 3.37+、原生 HTML/CSS/JavaScript、Waitress。Playwright 用于可选的浏览器验收。

## 项目目录

```text
algorithms/            检索、关系遍历和证据判定
routes/  services/     Flask 接口、业务服务与事务
sql/                   表结构、约束、索引及增量迁移
scripts/               建库、数据交换、索引、浏览器及报告工具
templates/  static/    页面与静态资源
data/                  自制样本、交换模式及生成统计
tests/                 数据库、算法、权限、接口与事务测试
benchmarks/            实验方法、标注、计时及分析
docs/                  正式报告、设计文档、图表和实机截图
```

## 环境配置与快速开始

仓库公开可克隆。在 Windows PowerShell 中执行以下命令。若系统没有 `py` 启动器，可用已安装的 Python 3.12+ 执行 `python -m venv .venv`。

使用课程源码 ZIP 时，解压后进入包含 `README.md` 的目录，从创建虚拟环境开始。实验程序在 Git 检出中读取当前提交，在正式源码 ZIP 中读取封存的提交标识。

```powershell
git clone https://github.com/1531275384-code/heritage-digital-archive-system.git
cd heritage-digital-archive-system
py -3 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python scripts/init_db.py
& $python scripts/seed_data.py --size small
& $python scripts/build_search_index.py
$env:HERITAGE_INDEX_FILE = (Resolve-Path 'instance/public-search.json.gz').Path
& $python wsgi.py --host 127.0.0.1 --port 5000 --threads 4
```

打开[本机登录页](http://127.0.0.1:5000/login)。使用生成器打印的本机凭据文件选择普通用户、专家或管理员。已含业务数据的库运行初始化脚本即可增量迁移，模拟数据生成使用新库。可用 `--report exports/seed-check.md` 指定本机验收报告。[演示账号](docs/demo_accounts.example.md) · [Docker 与正式部署](docs/cpu_deployment.md)

## 数据重建与实验复现

目录交换使用独立实验库。同一示例可分别从 CSV 和 JSON 导入，也可将导出目录重新导入空库。

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python scripts/catalog_exchange.py import --format json --db instance/exchange-json.db --path data/samples/json/catalog.json
& $python scripts/catalog_exchange.py import --format csv --db instance/exchange-csv.db --path data/samples/csv
& $python scripts/export_data.py --db instance/exchange-json.db --format catalog-csv --output-dir exports/catalog-csv
& $python scripts/export_data.py --db instance/exchange-csv.db --format json --output-dir exports/catalog-json
& $python scripts/seed_data.py --size medium --db instance/scale-medium.db
& $python -m unittest discover -s tests -v
& $python -m benchmarks.stage6_search --rounds 3 --output exports/retrieval
& $python -m benchmarks.stage6_cases --output exports/functional-cases
& $python -m benchmarks.stage6_capacity --size small --round 1 --samples 30 --output exports/capacity-small-1.json
```

模拟数据使用固定业务种子 2026。复现三档九轮容量、浏览器场景及制图见[实验复现说明](benchmarks/results/stage6/README.md)。

## 正式报告与技术文档

| 资料 | 链接 |
| --- | --- |
| 54 页课程设计报告 | [PDF](docs/course_design_report.pdf) · [Word](docs/course_design_report.docx) · [Markdown](docs/course_design_report.md) |
| 需求与设计 | [需求](docs/requirements.md) · [应用场景](docs/application_scenarios.md) · [系统总览](docs/system_overview.md) |
| 数据库 | [E-R 图源](docs/erd.mmd) · [关系模式](docs/relationship_schema.md) · [数据字典](docs/data_dictionary.md) |
| 算法、网页及接口 | [算法](docs/algorithms.md) · [Flask API](docs/backend.md) · [Web 集成](docs/web_integration.md) |
| 实验与部署 | [实验报告](docs/experiment_report.md) · [测试报告](docs/test_report.md) · [发布复现记录](docs/release_verification.md) · [CPU 部署](docs/cpu_deployment.md) |

Markdown 为报告编辑源。安装 python-docx 和 Pillow 后运行 `python -m scripts.build_course_report` 生成 Word。在装有 WPS 的 Windows 环境执行 `./scripts/export_course_report.ps1` 更新目录并生成 PDF。
