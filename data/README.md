# 公开课程数据

本目录中的地区、项目、技艺、来源编号和媒体均为本项目自制的教学模拟样本，可随本项目复制、修改、展示和再分发。人物实录、真实馆藏和真实授权文件均未用于制作样本。媒体用于测试文件类型、版本、长度和指纹；模拟作品编号用于演练绑定关系。

| 目录或文件 | 用途 |
| --- | --- |
| [samples/json/catalog.json](samples/json/catalog.json) | 一个自编项目、一个地区、一项技艺和一条来源；单个 JSON 对象含地区数组及项目子数组。 |
| [samples/csv](samples/csv) | 对同一批数据执行实际导出的四份关系文件。文本 UTF-8，表头固定，空单元格表示允许为空的字段。 |
| [schemas/catalog-v1.schema.json](schemas/catalog-v1.schema.json) | JSON 交换契约，交换版本 1 独立于 SQLite 模式版本。枚举、编号、必填、可空列与嵌套层级均在此定义。 |
| [samples/media](samples/media) | 程序生成的 64×64 双色方格 PNG、半秒方波 WAV、六帧灰阶条纹 Y4M 视频和 UTF-8 文本说明。 |
| [samples/media_manifest.json](samples/media_manifest.json) | 逐文件的相对路径、模拟作品编号、版本、媒体类别、实际字节数及 SHA-256。 |
| [evaluation](evaluation) | 三档模拟库按表行数、校验结果、独立两次生成耗时、大小与指纹。 |

## 复现与交换

以下命令从仓库根目录执行。目录交换以插入新记录为语义。重复编号或无效引用拒收整批；成功记录和来源明细一起提交。CSV 包须含四份文件，无该类记录时保留表头。地区父项在子项前面；输入可按业务编号引用库内已有地区。JSON 输入为文件，CSV 输入为目录；导出目标为新的目录。

```powershell
python scripts/catalog_exchange.py import --format json --db instance/exchange-json.db --path data/samples/json/catalog.json
python scripts/catalog_exchange.py import --format csv --db instance/exchange-csv.db --path data/samples/csv
python scripts/export_data.py --db instance/exchange-json.db --format catalog-csv --output-dir exports/catalog-csv
python scripts/export_data.py --db instance/exchange-csv.db --format json --output-dir exports/catalog-json
```

目录交换覆盖地区、项目、技艺和来源。原有 `scripts/export_data.py --format csv` 输出 13 张核心表的字段白名单统计快照。账号、审核、许可和日志受原业务流程约束。本机 SQLite 备份继续用于完整数据库恢复。批次质量报告可执行 `SELECT batch_id,status,inserted_rows,quality_result FROM import_batch ORDER BY batch_id` 查询，`inserted_rows` 统计交换业务行，排除批次台账自身。

从完成示例导入的 SQLite 库运行 `python scripts/catalog_features.py --db instance/exchange-json.db`，可生成[二值 CSR 与词表](evaluation/sample_features.json)。行键为项目业务编号；列为类别、级别和技艺材料的离散取值。此文件供本地实验复算，在线检索需按角色重新限定可见范围。

## 三档数据与媒体复核

```powershell
python scripts/seed_data.py --size small --db instance/scale-small.db
python scripts/seed_data.py --size medium --db instance/scale-medium.db
python scripts/seed_data.py --size large --db instance/scale-large.db
python scripts/seed_data.py --size large --verify-only --db instance/scale-large.db
python -X utf8 scripts/evaluate_scales.py
python -X utf8 scripts/evaluate_exchange.py
python scripts/media_assets.py register --db instance/scale-small.db --root data/samples/media --work WRK-000001 --version 1 --path grid.png
python scripts/media_assets.py verify --db instance/scale-small.db --root data/samples/media --work WRK-000001 --version 1
```

[交换与文件复核实测](evaluation/exchange_results.json)记录一次 JSON → SQLite → CSV → SQLite → JSON 的完整往返、一次非法来源类型的回滚，以及四个媒体版本的复核结果。复跑脚本自动创建临时库，结果写入标准输出。三档逐表统计见[行数表](evaluation/scale_counts.csv)和[两次独立重建记录](evaluation/scale_results.json)。

首次登记读取本机管理者指定的受控媒体根目录，按文件扩展名归类，并与作品类别核对。命令以 64 KiB 分块读取和计算摘要；不解码媒体内容。对同一作品登记新版本时指定新的正整数版本号，保留旧版本文件和台账。复核返回 matched、mismatch、missing 或 unregistered；不可读或违反路径及大小限制的文件报错。结果说明文件字节与登记参照的关系，来源与授权仍由各自档案提供依据。
