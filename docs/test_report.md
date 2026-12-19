# 阶段 6 系统测试报告

## 第九章　系统测试

### 9.1　测试范围、数据和方法

测试目标是核对数据库约束、权限与业务事务在跨层调用时保持一致。环境与被测提交沿用第 8.1 节。自动化测试为每个测试夹具创建独立 SQLite 库，校验迁移、关系完整性、视图、索引、触发器、事务并发、备份恢复、CSV/JSON、文件管理、检索、图、证据、API 和权限。新增用例对宏平均的基础指标、等级折扣、完整排名倒数和固定标注划分作独立核对。[测试逐项输出](../benchmarks/results/stage6/system_tests.json)

浏览器测试经真实回环 HTTP 对 Flask 页面交互。Playwright 验证检索、关系路径、申请；专家审核、许可及证据；管理员导入、异常回滚、发布与索引刷新。浏览器同时复查不同角色的资源可见性和页面脚本错误。脚本在运行结束后关闭服务并移除临时目录。[浏览器脚本](../scripts/verify_web_workflows.cjs) · [本轮浏览器实测](../benchmarks/results/stage6/browser.json)

### 9.2　验收结果

| 验证项目 | 实际结果 | 执行口径 |
| --- | --- | --- |
| Python 全量发现 | 85 项，85 通过 | 0 失败，0 异常，0 跳过，111.472 秒 |
| 浏览器业务场景 | 3 个通过 | Playwright 1.62.1、Edge 159.0.4402.55，实机页面与 API 断言 |
| 人工图断言 | 8/8 | 独立小型关系库 |
| 证据链断言 | 10/10 | 真实提交、专家审核与受控故障注入 |
| 质量与转换断言 | 11/11 | 原始样本、可控异常与回导 |
| 检索对照与容量执行 | 324 次检索计时，9 个进程轮次 | 检索 top-10 与离线排序比较，SQL 前后逐行比较 |

浏览器生成模拟申请 APP-000101 和许可 LIC-000051。已登记文件核验为 matched。管理员发布 WRK-920001 后，普通用户能检索到新档案，索引版本发生变化。授权申请未经完整事务处理前无法获得许可。实验还验证了非归属账户访问的拒绝响应和导入畸形数据时的批次原子性。以成功回写、拒绝访问、数据保持和状态转换为通过标准。

### 9.3　结论与复现

本轮证据支持在上述隔离环境和约定输入下复现关键业务流程、关系约束、异常响应及访问控制。分别保存功能测试逐项结果、受控故障的期望与输出以及计时样本。与第七章当前界面截图对应的证据来自同一套浏览器流程。本轮重新执行断言，使用第七章已有实机截图说明页面结构。[实验运行命令](../benchmarks/results/stage6/README.md) · [实机截图与图注](report_assets/stage4/README.md)

## 附录　原数据库测试记录（2026-12-13）

### 测试环境与目的

| 项目 | 实测环境 |
| --- | --- |
| 执行日期 | 2026-12-13，Asia/Shanghai |
| 运行环境 | Windows 11 x64、Python 3.12.16、SQLite 3.53.1 |
| Web 环境 | Flask 3.1.3、Werkzeug 3.1.9 |
| 测试方式 | Python `unittest`、独立 SQLite 文件、Flask 测试客户端及并发连接 |
| 全量执行 | 57 项通过，耗时 67.481 秒，0 项失败，0 项异常 |
| 查询计划实验数据 | 固定种子生成 1,317 条模拟记录，向两个独立库复制同一数据集 |

本阶段的目标是验证现有系统能拒绝无效数据、正确返回查询结果，并在审核事务出错或两个专家同时操作时保持一致。数据库测试在临时文件上运行。测试应用拒绝把 `instance/heritage.db` 配置为测试库，备份实验在 Git 忽略的 `backups/` 内创建临时文件。

