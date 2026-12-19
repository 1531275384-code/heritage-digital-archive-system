-- 版本 7。三个索引分别由大规模日志、联合筛选和公开分页对照验证。
CREATE INDEX idx_log_target ON operation_log(target_type, target_key);
CREATE INDEX idx_project_region_category ON ich_project(region_id, category);
CREATE INDEX idx_work_public_order ON digital_work(work_id) WHERE archive_status = 'published';

-- 缓存版本与业务数据在同一事务内更新，用随机标识区分恢复后分叉的版本。
CREATE TABLE archive_revision (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    catalog TEXT NOT NULL,
    visibility TEXT NOT NULL
) STRICT;
INSERT INTO archive_revision VALUES (1, lower(hex(randomblob(16))), lower(hex(randomblob(16))));

CREATE TRIGGER trg_revision_region_insert
AFTER INSERT ON region
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_region_update
AFTER UPDATE ON region
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_region_delete
AFTER DELETE ON region
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_ich_project_insert
AFTER INSERT ON ich_project
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_ich_project_update
AFTER UPDATE ON ich_project
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_ich_project_delete
AFTER DELETE ON ich_project
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_inheritor_insert
AFTER INSERT ON inheritor
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_inheritor_update
AFTER UPDATE ON inheritor
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_inheritor_delete
AFTER DELETE ON inheritor
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_technique_insert
AFTER INSERT ON technique
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_technique_update
AFTER UPDATE ON technique
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_technique_delete
AFTER DELETE ON technique
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_digital_work_insert
AFTER INSERT ON digital_work
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_digital_work_update
AFTER UPDATE ON digital_work
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_digital_work_delete
AFTER DELETE ON digital_work
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_event_insert
AFTER INSERT ON event
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_event_update
AFTER UPDATE ON event
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_event_delete
AFTER DELETE ON event
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_event_project_insert
AFTER INSERT ON event_project
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_event_project_update
AFTER UPDATE ON event_project
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_event_project_delete
AFTER DELETE ON event_project
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_project_inheritor_insert
AFTER INSERT ON project_inheritor
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_project_inheritor_update
AFTER UPDATE ON project_inheritor
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_project_inheritor_delete
AFTER DELETE ON project_inheritor
BEGIN
    UPDATE archive_revision SET catalog = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_authorization_application_insert
AFTER INSERT ON authorization_application
BEGIN
    UPDATE archive_revision SET visibility = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_authorization_application_update
AFTER UPDATE ON authorization_application
BEGIN
    UPDATE archive_revision SET visibility = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_authorization_application_delete
AFTER DELETE ON authorization_application
BEGIN
    UPDATE archive_revision SET visibility = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_review_record_insert
AFTER INSERT ON review_record
BEGIN
    UPDATE archive_revision SET visibility = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_review_record_update
AFTER UPDATE ON review_record
BEGIN
    UPDATE archive_revision SET visibility = lower(hex(randomblob(16))) WHERE id = 1;
END;

CREATE TRIGGER trg_revision_review_record_delete
AFTER DELETE ON review_record
BEGIN
    UPDATE archive_revision SET visibility = lower(hex(randomblob(16))) WHERE id = 1;
END;
