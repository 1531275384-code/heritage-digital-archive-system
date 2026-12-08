# Flask 后端运行与接口

## 本机运行

在 Windows PowerShell 中进入项目根目录并激活虚拟环境。

```powershell
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/init_db.py
python app.py
```

打开 `http://127.0.0.1:5000/login`，用 [模拟账号说明](demo_accounts.example.md) 中的账号登录。首次使用空数据库时，先运行 `python scripts/seed_data.py`。已有演示记录可直接使用，初始化会增量升级数据结构。旧传承人档案的等级为「未定级」，管理员可以在个人档案中补录。作品录入提供元数据接口，`storage_path` 是课程档案定位符，本阶段没有媒体上传或下载接口。

默认数据库为 `instance/heritage.db`。`HERITAGE_DATABASE` 可指定独立数据文件。测试使用 `create_app({"TESTING": True, "DATABASE": path})`。普通 HTTP 仅用于本机演示，监听地址固定为回环地址。需要 HTTPS 环境时，可设置 `HERITAGE_HTTPS=1` 使会话 Cookie 仅随 HTTPS 发送。会话签名密钥从 `HERITAGE_SECRET_KEY` 或本机忽略文件 `instance/.env.flask-secret` 读取。

## 会话和权限

Jinja 登录页使用隐藏的 CSRF 字段。JSON 客户端先调用 `GET /api/session`，保存会话 Cookie 和返回的 `csrf_token`。对所有写请求发送 `X-CSRF-Token`。用 `POST /api/login` 提交 JSON 对象，字段是 `username` 与 `password`。登录后返回新令牌，同一客户端后续须使用新值。退出使用 `POST /api/logout`。认证失败返回 401，角色无权返回 403，其他用户的私有记录返回 404，外键或业务状态冲突返回 409。

| 角色 | 写入权限 | 授权可见范围 |
| --- | --- | --- |
| 管理员 | 项目、传承人、技艺、作品、活动、账号。发布及归档作品。 | 所有申请、许可、统计和审计日志。 |
| 传承人 | 新建本人作品并维护本人草稿。查看关联项目。 | 本人作品收到的申请及对应许可。 |
| 专家 | 审核待审申请。 | 待审及本人经办的记录。 |
| 普通用户 | 提交对已发布作品的申请，撤回自己的待审申请。 | 自己的申请和许可。 |

账号管理支持创建、查询、停用、启用和重设口令。角色和档案绑定在建号时确定。每次请求重新查询账号状态，停用或变更口令后旧会话失效。未登录访客可读公开项目、传承人档案、技艺、活动及已发布作品。

## API

下表业务路径均以 `/api` 开头。列表默认每页 20 条，支持 `page`、`per_page`，单页上限 100。JSON 更新使用 `PATCH`，可省略保持原值的字段。删除成功返回 204。

