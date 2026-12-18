# 关系模式与理论说明

本文件将 [E-R 图](erd.mmd) 转换为可用于 SQLite 建表的关系模式。字段类型、默认值、空值和业务域见 [数据字典](data_dictionary.md)。版本 6 在原有 13 张核心关系表之外增加 3 张扩展表。

## 一、模型转换与读图

- **实体到关系**　将实体转换为关系，每个属性成为一列，选择一个候选码为主码，其余候选码保留唯一且非空的约束。
- **一对多**　多方保存指向一方的外码。例如每个项目属于一个地区，地区即使暂时没有项目也可先建档。
- **可选一对一**　申请与最终审核采用共享主码。申请与许可采用非空唯一外码。两种写法都允许先提交申请，后产生零或一条子记录。许可保留独立的内部标识和可查询的许可编号。
- **多对多**　项目与传承人、活动与项目分别拆成两条一对多联系。关联表两列外码共同确定一条联系，并直接防止重复。
- **补充约束**　地区的父项是自引用外码。账号与传承人通过可空唯一外码关联。作品的联合外码核对项目与创作者是否实际配对，分开的两条外码只能验证两个标识是否分别存在。

图中圆圈表示可选，竖线表示一，鸟爪表示多。实线表示父键参与子关系的主码，虚线表示父键不参与子关系的主码。图的基数表达结构约束，角色、层级、许可发放条件等还需额外业务约束。语法参见 [Mermaid E-R 图文档](https://mermaid.js.org/syntax/entityRelationshipDiagram.html)。

## 二、关系模式

下列箭头表示函数依赖。候选码均写出，函数依赖按最小决定因素分组，每个列出的候选码决定其余属性。只保存两列主码的关系另行说明。

## `region` · 地区

```text
REGION(region_id, region_code, region_name, region_level, parent_id)
```

- **主码**　`region_id`。
- **候选码**　`region_id`、`region_code`。
- **外码**　`parent_id` → `region.region_id`。父项可空，且须满足省 → 市 → 区县的相邻层级。
- **函数依赖**　`region_id` → `region_code`、`region_name`、`region_level`、`parent_id`。另有 `region_code` → `region_id`、`region_name`、`region_level`、`parent_id`。

## `ich_project` · 非遗项目

```text
ICH_PROJECT(project_id, project_code, project_name, region_id, category, level, description)
```

- **主码**　`project_id`。
- **候选码**　`project_id`、`project_code`。
- **外码**　`region_id` → `region.region_id`。
- **函数依赖**　`project_id` → `project_code`、`project_name`、`region_id`、`category`、`level`、`description`。另有 `project_code` → `project_id`、`project_name`、`region_id`、`category`、`level`、`description`。

## `inheritor` · 传承人

```text
INHERITOR(inheritor_id, inheritor_code, full_name, biography, inheritor_level, organization)
```

- **主码**　`inheritor_id`。
- **候选码**　`inheritor_id`、`inheritor_code`。
- **外码**　无。
- **函数依赖**　`inheritor_id` → `inheritor_code`、`full_name`、`biography`、`inheritor_level`、`organization`。另有 `inheritor_code` → `inheritor_id`、`full_name`、`biography`、`inheritor_level`、`organization`。

## `project_inheritor` · 项目与传承人关联

```text
PROJECT_INHERITOR(project_id, inheritor_id, participation_role)
```

- **主码**　`(project_id, inheritor_id)`（联合主码）。
- **候选码**　`(project_id, inheritor_id)`。
- **外码**　`project_id` → `ich_project.project_id`，`inheritor_id` → `inheritor.inheritor_id`。
- **函数依赖**　`(project_id, inheritor_id)` → `participation_role`。

## `technique` · 传统技艺

```text
TECHNIQUE(technique_id, technique_code, project_id, technique_name, description, materials, process_steps)
```

- **主码**　`technique_id`。
- **候选码**　`technique_id`、`technique_code`。
- **外码**　`project_id` → `ich_project.project_id`。
- **函数依赖**　`technique_id` → `technique_code`、`project_id`、`technique_name`、`description`、`materials`、`process_steps`。另有 `technique_code` → `technique_id`、`project_id`、`technique_name`、`description`、`materials`、`process_steps`。

## `digital_work` · 非遗数字作品

```text
DIGITAL_WORK(work_id, work_code, project_id, creator_id, title, media_type, summary, storage_path, archive_status, uploaded_at, created_on)
```

- **主码**　`work_id`。
- **候选码**　`work_id`、`work_code`。
- **外码**　`project_id` → `ich_project.project_id`，`creator_id` → `inheritor.inheritor_id`。另有联合外码 `(project_id, creator_id)`，引用 `project_inheritor(project_id, inheritor_id)`。
- **函数依赖**　`work_id` → `work_code`、`project_id`、`creator_id`、`title`、`media_type`、`summary`、`storage_path`、`archive_status`、`uploaded_at`、`created_on`。另有 `work_code` → `work_id`、`project_id`、`creator_id`、`title`、`media_type`、`summary`、`storage_path`、`archive_status`、`uploaded_at`、`created_on`。

## `event` · 传承活动

```text
EVENT(event_id, event_code, event_name, event_type, venue, starts_at, ends_at, description)
```

- **主码**　`event_id`。
- **候选码**　`event_id`、`event_code`。
- **外码**　无。
- **函数依赖**　`event_id` → `event_code`、`event_name`、`event_type`、`venue`、`starts_at`、`ends_at`、`description`。另有 `event_code` → `event_id`、`event_name`、`event_type`、`venue`、`starts_at`、`ends_at`、`description`。

## `event_project` · 活动与非遗项目关联

```text
EVENT_PROJECT(event_id, project_id)
```

- **主码**　`(event_id, project_id)`（联合主码）。
- **候选码**　`(event_id, project_id)`。
- **外码**　`event_id` → `event.event_id`，`project_id` → `ich_project.project_id`。
- **函数依赖**　除联合主码确定整行的平凡依赖外，无非平凡依赖。`event_id` 与 `project_id` 不能相互决定。

## `system_user` · 系统用户

```text
SYSTEM_USER(user_id, username, password_hash, role, inheritor_id, is_active, created_at)
```

- **主码**　`user_id`。
- **候选码**　`user_id`、`username`。
- **外码**　`inheritor_id` → `inheritor.inheritor_id`。此列可空，非空值唯一。仅传承人账号有档案绑定。
- **函数依赖**　`user_id` → `username`、`password_hash`、`role`、`inheritor_id`、`is_active`、`created_at`。另有 `username` → `user_id`、`password_hash`、`role`、`inheritor_id`、`is_active`、`created_at`。

## `authorization_application` · 作品授权申请

```text
AUTHORIZATION_APPLICATION(application_id, application_no, applicant_id, work_id, purpose, usage_scope, requested_start_on, requested_end_on, submitted_at, withdrawn_at)
```

- **主码**　`application_id`。
- **候选码**　`application_id`、`application_no`。
- **外码**　`applicant_id` → `system_user.user_id`，`work_id` → `digital_work.work_id`。
- **函数依赖**　`application_id` 与 `application_no` 分别决定全部其他申请属性，包括 `withdrawn_at`。申请状态由撤回事实和审核决定计算。

## `review_record` · 最终审核记录

```text
REVIEW_RECORD(application_id, reviewer_id, decision, review_note, reviewed_at, required_license_application_id)
```

- **主码**　`application_id`。
- **候选码**　`application_id`。
- **外码**　`application_id` → `authorization_application.application_id`，`reviewer_id` → `system_user.user_id`。生成列 `required_license_application_id` 延迟引用 `license_record.application_id`，只在通过时要求许可。
- **函数依赖**　`application_id` → `reviewer_id`、`decision`、`review_note`、`reviewed_at`。生成列由 `application_id` 与 `decision` 计算，属于约束实现，没有独立写入值。规范化证明针对基础事实列。

## `license_record` · 授权许可记录

```text
LICENSE_RECORD(license_id, application_id, license_no, valid_from, valid_until, issued_at)
```

- **主码**　`license_id`。
- **候选码**　`license_id`、`application_id`、`license_no`。
- **外码**　`application_id` → `authorization_application.application_id`。引用申请且该外码非空唯一，另按审核结果校验发证资格。
- **函数依赖**　`license_id` → `application_id`、`license_no`、`valid_from`、`valid_until`、`issued_at`。另有 `application_id` → `license_id`、`license_no`、`valid_from`、`valid_until`、`issued_at`。另有 `license_no` → `license_id`、`application_id`、`valid_from`、`valid_until`、`issued_at`。

## `operation_log` · 系统操作日志

```text
OPERATION_LOG(log_id, actor_id, action, target_type, target_key, detail, occurred_at)
```

- **主码**　`log_id`。
- **候选码**　`log_id`。
- **外码**　`actor_id` → `system_user.user_id`。无责任账号的系统日志可为空。
- **函数依赖**　`log_id` → `actor_id`、`action`、`target_type`、`target_key`、`detail`、`occurred_at`。

## 三、业务完整性和 SQLite 实施边界

| 规则 | 设计方法 |
| --- | --- |
| 实体完整性 | 各关系有唯一非空的主码。两张关联表的两列都应显式非空。替代候选码同时声明唯一和非空。可空唯一外码 `system_user.inheritor_id` 只约束已绑定的档案，不属于整个关系的候选码。 |
| 参照完整性 | 所有数据库连接启用 `PRAGMA foreign_keys = ON`。先录入父记录再录入子记录。一般限制删除被引用记录。关联表允许联动删除无其他引用的纯联系，作品仍引用的传承关系保持受保护。 |
| 行内检查 | 角色、审核结果和作品状态限制为字典规定的取值。检查活动和使用期间的先后、地区等级与父引用是否允许，以及账号角色与档案绑定是否匹配。 |
| 跨表检查 | 校验地区父项层级、申请时作品状态和账号角色、审核与发证的时间顺序，以及许可期间是否位于申请期间内。SQLite 的 `CHECK` 不能用子查询读取其他表。后续用触发器或受控服务事务校验。 |
| 授权事务 | 通过时同一事务保存审核、许可和日志。驳回仅保存审核及日志。许可插入触发器检查通过决定，审核虚拟生成列的延迟外码在提交时要求该许可已存在。撤回仅允许从待审状态进入。 |
| 历史追溯 | 沿许可 → 申请 → 作品 → 项目查询来源，通过申请联结最终审核及专家账号。申请范围来自原申请，批准日期来自许可。业务历史保留使用时的条款，项目名称等目录文字读自当前档案。 |

SQLite 约束的具体语义见 [SQLite 建表文档](https://www.sqlite.org/lang_createtable.html)和 [SQLite 外码文档](https://www.sqlite.org/foreignkeys.html)。

## 四、数据库理论分析

1. **为什么取关系模型**　项目、传承人、活动等有清楚的标识和可重复查询的关系。关系模型允许对项目和作品分别更新，再以投影、选择与连接得到地区目录、作品列表和许可历史。主码、外码与事务为这些操作的完整性提供可验证的约束。
2. **怎样从业务抽象实体**　能独立识别并反复引用的业务对象作为实体。项目名称和日期等描述作为属性。需要保存双方关系或关系上的属性时单独建表，例如「某传承人在某项目中的职责」。
3. **怎样转换成关系模式**　将实体属性转为列，一对多把外码放在多方。一对一要约束外码唯一。多对多将双方主码组合成关联表主码，细节见第一节。
4. **为什么拆分多对多**　用单个列表保存传承人或活动会妨碍逐项引用、去重和筛选。若按参与者重复项目资料，更改项目名称时必须同步多行。两个关联表让每项关系可单独增加、删除和查询。
5. **如何区分主码、候选码和外码**　候选码能唯一标识元组，且任一真子集都不具备这个性质。主码是从候选码中选出的标识。外码负责引用另一关系或本关系的有效键，通常允许重复。例：许可的内部标识、许可编号及申请标识均是候选码，内部标识作为主码，申请标识同时作为外码。
6. **如何保护实体完整性**　主码唯一且非空。对于 `project_inheritor`，两列主码共同决定职责。某个项目标识或传承人标识单独出现多次是有效情况。
7. **如何保护参照完整性**　必填外码要能在被引用的键中找到对应值。可选父地区和账号绑定只在外码非空时检查引用。作品用了联合外码来验证参与关系，避免分别存在的项目和人员被任意拼接。
8. **规范化初步判断**　字段按单一含义定义，传承人和活动列表拆为独立联系。项目职责依赖两个主码分量。地区名称、传承人姓名与作品标题只在各自实体维护，授权状态从审核推导。这些做法旨在减少部分依赖和传递依赖造成的更新异常。阶段二将列出最小函数依赖集，按实际候选码严格验证 1NF、2NF、3NF。对于仅部分记录适用的账号绑定唯一性，单独分析其业务条件。

## 【对应《数据库系统概论》知识点】

数据库系统、数据库需求分析、数据模型、关系模型、E-R 模型、实体与联系、数据库概念结构设计、关系模式、关系代数、主键和外键、实体完整性、参照完整性、用户定义完整性、函数依赖、规范化和事务。章节以实际教材版本为准。

## 版本 6 的数据管理关系

- import_batch(**batch_id**, source_file, format, imported_at, status, inserted_rows, quality_result)。同一输入可多次尝试，每次分配独立批号。
- project_source(**source_id**, project_id → ich_project, batch_id → import_batch, source_type, provider, external_id, collected_on)。候选码还有 (provider, external_id)。
- work_asset(**asset_id**, work_id, version, relative_path, media_type, byte_size, sha256, registered_at)。候选码还有 (work_id, version)。复合外码 (work_id, media_type) 指向 digital_work 的同名唯一列组，以保持父子类型一致。

三条扩展关系均为一对多。既有项目或作品可以没有来源或媒体行。一个导入批次可以没有来源明细，例如被整批拒收的批次。
