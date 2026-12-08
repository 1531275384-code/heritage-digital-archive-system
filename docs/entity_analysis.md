# 实体分析

设计覆盖 13 张核心表。本文件以 E-R 概念说明实体及业务职责，字段级取值和约束见[数据字典](data_dictionary.md)。项目、活动等主体在录入时可以先存在，关联记录后补。下文「候选码」包含被选为主码的键。

## 设计依据

地区以 `parent_id` 表示省、市、区县的层级。作品分别关联一个项目和一个创作者，此外按项目与创作者组合引用 `project_inheritor`。这样保留两条一对多关系，并能拒绝「项目和人分别存在，但此人从未参与该项目」的组合。

传承人档案独立于登录账号。新增 `system_user.inheritor_id` 作为可空且唯一的外码，支持服务判断传承人能否编辑本人作品。一个传承人可以只有档案而尚未开户，`inheritor` 账号必须绑定档案，其余角色不绑定。上述补充保留需求指定的关系。

## `region` · 地区

- **含义与作用**　非遗项目关联的省、市或区县档案，提供地区分类、目录导航和统计范围。
- **主要属性**　`region_id`、`region_code`、`region_name`、`region_level`、`parent_id`。
- **候选码与主码**　候选码 `region_id`、`region_code`，主码 `region_id`。
- **外码与联系**　`parent_id` 自引用 `region.region_id`。省级无父项，市和区县各有一个父项，一个父项可有多个下级。一个地区可对应零至多个项目。
- **解决的问题**　地区信息统一维护，也能沿层级统计上级地区中的项目，避免把多个地理层级散写在项目名称里。

## `ich_project` · 非遗项目

- **含义与作用**　数字档案所围绕的非遗名录项目。
- **主要属性**　`project_id`、`project_code`、`project_name`、`region_id`、`category`、`level`、`description`。
- **候选码与主码**　候选码 `project_id`、`project_code`，主码 `project_id`。
- **外码与联系**　`region_id` 引用 `region.region_id`。项目与地区为多对一，与技艺、数字作品为一对多，与传承人、活动分别通过关联实体形成多对多。
- **解决的问题**　为名录、技艺和作品提供统一归属，可按地区和类别查询。

## `inheritor` · 传承人

- **含义与作用**　关联非遗项目或创作数字作品的模拟人物档案。
- **主要属性**　`inheritor_id`、`inheritor_code`、`full_name`、`biography`、`inheritor_level`、`organization`。等级为个人档案的独立属性。
- **候选码与主码**　候选码 `inheritor_id`、`inheritor_code`，主码 `inheritor_id`。允许同名。
- **外码与联系**　本表无外码。经 `project_inheritor` 参与多个项目，是零至多件数字作品的创作者，可选择性绑定一个系统账号。
- **解决的问题**　保留单一人物档案，支持从创作者反查其项目和作品。

## `project_inheritor` · 项目与传承人关联

- **含义与作用**　表示某位传承人在某项目中的一段现行参与关系及其职责。
- **主要属性**　`project_id`、`inheritor_id`、`participation_role`。
- **候选码与主码**　唯一候选码及联合主码均为 `(project_id, inheritor_id)`。
- **外码与联系**　两列分别引用 `ich_project.project_id` 和 `inheritor.inheritor_id`。一条关联只对应一名传承人和一个项目。它也为作品的项目与创作者组合作为参照记录。
- **解决的问题**　双方可各自多次参与，职责属于这一对关系。联合主码防止同一对关系重复。

## `technique` · 传统技艺

- **含义与作用**　一个项目下可单独记录和检索的技艺或工序。
- **主要属性**　`technique_id`、`technique_code`、`project_id`、`technique_name`、`description`、`materials`、`process_steps`。
- **候选码与主码**　候选码 `technique_id`、`technique_code`，主码 `technique_id`。
- **外码与联系**　`project_id` 引用 `ich_project.project_id`。技艺必须属于一个项目，一个项目可有多项技艺。
- **解决的问题**　能为项目中的多项技艺独立维护描述，能按项目检索全部工序。

## `digital_work` · 非遗数字作品

- **含义与作用**　待保存、发布和授权的媒体作品档案。
- **主要属性**　`work_id`、`work_code`、`project_id`、`creator_id`、`title`、`media_type`、`summary`、`storage_path`、`archive_status`、`uploaded_at`、`created_on`。
- **候选码与主码**　候选码 `work_id`、`work_code`，主码 `work_id`。
- **外码与联系**　`project_id`、`creator_id` 分别引用 `ich_project.project_id`、`inheritor.inheritor_id`。联合外码 `(project_id, creator_id)` 引用 `project_inheritor(project_id, inheritor_id)`。一件作品可收到多条申请。
- **解决的问题**　可验证作品归属及创作者资格，发布与归档状态控制申请入口，授权以同一作品标识追溯。

## `event` · 传承活动

- **含义与作用**　一次课堂、展览、演出或其他传承活动。
- **主要属性**　`event_id`、`event_code`、`event_name`、`event_type`、`venue`、`starts_at`、`ends_at`、`description`。
- **候选码与主码**　候选码 `event_id`、`event_code`，主码 `event_id`。
- **外码与联系**　本表无外码。通过 `event_project` 与非遗项目形成多对多。
- **解决的问题**　时间、地点和名称只保存一份，一次活动可以覆盖多项非遗内容。

