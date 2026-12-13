"""可重复使用的独立测试库和授权 SQL 夹具。"""

from datetime import datetime, timedelta, timezone
import sqlite3

from db import connect_db
from web_helpers import WebCase


def submit_application(db, number, work=1, applicant=3):
    return db.execute(
        """INSERT INTO authorization_application(application_no, applicant_id, work_id, purpose,
                  usage_scope, requested_start_on, requested_end_on, submitted_at)
           VALUES (?, ?, ?, '课程资料', '仅限课堂', '2026-04-01', '2026-04-30', '2026-03-31 08:00:00')""",
        (f"APP-{number:06d}", applicant, work),
    ).lastrowid


def add_review(db, application, decision, reviewer=2):
    db.execute(
        """INSERT INTO review_record(application_id, reviewer_id, decision, review_note, reviewed_at)
           VALUES (?, ?, ?, '课程审核', '2026-03-31 09:00:00')""",
        (application, reviewer, decision),
    )


def issue_license(db, application, number=1, start="2026-04-01", end="2026-04-30"):
    db.execute(
        """INSERT INTO license_record(application_id, license_no, valid_from, valid_until, issued_at)
           VALUES (?, ?, ?, ?, '2026-03-31 09:00:01')""",
        (application, f"LIC-{number:06d}", start, end),
    )


def add_event(db, number=1):
    return db.execute(
        """INSERT INTO event(event_code, event_name, event_type, venue, starts_at, ends_at)
           VALUES (?, ?, 'exhibition', '课堂', '2026-04-01 08:00:00', '2026-04-01 10:00:00')""",
        (f"EVT-{number:06d}", f"模拟展览{number}"),
    ).lastrowid


class DatabaseCase(WebCase):
    def setUp(self):
        super().setUp()
        self.db = connect_db(self.database)
        self.addCleanup(self.db.close)

    def rejects(self, sql, params=(), code=None):
        with self.assertRaises(sqlite3.IntegrityError) as raised:
            self.db.execute(sql, params)
        if code is not None:
            self.assertEqual(raised.exception.sqlite_errorname, code)
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])


def request_payload(work=1):
    today = datetime.now(timezone.utc).date()
    return {"work_id": work, "purpose": "测试课程使用", "usage_scope": "限内部课堂",
            "requested_start_on": (today + timedelta(days=2)).isoformat(),
            "requested_end_on": (today + timedelta(days=10)).isoformat()}
