# 最终数据库设计摘要

## 结构与关系

版本 7 包含 13 张核心表、3 张扩展表及运行元数据 archive_revision。共有 6 个视图、23 个显式索引和 53 个触发器。完整业务字段及类型见[数据字典](data_dictionary.md)，16 个业务实体见[E-R 图](report_assets/erd_v6.svg)。[运行元数据与索引取舍](cpu_deployment.md)

| 表 | 主码 | 主要关系和约束 |
| --- | --- | --- |
| `region` | `region_id` | 业务编号唯一，父级自引用限制地区层级 |
| `ich_project` | `project_id` | 地区外键，项目编号唯一，类别与级别可查询 |
| `inheritor` | `inheritor_id` | 档案编号唯一，可保存机构、等级与简介 |
| `project_inheritor` | `(project_id, inheritor_id)` | 项目、传承人双外键，记录参与角色 |
| `technique` | `technique_id` | 所属项目外键，编号唯一，可保存材料和步骤 |
| `digital_work` | `work_id` | 项目及创作者外键，其组合同时引用项目参与关系，归档状态控制生命周期 |
| `event` | `event_id` | 活动编号唯一，类型与起止时间受约束 |
| `event_project` | `(event_id, project_id)` | 用双外键关联活动及项目 |
| `system_user` | `user_id` | 登录名唯一，传承人档案外键可空且唯一，保存口令哈希 |
| `authorization_application` | `application_id` | 关联普通用户和已发布作品，保留原始条款 |
| `review_record` | `application_id` | 共享申请主键，审核者为专家，生成列延迟引用许可 |
| `license_record` | `license_id` | 申请 ID 与许可编号分别唯一，有效期受申请和发证时间约束 |
| `operation_log` | `log_id` | 账号外键可空，按事件保留责任人、时间和目标 |
| `import_batch` | `batch_id` | 一次导入一次登记，拒收时写入数为零，质量结果保留诊断 |
| `project_source` | `source_id` | 关联项目和批次，提供方与外部编号联合唯一 |
| `work_asset` | `asset_id` | 作品与版本联合唯一，作品与媒体类型复合外键约束文件归属 |

## 关键设计决定

- 双关联表避免在项目表存入多值字段，作品的联合外键进一步保证作者在所属项目内有参与记录。
- 状态由审核与撤回事实派生。审批通过必须在同一事务内有许可，失败时审核、许可及日志一起撤销。
- Web 业务日志与 SQLite 触发器审计可以按来源区分。公开作品接口展示元数据并省略内部存储标识。
- 类别、级别、作品项目和专用待审队列的索引使用情况由实际查询计划验证。计划与限制见[数据库测试报告](test_report.md)。

## 结构复核

```powershell
.\.venv\Scripts\python.exe scripts/init_db.py --db instance/heritage-experiments.db
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_database.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_views.py -v
```

完整关系模式、候选码及基本事实列的函数依赖见[课程设计报告第四章](course_design_report.md)与[范式分析](normalization_analysis.md)。
