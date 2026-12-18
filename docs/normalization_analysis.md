# SQLite 关系模式与规范化分析

## 一、分析范围

版本 6 在原有 13 张核心表的基础上增加来源、文件版本与批次关系。核心表沿用业务编号、两张关联表和共享主码。审核表另有一个用于 SQLite 延迟外码的虚拟生成列。下文先分析核心表的基本事实列，再说明扩展表的依赖及受控冗余。

项目级别表示名录认可层级，地区层级表示行政地理层级。同一地区可以有不同级别的项目，故 `region_id` 不决定 `level`。许可状态随 UTC 日期变化，申请状态由审核与撤回事实决定，两者由查询计算。

## 二、函数依赖与逐表判断

下表用斜线分隔不同候选码。箭头右侧的属性组表示可拆成逐个右部属性的依赖。对于双码实体，列出两个候选码之间的双向依赖，再由主码决定剩余属性。这比重复列出备用码到每个属性的传递推导更精简。2NF 要求非主属性完全依赖每个候选码。3NF 对每个非平凡依赖 `X → A` 要求 `X` 是超码或 `A` 是主属性。

| 关系 | 候选码 / 选定主码 | 决定因素与依赖 | 1NF、2NF、3NF 判断 |
| --- | --- | --- | --- |
| `region` | `region_id` / `region_code`，主码 `region_id` | `region_id ↔ region_code`，`region_id → region_name, region_level, parent_id` | 每列单值。候选码均单列，本表无部分依赖。子地区的名称和父项由地区码决定，父项可有多个不同子地区，表内无非码到非主属性的传递依赖，满足 3NF。 |
| `ich_project` | `project_id` / `project_code`，主码 `project_id` | `project_id ↔ project_code`，`project_id → project_name, region_id, category, level, description` | 每个项目有一个地区引用及一个类别值。候选码均单列，满足 2NF。地区名称留在 `region`，地区码也不决定项目级别，满足 3NF。 |
| `inheritor` | `inheritor_id` / `inheritor_code`，主码 `inheritor_id` | `inheritor_id ↔ inheritor_code`，`inheritor_id → full_name, biography, inheritor_level, organization` | 姓名、简介、个人等级和所属机构均为单值。姓名允许重名且不能决定简介、等级或机构。两个单列候选码下满足 2NF 和 3NF。 |
| `project_inheritor` | `(project_id, inheritor_id)`，也是主码 | `(project_id, inheritor_id) → participation_role` | 每行一个项目与传承人配对。职责可随同一人的不同项目而变，也可随同一项目中的不同人而变，任一分量都不能单独确定职责，满足 2NF。无其他非主属性可产生传递依赖，满足 3NF。 |
| `technique` | `technique_id` / `technique_code`，主码 `technique_id` | `technique_id ↔ technique_code`，`technique_id → project_id, technique_name, description, materials, process_steps` | 每行一项技艺，候选码均单列，满足 1NF 和 2NF。项目可含多项不同技艺，项目名由项目表保存，满足 3NF。 |
| `digital_work` | `work_id` / `work_code`，主码 `work_id` | `work_id ↔ work_code`，`work_id → project_id, creator_id, title, media_type, summary, storage_path, archive_status, uploaded_at, created_on` | 每列单值，单列码无部分依赖。项目和创作者组合只校验参与关系，相同组合允许多件作品。参与职责留在关联表，满足 3NF。 |
| `event` | `event_id` / `event_code`，主码 `event_id` | `event_id ↔ event_code`，`event_id → event_name, event_type, venue, starts_at, ends_at, description` | 时间与地点均为单值，候选码均单列。活动地点不决定活动日期，结束时间必须晚于或等于开始的规则不是函数依赖，满足 3NF。 |
| `event_project` | `(event_id, project_id)`，也是主码 | 两分量可分别重复，无非平凡函数依赖 | 单值外码构成一个配对。没有非主属性或单列候选码，满足 1NF、2NF、3NF。 |
| `system_user` | `user_id` / `username`，主码 `user_id` | `user_id ↔ username`，`user_id → password_hash, role, inheritor_id, is_active, created_at` | 每号一个角色，单列候选码满足 2NF。角色不能决定具体用户或档案。非空档案绑定的唯一性只对传承人子集成立，可空外码不是全表候选码。基本事实列满足 3NF。 |
| `authorization_application` | `application_id` / `application_no`，主码 `application_id` | `application_id ↔ application_no`，`application_id → applicant_id, work_id, purpose, usage_scope, requested_start_on, requested_end_on, submitted_at, withdrawn_at` | 每行是一条申请，使用范围是文本条款的单值。每个人可多次申请同一作品，申请人和作品组合不是决定因素。单列码满足 2NF，状态和审核者另行计算或关联，满足 3NF。 |
| `review_record` | `application_id`，也是主码 | `application_id → reviewer_id, decision, review_note, reviewed_at` | 每行一项最终决定。主码单列，专家账号或审核结果不能决定审核意见，基本事实列无部分或传递依赖，满足 3NF。物理生成列由同一行的主码与决定计算。 |
| `license_record` | `license_id` / `application_id` / `license_no`，主码 `license_id` | `license_id ↔ application_id`，`license_id ↔ license_no`，`license_id → valid_from, valid_until, issued_at` | 各列是单值，候选码均单列。期限上下界是分别选择的值，比较约束不构成依赖。许可状态取决于查询日期，移至视图，满足 3NF。 |
| `operation_log` | `log_id`，也是主码 | `log_id → actor_id, action, target_type, target_key, detail, occurred_at` | 每行记录一个操作，对象键是审计用的单个标记。它不用于列表查询，组合键中的冒号只是编码规则。单列主码满足 2NF。相同责任用户、类型和对象可产生多个操作，账号资料由用户表管理，满足 3NF。 |

