# SQLite SQL 实验

在项目根目录选择一个尚不存在的实验库路径。例如用 Windows PowerShell 运行 `python scripts/init_db.py --db ..\..\work\sql-experiments.db`。使用 Python 3.12 自带的 `python -m sqlite3 ..\..\work\sql-experiments.db` 进入交互环境。以下实验在**同一个全新实验库和连接**中按顺序执行，样本均为模拟数据。实验账号的占位哈希不能用于登录。请不要在正式项目库运行本页的固定编号脚本。

## 实验准备 · 写入最小样本

```sql
PRAGMA foreign_keys = ON;
PRAGMA recursive_triggers = ON;

BEGIN IMMEDIATE;
INSERT INTO region(region_id, region_code, region_name, region_level)
VALUES (1, 'RGN-000001', '模拟青川省', 'province');
INSERT INTO region(region_id, region_code, region_name, region_level, parent_id)
VALUES (2, 'RGN-000002', '模拟青州市', 'city', 1);

INSERT INTO ich_project(project_id, project_code, project_name, region_id, category, level)
VALUES (1, 'PRJ-000001', '模拟织样技艺', 2, 'craft', '市级'),
       (2, 'PRJ-000002', '模拟纸纹技艺', 2, 'craft', '县级');

INSERT INTO inheritor(inheritor_id, inheritor_code, full_name)
VALUES (1, 'IHR-000001', '模拟传承人甲');
INSERT INTO project_inheritor(project_id, inheritor_id, participation_role)
VALUES (1, 1, '示范教学');

INSERT INTO digital_work(work_id, work_code, project_id, creator_id, title, media_type, summary, storage_path)
VALUES (1, 'WRK-000001', 1, 1, '模拟织样图', 'image', '课堂图样', 'demo/sample.png');
UPDATE digital_work SET archive_status = 'published' WHERE work_id = 1;

INSERT INTO system_user(user_id, username, password_hash, role)
VALUES (1, 'lab_user', '!disabled-fixture', 'user'),
       (2, 'lab_expert', '!disabled-fixture', 'expert');

INSERT INTO event(event_id, event_code, event_name, event_type, venue, starts_at, ends_at)
VALUES (1, 'EVT-000001', '模拟传承课', 'workshop', '模拟教室',
        '2030-03-01 09:00:00', '2030-03-01 11:00:00');
INSERT INTO event_project(event_id, project_id) VALUES (1, 1);

INSERT INTO authorization_application(
    application_id, application_no, applicant_id, work_id, purpose, usage_scope,
    requested_start_on, requested_end_on, submitted_at
)
VALUES (1, 'APP-000001', 1, 1, '课堂教学', '课堂内展示',
        '2030-03-01', '2030-03-10', '2030-02-01 08:00:00');
COMMIT;
```

## 1. CREATE TABLE

**目的**　观察实体主码和取值约束。

**预期结果**　返回 `experiment_note, table`，表只存在于本连接。

**对应知识点**　SQL 数据定义、主码、实体完整性。

```sql
CREATE TEMP TABLE experiment_note (
    note_id INTEGER PRIMARY KEY,
    text_value TEXT NOT NULL CHECK (length(trim(text_value)) > 0)
) STRICT;
SELECT name, type FROM sqlite_temp_schema WHERE name = 'experiment_note';
```

## 2. INSERT

**目的**　插入一条实验备注并读取。

**预期结果**　返回 `1, 草稿`。

**对应知识点**　SQL 数据操作、插入。

```sql
INSERT INTO experiment_note(note_id, text_value) VALUES (1, '草稿');
SELECT note_id, text_value FROM experiment_note WHERE note_id = 1;
```

## 3. UPDATE

**目的**　按主码修改指定备注。

**预期结果**　返回 `1, 已校对`。

**对应知识点**　SQL 数据操作、按条件更新。

```sql
UPDATE experiment_note SET text_value = '已校对' WHERE note_id = 1;
SELECT note_id, text_value FROM experiment_note WHERE note_id = 1;
```

## 4. DELETE

**目的**　删除指定备注并核对行数。

**预期结果**　返回 `0`。

**对应知识点**　SQL 数据操作、按条件删除。

```sql
DELETE FROM experiment_note WHERE note_id = 1;
SELECT count(*) AS remaining FROM experiment_note;
```

## 5. JOIN

**目的**　从项目经关联表查到传承人。

**预期结果**　返回项目 `PRJ-000001`、传承人 `IHR-000001`、职责「示范教学」。

**对应知识点**　SQL 联接、参照完整性。

```sql
SELECT p.project_code, i.inheritor_code, pi.participation_role
FROM ich_project p
JOIN project_inheritor pi ON pi.project_id = p.project_id
JOIN inheritor i ON i.inheritor_id = pi.inheritor_id
ORDER BY p.project_code, i.inheritor_code;
```

## 6. LEFT JOIN

**目的**　保留没有数字作品的项目。

**预期结果**　两行。第一个项目有 `WRK-000001`，第二个项目的作品编号为 `NULL`。

