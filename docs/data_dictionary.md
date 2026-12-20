# 数据字典

本字典描述版本 7 的 13 张核心表和 3 张扩展业务表。单行运行表 `archive_revision` 的 `id` 为固定值 1，`catalog` 和 `visibility` 保存检索和关系缓存的版本标记。字段类型采用 SQLite 的 `INTEGER` 和 `TEXT`。键标记 `PK` 为主码，`FK` 为外码，`UK` 为唯一性约束。多个字段标为 `PK` 时共同组成一个联合主码。

- 「无」表示无默认值，字段通常由写入方提供。「自动分配」用于独立整数主码，后续采用 SQLite 自增主码避免已提交编号被自动复用。历史记录和引用使用稳定的标识。
- 业务编号由对应前缀和六位数字组成，例如 `PRJ-000001`。编号唯一性约束在各自的表内。普通文本要求非空白时按去除首尾空白后检查。
- 日期使用 `YYYY-MM-DD`，UTC 时间戳使用 `YYYY-MM-DD HH:MM:SS`。SQLite 以文本保存规范表示，写入时校验实际日历值及行内先后顺序。物理表采用 `STRICT`，要求 SQLite 3.37 或更新版本。
- 主码列及必填字段要求非空。候选码的备用键用 `UNIQUE` 和 `NOT NULL` 实现。可空的唯一外码 `system_user.inheritor_id` 约束非空绑定值。
- 下表含跨表和流程规则。各规则由外码、触发器或服务事务实现的设计分工见末尾。

## `region` · 地区

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `region_id` | `INTEGER` | 否 | `PK` | 自动分配 | 地区内部标识 | 正整数，由 SQLite 分配。 |
| `region_code` | `TEXT` | 否 | `UK` | 无 | 模拟地区编号 | 形如 `RGN-000001`，表内唯一。 |
| `region_name` | `TEXT` | 否 | — | 无 | 地区显示名称 | 非空白。 |
| `region_level` | `TEXT` | 否 | — | 无 | 地区层级 | 枚举 `province`、`city`、`county`。 |
| `parent_id` | `INTEGER` | 是 | `FK` | `NULL` | 上一级地区标识 | 引用 `region.region_id`。仅省级地区可为空，市与区县必须分别引用省与市。 |

## `ich_project` · 非遗项目

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `project_id` | `INTEGER` | 否 | `PK` | 自动分配 | 非遗项目内部标识 | 正整数，由 SQLite 分配。 |
| `project_code` | `TEXT` | 否 | `UK` | 无 | 模拟项目编号 | 形如 `PRJ-000001`，表内唯一。 |
| `project_name` | `TEXT` | 否 | — | 无 | 项目名称 | 非空白。 |
| `region_id` | `INTEGER` | 否 | `FK` | 无 | 项目所属地区 | 引用 `region.region_id`。必有一个所属地区。 |
| `category` | `TEXT` | 否 | — | 无 | 项目类别 | 非空白，使用统一的模拟类别名称。 |
| `level` | `TEXT` | 否 | — | 无 | 非遗项目级别 | 枚举 `国家级`、`省级`、`市级`、`县级`。与地区的行政层级是两项独立事实。 |
| `description` | `TEXT` | 是 | — | `NULL` | 项目介绍 | 有值时为非空白文本。 |

## `inheritor` · 传承人

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `inheritor_id` | `INTEGER` | 否 | `PK` | 自动分配 | 传承人内部标识 | 正整数，由 SQLite 分配。 |
| `inheritor_code` | `TEXT` | 否 | `UK` | 无 | 模拟传承人编号 | 形如 `IHR-000001`，表内唯一。 |
| `full_name` | `TEXT` | 否 | — | 无 | 模拟姓名 | 非空白，允许重名。 |
| `biography` | `TEXT` | 是 | — | `NULL` | 传承经历简介 | 有值时为非空白文本。 |
| `organization` | `TEXT` | 是 | — | `NULL` | 所属机构 | 有值时为非空白文本。 |
| `inheritor_level` | `TEXT` | 否 | — | `'未定级'` | 个人传承等级 | 阶段四迁移加入。取 `未定级`、`国家级`、`省级`、`市级`、`县级`。 |