## `event_project` · 活动与项目关联

- **含义与作用**　一次活动涉及一个非遗项目的事实。
- **主要属性**　`event_id`、`project_id`。
- **候选码与主码**　唯一候选码及联合主码均为 `(event_id, project_id)`。
- **外码与联系**　两列分别引用 `event.event_id` 和 `ich_project.project_id`。一条关联必须同时对应一个活动和一个项目。
- **解决的问题**　用可验证、可去重的关联记录支持两边反查，并允许逐项维护活动所涉项目。

## `system_user` · 系统用户

- **含义与作用**　登录、角色授权及归属判断所用的账号。
- **主要属性**　`user_id`、`username`、`password_hash`、`role`、`inheritor_id`、`is_active`、`created_at`。
- **候选码与主码**　候选码 `user_id`、`username`，主码 `user_id`。可空的 `inheritor_id` 不是整个关系的候选码。
- **外码与联系**　`inheritor_id` 可选引用 `inheritor.inheritor_id`，非空值唯一。一个账号可提交多条申请、做出多条审核或留下多条日志，分别按角色控制。
- **解决的问题**　统一身份和责任来源，传承人档案可独立存在，停用账号同时保留历史引用。

## `authorization_application` · 授权申请

- **含义与作用**　普通用户针对一件作品提出的用途、范围和日期请求。
- **主要属性**　`application_id`、`application_no`、`applicant_id`、`work_id`、`purpose`、`usage_scope`、`requested_start_on`、`requested_end_on`、`submitted_at`、`withdrawn_at`。
- **候选码与主码**　候选码 `application_id`、`application_no`，主码 `application_id`。
- **外码与联系**　`applicant_id` 引用 `system_user.user_id`，`work_id` 引用 `digital_work.work_id`。一次申请最多有一条最终审核和一条许可，两者在申请提交时均允许缺省。
- **解决的问题**　保存初始请求条款，支持反查用户、作品和审核结果。多个历史申请可属于同一用户和同一作品。

## `review_record` · 最终审核记录

- **含义与作用**　专家对一条申请作出的最终决定和审核意见。
- **主要属性**　`application_id`、`reviewer_id`、`decision`、`review_note`、`reviewed_at`。
- **候选码与主码**　候选码及主码均为 `application_id`。
- **外码与联系**　`application_id` 同时引用 `authorization_application.application_id`，使每条申请至多有一条最终审核。专家标识 `reviewer_id` 引用 `system_user.user_id`。物理生成列 `required_license_application_id` 在通过时延迟引用许可表的申请键。
- **解决的问题**　保留唯一的最终决定及责任人。申请有无最终审核和审核决定共同确定申请状态。

## `license_record` · 授权许可记录

- **含义与作用**　审核通过后发出的唯一许可，记录发证时间和批准期限。
- **主要属性**　`license_id`、`application_id`、`license_no`、`valid_from`、`valid_until`、`issued_at`。
- **候选码与主码**　候选码 `license_id`、`application_id`、`license_no`，主码 `license_id`。
- **外码与联系**　`application_id` 是非空唯一外码，引用 `authorization_application.application_id`。跨表校验通过申请查到审核决定，确认该决定为通过。按申请同时可取回获准使用范围。
- **解决的问题**　限制一件申请只发一次证，并可凭许可号反查申请、审核、作品来源与可用期间。

## `operation_log` · 系统操作日志

- **含义与作用**　记录关键业务操作的责任账号、时间和可选对象。
- **主要属性**　`log_id`、`actor_id`、`action`、`target_type`、`target_key`、`detail`、`occurred_at`。
- **候选码与主码**　候选码及主码均为 `log_id`。
- **外码与联系**　`actor_id` 引用 `system_user.user_id`，一个账号可有多条操作记录。无责任账号的系统事件允许空值。对象类型与对象键组合用于定位不同实体。
- **解决的问题**　将业务状态与操作历史对应，可查到谁发布、谁审核、何时发证。

## 为什么使用两张关联表

在项目表中写入多个传承人编号会形成列表字段，无法为列表中的每个值声明普通外码。若为每位传承人重复一行项目，则项目名称和地区随之重复，修改、插入和删除可能产生异常。传承人姓名与简介由传承人编号决定，项目中的职责由传承人编号与项目编号共同决定，因此使用 `project_inheritor` 保存关系与职责。

活动的时间和场馆由活动编号决定，一个活动却可关联多个项目，一个项目也可关联多场活动。将活动信息写进项目表会造成重复和更新异常，还会限制项目能登记的活动数。通过 `event_project` 记录单项联系，两边的实体均可独立修改和查询。

## 【对应《数据库系统概论》知识点】

数据库系统、数据库需求分析、数据模型、关系模型、E-R 模型、实体与联系、数据库概念结构设计、关系模式、主键和外键、实体完整性、参照完整性及用户定义完整性。章节以实际教材版本为准。
