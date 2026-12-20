# 系统总体设计

归集、发现、关联浏览和授权复核共用稳定业务编号。SQLite 记录档案与用权事实，搜索索引及邻接表由当前可见数据重建。

![四维技术框架](report_assets/application/framework.png)

[可编辑四维框架图](report_assets/application/framework.svg)

| 层次 | 责任与实现 |
| --- | --- |
| 展示 | Jinja2、HTML、CSS 与原生 JavaScript 展示目录、搜索结果、关系和办理时间线 |
| 接口 | Flask 蓝图绑定查询参数并校验身份，返回分页数据、业务状态和错误 |
| 业务 | 档案、授权、数据治理及统计服务执行可见性控制和事务 |
| 算法 | 字符 TF-IDF、有限深度 BFS、授权事实及文件核验 |
| 持久化 | SQLite v7 保存 16 张业务表及运行版本表，CSV/JSON 用于交换，原始媒体由受控文件系统保存 |
| 运行 | Waitress 单进程线程池，SQLite WAL、版本化索引缓存和流式文件读取 |

![六层架构](report_assets/stage5/architecture.png)

发布作品或更新关联资料时，变更与目录版本标记在同一写事务提交。后续读取按权限范围获取派生结构；缓存失效时使用当前快照刷新。授权复核按申请读取办理事实，在释放读快照后复核指定文件。

[需求规格](requirements.md) · [业务场景](application_scenarios.md) · [正式报告](course_design_report.md) · [实测依据](experiment_report.md)
