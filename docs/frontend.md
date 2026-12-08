# 阶段五 · 前端页面与交互

## 本机运行

在项目目录激活虚拟环境后执行以下命令。已初始化的 SQLite 库会自动应用增量迁移。

```powershell
python scripts/init_db.py
python app.py
```

打开本机 Flask 的 `/login` 页面。演示账号和口令从本机账号文件中读取，新库可用 `python scripts/seed_data.py` 初始化教学记录。[演示账号说明](demo_accounts.example.md)

## 页面和权限

| 页面 | 路径 | 数据和操作 |
| --- | --- | --- |
| 登录 | `/login` | Flask 校验口令和 Session，登录错误在原页显示。 |
| 档案总览 | `/` | 六个指标与四幅图表来自 `/api/reports/dashboard`。 |
| 非遗项目 | `/ui/projects` | 名称、地区、类别、级别筛选及分页。管理员可新增、编辑、确认删除。 |
| 项目详情 | `/ui/projects/<id>` | 查询项目属性、传承人和关联档案统计。 |
| 传承人 | `/ui/inheritors` | 按姓名、机构和等级检索并查看参与项目。管理员可维护档案。 |
| 传统技艺 | `/ui/techniques` | 按名称、材料或所属项目查询，查看工艺说明和步骤。管理员可维护档案。 |
| 数字作品 | `/ui/works` | 展示作品元数据、创作日期、状态和本地占位图，详情跳转授权记录。传承人可维护本人的草稿，管理员可发布和归档。 |
| 传承活动 | `/ui/events` | 查询场地、类型和时间，管理员可新增、编辑及选择多个关联项目。 |
| 授权申请 | `/ui/applications` | 普通用户可选择已发布作品提交申请，并查看本人的审核结果。其余角色按服务权限读取申请。 |
| 专家审核 | `/ui/reviews` | 专家处理待审核申请、查看本人经办历史，审核提交至现有 Flask 事务接口。 |
| 授权记录 | `/ui/licenses` | 依据角色查询许可，支持编号、作品、申请人和有效状态过滤。详情展示申请、审核与发证时间线。 |
| 数据统计 | `/ui/statistics` | 管理员查看汇总、通过率及指定年度活动数量阈值。 |
| 个人账户 | `/ui/account` | 当前账号、角色、创建时间、关联传承人编号和退出操作。 |

## 显示口径

- 总览对管理员统计所有作品，对其他角色统计已发布作品。待审核与授权指标应用对应角色的业务可见范围。已授权作品按拥有许可的作品 ID 去重，许可页面逐张显示许可。
- 通过率以已通过与已驳回的最终审核总数为分母。地区柱状图使用直接归属项目数，年度活动按 UTC 开始年份分组。
- 迁移新增传承人机构、技艺材料和步骤、作品创作日期四个可空字段。已有记录缺值时显示「未登记」，全新生成的模拟库包含这些字段。活动和申请采用 UTC 时间，申请时刻由服务器登记。
- 登录页、总览页和作品封面占位共用 `static/images/archive-craft.jpg`。课程作品保留数据库中的元数据，封面为本地插图。

### 本地视觉资产

使用内置 ImageGen 生成插图，再编码为项目内的 JPEG。生成提示词如下。

> Use case: product-mockup. Asset: standalone photographic illustration for a formal Chinese intangible cultural heritage archive dashboard. The right two thirds show an elegant deep cinnabar red peony papercut worked into a traditional octagonal lattice, a small dark celadon inkstone, and carefully arranged bamboo weaving and traditional textile swatches on warm off-white xuan paper. Diagonal editorial composition, museum conservation photography, high fidelity tactile paper fibers, refined and restrained, warm diffuse daylight, shallow gentle shadows. The main subject cluster sits center-right with spare warm paper around it so it can be cropped into both a wide banner and a tall login picture. Quiet muted ink, sage and warm ivory palette with beautiful red cutpaper accents. Landscape, photorealistic. No text, no logos, no seals with letters, no people, no interface or frame.

## 【对应《数据库系统概论》知识点】

- **数据库应用程序开发与访问接口**　Jinja 输出页面，JavaScript 调用 Flask JSON 接口，Python 服务通过 `sqlite3` 访问数据库。
- **SQL 查询结果展示**　多表连接、分页和聚合形成列表和图表。Canvas 图表旁提供文字数据。
- **视图**　申请、审核和许可由授权视图汇总，地区统计视图提供项目计数。
- **数据库安全性**　Flask 校验会话、角色、资源归属及 CSRF，服务使用参数化 SQL。
- **数据库与应用程序分层**　模板和脚本处理交互，路由处理 HTTP，服务处理查询和事务，SQLite 维护外键与授权完整性。章节以实际教材版本为准。
