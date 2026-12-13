"""逐类用非法行验证 SQLite 完整性。"""

from db_cases import DatabaseCase, add_event, add_review, submit_application


PROJECT = "INSERT INTO ich_project(project_id,project_code,project_name,region_id,category,level) VALUES (?,?,?,?,?,?)"


class ConstraintTests(DatabaseCase):
    def test_primary_unique_required_foreign_and_check_constraints(self):
        examples = [
            ("主键重复", (1, "PRJ-000003", "测试", 1, "传统技艺", "省级"), "PRIMARYKEY"),
            ("项目编号重复", (3, "PRJ-000001", "测试", 1, "传统技艺", "省级"), "UNIQUE"),
            ("名称为空", (3, "PRJ-000003", None, 1, "传统技艺", "省级"), "NOTNULL"),
            ("地区不存在", (3, "PRJ-000003", "测试", 999, "传统技艺", "省级"), "FOREIGNKEY"),
            ("级别非法", (3, "PRJ-000003", "测试", 1, "传统技艺", "无级"), "CHECK"),
        ]
        for name, values, code in examples:
            with self.subTest(name=name):
                self.rejects(PROJECT, values, f"SQLITE_CONSTRAINT_{code}")
        self.rejects("INSERT INTO technique(technique_code,project_id,technique_name) VALUES ('TEC-000001',999,'测试')",
                     code="SQLITE_CONSTRAINT_FOREIGNKEY")
        self.assertEqual(self.rows("SELECT count(*) FROM ich_project"), [(2,)])

    def test_composite_keys_and_creator_membership(self):
        self.rejects("INSERT INTO project_inheritor VALUES (1,1,'二次关联')", code="SQLITE_CONSTRAINT_PRIMARYKEY")
        event = add_event(self.db)
        self.db.execute("INSERT INTO event_project VALUES (?,1)", (event,))
        self.rejects("INSERT INTO event_project VALUES (?,1)", (event,), code="SQLITE_CONSTRAINT_PRIMARYKEY")
        self.rejects("""INSERT INTO digital_work(work_code,project_id,creator_id,title,media_type,summary,storage_path)
                     VALUES ('WRK-000004',1,2,'测试','image','说明','demo/file')""", code="SQLITE_CONSTRAINT_FOREIGNKEY")

    def test_cascade_removes_links_but_protected_references_block_parent_delete(self):
        event = add_event(self.db)
        self.db.execute("INSERT INTO event_project VALUES (?,1)", (event,))
        self.db.execute("DELETE FROM event WHERE event_id=?", (event,))
        self.assertEqual(self.rows("SELECT * FROM event_project"), [])
        self.assertEqual(self.rows("SELECT count(*) FROM ich_project"), [(2,)])
        self.rejects("DELETE FROM ich_project WHERE project_id=1", code="SQLITE_CONSTRAINT_TRIGGER")
        self.assertEqual(self.rows("SELECT count(*) FROM project_inheritor WHERE project_id=1"), [(1,)])

    def test_date_validation_for_calendar_and_order(self):
        for starts, ends in [("2026-02-30 10:00:00", "2026-03-02 11:00:00"),
                             ("2026-04-01 12:00:00", "2026-04-01 09:00:00")]:
            with self.subTest(starts=starts, ends=ends):
                self.rejects("""INSERT INTO event(event_code,event_name,event_type,venue,starts_at,ends_at)
                             VALUES ('EVT-000001','测试','exhibition','课堂',?,?)""", (starts, ends),
                             code="SQLITE_CONSTRAINT_CHECK")
        self.rejects("UPDATE digital_work SET created_on='2026-01-02' WHERE work_id=1", code="SQLITE_CONSTRAINT_CHECK")

    def test_invalid_authorization_decision_and_unknown_application(self):
        sql = """INSERT INTO review_record(application_id,reviewer_id,decision,review_note,reviewed_at)
                 VALUES (?,2,?,'测试','2026-03-31 09:00:00')"""
        aid = submit_application(self.db, 1)
        self.rejects(sql, (aid, "pending"), code="SQLITE_CONSTRAINT_CHECK")
        self.rejects(sql, (999, "rejected"), code="SQLITE_CONSTRAINT_TRIGGER")
        self.assertEqual(self.rows("SELECT status FROM v_application_status WHERE application_id=?", (aid,)), [("pending",)])
