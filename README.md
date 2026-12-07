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

`requirements.txt` 当前仅含说明，步骤 0 无需安装应用依赖。
如果 Windows 应用控制策略阻止 `pip.exe`，请继续使用 `python -m pip`。

## GitHub 版本管理

目标仓库为 `heritage-digital-archive-system`，主分支为 `main`。每个独立任务通过测试后，检查工作区与差异，明确暂存文件，提交并推送，再比对本地与远程提交 SHA。虚拟环境、真实凭据、运行时 SQLite 文件和本地日志应保留在本地。

## 当前进度

步骤 0 为开发环境与 GitHub 初始化，业务功能均为计划实现。阶段记录见 [开发进度](docs/development_progress.md)。
