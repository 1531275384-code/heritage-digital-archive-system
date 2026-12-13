# 非遗数字档案与传承授权溯源管理系统的设计与实现

**关系数据库课程设计报告**

**摘要**　围绕非遗项目档案分散、数字作品来源难核对和授权过程难追踪的问题，设计并实现一套课程演示系统。系统采用 SQLite 建立 13 张关系表，使用 Flask 提供业务接口和网页，覆盖档案管理、作品发布、授权申请、专家审核、许可查询及统计。设计重点是通过联合外键约束作品的创作者归属，并用延迟外键、触发器和事务保证审核通过与许可发放一致。最终以独立数据库生成并复核 1,317 条模拟记录，57 项自动化测试全部通过，并在浏览器中实测了提交、通过、发证和审计追溯。

**关键词**　非物质文化遗产、关系数据库、SQLite、Flask、授权溯源

## 第一章 项目背景与需求分析

### 1.1 背景与实际需求

非物质文化遗产的记录和传承涉及项目、参与者、技艺、活动和数字作品。国际公约将识别、记录、保护和传承列为保护措施，并要求建立和更新清单。本项目将上述档案管理需求转化为可查询的关系模型，用课程样例演示如何记录作品归属和使用许可。应用中的许可代表模拟工作流产生的记录，真实性和适用范围都限于课程设计。[联合国教科文组织《保护非物质文化遗产公约》](https://ich.unesco.org/en/convention)

零散的项目资料缺少统一标识，作品与创作者关系容易丢失，重复填写传承人或地区名称又会造成不一致。系统以业务编号和关系表组织档案。授权业务保留申请时的用途、范围和期限，使查询者可以由许可反查原始申请、专家决定和操作时间。

### 1.2 用户角色与功能需求

| 角色 | 操作范围 |
| --- | --- |
| 管理员 | 维护项目、传承人、技艺、作品和活动，发布或归档作品。管理用户并查看授权记录、日志与统计 |
| 传承人 | 查看自己参与的项目，新增和维护本人作品草稿，查看与本人作品相关的授权 |
| 专家 | 查看待审申请和本人经办记录，填写意见并作出通过或驳回决定 |
| 普通用户 | 浏览公开档案和已发布作品，提交或撤回本人的待审申请，查询本人结果 |

核心用例是建立项目和参与关系，由传承人登记作品元数据，管理员发布后开放申请。专家作出一次最终决定，系统按决定保留审核历史，通过时签发许可。查询层提供项目详情、地区类别筛选、年度活动统计和通过率。

### 1.3 非功能需求与选型

完整性要求跨表标识有效、作品来源可核对、许可和审核一致。访问控制要求后端按角色与资源归属判定。可复现性要求初始化、模拟数据、导出和测试均可从源码执行。SQLite 便于本机部署及观察 SQL 和事务，Flask 适合将 HTTP 与数据库服务分开。技术栈为 Python 3.12、SQLite、Flask、Werkzeug、Jinja2 和原生 JavaScript。

## 第二章 系统总体设计

### 2.1 分层架构

| 层次 | 文件与职责 |
| --- | --- |
| 展示 | `templates/` 输出 Jinja 页面，`static/` 提供样式、交互、Canvas 图表和本地视觉资源 |
| 接口 | `app.py` 创建应用并统一错误响应，`routes/` 组织页面、认证及各模块 API |
| 业务 | `services/` 执行查询、校验操作范围、编排写入及审核事务 |
| 数据 | `db.py` 管理连接与提交回滚，`sql/` 管理表、视图、索引、触发器和迁移 |
| 工具与测试 | `scripts/` 初始化、生成、导出及分析计划，`tests/` 使用独立库验证行为 |

HTTP 请求先经过 Session 和 CSRF 检查，再进入对应路由。业务服务将查询参数绑定到 SQLite。查询结果通过模板或 JSON 返回。统计图数字由后端查询提供，页面负责表现。

### 2.2 功能结构与流程

档案管理包含地区、项目、传承人、技艺、数字作品和活动。授权管理以作品为入口，经过申请、审核、许可和查询。账号与审计支撑各模块，统计模块复用业务表、视图和聚合查询。

1. 管理员维护项目和项目成员。传承人登记自己的作品草稿，管理员依次发布或归档。
2. 普通用户对已发布作品填写使用目的、范围和日期。申请提交后进入待审，用户可撤回本人待审申请。
3. 专家提交审核意见。通过时写入审核、许可和审计日志，驳回时保存决定和审计日志。
4. 使用者按账号可见范围查询决定、许可编号、有效期及历史事件。

## 第三章 数据库概念结构设计

### 3.1 实体识别与属性

地区、非遗项目、传承人、技艺、数字作品和活动是档案实体。用户、申请、审核、许可和操作日志是业务及审计实体。项目传承人和活动项目是两张关联表。实体用内部主标识关联，项目编号、作品编号、用户名等有业务意义的属性单独施加唯一约束。名称及描述允许正常的同名或相似值。

### 3.2 实体联系与 E-R 图

![图 3-1 最终数据库 E-R 图](report_assets/erd.png)

图 3-1 由项目 E-R 源文件渲染。标记 1、0..1 与 0..N 分别表示恰一、可选一和零至多。实线标记标识联系，虚线标记非标识联系。图中列出各表主码，完整属性及外码见第四章。E-R 的 13 个实体和字段已用 `PRAGMA table_xinfo` 与初始化后的库逐项比对。[E-R 源文件](erd.mmd) · [可缩放矢量图](report_assets/erd.svg)

地区具有自引用层级，一个项目属于一个地区。项目与传承人、活动与项目均通过关联表实现多对多。数字作品同时引用项目、创作者和二者的有效参与关系。申请属于一名用户和一件作品，最多关联一次最终审核和一张许可。每张许可关联已通过的审核。系统事件的责任账号可空。

## 第四章 数据库逻辑结构设计

### 4.1 E-R 到关系模式

实体映射为关系表，一对多联系在多端设置外键。项目传承人、活动项目以双方标识的组合为主键。可选一对一关系通过共享主键或唯一外键表达。下表中斜线分隔不同候选码，括号内的多列构成一个联合码。业务编号有 UNIQUE 和非空限制。

| 关系 | 全部属性 | 主码与其他候选码 | 外码指向 |
| --- | --- | --- | --- |
| `region` | `region_id`、`region_code`、`region_name`、`region_level`、`parent_id` | 主码 `region_id`。其他 `region_code` | parent_id → region |
| `ich_project` | `project_id`、`project_code`、`project_name`、`region_id`、`category`、`level`、`description` | 主码 `project_id`。其他 `project_code` | region_id → region |
| `inheritor` | `inheritor_id`、`inheritor_code`、`full_name`、`biography`、`inheritor_level`、`organization` | 主码 `inheritor_id`。其他 `inheritor_code` | — |
| `project_inheritor` | `project_id`、`inheritor_id`、`participation_role` | 主码 `(project_id, inheritor_id)`。其他 — | project_id → ich_project，inheritor_id → inheritor |
| `technique` | `technique_id`、`technique_code`、`project_id`、`technique_name`、`description`、`materials`、`process_steps` | 主码 `technique_id`。其他 `technique_code` | project_id → ich_project |
| `digital_work` | `work_id`、`work_code`、`project_id`、`creator_id`、`title`、`media_type`、`summary`、`storage_path`、`archive_status`、`uploaded_at`、`created_on` | 主码 `work_id`。其他 `work_code` | project_id → ich_project，creator_id → inheritor，(project_id, creator_id) → project_inheritor |
| `event` | `event_id`、`event_code`、`event_name`、`event_type`、`venue`、`starts_at`、`ends_at`、`description` | 主码 `event_id`。其他 `event_code` | — |
| `event_project` | `event_id`、`project_id` | 主码 `(event_id, project_id)`。其他 — | event_id → event，project_id → ich_project |
| `system_user` | `user_id`、`username`、`password_hash`、`role`、`inheritor_id`、`is_active`、`created_at` | 主码 `user_id`。其他 `username` | inheritor_id → inheritor（可空唯一） |
| `authorization_application` | `application_id`、`application_no`、`applicant_id`、`work_id`、`purpose`、`usage_scope`、`requested_start_on`、`requested_end_on`、`submitted_at`、`withdrawn_at` | 主码 `application_id`。其他 `application_no` | applicant_id → system_user，work_id → digital_work |
| `review_record` | `application_id`、`reviewer_id`、`decision`、`review_note`、`reviewed_at`、`required_license_application_id` | 主码 `application_id`。其他 — | application_id → authorization_application，reviewer_id → system_user，required_license_application_id → license_record.application_id（延迟） |
| `license_record` | `license_id`、`application_id`、`license_no`、`valid_from`、`valid_until`、`issued_at` | 主码 `license_id`。其他 `application_id / license_no` | application_id → authorization_application |
| `operation_log` | `log_id`、`actor_id`、`action`、`target_type`、`target_key`、`detail`、`occurred_at` | 主码 `log_id`。其他 — | actor_id → system_user（可空） |

### 4.2 函数依赖与规范化

上表每个候选码 K 都有函数依赖 K → 该关系的其他基础属性。例如，`project_id → project_code, project_name, region_id, category, level, description`，而 `project_code → project_id`。由于项目编号也是候选码，它同样决定项目的其他属性。其他具体依赖和边界如下。

| 关系 | 关键函数依赖与反例 |
| --- | --- |
| 地区与项目 | `region_id → region_code, region_name, region_level, parent_id`。同一地区容纳多个项目。地区名称和层级由地区表维护 |
| 项目传承人 | `(project_id, inheritor_id) → participation_role`。同一人在不同项目承担不同职责，同一项目允许多人职责不同 |
| 活动项目 | 关系仅有两列联合码，单独的项目或活动可以重复。无非平凡的非键属性依赖 |
| 作品 | `work_id → project_id, creator_id, title, media_type, summary, storage_path, archive_status, uploaded_at, created_on`。同一项目和创作者组合可有多件作品 |
| 账号 | `user_id ↔ username`。可空且唯一的 `inheritor_id` 只在有绑定值的传承人子集内决定账号 |
| 申请 | `application_id ↔ application_no`，两者分别确定申请人、作品、原始条款、提交和撤回时间。同一用户可多次申请同一作品 |
| 审核与许可 | `review_record.application_id → reviewer_id, decision, review_note, reviewed_at`。许可的三个候选码分别确定有效期和发放时间 |
| 技艺、传承人、活动及日志 | 各自主码确定所属实体或描述属性，具有业务唯一编号时编号也能确定其他属性。日志按 `log_id` 识别，同一对象可有多次操作 |

**1NF**　每列按项目需要保存一个值。材料步骤及条款作为单一文本保存。项目成员与活动参加项目以独立行表示。

**2NF**　除两个关联关系外，候选码均是单列。项目传承关系的参与职责由完整联合码决定，活动项目关系只有联合码。

**3NF**　在基础事实列及已确认的业务依赖下，非键属性无对候选码的传递依赖。项目表仅保存 `region_id`，地区名称由地区表决定。申请表仅保存申请人和作品的标识，姓名与作品名称通过连接取得。审核的 `required_license_application_id` 是物理约束用虚拟生成列，由申请 ID 与决定导出，基础事实的规范化判断单独进行。

若把项目、地区和传承人展平为同一张表，`project_id → region_id → region_name` 形成传递依赖，项目名和传承人名还分别依赖联合码的一部分。分解后可以先建项目，无须预先选定传承人。删除最后一条参与关系时，项目仍独立存在。同一地区改名只需修改一行。项目键、地区键和传承人键支撑无损地恢复归属与描述。[范式分析](normalization_analysis.md)

## 第五章 数据库物理设计与实现

### 5.1 结构与完整性

最终数据库结构版本为 5，含 13 张核心表、6 个视图、16 个显式索引和 23 个触发器。表采用 SQLite 的 `STRICT` 模式。每个连接开启外键和递归触发器，初始化设置 WAL 并检查对象及数据完整性。日期按规范文本检查格式及合法性，跨行、跨表条件由触发器与外键共同实施。

下列 SQL 摘自 `sql/01_schema.sql` 的 `digital_work` 表定义。两个独立外键检查项目和创作者存在，联合外键核对二者的配对。

```sql
FOREIGN KEY (project_id, creator_id) REFERENCES project_inheritor (project_id, inheritor_id)
    ON UPDATE RESTRICT ON DELETE RESTRICT
```

### 5.2 视图与索引

项目总览和项目传承人视图组合档案，授权相关三个视图分别计算申请状态、授权详情和待审队列。地区统计视图以递归 CTE 展开地区子树。索引覆盖类别、级别、作品项目、待审队列等检索路径。

```sql
CREATE INDEX idx_project_category ON ich_project(category);
CREATE INDEX idx_project_level ON ich_project(level);
CREATE INDEX idx_work_project ON digital_work(project_id, creator_id);
CREATE INDEX idx_application_status ON authorization_application(submitted_at)
    WHERE withdrawn_at IS NULL;
```

### 5.3 授权事务、触发器与迁移

审核服务通过 `BEGIN IMMEDIATE` 取得写事务，重新检查角色和申请状态。审核通过时先写审核事实，再生成许可。申请状态视图按撤回时间和审核决定计算状态。发证触发器检查已有通过审核，虚拟生成列的延迟外键保证通过审核在事务提交时已有匹配许可。提交、审核、发证和撤回的日志由 SQLite 触发器写入同一事务。

```sql
CREATE TRIGGER trg_license_approved_only
BEFORE INSERT ON license_record
WHEN NOT EXISTS (
    SELECT 1 FROM review_record
    WHERE application_id = NEW.application_id AND decision = 'approved'
)
BEGIN
    SELECT RAISE(ABORT, 'license requires an approved review');
END;
```

上述索引和触发器来自 `sql/04_indexes.sql` 和 `sql/05_triggers.sql`。初始化执行基础 SQL 和增量迁移。版本 5 扩展了中文登录名值域并保留用户主键、引用和自增序列。最后以外键检查和快速检查验收结构。[SQLite 外键及延迟约束](https://www.sqlite.org/foreignkeys.html)

## 第六章 模拟数据生成

### 6.1 原则与执行顺序

固定随机种子 2026 使课程业务数据可复现。地区、项目、人物和作品为模拟样本，人物名称明确标记为虚构。账号口令独立随机生成，SQLite 保存带盐 scrypt 哈希。生成器在一个受控写入流程内先生成地区、项目、人员及参与关系，再生成技艺、作品、活动和关联。之后建立用户、申请、审核、许可及审计数据。通过审核在同一事务产生许可。

### 6.2 统计与一致性验证

下表来自本阶段在独立库中重新初始化、生成及重置后的 SQLite 查询。记录数统计在浏览器操作前执行。

| 表 | 用途 | 实测记录数 |
| --- | --- | ---: |
| `region` | 地区层级 | 15 |
| `ich_project` | 项目档案 | 50 |
| `inheritor` | 传承人档案 | 100 |
| `project_inheritor` | 人员与项目关联 | 150 |
| `technique` | 工艺档案 | 150 |
| `digital_work` | 作品元数据 | 200 |
| `event` | 活动档案 | 40 |
| `event_project` | 活动项目关联 | 80 |
| `system_user` | 系统账号 | 12 |
| `authorization_application` | 授权申请 | 100 |
| `review_record` | 最终审核 | 70 |
| `license_record` | 许可凭证 | 50 |
| `operation_log` | 操作记录 | 300 |
| 总计 | 13 张表 | 1,317 |

申请状态为 30 条待审、50 条通过、20 条驳回。50 张许可涉及 44 件去重作品，已完成的 70 次决定中有 50 次通过，通过率为 71.43%。传承人和作品的组合参与关系完整，重复主键分组和 12 项完整性检查中的违规数均为 0。重置前后业务指纹一致，导出程序得到 13 份 CSV，行数与查询一致。登录审计会使运行中库的日志数量随操作增加。

## 第七章 Flask 应用程序设计与实现

### 7.1 环境、连接与认证

验收使用 Windows 11 x64、Python 3.12.16、Flask 3.1.3、Werkzeug 3.1.9、SQLite 3.53.1。应用工厂支持指定数据库路径，测试模式拒绝使用默认演示库。一个请求共享一个 SQLite 连接，请求结束关闭资源。用户登录由 Werkzeug 校验哈希，Session 关联账号与口令指纹。停用或改密后旧会话失效，写操作需要 CSRF 令牌。

![图 7-1 登录页实拍](report_assets/login.jpg)

### 7.2 档案管理与统计

项目支持筛选、分页、详情、录入、编辑和关联保护。传承人列表展示机构及参与项目，技艺保存材料与步骤。作品保存创作日期、元数据和归档状态，使用本地插图作为封面占位。活动支持类型和时间筛选及项目关联。统计模块返回数量、地区和类别分布、年度活动及授权状态。

![图 7-2 项目档案列表实拍](report_assets/projects.jpg)

![图 7-3 总览取数与可视化实拍](report_assets/dashboard.jpg)

### 7.3 授权申请、审核与追溯

普通用户填写用途、范围和申请期限，专家只能处理可见申请并提交意见。应用服务执行状态与归属校验后进入数据库事务。角色权限在路由与服务层生效，申请和许可证的历史查询也按角色限制。

![图 7-4 专家审核实拍](report_assets/review.jpg)

![图 7-5 授权许可证列表实拍](report_assets/licenses.jpg)

上述界面由 Edge 打开连接独立模拟库的 Flask 实例后截取。复测从真实页面提交编号为 101 的申请，通过审核后得到许可，历史接口依次返回提交、审核通过和授权签发日志。

## 第八章 数据库实验与查询分析

### 8.1 查询实验

以下 SELECT 使用项目服务、视图和已验证测试中的原生 SQL 表达式。为便于逐项复查，在隔离库中按所列参数执行并记录实际行。连接实验将作品、项目和创作者三条记录联接。统计实验按活动开始年份聚合。

#### 实验 1 基础查询

目的为筛选已发布作品并按编号取前三项。在已生成模拟数据的独立库执行，绑定参数 `["published"]`。

```sql
SELECT work_id, title
FROM digital_work
WHERE archive_status=?
ORDER BY work_id
LIMIT 3
```

实测 3 行，按查询列顺序为（1，【模拟】云箔编结·档案照片（001））、（2，【模拟】云箔编结·口述讲解（002））、（3，【模拟】云箔编结·示范短片（003））。对应选择、排序和行限制。

#### 实验 2 多表连接

目的为核对前三件作品、项目与创作者的对应。在已生成模拟数据的独立库执行，语句使用固定投影和排序。

```sql
SELECT w.work_code,p.project_code,i.full_name
FROM digital_work w
JOIN ich_project p ON p.project_id=w.project_id
JOIN inheritor i ON i.inheritor_id=w.creator_id
ORDER BY w.work_id
LIMIT 3
```

实测 3 行，按查询列顺序为（WRK-000001，PRJ-000001，【虚构】桐弦传习员029）、（WRK-000002，PRJ-000001，【虚构】黎穗传习员039）、（WRK-000003，PRJ-000001，【虚构】叶翎传习员004）。对应INNER JOIN 和参照关系。

#### 实验 3 嵌套查询

目的为查找传承人 1 参与的项目。在已生成模拟数据的独立库执行，绑定参数 `[1]`。

```sql
SELECT p.project_id
FROM ich_project p
WHERE EXISTS (SELECT 1
FROM project_inheritor pi
WHERE pi.project_id=p.project_id AND pi.inheritor_id=?)
ORDER BY p.project_id
```

实测 1 行，按查询列顺序为（47）。对应相关子查询和 EXISTS。

#### 实验 4 分组统计

目的为按年汇总活动并筛选达到阈值的年份。在已生成模拟数据的独立库执行，绑定参数 `[1]`。

```sql
SELECT cast(substr(starts_at,1,4) AS INTEGER) AS year,count(*) AS event_count
FROM event
GROUP BY year
HAVING count(*)>=?
ORDER BY year
```

实测 1 行，按查询列顺序为（2026，40）。对应GROUP BY、HAVING 与聚合。

#### 实验 5 视图实验

目的为检查项目 1 的地区和四类关联计数。在已生成模拟数据的独立库执行，绑定参数 `[1]`。

```sql
SELECT project_id,region_name,inheritor_count,technique_count,work_count,event_count
FROM v_project_overview
WHERE project_id=?
```

实测 1 行，按查询列顺序为（1，【模拟】岚纹省，3，3，4，2）。对应视图与派生数据。

### 8.2 索引与查询计划

**目的与执行过程**　使用 `scripts/analyze_query_plans.py` 在同一份模拟数据的两个临时副本上执行 `ANALYZE` 和 `EXPLAIN QUERY PLAN`。对照库移除 5 个被测索引，保留主键、唯一约束和其他索引。执行下列类别查询，参数为「传统技艺」。

```sql
EXPLAIN QUERY PLAN
SELECT project_id, project_name FROM ich_project WHERE category=? ORDER BY project_id;
```

**实测结果**　两边同样返回 8 行。对照计划为 `SCAN ich_project`，现有索引计划为 `SEARCH ich_project USING INDEX idx_project_category (category=?)`。级别和作品所属项目也转为索引查找。通用申请状态视图仍遍历候选记录。专用待审视图利用部分索引并省去临时排序。审核 ID 查找使用主键。作品的排序候选索引在实验库中省去临时排序，正式库继续使用现有结构。**知识点**　索引、查询处理与优化。[完整查询计划](test_report.md)

### 8.3 触发器与事务实验

**触发器目的与执行过程**　在 SQL 测试夹具中直接写入待审申请，再对申请 ID 1 写审核和许可，绕开网页但保留数据库触发器。查询操作日志以核对数据库自动产生的记录。插入语句来自测试夹具。

```sql
INSERT INTO review_record(application_id, reviewer_id, decision, review_note, reviewed_at)
VALUES (1, 2, 'approved', '课程审核', '2026-03-31 09:00:00');
INSERT INTO license_record(application_id, license_no, valid_from, valid_until, issued_at)
VALUES (1, 'LIC-000001', '2026-04-01', '2026-04-30', '2026-03-31 09:00:01');
```

**实际结果**　申请提交、审核通过与发证均自动产生审计记录。待审与驳回直接发证、许可结束早于开始、许可超出申请期及已审核后撤回均被拒绝。**知识点**　用户定义完整性、触发器。

**事务目的与执行过程**　在 `tests/test_transactions.py` 的独立连接上执行 `BEGIN IMMEDIATE`，写通过审核，然后故意省略许可并提交。另一次从 Flask 接口执行审批，以错误许可号触发数据库约束。

```sql
BEGIN IMMEDIATE;
INSERT INTO review_record(application_id, reviewer_id, decision, review_note, reviewed_at)
VALUES (1, 2, 'approved', '课程审核', '2026-03-31 09:00:00');
INSERT INTO operation_log(action) VALUES ('test.extra_write');
COMMIT;
```

**实际结果**　缺少许可的提交触发延迟外键错误，事务管理器执行回滚，审核、许可及新增日志归零，申请恢复为待审。错误许可编号让 API 返回 409，修正后重试成功。**知识点**　事务、原子性、一致性、延迟外键及数据库恢复。

## 第九章 系统测试

测试使用 `unittest` 和 Flask 测试客户端，SQL 测试在独立库上运行。最终阶段重新执行全套测试，57 项通过，耗时 48.243 秒。阶段六报告中 67.481 秒属于另一轮全量执行。两轮均为真实测试时间。

| 测试范围 | 本项目实测结论 |
| --- | --- |
| 功能与完整性 | 档案筛选、作品归属及活动关联通过。约束能拒绝非法主外键、空值、日期和状态 |
| 认证与安全 | 游客被重定向或得到 401。普通用户越权得到 403，越权访问其他账号记录得到 404，缺失或跨会话 CSRF 被拒绝 |
| 事务与并发 | 通过和驳回独立提交，中途故障回滚，重复审核受阻。两个专家竞争同一申请返回 200 和 409，只有一条最终审核和一张许可 |
| 备份恢复 | 使用 Python SQLite Backup API 从独立 WAL 库生成备份，再恢复到新文件。结构、记录和视图结果一致，`integrity_check` 为 `ok`，外键违规为 0 |
| 查询优化 | 对照测试返回相同结果集。现有索引改善相应访问路径，候选索引仅在实验库验证 |
| 完整运行 | 全新库初始化、生成、重置及导出均通过。Edge 在临时 Flask 服务打开核心页面，提交、审核并核对追溯日志 |

测试库和备份暂存于独立位置，演示数据库中的业务记录由本地演示保留。现场测试的发证异常和非法写入均为预期拒绝。[测试报告](test_report.md)

## 第十章 总结与展望

项目建立了可重建的 13 表数据库，完成档案管理、作品状态管理、分权授权审核、许可证追溯及数据统计。通过 E-R 联系确定关系模式，再用约束、视图和事务实现规则。多对多、递归地区、派生状态、角色隔离和事务失败回滚分别对应关系模型、SQL、完整性、安全性与恢复技术。

系统当前在本机课程数据上运行。数字作品维护元数据与本地封面占位，实际媒体存储与内容校验属于扩展范围。SQLite 同一时刻只允许一个写入者。长事务与较大数据量下的吞吐仍需专项测量。可按真实需求进一步建设媒体版本管理、归档来源证明和备份保留策略。

## 参考资料

1. 王珊、杜小勇、陈红。《数据库系统概论》第6版。高等教育出版社，2023。ISBN 978-7-04-059125-5。以教材公开资料核对知识点，与课堂用书的版次以教材版权页为准。[高等教育出版社书目](https://abook.hep.com.cn/187537)
2. UNESCO. Convention for the Safeguarding of the Intangible Cultural Heritage, 2003. [公约原文](https://ich.unesco.org/en/convention)
3. SQLite. Foreign Key Support、EXPLAIN QUERY PLAN、Isolation、Backup API。[外键](https://www.sqlite.org/foreignkeys.html) · [查询计划](https://www.sqlite.org/eqp.html) · [隔离](https://www.sqlite.org/isolation.html) · [备份](https://www.sqlite.org/backup.html)
