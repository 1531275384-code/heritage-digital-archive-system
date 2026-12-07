-- 跨行和跨表约束。SQLite 的 CHECK 不接受子查询，在此用触发器校验。
-- 日期字符串的格式和行内顺序由 01_schema.sql 保证。

CREATE TRIGGER trg_region_parent_insert
BEFORE INSERT ON region
WHEN NEW.parent_id IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM region AS p
    WHERE p.region_id = NEW.parent_id
      AND ((NEW.region_level = 'city' AND p.region_level = 'province')
           OR (NEW.region_level = 'county' AND p.region_level = 'city'))
)
BEGIN
    SELECT RAISE(ABORT, 'region parent must be one level above');
END;

CREATE TRIGGER trg_region_parent_update
BEFORE UPDATE OF parent_id, region_level ON region
WHEN NEW.region_level IS NOT OLD.region_level
   OR (NEW.parent_id IS NOT NULL AND NOT EXISTS (
       SELECT 1 FROM region AS p
       WHERE p.region_id = NEW.parent_id
         AND ((NEW.region_level = 'city' AND p.region_level = 'province')
              OR (NEW.region_level = 'county' AND p.region_level = 'city'))
   ))
BEGIN
    SELECT RAISE(ABORT, 'region level is fixed and parent must be one level above');
END;

CREATE TRIGGER trg_work_initial_status
BEFORE INSERT ON digital_work
WHEN NEW.archive_status <> 'draft'
BEGIN
    SELECT RAISE(ABORT, 'new work must be a draft');
END;

CREATE TRIGGER trg_work_lifecycle
BEFORE UPDATE ON digital_work
WHEN (NEW.archive_status IS NOT OLD.archive_status AND NOT (
          (OLD.archive_status = 'draft' AND NEW.archive_status = 'published')
          OR (OLD.archive_status = 'published' AND NEW.archive_status = 'archived')
      ))
   OR (OLD.archive_status <> 'draft' AND (
          NEW.work_id IS NOT OLD.work_id
          OR NEW.work_code IS NOT OLD.work_code
          OR NEW.project_id IS NOT OLD.project_id
          OR NEW.creator_id IS NOT OLD.creator_id
          OR NEW.storage_path IS NOT OLD.storage_path
          OR NEW.media_type IS NOT OLD.media_type
          OR NEW.uploaded_at IS NOT OLD.uploaded_at
      ))
BEGIN
    SELECT RAISE(ABORT, 'invalid work lifecycle change or published source change');
END;

CREATE TRIGGER trg_work_keep_published
BEFORE DELETE ON digital_work
WHEN OLD.archive_status <> 'draft'
BEGIN
    SELECT RAISE(ABORT, 'published and archived works must be kept');
END;

CREATE TRIGGER trg_user_keep_role_binding
BEFORE UPDATE OF role, inheritor_id ON system_user
WHEN NEW.role IS NOT OLD.role OR NEW.inheritor_id IS NOT OLD.inheritor_id
BEGIN
    SELECT RAISE(ABORT, 'user role and inheritor binding cannot be rewritten');
END;

CREATE TRIGGER trg_application_validate_insert
BEFORE INSERT ON authorization_application
WHEN NEW.withdrawn_at IS NOT NULL
   OR NOT EXISTS (
       SELECT 1 FROM system_user
       WHERE user_id = NEW.applicant_id AND role = 'user' AND is_active = 1
   )
   OR NOT EXISTS (
       SELECT 1 FROM digital_work
       WHERE work_id = NEW.work_id AND archive_status = 'published'
   )
BEGIN
    SELECT RAISE(ABORT, 'new application requires an active user and a published work');
END;

CREATE TRIGGER trg_application_content_immutable
BEFORE UPDATE ON authorization_application
WHEN NEW.application_id IS NOT OLD.application_id
   OR NEW.application_no IS NOT OLD.application_no
   OR NEW.applicant_id IS NOT OLD.applicant_id
   OR NEW.work_id IS NOT OLD.work_id
   OR NEW.purpose IS NOT OLD.purpose
   OR NEW.usage_scope IS NOT OLD.usage_scope
   OR NEW.requested_start_on IS NOT OLD.requested_start_on
   OR NEW.requested_end_on IS NOT OLD.requested_end_on
   OR NEW.submitted_at IS NOT OLD.submitted_at
BEGIN
    SELECT RAISE(ABORT, 'submitted application terms are immutable');
END;

CREATE TRIGGER trg_application_keep_history
BEFORE DELETE ON authorization_application
BEGIN
    SELECT RAISE(ABORT, 'authorization applications must be kept');
END;

CREATE TRIGGER trg_review_requires_pending
BEFORE INSERT ON review_record
WHEN NOT EXISTS (
       SELECT 1 FROM authorization_application AS a
       WHERE a.application_id = NEW.application_id
         AND a.withdrawn_at IS NULL AND NEW.reviewed_at >= a.submitted_at
   )
   OR EXISTS (SELECT 1 FROM review_record WHERE application_id = NEW.application_id)
   OR NOT EXISTS (
       SELECT 1 FROM system_user
       WHERE user_id = NEW.reviewer_id AND role = 'expert' AND is_active = 1
   )
BEGIN
    SELECT RAISE(ABORT, 'review requires a pending application and an active expert');
END;

CREATE TRIGGER trg_review_immutable_update
BEFORE UPDATE ON review_record
BEGIN
    SELECT RAISE(ABORT, 'final reviews are immutable');
END;

CREATE TRIGGER trg_review_immutable_delete
BEFORE DELETE ON review_record
BEGIN
    SELECT RAISE(ABORT, 'final reviews must be kept');
END;

CREATE TRIGGER trg_license_immutable_update
BEFORE UPDATE ON license_record
BEGIN
    SELECT RAISE(ABORT, 'issued licenses are immutable');
END;

CREATE TRIGGER trg_license_immutable_delete
BEFORE DELETE ON license_record
BEGIN
    SELECT RAISE(ABORT, 'issued licenses must be kept');
END;

CREATE TRIGGER trg_log_immutable_update
BEFORE UPDATE ON operation_log
BEGIN
    SELECT RAISE(ABORT, 'operation logs are append-only');
END;

CREATE TRIGGER trg_log_immutable_delete
BEFORE DELETE ON operation_log
BEGIN
    SELECT RAISE(ABORT, 'operation logs are append-only');
END;