| 路径 | 方法 | 参数或用途 |
| --- | --- | --- |
| `/users`, `/users/{id}` | GET、POST、PATCH | 新建使用 `username`、`password`、`role` 和传承人角色所需的 `inheritor_id`。更新使用 `is_active` 或 `password`。 |
| `/projects`, `/projects/{id}` | GET、POST、PATCH、DELETE | 筛选用 `q`、`region_id`、`category`、`level`。写入字段为 `project_name`、`region_id`、`category`、`level` 和可选 `description`。 |
| `/projects/{id}/inheritors` | PUT | 传入 `inheritors` 数组，每项包含 `inheritor_id` 和 `participation_role`。作品仍引用的配对受外键保护。 |
| `/inheritors`, `/inheritors/{id}` | GET、POST、PATCH、DELETE | 按 `level` 筛选。写入字段为 `full_name`、`biography` 和 `inheritor_level`。详情含所属项目。 |
| `/techniques`, `/techniques/{id}` | GET、POST、PATCH、DELETE | 用 `project_id` 筛选。写入字段为 `project_id`、`technique_name` 和可选 `description`。 |
| `/works`, `/works/{id}` | GET、POST、PATCH、DELETE | 支持 `project_id`、`creator_id` 和 `archive_status` 筛选。写入 `title`、`media_type`、`summary`、`project_id`、`creator_id` 和可选 `storage_path`。传承人可省略创作者编号。 |
| `/works/{id}/status` | PATCH | 管理员设置 `archive_status` 为 `published` 或 `archived`。 |
| `/events`, `/events/{id}` | GET、POST、PATCH | 按 `from`、`to`、`event_type` 和 `project_id` 筛选。写入 `event_name`、`event_type`、`venue`、`starts_at`、`ends_at`、可选 `description`、`project_ids`。传入项目数组代表替换关联。 |
| `/authorizations`, `/authorizations/{id}` | GET、POST | 列表支持 `status` 和 `work_id`。申请需 `work_id`、`purpose`、`usage_scope`、`requested_start_on` 和 `requested_end_on`。 |
| `/authorizations/pending` | GET | 专家读取待审队列。 |
| `/authorizations/{id}/review` | POST | 专家提交 `decision` 和 `review_note`。通过时可选 `valid_from`、`valid_until`。 |
| `/authorizations/{id}/withdraw` | POST | 普通用户撤回自己的待审申请。 |
| `/authorizations/{id}/history`, `/authorizations/licenses/{license_no}` | GET | 按可见范围查询授权历史或按号查许可。 |
| `/reports/summary`, `/reports/logs` | GET | 管理员查看汇总或审计。统计可传 `min_events`，日志可用 `source` 或 `actor_id` 筛选。 |

日期输入使用 `YYYY-MM-DD`。活动时间用 `YYYY-MM-DD HH:MM:SS`（UTC）。活动范围筛选会包含与请求日期相交的跨日活动。申请日期起点不得早于 UTC 当日。许可通过率按 `通过 ÷ (通过 + 驳回)` × 100 计算，零分母返回 `null`。

## 授权事务和教材对应

服务用 `BEGIN IMMEDIATE` 先取得 SQLite 写锁，再校验专家角色及申请状态。审批写入 `review_record` 后，`v_application_status` 就显示最终状态，`authorization_application` 保留原始条款。通过时，同一事务写入 `license_record`。如果许可写入或延迟外键在提交时失败，审核、许可和本次触发器日志一起回滚。驳回产生审核及状态日志。业务层的登录、档案等日志带 `web.` 前缀，申请、审核、撤回、发证的日志由 SQLite 触发器写入。管理员日志接口标记 `web`、`sqlite_trigger` 和其他来源。

| 知识点 | 后端中的实际用法 |
| --- | --- |
| 数据库应用程序开发、数据库编程 | Flask 工厂注册 Blueprint，请求上下文分配和关闭 SQLite 连接，路由与 SQL 服务分离。 |
| SQL 数据查询与更新 | 报表、检索和 CRUD 使用 SELECT、INSERT、UPDATE、DELETE。通过占位符绑定请求参数。 |
| 多表连接、嵌套查询、视图 | 查询项目传承人、作品创作者、活动项目及授权历史。用 EXISTS 限定传承人的可见项目。 |
| 事务、ACID、参照完整性 | 审核与发证原子提交，活动项目替换失败时保留旧关联，所有请求连接启用外键约束。 |
| 数据库安全性 | Werkzeug 验证哈希、Flask 会话、CSRF、角色与对象范围检查，日志省略口令。 |
| 聚合、SQL 分组 | 统计使用 GROUP BY、HAVING、ORDER BY、聚合函数及同一数据库读快照。 |

运行测试用 `python -m unittest discover -s tests -v`。测试在独立临时 SQLite 文件中执行。

【对应《数据库系统概论》知识点】数据库应用程序开发、数据库编程、SQL 数据查询与更新、多表连接、嵌套查询、视图、事务、ACID、数据库安全性、参照完整性。章节以实际教材为准。