## `project_inheritor` · 项目与传承人关联

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `project_id` | `INTEGER` | 否 | `PK, FK` | 无 | 关联的项目 | 引用 `ich_project.project_id`。联合主码第 1 列。 |
| `inheritor_id` | `INTEGER` | 否 | `PK, FK` | 无 | 关联的传承人 | 引用 `inheritor.inheritor_id`。联合主码第 2 列。 |
| `participation_role` | `TEXT` | 否 | — | 无 | 传承人在该项目中的职责 | 非空白。 |

## `technique` · 传统技艺

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `technique_id` | `INTEGER` | 否 | `PK` | 自动分配 | 技艺内部标识 | 正整数，由 SQLite 分配。 |
| `technique_code` | `TEXT` | 否 | `UK` | 无 | 模拟技艺编号 | 形如 `TEC-000001`，表内唯一。 |
| `project_id` | `INTEGER` | 否 | `FK` | 无 | 技艺所属项目 | 引用 `ich_project.project_id`。必有一个所属项目。 |
| `technique_name` | `TEXT` | 否 | — | 无 | 技艺名称 | 非空白。 |
| `description` | `TEXT` | 是 | — | `NULL` | 工序或技艺简介 | 有值时为非空白文本。 |
| `materials` | `TEXT` | 是 | — | `NULL` | 技艺使用的材料 | 有值时为非空白文本。 |
| `process_steps` | `TEXT` | 是 | — | `NULL` | 制作步骤 | 有值时为非空白文本。 |

## `digital_work` · 非遗数字作品

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `work_id` | `INTEGER` | 否 | `PK` | 自动分配 | 作品内部标识 | 正整数，由 SQLite 分配。 |
| `work_code` | `TEXT` | 否 | `UK` | 无 | 模拟作品编号 | 形如 `WRK-000001`，表内唯一。 |
| `project_id` | `INTEGER` | 否 | `FK` | 无 | 作品所属项目 | 引用 `ich_project.project_id`。与 `creator_id` 共同构成关联表的联合外码第 1 列。 |
| `creator_id` | `INTEGER` | 否 | `FK` | 无 | 作品创作者 | 引用 `inheritor.inheritor_id`。与 `project_id` 共同构成关联表的联合外码第 2 列。 |
| `title` | `TEXT` | 否 | — | 无 | 作品标题 | 非空白。 |
| `media_type` | `TEXT` | 否 | — | 无 | 作品媒体类型 | 枚举 `image`、`audio`、`video`、`document`。 |
| `summary` | `TEXT` | 否 | — | 无 | 作品内容摘要 | 非空白。 |
| `storage_path` | `TEXT` | 否 | — | 无 | 受控媒体根目录下的相对路径 | 非空白，由服务校验路径与文件访问权限。 |
| `archive_status` | `TEXT` | 否 | — | `'draft'` | 作品归档状态 | 枚举 `draft`、`published`、`archived`。 |
| `uploaded_at` | `TEXT` | 否 | — | `CURRENT_TIMESTAMP` | 上传档案的 UTC 时刻 | 合法 UTC 时间。 |
| `created_on` | `TEXT` | 是 | — | `NULL` | 作品创作日期 | 合法日期 YYYY-MM-DD，且不晚于上传日期。 |