在项目根目录可重复执行以下命令。查询计划脚本使用独立临时目录，生成固定业务数据并在结束时清理。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/analyze_query_plans.py
```

### 用例与实测结果

| 范围 | 预期 | 实测结果 |
| --- | --- | --- |
| 结构、主键、非空和唯一 | 13 张核心表、6 个视图、16 个显式索引、23 个触发器存在。拒绝重复主键、重复项目编号、空项目名 | 对象数量一致。非法写入分别返回主键、唯一和非空约束错误 |
| 外键与联合主键 | 拒绝不存在的地区或项目、无对应参与关系的创作者、重复项目传承人及活动项目 | 全部拒绝，外键完整性检查返回零行 |
| 级联与限制删除 | 删除活动时清理活动项目关系。作品依赖中的项目受保护 | 活动删除后关联行归零，项目仍在。删除被作品引用的项目失败，原有参与关系保留 |
| CHECK、日期与业务状态 | 拒绝非法级别、2 月 30 日、结束早于开始、创作日晚于上传、无效审核值及未知申请 ID | 均被 CHECK、外键或触发器拒绝。无效审核尝试后申请仍为待审 |
| SQL 查询 | 基本 SELECT、条件、排序、INNER JOIN、LEFT JOIN、子查询、分组、HAVING、聚合均按夹具返回精确结果 | 项目作品计数为 2、1、0，零作品项目出现在 LEFT JOIN 结果中。HAVING 阈值 2 只留下作品数为 2 的项目 |
| 中文登录名迁移 | 原账号外键、自增序列和角色保留，允许基本区汉字用户名 | 序列从既有高水位继续，自增到 10。旧日志仍指向同一账号，中文登录名通过库和接口测试 |
| 触发器 | 仅执行 SQL 即自动记录提交、审核、发证和撤回，拒绝错误日期、越级流转及待审或驳回后发证 | 审计行数、操作者和目标键均吻合。越界许可、已撤回转回待审、审核后撤回及草稿直接归档均失败 |
| 安全与权限 | 游客重定向或返回 401，普通用户越权返回 403，访问其他账号的私有记录按接口约定返回 404 | 管理员页面、统计、账号管理、专家审核和资源归属均由 Flask 校验。越权请求后库中对应数据保持原值 |
| 口令、Session、CSRF | 仅存储 scrypt 哈希，校验正确口令，修改口令使旧会话失效，缺失或跨会话 CSRF 失败 | 登录结果和 Cookie 属性符合预期。旧会话失效，旧口令返回 401，缺失或跨会话 CSRF 返回 400 |
| SQL 参数边界 | 正常业务文字中的引号、百分号与下划线按字面匹配，非法 ID 类型被拒绝 | 特殊字符文字完整写入，只匹配目标记录。非法 ID 返回 400，其他记录保持原值 |
| 媒体与请求限制 | 作品接口只接收 JSON 元数据，无上传路由，拒绝非法媒体类型、无效档案标识、超限或不支持的请求 | 返回 400、413、415 或 404，作品记录数保持原值。公开读取响应省略存储路径 |
| 备份和恢复 | 从 WAL 测试库复制并恢复全套对象和数据，恢复库可继续读写 | 数据和对象定义一致。完整性检查为 `ok`，外键检查零行，恢复库可自动写入新审计日志 |
| 并发与隔离 | 读者看到稳定快照，第二写者等待或返回忙，两个专家竞争时仅一次提交 | 读者重开事务后才看到新行。立即竞争得到 `SQLITE_BUSY`，释放后写入成功。两个专家返回 200、409 |

主要测试位于 `tests/test_database.py`、`tests/test_constraints.py`、`tests/test_views.py`、`tests/test_triggers.py`、`tests/test_transactions.py`、`tests/test_auth.py`、`tests/test_routes.py`、`tests/test_backup.py` 和 `tests/test_query_plans.py`。原有种子、后端及页面测试同时纳入全量执行。

### 五个视图的交叉核对

| 视图 | 实测结果 |
| --- | --- |
| `v_project_overview` | 列清单完整。按项目每行展示地区，项目 1 的传承人、技艺、作品、活动计数分别为 1、1、2、1 |
| `v_project_inheritors` | 列清单完整。读出两项目三条关联，明确区分同项目中的两名传承人，并核对角色 |
| `v_work_authorization` | 列清单完整。显示待审、通过、驳回和撤回四种状态，仅通过行关联许可证，没有申请的作品仍可保留 |
| `v_pending_reviews` | 列清单完整。夹具中四条不同状态申请只返回待审的一条，作品、申请人和标题一致 |
| `v_region_statistics` | 列清单完整。省、市、县的子树项目数为 3、2、1，空地区为 0 |

### 失败用例与修复记录

全量运行有 0 项非预期失败。审计日志中的 SQLite 错误行来自缺失测试库用例，接口按断言返回 503，且未创建缺失文件。非法数据写入、越权请求、失效会话、写锁冲突和故意制造的发证异常均为预期拒绝，相关测试在拒绝后继续核对数据库状态。

本批将此前本机中文用户名支持纳入正式版本，通过版本 5 结构迁移调整用户名约束，并覆盖旧账号外键与序列的回归检查。索引实验确认了待审视图的排序优势和作品排序候选索引的效果，候选索引只建立在实验库中。

### 授权事务实验

| 场景 | 实测结果 |
| --- | --- |
| A 审核通过 | 独立连接在提交前检查到 0 条审核和 0 条许可。提交后读到通过审核、`approved` 状态、1 张许可，以及审核与发证日志 |
| B 审核驳回 | 提交后读到驳回审核、`rejected` 状态和驳回日志，许可表仅有通过分支的一条记录 |
| C 中途异常 | Flask 发证使用错误格式编号触发数据库约束，返回 409，审核、许可和新增日志全部回滚，待审状态恢复，随后重试成功。仅写通过审核而不写许可时，延迟外键在提交时拒绝事务，额外写入的审计行也被回滚 |
| D 重复审核 | SQLite 触发器阻止第二次审核，唯一约束阻止第二张许可。审核人、许可编号及原有日志保持原值。两个并发专家请求也只成功一次 |

申请状态通过审核事实和撤回时间推导。审核、许可和自动日志共用一个事务，结合延迟外键和状态规则保证一致性。

### 索引对照与性能分析

两个副本的数据完全相同，均执行 `ANALYZE`，自动索引开关为 1。对照库只移除 5 个被测显式索引，保留其他索引及主键和 UNIQUE 约束。每条 SQL 在两库返回相同、有序的结果。以下记录 SQLite 实际返回的计划。查询计划文本可能随 SQLite 版本变化。[SQLite 查询计划说明](https://www.sqlite.org/eqp.html)

| 查询 | SQL | 参数 | 返回行数 |
| --- | --- | --- | ---: |
| 项目类别 | `SELECT project_id, project_name FROM ich_project WHERE category=? ORDER BY project_id` | `["传统技艺"]` | 8 |
| 项目级别 | `SELECT project_id, project_name FROM ich_project WHERE level=? ORDER BY project_id` | `["省级"]` | 13 |
| 作品所属项目 | `SELECT work_id, title FROM digital_work WHERE project_id=? ORDER BY work_id` | `[1]` | 4 |
| 申请的推导状态 | `SELECT application_id FROM v_application_status WHERE status=? ORDER BY submitted_at, application_id` | `["pending"]` | 30 |
| 审核申请 ID | `SELECT application_id, decision FROM review_record WHERE application_id=?` | `[31]` | 1 |
| 待审队列 | `SELECT application_id FROM v_pending_reviews ORDER BY submitted_at, application_id` | — | 30 |
| 审核决定 | `SELECT application_id FROM review_record WHERE decision=? ORDER BY application_id` | `["rejected"]` | 20 |

| 查询 | 移除被测索引 | 使用现有索引 | 访问方式 |
| --- | --- | --- | --- |
| 项目类别 | `SCAN ich_project` | `SEARCH ich_project USING INDEX idx_project_category (category=?)` | 项目全表扫描 → 索引查找 |
| 项目级别 | `SCAN ich_project` | `SEARCH ich_project USING INDEX idx_project_level (level=?)` | 项目全表扫描 → 索引查找 |
| 作品所属项目 | `SCAN digital_work` | `SEARCH digital_work USING INDEX idx_work_project (project_id=?)`<br>`USE TEMP B-TREE FOR ORDER BY` | 作品全表扫描 → 索引查找并临时排序 |
| 申请的推导状态 | `SCAN a USING INDEX idx_application_applicant`<br>`SEARCH r USING PRIMARY KEY (application_id=?) LEFT-JOIN`<br>`USE TEMP B-TREE FOR ORDER BY` | `SCAN a USING INDEX idx_application_applicant`<br>`SEARCH r USING PRIMARY KEY (application_id=?) LEFT-JOIN`<br>`USE TEMP B-TREE FOR ORDER BY` | 两侧均遍历申请人的索引并临时排序 |
| 审核申请 ID | `SEARCH review_record USING PRIMARY KEY (application_id=?)` | `SEARCH review_record USING PRIMARY KEY (application_id=?)` | 两侧均按审核记录主键点查 |
| 待审队列 | `SCAN a`<br>`CORRELATED SCALAR SUBQUERY 3`<br>`SEARCH r USING PRIMARY KEY (application_id=?)`<br>`SEARCH w USING INTEGER PRIMARY KEY (rowid=?)`<br>`USE TEMP B-TREE FOR ORDER BY` | `SCAN a USING INDEX idx_application_status`<br>`CORRELATED SCALAR SUBQUERY 3`<br>`SEARCH r USING PRIMARY KEY (application_id=?)`<br>`SEARCH w USING INTEGER PRIMARY KEY (rowid=?)` | 申请表全表扫描并临时排序 → 部分索引扫描 |
| 审核决定 | `SCAN review_record` | `SEARCH review_record USING COVERING INDEX idx_review_application (decision=?)` | 审核表全表扫描 → 覆盖索引查找 |

优化建议基于上述结果。

- 保留项目类别和级别索引。按项目筛选作品时，现有索引先缩小记录范围，再按作品 ID 临时排序。实验库新增 `CREATE INDEX idx_experiment_work_project_order ON digital_work(project_id, work_id)` 后，计划变为 `SEARCH digital_work USING INDEX idx_experiment_work_project_order (project_id=?)`，同样返回 4 条且省去排序。该索引与现有索引前缀重叠，在扩充数据规模并衡量写入成本后再决定是否加入正式结构。
- 待审清单采用专用 `v_pending_reviews`，它与通用状态视图的待审查询返回同样的 30 条记录。部分索引按提交顺序扫描候选行并省去临时排序。通用状态视图的 CASE 推导仍需遍历候选并读取审核行。
- 审核按申请 ID 点查直接使用审核表主键。`idx_review_application` 用于按决定筛选，实际计划使用覆盖索引。
- 本次记录访问路径、排序步骤和结果一致性。1,317 条模拟数据适用于功能和计划对照，高并发写入吞吐与查询延迟需要另行压测。

### 备份与恢复

在 WAL 测试库中关闭自动 checkpoint，提交授权事务后确认 WAL 文件包含数据。用 `sqlite3.Connection.backup()` 从源库写入快照，再从快照恢复到另一份文件。对照 13 张表与 6 个视图的所有结果行，并逐项比较表、视图、索引和触发器的定义。恢复后 `PRAGMA integrity_check` 返回 `ok`，`PRAGMA foreign_key_check` 无结果。恢复库可以提交新申请并自动写入日志，源库仍只有初始申请。备份文件和恢复文件在 `backups/` 的临时子目录中生成，测试结束后清理。[SQLite Backup API](https://www.sqlite.org/backup.html)

### 并发控制与项目不足

WAL 环境下，读事务保持自身快照。实测写连接提交后，旧读事务仍得到 2 个项目，新事务得到 3 个。第二连接可同时读取。它在第一写入者持有写锁时以零等待获取写锁会返回 `SQLITE_BUSY`。应用的普通数据库连接设置了 5 秒等待时间，审核使用 `BEGIN IMMEDIATE`。长事务会延迟其他写者，长期读事务也可能妨碍 checkpoint 回收 WAL。SQLite 的文件级单写入者机制应作为高并发部署的限制。[SQLite 隔离说明](https://www.sqlite.org/isolation.html)

系统现有作品模块只维护元数据，因此已验收请求体、媒体类型与标识边界。真实文件上传的内容嗅探、保存权限和文件扫描要等相应功能实现后再验收。当前压力证据来自两专家竞争和两连接读写实验，部署规模的吞吐上限仍待专项测量。

### 【对应《数据库系统概论》知识点】

数据库完整性、数据库安全性、视图、索引、查询处理与优化、事务、ACID、并发控制和数据库恢复。章节以实际教材版本为准。

### 阶段七独立复验

最终源码全量复跑 57 项，耗时 48.243 秒，全部通过。另一份独立库从空数据库初始化，生成和重置后的业务指纹一致，13 张表共 1,317 条初始记录。导出的 13 份 CSV 行数与源表一致。逐表比对数据库列与 E-R 源图。Edge 实测档案及统计页面，并通过浏览器提交、审核和生成许可，再由历史接口核对三条触发器日志。截图收录于 [课程设计报告](course_design_report.md)。
