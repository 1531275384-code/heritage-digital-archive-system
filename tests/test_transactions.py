"""审核原子性、延迟完整性和 WAL 隔离的可重复测试。"""

from contextlib import closing
import sqlite3
from unittest.mock import patch

from db import connect_db, write_transaction
from db_cases import DatabaseCase, add_review, issue_license, request_payload, submit_application


class TransactionTests(DatabaseCase):
    def test_commit_approval_and_rejection_persist_on_another_connection(self):
        approved, rejected = [submit_application(self.db, number) for number in (1, 2)]
        with write_transaction(self.db):
            add_review(self.db, approved, "approved")
            issue_license(self.db, approved)
            self.assertEqual(self.rows("SELECT count(*) FROM review_record"), [(0,)])
            self.assertEqual(self.rows("SELECT count(*) FROM license_record"), [(0,)])
        with write_transaction(self.db):
            add_review(self.db, rejected, "rejected")
        self.assertEqual(self.rows("SELECT status FROM v_application_status ORDER BY application_id"),
                         [("approved",), ("rejected",)])
        self.assertEqual(self.rows("SELECT decision FROM review_record ORDER BY application_id"),
                         [("approved",), ("rejected",)])
        self.assertEqual(self.rows("SELECT application_id FROM license_record"), [(approved,)])
        self.assertEqual(self.rows("SELECT action FROM operation_log ORDER BY log_id"), [
            ("application.pending",), ("application.pending",), ("application.approved",),
            ("license.issue",), ("application.rejected",),
        ])

    def test_missing_license_fails_commit_and_rolls_back_all_writes(self):
        aid = submit_application(self.db, 1)
        before = self.rows("SELECT * FROM operation_log")
        with self.assertRaises(sqlite3.IntegrityError) as raised:
            with write_transaction(self.db):
                add_review(self.db, aid, "approved")
                self.db.execute("INSERT INTO operation_log(action) VALUES ('test.extra_write')")
                self.assertEqual(self.db.execute("SELECT status FROM v_application_status").fetchone()[0], "approved")
                self.assertEqual(self.db.execute("SELECT count(*) FROM operation_log").fetchone()[0], len(before) + 2)
        self.assertEqual(raised.exception.sqlite_errorname, "SQLITE_CONSTRAINT_FOREIGNKEY")
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.rows("SELECT status FROM v_application_status"), [("pending",)])
        self.assertEqual(self.rows("SELECT * FROM review_record"), [])
        self.assertEqual(self.rows("SELECT * FROM license_record"), [])
        self.assertEqual(self.rows("SELECT * FROM operation_log"), before)

    def test_invalid_license_code_from_api_rolls_back_then_retry_commits(self):
        applicant = self.client_for("user")
        expert = self.client_for("expert")
        result = self.mutate(applicant, "post", "/api/authorizations", request_payload())
        self.assertEqual(result.status_code, 201)
        uri = f"/api/authorizations/{result.json['application_id']}/review"
        body = {"decision": "approved", "review_note": "课堂展示范围"}
        before = self.rows("SELECT * FROM operation_log")
        with patch("services.authorization_service.next_code", return_value="incorrect-format"):
            self.assertEqual(self.mutate(expert, "post", uri, body).status_code, 409)
        self.assertEqual(self.rows("SELECT status FROM v_application_status"), [("pending",)])
        self.assertEqual(self.rows("SELECT * FROM review_record"), [])
        self.assertEqual(self.rows("SELECT * FROM license_record"), [])
        self.assertEqual(self.rows("SELECT * FROM operation_log"), before)
        self.assertEqual(self.mutate(expert, "post", uri, body).status_code, 200)

    def test_duplicate_review_and_duplicate_license_leave_state_and_audit_unchanged(self):
        aid = submit_application(self.db, 1)
        with write_transaction(self.db):
            add_review(self.db, aid, "approved")
            issue_license(self.db, aid)
        before = self.rows("SELECT * FROM operation_log")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "review requires"):
            with write_transaction(self.db):
                add_review(self.db, aid, "approved", reviewer=7)
        with self.assertRaises(sqlite3.IntegrityError) as raised:
            with write_transaction(self.db):
                issue_license(self.db, aid, number=2)
        self.assertEqual(raised.exception.sqlite_errorname, "SQLITE_CONSTRAINT_UNIQUE")
        self.assertEqual(self.rows("SELECT reviewer_id FROM review_record"), [(2,)])
        self.assertEqual(self.rows("SELECT license_no FROM license_record"), [("LIC-000001",)])
        self.assertEqual(self.rows("SELECT * FROM operation_log"), before)

    def test_wal_reader_keeps_its_snapshot_while_writer_commits(self):
        case = "SELECT count(*) FROM ich_project"
        self.assertEqual(self.db.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        with closing(connect_db(self.database)) as reader:
            reader.execute("BEGIN")
            self.assertEqual(reader.execute(case).fetchone()[0], 2)
            with write_transaction(self.db):
                self.db.execute("""INSERT INTO ich_project(project_code,project_name,region_id,category,level)
                                VALUES ('PRJ-000003','模拟并发项目',1,'传统美术','省级')""")
                self.assertEqual(reader.execute(case).fetchone()[0], 2)
            self.assertEqual(reader.execute(case).fetchone()[0], 2)
            reader.execute("COMMIT")
            self.assertEqual(reader.execute(case).fetchone()[0], 3)

    def test_second_writer_gets_busy_until_first_releases_lock(self):
        with closing(connect_db(self.database)) as second:
            second.execute("PRAGMA busy_timeout=0")
            with write_transaction(self.db):
                self.assertEqual(second.execute("SELECT count(*) FROM region").fetchone()[0], 2)
                with self.assertRaises(sqlite3.OperationalError) as raised:
                    second.execute("BEGIN IMMEDIATE")
                self.assertEqual(raised.exception.sqlite_errorname, "SQLITE_BUSY")
            with write_transaction(second):
                second.execute("INSERT INTO operation_log(action) VALUES ('test.second_writer')")
        self.assertEqual(self.rows("SELECT action FROM operation_log"), [("test.second_writer",)])