## `event` · 传承活动

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `event_id` | `INTEGER` | 否 | `PK` | 自动分配 | 活动内部标识 | 正整数，由 SQLite 分配。 |
| `event_code` | `TEXT` | 否 | `UK` | 无 | 模拟活动编号 | 形如 `EVT-000001`，表内唯一。 |
| `event_name` | `TEXT` | 否 | — | 无 | 活动名称 | 非空白。 |
| `event_type` | `TEXT` | 否 | — | 无 | 活动类别 | 枚举 `workshop`、`exhibition`、`performance`、`lecture`、`other`。 |
| `venue` | `TEXT` | 否 | — | 无 | 活动地点或场馆名称 | 非空白。 |
| `starts_at` | `TEXT` | 否 | — | 无 | 活动开始 UTC 时刻 | 合法 UTC 时间。 |
| `ends_at` | `TEXT` | 否 | — | 无 | 活动结束 UTC 时刻 | 合法 UTC 时间，且不早于 `starts_at`。 |
| `description` | `TEXT` | 是 | — | `NULL` | 活动介绍 | 有值时为非空白文本。 |

## `event_project` · 活动与非遗项目关联

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `event_id` | `INTEGER` | 否 | `PK, FK` | 无 | 参加关联的活动 | 引用 `event.event_id`。联合主码第 1 列。 |
| `project_id` | `INTEGER` | 否 | `PK, FK` | 无 | 活动所涉及的项目 | 引用 `ich_project.project_id`。联合主码第 2 列。 |

## `system_user` · 系统用户

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `user_id` | `INTEGER` | 否 | `PK` | 自动分配 | 系统账号内部标识 | 正整数，由 SQLite 分配。 |
| `username` | `TEXT` | 否 | `UK` | 无 | 登录名 | 2 至 32 个基本区汉字，或 3 至 32 个 ASCII 小写字母、数字或下划线。 |
| `password_hash` | `TEXT` | 否 | — | 无 | 密码哈希 | 非空白，存储应用生成的完整安全哈希串。 |
| `role` | `TEXT` | 否 | — | 无 | 角色 | 枚举 `admin`、`inheritor`、`expert`、`user`。 |
| `inheritor_id` | `INTEGER` | 是 | `FK, UK` | `NULL` | 账号绑定的传承人 | 引用 `inheritor.inheritor_id`。仅 `inheritor` 角色必填。其他角色为空。非空值唯一。 |
| `is_active` | `INTEGER` | 否 | — | `1` | 账号启用状态 | 枚举 `0`（停用）、`1`（启用）。 |
| `created_at` | `TEXT` | 否 | — | `CURRENT_TIMESTAMP` | 账号建立 UTC 时刻 | 合法 UTC 时间。 |

## `authorization_application` · 作品授权申请

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `application_id` | `INTEGER` | 否 | `PK` | 自动分配 | 申请内部标识 | 正整数，由 SQLite 分配。 |
| `application_no` | `TEXT` | 否 | `UK` | 无 | 模拟申请编号 | 形如 `APP-000001`，表内唯一。 |
| `applicant_id` | `INTEGER` | 否 | `FK` | 无 | 提交申请的账号 | 引用 `system_user.user_id`。提交时须为启用的 `user`。 |
| `work_id` | `INTEGER` | 否 | `FK` | 无 | 申请所针对的作品 | 引用 `digital_work.work_id`。提交时作品须为 `published`。 |
| `purpose` | `TEXT` | 否 | — | 无 | 用途说明 | 非空白。 |
| `usage_scope` | `TEXT` | 否 | — | 无 | 使用范围与限制 | 非空白，许可引用此范围。 |
| `requested_start_on` | `TEXT` | 否 | — | 无 | 请求使用起始日期 | 合法日期，含起始日，不早于提交申请的 UTC 日期。 |
| `requested_end_on` | `TEXT` | 否 | — | 无 | 请求使用结束日期 | 合法日期，含结束日，且不早于 `requested_start_on`。 |
| `submitted_at` | `TEXT` | 否 | — | `CURRENT_TIMESTAMP` | 提交申请的 UTC 时刻 | 合法 UTC 时间。 |
| `withdrawn_at` | `TEXT` | 是 | — | `NULL` | 撤回申请的 UTC 时刻 | 仅待审时允许首次写入且不早于提交时间。非空后进入终态 `withdrawn`。 |

