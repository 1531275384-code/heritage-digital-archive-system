# 开发进度

## 步骤 0 · 开发环境与 GitHub 初始化

| 项目 | 记录 |
| --- | --- |
| 本地环境 | 2026-12-07 检查 Windows 环境。系统 `python` 别名无法运行，使用可运行的 Codex 内置 Python 3.12.14。Git 版本为 2.56.0.windows.4。 |
| 项目目录 | `heritage_system/`。初始文件为 README、依赖清单、忽略规则、进度记录和 `instance/.gitkeep`。 |
| Python 虚拟环境 | 已创建并在 PowerShell 激活 `.venv/`，验证 Python 3.12.14 和 `python -m pip` 25.0.1 可运行。Windows 应用控制策略阻止直接运行 `pip.exe`。本阶段无需安装应用依赖。 |
| Git 分支与身份 | `main`。已按用户提供的信息配置并验证本仓库的提交用户名与邮箱。 |
| GitHub 仓库配置 | 已用 GitHub CLI 2.106.1 创建 [私有仓库](https://github.com/1531275384-code/heritage-digital-archive-system)，验证仓库归属、可见性和管理员权限。通过 Git HTTPS 确认远程仓库为空，并配置为 `origin`。 |
| 环境与文件检查 | 验证虚拟环境中的 Python、pip 和 SQLite，检查初始文件清单、空白、忽略规则及常见凭据。 |
| 对应教材知识点 | 数据库系统概述、数据库应用程序开发环境。教材章节待按实际版本目录核对。 |
| Commit Message | `chore: initialize project and GitHub workflow`。 |
| Commit SHA | `971f91472a22d95daaab1d91fc98ca9eb9dd0ca9`。 |
| Push 状态 | 首次推送成功，`main` 已跟踪 `origin/main`。推送后通过 `git ls-remote` 确认远程 SHA 与首次提交一致，工作区干净。 |
| 当前开发状态 | 步骤 0 初始化完成，业务功能为计划实现。 |
| 下一阶段 | 等待阶段一指令。计划梳理需求与授权规则，绘制 E-R 模型并推导关系模式。 |

以后每次推送后，在项目目录用 `git rev-parse HEAD` 和 `git ls-remote origin refs/heads/main` 核对提交 SHA，再用 `git status --short` 检查工作区。

## 阶段一 · 需求分析与数据库概念结构设计

| 任务 | 内容与检查 | 对应知识点 | 提交信息 | Commit SHA 与 Push |
| --- | --- | --- | --- | --- |
| 1 | 完成需求分析，核对四种角色、三个授权状态、各模块要求和 1,317 条模拟数据目标。 | 数据库系统、数据库需求分析、事务 | `docs(design): complete system requirements analysis` | `35578bb084011af2549c9086d18d8c08d36c07ca`，已推送并核对远程 SHA。 |
| 2 | 完成实体分析与数据字典，核对 13 张表、77 个字段、两组联合主码、16 个单列外码及一个联合外码。 | 实体与联系、主键和外键、实体与参照完整性 | `docs(database): define entities and data dictionary` | `c0240e32b4e4177e3f479a3401ccc41a55c34389`，网络错误重试后推送成功，已核对远程 SHA。 |
| 3 | 完成 E-R 图和关系模式。字段、键及 17 条联系的结构检查通过，两个多对多联系均经关联表实现。 | 概念结构设计、E-R 模型、关系模式、函数依赖 | `docs(design): complete ER model and relational schema` | `6cbbebc4381d9cbb25dc48b3bf308999643b4477`，网络错误重试后推送成功，已核对远程 SHA。 |

阶段一设计验收通过。每次设计提交均检查文件清单、差异空白和常见敏感信息。当前环境未找到 Mermaid CLI，交付 `erd.mmd` 源文件。等待阶段二指令，届时按实际候选码完成 1NF、2NF、3NF 的严格分析。

## 【对应《数据库系统概论》知识点】

数据库系统、数据库需求分析、数据模型、关系模型、E-R 模型、实体与联系、数据库概念结构设计、关系模式、主键和外键、函数依赖及完整性约束。章节以实际教材版本为准。

## 阶段二 · SQLite 逻辑设计与物理实现

| 任务 | 实际结果与验收 | 对应知识点 | 提交信息 | Commit SHA 与 Push |
| --- | --- | --- | --- | --- |
| 1 | 创建 13 张严格类型表，核对 80 个字段和设计文档。通过 32 个约束拒绝用例，完成逐表范式判断和分解示例。 | SQL 数据定义、主外码、函数依赖、1NF、2NF、3NF | `database(schema): create relational tables and integrity rules` | `53ea921bd5699e76e726a6e85782e9629935b728`，已推送且核对远程 SHA。 |
| 2 | 实际验证 6 个视图、16 个显式索引、23 个触发器。运行 14 项 SQL 实验和 16 项补充约束测试。 | SQL 数据操作、视图、索引、查询优化、触发器和事务 | `database(objects): implement views indexes and triggers` | `e6db8d6720c8c39c2fbe43dfa24ef77a3c01c8b1`，已推送且核对远程 SHA。 |
| 3 | 创建并核验 `instance/heritage.db`。验证 WAL、外键、重复初始化保留数据、后段 SQL 失败整体回滚、拒绝覆盖无关数据库。 | 数据库应用程序开发、完整性约束、事务与恢复 | `feat(database): implement SQLite initialization workflow` | `9cb53e8d55224fd33732b10ee9cccf2c5b476139`，已推送且核对远程 SHA。 |

数据库文件、WAL 和共享内存文件受忽略规则保护。四种申请状态和三种许可有效状态由视图计算。等待阶段三指令。

### 【对应《数据库系统概论》知识点】

关系数据库、SQL 数据定义与操作、完整性约束、函数依赖、关系规范化、1NF、2NF、3NF、视图、索引、触发器及事务。章节以实际教材版本为准。

## 阶段三 · Python 模拟数据生成与数据导入

| 任务 | 验收结果 | 对应知识点 | 提交信息 | Commit SHA 与 Push |
| --- | --- | --- | --- | --- |
| 1 | 两次实插地区、项目、传承人和项目参与关系。15、50、100、150 条均一致，覆盖 7 类项目和 4 个级别。 | SQL INSERT、外键、参照完整性 | `feat(seed): generate regions projects and inheritors` | `8de6c1391661962b5f6a99c67f09d5454d982d41`，已推送并核对远程 SHA。 |
| 2 | 两次实插技艺、作品、活动及活动关联。各有 150、200、40、80 条，检查创作者的项目参与关系和活动日期。 | 多对多联系、参照完整性、完整性约束 | `feat(seed): generate techniques works and events` | `ec2f2194deeae1b4cc8791d37aa46fc88648523f`，已推送并核对远程 SHA。 |
| 3 | 实跑账号、授权和日志生成。12 个口令通过 scrypt 哈希匹配。验证重复生成拒绝、原库安全重置、结构不变和已编辑库保护。 | 事务、数据库应用程序、数据安全 | `feat(seed): generate authorization and audit data` | `7fedb168ccee0e41136d5410882b4d9264c32a81`，已推送并核对远程 SHA。 |
| 4 | 默认库实写并验证 1,317 条，导出 13 份 CSV。3 项集成测试通过，涵盖外键、重复键、授权与日期、失败回滚及敏感字段排除。 | SQL 查询与统计、完整性约束、事务、数据管理 | `test(seed): verify mock data consistency` | `478027f7f81c8855ce18df07ba8e08219c70d29a`，网络超时重试后已推送并核对远程 SHA。 |

本机数据库、演示口令和导出的 CSV 由 Git 忽略。模拟数据查询证据见 [数据验收报告](seed_data_report.md)。阶段三完成后等待阶段四指令。

### 【对应《数据库系统概论》知识点】

SQL INSERT、外键、参照完整性、完整性约束、事务、数据库应用程序及数据管理。章节以实际教材版本为准。

## 阶段四 · Flask 后端业务开发

| 任务 | 验收结果 | 对应知识点 | Commit | Commit SHA 与 Push |
| --- | --- | --- | --- | --- |
| 1 | Flask 工厂、真实健康查询、请求独立连接、关闭与测试库隔离。 | 数据库应用程序开发、数据库编程 | `feat(backend): implement Flask application and database layer` | `a4c1f5c39d4a574e9ca21dede320c6706dbe5419`，已推送并核对远程 SHA。 |
| 2 | 登录、失败提示、退出、CSRF、管理员账户管理及停用后的会话校验。 | 数据库安全性、SQL 数据更新 | `feat(auth): implement authentication and role permissions` | `b89adce110e5b61d206955d059bf2f2dcb2c81cc`，已推送并核对远程 SHA。 |
| 3 | 项目、传承人和技艺 CRUD、搜索筛选分页、关联保护及可回滚等级迁移。 | SQL 查询与更新、参照完整性、视图、嵌套查询 | `feat(backend): implement heritage project management` | `b5cb27ee98f27b7a9ff2ec46449a9e49cbfe8954`，网络重试后推送并核对远程 SHA。 |
| 4 | 作品归属、草稿和发布状态、活动筛选、关联替换失败回滚。 | 多表连接、事务、参照完整性 | `feat(backend): implement digital works and events` | `9d8c73a1e8015398b122558c4d1c91ade568ae41`，已推送并核对远程 SHA。 |
| 5 | 申请、历史、撤回、审核通过及发证、驳回、并发冲突、真实约束失败回滚及审计来源。 | ACID、事务、视图、数据库安全性 | `feat(authorization): implement transactional review workflow` | `d2f421e19168ae47295e00bf51c0662a97c27f21`，已推送并核对远程 SHA。 |
| 6 | 实测管理员统计、地区类别分组、年份阈值、通过率和审计过滤。 | SQL 数据查询、视图、分组、聚合 | `feat(analytics): implement heritage statistics` | `2adc5cc95a30022e0df98b0c7b15b7ec1a8ad08b`，网络重试后推送并核对远程 SHA。 |

全量 19 项测试通过。Flask 经本机 HTTP 实测读取演示库（50 个项目、140 件已发布作品），同时在独立测试库通过登录退出、越权拦截、申请、通过发证、驳回、审计和统计流程。运行说明、接口及权限矩阵见 [Flask 后端](backend.md)。

已核对阶段四历史，数据库、导出文件、本地演示口令和会话密钥均留在本机。等待阶段五指令。

## 阶段五 · 前端页面与交互

| 任务 | 浏览器验收 | 提交 | 已核对的远程提交 |
| --- | --- | --- | --- |
| 1 | 登录失败提示、登录、个人账户和退出。 | `feat(frontend): add base layout and login page` | `38dfe5bae374e3ff9875bec2355098a52c336df9` |
| 2 | 真实指标、四幅图表、年度统计阈值和管理员统计权限。 | `feat(frontend): implement dashboard and analytics` | `d3cb0106ac9d0274b6078c30ff5cb4b435fbacda` |
| 3 | 项目筛选、新增、详情、编辑、删除确认，传承人和技艺检索与录入。 | `feat(frontend): implement heritage management pages` | `745197da23f312eee2036d6f02402cf383bfcfc8` |
| 4 | 作品检索、创作日期、发布，活动增改、筛选与关联项目维护。 | `feat(frontend): implement works and events pages` | `45c558873dc7d6c7499a3b7d3852d761fd6ce7ab` |
| 5 | 申请、通过发证、驳回、历史审核与许可筛选。 | `feat(frontend): implement authorization workflow pages` | `174fc4073ce35524a8222ea6b897721876c86513` |
| 6 | 1440 和 390 像素窗口、键盘导航、分页和读取失败后的重试。 | `style(frontend): improve UI and responsive layout` | 见本记录所属提交。 |

Flask 从完整演示 SQLite 库读取 50 个项目、100 位传承人、200 件作品和 40 场活动。浏览器总览与 SQL 查询相符，显示 30 条待审核申请和 44 件去重后的已授权作品。授权列表查询到 50 张许可。默认演示库由版本 3 升级到版本 4，原有 1,317 条记录保留，外键检查为零错误。

21 项自动化测试通过。Edge 完成六组浏览器验收，Chrome 复核授权流程和桌面、窄窗口看板。

页面入口、图表口径和数据库访问说明见 [阶段五前端说明](frontend.md)。等待阶段六指令。

### 【对应《数据库系统概论》知识点】

数据库应用程序开发、数据库访问接口、SQL 查询结果展示、视图、数据库安全性、数据库与应用程序分层。章节以实际教材版本为准。

## 阶段六 · 数据库测试、事务验证与查询优化

| 任务 | 验收结果 | Commit | 远程 SHA |
| --- | --- | --- | --- |
| 1 | 主键、外键、CHECK、级联、SQL 和视图通过，中文登录名迁移已核对。 | `test(database): add schema integrity and query tests` | `c599e1d32fc2d9b55c1b4d075917eb1955e54677` |
| 2 | 触发器、审核提交与回滚、重复审核、WAL 读写隔离和备份恢复通过。 | `test(database): verify triggers and transaction rollback` | `762f2725df1dda6ca8900ea74fe19fda81ded106` |
| 3 | Session、CSRF、口令哈希、接口权限、参数字面匹配和元数据边界通过。 | `test(security): verify authentication and permissions` | `631f78c9126b1d8dd3eae401f3b522954e74ad6f` |
| 4 | 以同一批模拟数据对照索引和扫描路径，复核待审视图和作品排序候选索引。 | `test(performance): analyze query plans and indexes` | `81e8f3dde9188601c802a6a0772bb116cc4eda5f` |
| 5 | 汇总全量 57 项通过结果、实际查询计划、事务证据、恢复及并发限制。 | `docs(test): complete database test report` | 见本记录所属提交。 |

全量测试使用独立数据库，实际耗时 67.481 秒。阶段六报告见 [数据库测试报告](test_report.md)。等待阶段七指令。

## 阶段七 · 课程设计报告与交付材料

| 任务 | 验收结果 | Commit |
| --- | --- | --- |
| 1 | 十章报告及 17 页 Word 版，含封面、目录、页码、E-R 图和实际界面截图。已逐页核对。 | `079ef8d4b374ca2732ef326f5cc12881b38971d8` |
| 2 | 完成 Windows 运行说明、数据库设计摘要、答辩提纲、测试补记和最终提交索引。 | `docs(project): complete final project documentation`（本记录所属提交） |

独立数据库复验包含初始化、重置、1,317 条初始记录、13 份 CSV、E-R 字段一致性和浏览器授权流程。全量 57 项测试通过。教材知识点表单独交付，书目信息有公开出处，课堂教材版次以本人用书为准。

### 截至课程报告提交的完整历史

```text
971f914 chore: initialize project and GitHub workflow
3ba98b2 docs(progress): record verified initial GitHub push
35578bb docs(design): complete system requirements analysis
c0240e3 docs(database): define entities and data dictionary
6cbbebc docs(design): complete ER model and relational schema
f63f60a docs(progress): record verified phase one delivery
53ea921 database(schema): create relational tables and integrity rules
e6db8d6 database(objects): implement views indexes and triggers
9cb53e8 feat(database): implement SQLite initialization workflow
bdabb5a docs(progress): record verified stage two delivery
8de6c13 feat(seed): generate regions projects and inheritors
ec2f219 feat(seed): generate techniques works and events
7fedb16 feat(seed): generate authorization and audit data
478027f test(seed): verify mock data consistency
55bb7ab docs(progress): record verified stage three delivery
a4c1f5c feat(backend): implement Flask application and database layer
b89adce feat(auth): implement authentication and role permissions
b5cb27e feat(backend): implement heritage project management
9d8c73a feat(backend): implement digital works and events
d2f421e feat(authorization): implement transactional review workflow
2adc5cc feat(analytics): implement heritage statistics
310842d docs(progress): record verified stage four delivery
38dfe5b feat(frontend): add base layout and login page
d3cb010 feat(frontend): implement dashboard and analytics
745197d feat(frontend): implement heritage management pages
45c5588 feat(frontend): implement works and events pages
174fc40 feat(frontend): implement authorization workflow pages
dd213e4 style(frontend): improve UI and responsive layout
c599e1d test(database): add schema integrity and query tests
762f272 test(database): verify triggers and transaction rollback
631f78c test(security): verify authentication and permissions
81e8f3d test(performance): analyze query plans and indexes
9a62231 docs(test): complete database test report
079ef8d docs(report): complete database course design report
```
