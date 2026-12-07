-- 授权状态与日志。日志写入属于触发它的同一个事务。

CREATE TRIGGER trg_application_status_transition
BEFORE UPDATE OF withdrawn_at ON authorization_application
WHEN NEW.withdrawn_at IS NOT OLD.withdrawn_at
 AND (
      OLD.withdrawn_at IS NOT NULL
      OR NEW.withdrawn_at IS NULL
      OR EXISTS (SELECT 1 FROM review_record WHERE application_id = OLD.application_id)
      OR NOT EXISTS (
          SELECT 1 FROM system_user
          WHERE user_id = OLD.applicant_id AND role = 'user' AND is_active = 1
      )
 )
BEGIN
    SELECT RAISE(ABORT, 'only a pending application of an active user can be withdrawn');
END;

CREATE TRIGGER trg_license_approved_only
BEFORE INSERT ON license_record
WHEN NOT EXISTS (
    SELECT 1 FROM review_record
    WHERE application_id = NEW.application_id AND decision = 'approved'
)
BEGIN
    SELECT RAISE(ABORT, 'license requires an approved review');
END;

CREATE TRIGGER trg_license_date_check
BEFORE INSERT ON license_record
WHEN NEW.valid_until < NEW.valid_from
   OR NEW.valid_from < substr(NEW.issued_at, 1, 10)
   OR EXISTS (
       SELECT 1 FROM authorization_application a
       WHERE a.application_id = NEW.application_id
         AND (NEW.valid_from < a.requested_start_on OR NEW.valid_until > a.requested_end_on)
   )
   OR EXISTS (
       SELECT 1 FROM review_record r
       WHERE r.application_id = NEW.application_id AND NEW.issued_at < r.reviewed_at
   )
BEGIN
    SELECT RAISE(ABORT, 'license dates must fit application and issue/review dates');
END;

CREATE TRIGGER trg_application_submitted_log
AFTER INSERT ON authorization_application
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at)
    VALUES (NEW.applicant_id, 'application.pending', 'authorization_application',
            CAST(NEW.application_id AS TEXT), NEW.submitted_at);
END;

CREATE TRIGGER trg_application_status_log
AFTER INSERT ON review_record
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at)
    VALUES (NEW.reviewer_id, 'application.' || NEW.decision, 'authorization_application',
            CAST(NEW.application_id AS TEXT), NEW.reviewed_at);
END;

CREATE TRIGGER trg_application_withdrawn_log
AFTER UPDATE OF withdrawn_at ON authorization_application
WHEN OLD.withdrawn_at IS NULL AND NEW.withdrawn_at IS NOT NULL
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at)
    VALUES (NEW.applicant_id, 'application.withdrawn', 'authorization_application',
            CAST(NEW.application_id AS TEXT), NEW.withdrawn_at);
END;

CREATE TRIGGER trg_license_issue_log
AFTER INSERT ON license_record
BEGIN
    INSERT INTO operation_log(actor_id, action, target_type, target_key, occurred_at)
    SELECT r.reviewer_id, 'license.issue', 'license_record',
           CAST(NEW.license_id AS TEXT), NEW.issued_at
    FROM review_record r
    WHERE r.application_id = NEW.application_id;
END;