## `review_record` · 最终审核记录

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `application_id` | `INTEGER` | 否 | `PK, FK` | 无 | 被最终审核的申请标识 | 引用 `authorization_application.application_id`。同时为主码和外码，每个申请至多一条记录。 |
| `reviewer_id` | `INTEGER` | 否 | `FK` | 无 | 作出最终决定的专家账号 | 引用 `system_user.user_id`。审核时须为启用的 `expert`。 |
| `decision` | `TEXT` | 否 | — | 无 | 最终审核决定 | 枚举 `approved`、`rejected`。 |
| `review_note` | `TEXT` | 否 | — | 无 | 审核意见或驳回原因 | 非空白，记录决定依据。 |
| `reviewed_at` | `TEXT` | 否 | — | `CURRENT_TIMESTAMP` | 最终审核 UTC 时刻 | 合法 UTC 时间，且不早于申请提交时刻。 |
| `required_license_application_id` | `INTEGER` | 是 | `FK` | 生成列 | 通过决定所要求的许可申请编号 | 虚拟生成列。通过时等于 `application_id`，驳回时为 `NULL`。延迟外码引用 `license_record.application_id`，事务提交时检查。 |

## `license_record` · 授权许可记录

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `license_id` | `INTEGER` | 否 | `PK` | 自动分配 | 许可内部标识 | 正整数，由 SQLite 分配。 |
| `application_id` | `INTEGER` | 否 | `FK, UK` | 无 | 获准的申请标识 | 引用 `authorization_application.application_id`。每申请至多一条许可，且须存在通过审核。 |
| `license_no` | `TEXT` | 否 | `UK` | 无 | 模拟许可编号 | 形如 `LIC-000001`，表内唯一。 |
| `valid_from` | `TEXT` | 否 | — | 无 | 许可生效日期 | 含当日，须在申请期间内且不早于发证 UTC 日期。 |
| `valid_until` | `TEXT` | 否 | — | 无 | 许可到期日期 | 含当日，须在申请期间内且不早于 `valid_from`。 |
| `issued_at` | `TEXT` | 否 | — | `CURRENT_TIMESTAMP` | 发证 UTC 时刻 | 合法 UTC 时间，且不早于审核时刻。 |

## `operation_log` · 系统操作日志

| 字段 | 类型 | 可空 | 键 | 默认值 | 业务含义 | 约束说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `log_id` | `INTEGER` | 否 | `PK` | 自动分配 | 操作日志内部标识 | 正整数，由 SQLite 分配。 |
| `actor_id` | `INTEGER` | 是 | `FK` | `NULL` | 承担责任的账号 | 引用 `system_user.user_id`。无责任人员的系统事件可为空。自动发证记录审核专家。 |
| `action` | `TEXT` | 否 | — | 无 | 操作代码 | 非空白，由服务分配，如 `work.publish` 或 `license.issue`。 |
| `target_type` | `TEXT` | 是 | — | `NULL` | 操作对象类型 | 与 `target_key` 同为空或同非空。非空时取本模型其他 12 个实体之一的表名。 |
| `target_key` | `TEXT` | 是 | — | `NULL` | 操作对象主码的文本形式 | 与 `target_type` 同为空或同非空。单列主码用十进制文本，联合主码按主码列顺序用冒号连接。 |
| `detail` | `TEXT` | 是 | — | `NULL` | 日志摘要 | 只写必要的操作信息，省略凭据、敏感资料与受保护存储路径。 |
| `occurred_at` | `TEXT` | 否 | — | `CURRENT_TIMESTAMP` | 操作发生 UTC 时刻 | 合法 UTC 时间。 |

## 跨表约束与生命周期