**对应知识点**　外联接及空值。

```sql
SELECT p.project_code, w.work_code
FROM ich_project p
LEFT JOIN digital_work w ON w.project_id = p.project_id
ORDER BY p.project_code, w.work_code;
```

## 7. 子查询

**目的**　筛出当前至少有一项待审申请的作品。

**预期结果**　仅返回 `WRK-000001`。

**对应知识点**　相关子查询与 `EXISTS`。

```sql
SELECT w.work_code
FROM digital_work w
WHERE EXISTS (
    SELECT 1 FROM v_pending_reviews q WHERE q.work_id = w.work_id
)
ORDER BY w.work_code;
```

## 8. GROUP BY

**目的**　按项目类别计算项目数。

**预期结果**　返回 `craft, 2`。

**对应知识点**　分组与聚集函数。

```sql
SELECT category, count(*) AS project_count
FROM ich_project
GROUP BY category;
```

## 9. HAVING

**目的**　在聚合后筛出至少有一件作品的项目。

**预期结果**　返回 `PRJ-000001, 1`。

**对应知识点**　组筛选，`COUNT(列)` 忽略空值。

```sql
SELECT p.project_code, count(w.work_id) AS work_count
FROM ich_project p
LEFT JOIN digital_work w ON w.project_id = p.project_id
GROUP BY p.project_id, p.project_code
HAVING count(w.work_id) >= 1
ORDER BY p.project_code;
```

## 10. ORDER BY

**目的**　按项目编号确认倒序展示。

**预期结果**　顺序为 `PRJ-000002`、`PRJ-000001`。

**对应知识点**　SQL 结果排序。

```sql
SELECT project_code FROM ich_project ORDER BY project_code DESC;
```

## 11. VIEW

**目的**　使用视图比较地区直接项目数和辖区项目数。

**预期结果**　省为 `0, 2`，市为 `2, 2`。

**对应知识点**　视图、递归查询、汇总。

```sql
SELECT region_code, direct_project_count, subtree_project_count
FROM v_region_statistics
ORDER BY region_code;
```

## 12. INDEX

**目的**　用查询计划观察活动起始时间索引。

**预期结果**　计划出现 `idx_event_start_date`。不同 SQLite 版本可能使用不同描述文字。

**对应知识点**　索引、范围查找、查询优化。

```sql
EXPLAIN QUERY PLAN
SELECT event_id FROM event
WHERE starts_at >= '2030-03-01 00:00:00'
ORDER BY starts_at;
```

## 13. TRIGGER

**目的**　尝试为尚未审核的申请发证。

**预期结果**　语句被 `trg_license_approved_only` 拒绝，提示 `license requires an approved review`。可继续运行下一实验。

**对应知识点**　触发器、跨表业务完整性。

```sql
INSERT INTO license_record(application_id, license_no, valid_from, valid_until, issued_at)
VALUES (1, 'LIC-000001', '2030-03-01', '2030-03-10', '2030-02-02 10:00:00');
```

## 14. TRANSACTION

**目的**　在同一事务写入通过审核和许可，并核对日志。

**预期结果**　申请变为 `approved`，许可号为 `LIC-000001`。日志依次为 `application.pending`、`application.approved`、`license.issue`。

**对应知识点**　事务原子性、延迟外码、触发器。

```sql
BEGIN IMMEDIATE;
INSERT INTO review_record(application_id, reviewer_id, decision, review_note, reviewed_at)
VALUES (1, 2, 'approved', '模拟审核通过', '2030-02-02 09:00:00');
INSERT INTO license_record(application_id, license_no, valid_from, valid_until, issued_at)
VALUES (1, 'LIC-000001', '2030-03-02', '2030-03-08', '2030-02-02 10:00:00');
COMMIT;

SELECT application_status, license_no FROM v_work_authorization WHERE application_id = 1;
SELECT action FROM operation_log ORDER BY log_id;
```

## 查询与写入说明

- `v_pending_reviews` 通过撤回字段和审核共享主码识别待审。队列索引 `idx_application_status` 是以提交时间为键的部分索引，过滤已撤回记录。
- `idx_review_application` 支持按决定筛选并按申请标识排序。只查某一申请的审核结果时，SQLite 可直接使用审核表主码。
- `v_work_authorization` 用 UTC 当日判断许可为 `not_yet_valid`、`active` 或 `expired`。实验固定日期只用于可重复测试，许可状态随执行日变化。
- 如果在显式事务中只写通过审核，`COMMIT` 会因延迟外码失败。连接仍在事务中，需补齐符合要求的许可再提交，或执行 `ROLLBACK`，审核和日志随之撤销。
- 可用 `PRAGMA foreign_key_check` 检查参照完整性，实验正常完成后应返回空结果。涉及多条写入时，遇到异常要回滚整个事务。

【对应《数据库系统概论》知识点】

SQL 数据定义、SQL 数据操作、外联接、子查询、聚集、视图、索引、查询优化、触发器、参照完整性和事务。章节以实际教材版本为准。
