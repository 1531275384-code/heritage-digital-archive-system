# Flask 网页整合与接口

## 运行

安装仓库依赖后，从仓库根目录执行以下命令。使用新的 SQLite 文件可以独立复现。示例文件和账号均为课程模拟数据。

```powershell
python scripts/seed_data.py --db instance/integration.db --size small
$env:HERITAGE_DATABASE = 'instance/integration.db'
$env:HERITAGE_MEDIA_ROOT = (Resolve-Path 'data/samples/media').Path
python app.py
```

访问 [本地登录](http://127.0.0.1:5000/login)，使用生成命令给出的本地账号文件。已有库可先运行 `python scripts/init_db.py --db <原库路径>` 检查版本。页面手机版沿用原导航和内容断点。

| 页面 | 入口与操作 |
| --- | --- |
| 智能检索 | 登录后打开 `/ui/search`，输入名称、技艺、创作者或编号，选择地区、类别、媒体类型及排序。命中卡片可打开作品详情。 |
| 资源详情 | `/ui/works/<work_id>` 显示所属项目、创作者、同项目技艺、来源、文件版本及关联作品。普通用户可从已发布作品打开授权申请表单。 |
| 关联分析 | 从作品或项目详情进入 `/ui/relations/<kind>/<key>`，选择最大跳数。分层图显示前 12 个可见结果与最短路径，文字路径逐边给出关系方向。 |
| 授权证据链 | 在授权申请或许可详情点击“查看完整证据链”。时间线显示实际办结事件，右侧显示关系、许可期间、文件与日志核验。 |
| 数据管理 | 管理员打开 `/ui/data` 上传交换文件、检查每批写入及全库质量概览，审阅导入草稿并发布。 |

## REST API

响应沿用现有 JSON 结构。列表使用 `items`、`total`、`page`、`per_page`，错误通过 `error` 说明。写请求须带 `X-CSRF-Token`，同源页面通过 csrf-token 元数据获取。程序客户端可读 `GET /api/session` 并保留会话 Cookie，点击提交时网页调用同一套 API。

| 方法和路径 | 请求参数及返回 | 权限 |
| --- | --- | --- |
| GET `/api/search` | `q` 至多 100 字，`method=literal|single|weighted`，`region_id`、`category`、`media_type` 可组合。先取 `limit`（1–100，默认 10）条结果，可按 `sort=relevance|title` 排序，再分页。返回 `method`、`index_version`、作品、相关分和字段贡献。 `total` 为 Top-K 窗内条数。`per_page` 缺省为 `limit`。 | 公开及登录角色可见范围 |
| GET `/api/relations/<kind>/<key>` | `kind` 为 work、project、inheritor、technique、event、region；`key` 为正整数内部键。接受 `depth`（1–4）和 `limit`（1–100），返回起点、最短路径和推荐作品。 | 隐藏节点及路径均按原角色过滤 |
| GET `/api/works/<id>/context` | 作品、所属项目及分页的 `techniques` 与 `assets`。文件版本包含版本号、类别、字节数、摘要和登记时间。 | 登录且作品及所属项目可见 |
| GET `/api/projects/<id>/sources` | 分页返回来源类型、提供方、外部编号和采集日期。 | 登录且项目可见 |
| GET `/api/authorizations/<id>/evidence` | `version` 可选。返回 `nodes`、`edges` 和 `checks`。当前许可和登记文件版本分别列出，签发时版本未记录则显示未绑定。 | 登录且申请可见 |
| GET `/api/data/batches` | 分页批次及解析后的 `quality_result`，并返回 `totals`、按状态的 `counts` 和 `quality`。质量指标覆盖外键违规、项目未登记来源、作品未登记文件。 | 管理员 |
| POST `/api/data/import` | `multipart/form-data`，字段 `format=json|csv`，重复文件字段 `files`，请求上限 64 KiB。201 成功返回批号、行数与本批草稿，422 拒收返回批号、错误位置、原因及零写入行数。 | 管理员及 CSRF |
| POST `/api/works/<id>/assets` | JSON 含 `path`（受控媒体根下相对路径）和正整数 `version`。201 返回档案号、版本、字节数及摘要。此接口登记服务器已有文件。 | 管理员及 CSRF |
| POST `/api/works/<id>/assets/<version>/verify` | 在受控媒体根复算已登记文件，返回 `status` 与不含真实路径的依据。 | 管理员及 CSRF |

错误码包括 400 参数、文件选择和 CSRF 校验错误，401 需要登录，403 角色不足，404 对象缺失或不可见，409 数据约束冲突，413 超过请求体上限，415 上传类型错误，422 批内内容被拒收。已有授权申请、撤回、审核、作品状态等接口继续沿用 [后端接口说明](backend.md)。

## 目录交换

CSV 选择 `regions.csv`、`projects.csv`、`techniques.csv`、`sources.csv` 四份文件，格式遵循[数据使用说明](../data/README.md)。JSON 可上传原目录 v1，也可上传 [网页 v2 示例](../data/samples/json/catalog-web-v2.json)。v2 在 `regions`、带嵌套技艺和来源的 `projects` 之外增加 `memberships` 和 `works` 数组。前者用项目编号和已有传承人编号登记参与关系，后者引用同一组合写入草稿。外键校验失败时，保存点回滚整个批次，仅保留批次拒收及审计。存储标识由系统生成，上传文件名只用于批次识别。成功后管理员可从导入结果打开草稿并发布，后续检索按变化后的可见快照更新索引。[网页 v2 JSON Schema](../data/schemas/catalog-web-v2.schema.json)

## 可复验测试

```powershell
python -m unittest discover -s tests -p test_web_integration.py -v
python -m unittest discover -s tests -v
```

浏览器验证使用 Node.js、Playwright 和本机 Chromium 或 Edge。`HERITAGE_TEST_PYTHON` 可指定已安装项目依赖的解释器，`HERITAGE_TEST_BROWSER` 可指定浏览器可执行文件。确保 Node 能解析 `playwright` 模块后执行 `node scripts/verify_web_workflows.cjs docs/report_assets/stage4`。脚本在本机随机端口启动独立 Flask 服务，使用一次性数据库及演示账号，按三组场景断言网页数据并保存真实截图。