| 规则 | 设计分工 |
| --- | --- |
| 外码与删除 | 每个连接启用 `PRAGMA foreign_keys = ON`。普通外码使用 `ON UPDATE RESTRICT`，一般用 `ON DELETE RESTRICT`。两张关联表到各自主体的外码使用 `ON DELETE CASCADE`，经作品引用的项目与传承人组合仍受保护。审核的延迟外码使用 `NO ACTION`，在提交时检查。 |
| 地区层级 | 行内检查是否允许父项。外码校验父项存在，跨行检查保证市的父项为省、区县的父项为市。地区层级创建后固定，按层级向上引用可排除循环。 |
| 作品创作关系 | 联合外码 `digital_work(project_id, creator_id)` 引用 `project_inheritor(project_id, inheritor_id)`。系统同时检查操作者为对应传承人。作品从草稿发布，之后可归档。发布后的来源、文件和创作者保持稳定。 |
| 申请、角色和时间 | 触发器核验申请人角色、启用状态和作品发布状态。已提交的申请保留原条款，待审申请可以撤回。有效申请状态为 `pending`、`approved`、`rejected`、`withdrawn`，由审核与撤回事实计算。服务负责验证执行人是否有权撤回。 |
| 最终审核与发证 | 审核的主码及许可的申请唯一外码分别防止重复。许可写入前校验审核通过、期限和发证时刻。通过审核、许可和触发器日志在同一事务提交。审核生成列的延迟外码可以拒绝孤立的通过决定。最终审核、许可和日志由触发器保护。 |
| 许可状态 | 从查询当日的 UTC 日期和闭区间 `[valid_from, valid_until]` 推导。状态为 `not_yet_valid`、`active`、`expired`。不需要定时更新字段。 |
| 责任人与审计对象 | 责任账号由外码保护。审计对象可跨多种实体，因此对象类型与主码文本作为历史定位信息。服务检查二者配对及格式，日志不依赖这些对象永久存在。 |

## 【对应《数据库系统概论》知识点】

数据库系统、数据库需求分析、数据模型、关系模型、E-R 模型、实体与联系、数据库概念结构设计、关系模式、主键和外键、实体完整性、参照完整性及用户定义完整性。章节以实际教材版本为准。

## 版本 6 扩展字段

全部扩展表均为 STRICT。下表各字段必填；三个整数主码由 SQLite 分配，两个登记时间字段默认 CURRENT_TIMESTAMP（UTC）。版本、大小和计数为 INTEGER，其他非键字段为 TEXT。

| 关系 | 字段 | 值域与用途 |
| --- | --- | --- |
| import_batch | batch_id（PK），source_file，format | 一次尝试、来源文件或 CSV 包目录名、csv/json |
| import_batch | imported_at，status，inserted_rows，quality_result | 处理时间、accepted/rejected、实际写入交换行数、由装载器序列化的 JSON 结果；拒收时计数为零 |
| project_source | source_id（PK），project_id（FK），batch_id（FK） | 来源行、归属项目、导入批次；限制删除被引用的父行 |
| project_source | provider，external_id，source_type，collected_on | 提供方与外部编号组合唯一；类型 simulation/institution/publication；采集日 YYYY-MM-DD |
| work_asset | asset_id（PK），work_id，media_type，version | 作品和媒体类型组成复合外键；正整数版本在同一作品内唯一 |
| work_asset | relative_path，byte_size，sha256，registered_at | 受控相对路径、1 至 16,777,216 字节、64 位小写十六进制摘要、首次登记时间 |

来源按项目及批次建索引，媒体按摘要建索引，作品与类型的唯一索引支持复合外键。文件内容保存在受控目录；库中保留每一版本的元数据。

## 版本 7 运行元数据

`archive_revision` 仅保存一行，`id` 为值 1 的整数主键，`catalog` 和 `visibility` 为文本快照标识。前者追踪目录及关系变化，后者追踪专家所见范围随申请与审核发生的变化。相关触发器与业务写入同事务执行。