`region` 的父层级限制、`system_user` 的条件绑定以及发证的前置审核属于取值域和跨关系完整性规则。它们无需将同一事实再存入其他行。可空列的候选码判断使用「对所有元组非空且唯一」的标准，SQLite 的 `UNIQUE` 允许多个 `NULL`。

## 三、依赖分解与异常实例

### 1. 项目、地区与项目传承人

若使用宽表 `PROJECT_PERSON(project_id, inheritor_id, project_name, region_id, region_name, full_name, biography, participation_role)`，候选码为 `(project_id, inheritor_id)`。其依赖可分为以下四组。

- `project_id → project_name, region_id`，对联合码的真子集依赖。
- `inheritor_id → full_name, biography`，同样是部分依赖。
- `region_id → region_name`，在项目子关系内形成传递依赖。
- `(project_id, inheritor_id) → participation_role`，是对全码的依赖。

先按 `project_id` 分出项目事实，按 `inheritor_id` 分出人员事实，保留关联事实及其职责。再从项目关系按 `region_id` 分出地区名称和层级。每次分解的公共列是被分出关系的键，因此用这些键连接可恢复原有的配对与描述，列出的依赖仍可在相应关系中检查。

- **插入异常**　宽表没有项目与人员配对时，无法先录入新地区、项目或传承人。分解后各档案可独立建立。
- **删除异常**　删除项目最后一条传承关系时，宽表同时丢失项目本身。分解后仅删除关联。
- **更新异常**　同一传承人跨多个项目，或者同一地区有多个项目时，宽表需要同步修改多行姓名或地区名。实体表只需修改一行。

### 2. 活动与项目

宽表 `EVENT_PROJECT_WIDE(event_id, project_id, event_name, venue, project_name)` 的联合码同样有部分依赖。`event_id → event_name, venue`，`project_id → project_name`。分成 `event`、`ich_project` 和 `event_project`，分别按公共的活动码和项目码恢复匹配。活动可以先录入，修改场馆只需一处，移除最后一个参加项目不会删除活动。

### 3. 原始申请、最终审核与许可

申请在待审或撤回时没有审核，驳回没有许可。宽表若把三阶段合并，会出现尚未生成的决定和编号列，也会把申请提交与专家决定绑定为一次写入。若再复制用户名和作品名称，就会出现 `application_id → applicant_id → username` 和 `application_id → work_id → title` 的传递依赖。

按申请、最终审核、许可各自的生命周期分表，通过申请码连接。每个审核和许可最多有一条，但申请可无子记录，查询用左外连接保留待审与撤回记录。账号名和作品名分别由其主码所决定。撤回时保留原始条款，系统不会同时再接受最终审核。

### 4. 审计日志

一个业务对象可以经历多次操作。如果把「最后操作时间和人员」放进项目表，后续更新会覆盖历史，删除对象也会丢失操作证据。日志以 `log_id` 独立标识操作，保存操作时间和可选责任账号。多种对象用类型和标识文本记录，避免把通用字段错误地约束到某一张业务表。

## 四、SQLite 约束分工

基础类型和行内约束见 `01_schema.sql`，跨行规则见 `02_constraints.sql` 和 `05_triggers.sql`。审核生成列不增加基础业务事实，使用 SQLite 的延迟外码保证「通过时必须有许可」在事务提交前成立。许可插入时仍需通过触发器校验审核决定和日期。检查外码前连接必须启用 `PRAGMA foreign_keys = ON`。

【对应《数据库系统概论》知识点】

关系模型、候选码与主码、函数依赖、完全依赖与部分依赖、传递依赖、1NF、2NF、3NF、无损连接、依赖保持、完整性约束和事务。章节以实际教材版本为准。

## 版本 6 的函数依赖

在 project_source 中，来源行标识和 (provider, external_id) 均唯一决定整行；提供方可对应多个类型的材料。按该业务约定，关系满足 BCNF。import_batch 的批号决定一次执行的来源、时间与结果，文件名可以重复；质量报告作为一次运行的序列化输出留存，按批次读取。

work_asset 的 (work_id, version) 决定相对路径、字节数、摘要及登记时间。相同内容可属于多个作品，sha256 不作候选码。media_type 沿用作品的粗粒度分类，存在 work_id → media_type 的部分依赖。物理表为直接登记并约束文件类型保留了这一冗余，使用联合外键阻止登记或更新产生矛盾。仅由作品表提供类别、在查询时连接，是相应的规范化分解。
