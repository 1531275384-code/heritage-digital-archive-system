# 非遗检索、关系路径与授权证据

需先完成数据库初始化或升级到版本 7。启动 Flask 后使用以下只读 API。响应格式为 JSON。搜索和关联接口沿用公开作品目录及登录角色范围，证据接口要求登录并检查申请归属。

| 接口 | 用法与返回 |
| --- | --- |
| `GET /api/search` | 传入 `q` 和 `method=literal`、`single` 或 `weighted`。支持 `region_id`、`category`、`media_type` 与 `limit`（1–100，默认 10）。完整 `WRK-xxxxxx` 或 `PRJ-xxxxxx` 使用编号精确查作品；后者返回所属项目的可见作品。 |
| `GET /api/relations/work/1?depth=2&limit=25` | 类型可取 `project`、`inheritor`、`technique`、`work`、`event`、`region`。以内部主键为起点，深度范围 1–4，节点数上限 100。每步含起止节点、关系类型和 `reverse`，表示是否沿关系的反向导航。返回节点中的作品按跳数与稳定遍历顺序提供为推荐。 |
| `GET /api/authorizations/1/evidence` | 登录后访问可见申请，返回证据节点、关系与分项核验。可传 `version` 核查指定登记版本，省略时取该作品唯一编号最大的登记版本。 |

例如以 PowerShell 运行：

```powershell
$archiveQuery = [Uri]::EscapeDataString('云箔编结')
Invoke-RestMethod "http://127.0.0.1:5000/api/search?q=$archiveQuery&method=weighted&limit=5"
Invoke-RestMethod 'http://127.0.0.1:5000/api/relations/work/1?depth=2'
```

## 索引和校准

三个方法以数字作品为命中单位。SQL 基线沿用标题与编号的 `instr` 查询。单字段方法仅把作品标题映射为 TF-IDF。加权法使用名称、技艺、摘要和关联信息四组向量，返回加权分数与各字段贡献。筛选条件与权限对三种方法一致。索引和词频以权限范围为基础，筛选地区、类别或类型时沿用该范围的词频。

可设置 `HERITAGE_SEARCH_WEIGHTS=0.35,0.20,0.20,0.25`，按名称、技艺、摘要、关联信息排列。服务接受有限非负权重并将其归一化。可在应用工厂通过 `ARCHIVE_SEARCH_WEIGHTS` 显式传入权重。每个进程最多缓存四份稀疏索引，SQLite 运行版本和身份范围共同决定命中。热请求仅读取版本键、所需筛选候选和 Top-K 结果。变化后构建或加载匹配版本，同范围旧条目随之替换。公开索引可预构建落盘。[部署及缓存管理](cpu_deployment.md)

```powershell
python -X utf8 scripts/calibrate_search.py
python -m unittest discover -s tests -v
```

[校准查询](../data/evaluation/search_calibration.json)含六条围绕教学样本确定目标作品的人工判断。[校准结果](../data/evaluation/search_calibration_results.json)按 MRR@5 选权，正式检索质量与各方法耗时将在阶段 6 评估。

## 文件与许可证据

使用阶段 2 的媒体工具登记版本，并将 `HERITAGE_MEDIA_ROOT` 指向同一个受控目录。未设置时，Flask 使用实例目录下的 `media/`。证据响应只含资产编号、版本、大小及摘要等核验信息，文件路径保留在本机。已登记文件返回 `matched`、`mismatch`、`missing` 或 `unreadable`，没有对应登记时返回 `unregistered`。证据链以当前数据库记录和实际文件为依据，许可有效期按 UTC 日期和闭区间计算。

当前许可通过申请关联作品，文件版本独立登记。因此有许可时文件绑定状态为 `unbound`，无许可时为 `not_applicable`。文件一致仅说明本次核验的字节与登记指纹相符。申请、专家审核、发证及日志沿用原事务。

[报告第五章](upgrade_report.md#algorithm-design) · [流程图源](report_assets/algorithm_flow.dot)
