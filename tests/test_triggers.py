"""只用 SQL 触发授权规则和日志，排除应用层参与。"""

from sqlite3 import IntegrityError

from db import write_transaction
from db_cases import DatabaseCase, add_review, issue_license, submit_application


class TriggerTests(DatabaseCase):
    def test_automatic_audit_for_submit_approval_issue_rejection_and_withdrawal(self):
        with write_transaction(self.db):
            approved, rejected, withdrawn = [submit_application(self.db, number) for number in range(1, 4)]
            add_review(self.db, approved, "approved")
            issue_license(self.db, approved)
            add_review(self.db, rejected, "rejected", reviewer=7)
            self.db.execute("UPDATE authorization_application SET withdrawn_at='2026-03-31 10:00:00' WHERE application_id=?",
                            (withdrawn,))
        self.assertEqual(self.rows("SELECT status FROM v_application_status ORDER BY application_id"),
                         [("approved",), ("rejected",), ("withdrawn",)])
        self.assertEqual(self.rows("""
            SELECT actor_id,action,target_type,target_key FROM operation_log ORDER BY log_id
        """), [(3, "application.pending", "authorization_application", str(aid)) for aid in (approved, rejected, withdrawn)] + [
            (2, "application.approved", "authorization_application", str(approved)),
            (2, "license.issue", "license_record", "1"),
            (7, "application.rejected", "authorization_application", str(rejected)),
            (3, "application.withdrawn", "authorization_application", str(withdrawn)),
        ])
        self.assertEqual(self.rows("SELECT count(*) FROM operation_log WHERE detail IS NULL"), [(0,)])

    def test_pending_and_rejected_applications_cannot_generate_licenses(self):
        pending, rejected = [submit_application(self.db, number) for number in (1, 2)]
        add_review(self.db, rejected, "rejected")
        for aid in (pending, rejected):
            with self.subTest(application=aid):
                with self.assertRaisesRegex(IntegrityError, "license requires an approved review"):
                    issue_license(self.db, aid)
        self.assertEqual(self.rows("SELECT count(*) FROM license_record"), [(0,)])
        self.assertEqual(self.rows("SELECT count(*) FROM operation_log WHERE action='license.issue'"), [(0,)])

    def test_license_date_triggers_enforce_order_and_requested_window(self):
        aid = submit_application(self.db, 1)
        with write_transaction(self.db):
            add_review(self.db, aid, "approved")
            for start, end in [("2026-04-10", "2026-04-05"), ("2026-04-01", "2026-05-01")]:
                with self.subTest(start=start, end=end):
                    with self.assertRaisesRegex(IntegrityError, "license dates must fit"):
                        issue_license(self.db, aid, start=start, end=end)
            issue_license(self.db, aid)
        self.assertEqual(self.rows("SELECT valid_from,valid_until FROM license_record"), [("2026-04-01", "2026-04-30")])
        self.assertEqual(self.rows("SELECT count(*) FROM operation_log WHERE action='license.issue'"), [(1,)])

    def test_illegal_state_transitions_preserve_original_status(self):
        withdrawn, rejected = [submit_application(self.db, number) for number in (1, 2)]
        self.db.execute("UPDATE authorization_application SET withdrawn_at='2026-03-31 09:00:00' WHERE application_id=?",
                        (withdrawn,))
        add_review(self.db, rejected, "rejected")
        self.rejects("UPDATE authorization_application SET withdrawn_at=NULL WHERE application_id=?", (withdrawn,),
                     code="SQLITE_CONSTRAINT_TRIGGER")
        self.rejects("UPDATE authorization_application SET withdrawn_at='2026-03-31 10:00:00' WHERE application_id=?", (rejected,),
                     code="SQLITE_CONSTRAINT_TRIGGER")
        self.rejects("UPDATE digital_work SET archive_status='archived' WHERE work_id=2", code="SQLITE_CONSTRAINT_TRIGGER")
        self.assertEqual(self.rows("SELECT status FROM v_application_status ORDER BY application_id"), [("withdrawn",), ("rejected",)])
        self.assertEqual(self.rows("SELECT archive_status FROM digital_work WHERE work_id=2"), [("draft",)])
