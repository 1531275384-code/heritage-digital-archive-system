-- 替换触发器定义，为后续授权写入记录审计详情。既有日志及权限规则保持原值。
DROP TRIGGER trg_application_submitted_log;
DROP TRIGGER trg_application_status_log;
DROP TRIGGER trg_application_withdrawn_log;
DROP TRIGGER trg_license_issue_log;

CREATE TRIGGER trg_application_submitted_log
AFTER INSERT ON authorization_application
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at, detail)
    VALUES (NEW.applicant_id, 'application.pending', 'authorization_application',
            CAST(NEW.application_id AS TEXT), NEW.submitted_at, '提交申请，进入待审');
END;

CREATE TRIGGER trg_application_status_log
AFTER INSERT ON review_record
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at, detail)
    VALUES (NEW.reviewer_id, 'application.' || NEW.decision, 'authorization_application',
            CAST(NEW.application_id AS TEXT), NEW.reviewed_at,
            CASE NEW.decision WHEN 'approved' THEN '专家审核通过' ELSE '专家审核驳回' END);
END;

CREATE TRIGGER trg_application_withdrawn_log
AFTER UPDATE OF withdrawn_at ON authorization_application
WHEN OLD.withdrawn_at IS NULL AND NEW.withdrawn_at IS NOT NULL
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at, detail)
    VALUES (NEW.applicant_id, 'application.withdrawn', 'authorization_application',
            CAST(NEW.application_id AS TEXT), NEW.withdrawn_at, '申请人撤回待审申请');
END;

CREATE TRIGGER trg_license_issue_log
AFTER INSERT ON license_record
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at, detail)
    SELECT r.reviewer_id, 'license.issue', 'license_record', CAST(NEW.license_id AS TEXT),
           NEW.issued_at, '审核通过后生成许可'
    FROM review_record r WHERE r.application_id = NEW.application_id;
END;
