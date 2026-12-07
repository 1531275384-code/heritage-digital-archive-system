# 非遗数字档案与传承授权溯源管理系统

Intangible Cultural Heritage Digital Archive & Authorization Traceability System

这是一个关系数据库课程设计项目。系统以教学模拟数据管理非遗项目及其数字档案，记录授权申请、审核决定和许可，用于演示数据完整性、关联查询和历史追溯。项目数据不代表真实非遗名录、传承人或授权记录。

## 技术栈

- 数据库：SQLite，使用 Python 标准库 `sqlite3` 和参数化 SQL。
- Web 应用（计划实现）：Python、Flask、Jinja2、HTML、CSS 和 JavaScript。
- 可视化（计划实现）：使用 JavaScript 展示统计结果。

## 开发目标和功能模块

| 功能模块 | 设计目标 | 进度 |
| --- | --- | --- |
| 非遗档案 | 管理地区、项目、传承人、传统技艺与数字作品，支持关联查询。 | 计划实现 |
| 传承活动 | 管理活动，查询活动涉及的非遗项目。 | 计划实现 |
| 授权与溯源 | 提交授权申请，执行审核与发放许可，追查作品、申请、审核与许可之间的关系。 | 计划实现 |
| 用户与日志 | 管理登录与角色权限，保存密码哈希并记录关键业务操作。 | 计划实现 |
| 数据分析 | 统计档案与授权情况，提供查询视图与图表。 | 计划实现 |

## 数据库设计规划

| 领域 | 计划实现的数据表 |
| --- | --- |
| 档案 | `region`、`ich_project`、`inheritor`、`project_inheritor`、`technique`、`digital_work` |
| 活动 | `event`、`event_project` |
| 用户与日志 | `system_user`、`operation_log` |
| 授权 | `authorization_application`、`review_record`、`license_record` |

项目与传承人、活动与项目均为多对多关系，计划用独立关联表及联合主键实现。授权申请最多对应一条最终审核记录，审核通过的申请最多对应一条许可记录。计划每次连接启用外键约束，使用事务保存相关授权变更，使用 SQL 脚本和 Python 模拟数据程序重建数据库。

## Windows 开发环境

在项目根目录运行以下 PowerShell 命令。若系统的 `python` 命令无法运行，创建环境时可使用已安装的 Python 解释器完整路径。

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python --version
python -m pip --version
```

SQLite 初始化使用 Python 标准库。模拟账号使用 Werkzeug 生成安全哈希，在激活虚拟环境后运行 `python -m pip install -r requirements.txt` 安装依赖。

## 初始化 SQLite

项目使用 SQLite 3.37 或更新版本的 `STRICT` 表。当前开发环境使用 Python 3.12.14 和 SQLite 3.53.1。

```powershell
. .\.venv\Scripts\Activate.ps1
python scripts/init_db.py
# 可选：另建一份用于课程实验的独立数据库
python scripts/init_db.py --db instance/heritage-experiments.db
```

首次运行在 `instance/heritage.db` 建立 13 张核心表、6 个视图、16 个显式索引和 23 个触发器。脚本启用 WAL，在同一事务执行五份 SQL、核对对象清单并检查外键完整性。重复运行会检查已有项目库并保留数据。对于包含其他表的未登记数据库，脚本会提示另选空路径。SQLite 数据库和 WAL 文件由 Git 忽略。

`db.py` 的 `connect_db()` 为每个连接启用外键和递归触发器，`write_transaction()` 提供提交与失败回滚。审批通过时，在同一事务内先保存审核再保存许可，触发器的操作日志也随事务提交。

## 生成、复核和导出模拟数据

在项目根目录激活 Python 3.12 或更新版本的虚拟环境后运行。

```powershell
python scripts/seed_data.py
python scripts/seed_data.py --verify-only
python scripts/export_data.py
```

生成器固定业务随机种子 2026，默认拒绝对已有数据重复生成。`python scripts/seed_data.py --reset` 只接受内容仍与生成标记一致的完整模拟库，保留表、视图、索引和触发器。清理、生成与验证都在同一事务中进行。需要独立试验时可用 `--db instance/heritage-experiments.db`。

随机口令和哈希不随业务随机种子固定。每次成功生成或重置后，程序显示新账号文件的本机路径，口令以最新文件为准。账号文件、数据库和 `exports/` 内的 CSV 均由 Git 忽略。[模拟演示账号](docs/demo_accounts.example.md)

默认数据库会生成 [数据验收报告](docs/seed_data_report.md)。导出使用 UTF-8 CSV 和明确的字段清单，排除口令哈希、受保护媒体路径和内部日志详情。CSV 导出可用 `--output-dir` 指定本地目录。

## GitHub 版本管理

目标仓库为 `heritage-digital-archive-system`，主分支为 `main`。每个独立任务通过测试后，检查工作区与差异，明确暂存文件，提交并推送，再比对本地与远程提交 SHA。虚拟环境、真实凭据、运行时 SQLite 文件和本地日志应保留在本地。

## 当前进度

已完成需求分析、概念结构设计、SQLite 逻辑与物理实现和模拟数据生成。课程实验见 [SQL 实验](docs/sql_experiments.md)，理论分析见 [关系规范化](docs/normalization_analysis.md)，阶段提交见 [开发进度](docs/development_progress.md)。Web 功能为后续计划。
