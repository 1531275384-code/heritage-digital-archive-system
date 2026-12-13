"""视图列契约和基于源数据的结果交叉校验。"""

from db import write_transaction
from db_cases import DatabaseCase, add_event, add_review, issue_license, submit_application


class ViewTests(DatabaseCase):
    def assert_columns(self, view, expected):
        cols = self.db.execute("SELECT * FROM " + view + " LIMIT 0").description
        self.assertEqual([col[0] for col in cols], expected.split())

    def test_project_overview_cardinality_and_counts(self):
        event = add_event(self.db)
        self.db.execute("INSERT INTO event_project VALUES (?,1)", (event,))
        self.db.execute("INSERT INTO technique(technique_code,project_id,technique_name) VALUES ('TEC-000001',1,'测试')")
        self.assert_columns("v_project_overview", """project_id project_code project_name category level region_id
                            region_code region_name region_level description inheritor_count technique_count work_count event_count""")
        self.assertEqual(self.rows("""
            SELECT project_id,region_name,inheritor_count,technique_count,work_count,event_count
            FROM v_project_overview ORDER BY project_id
        """), [(1, "模拟省", 1, 1, 2, 1), (2, "模拟市", 1, 0, 1, 0)])

    def test_project_inheritors_matches_bridge_table(self):
        self.db.execute("INSERT INTO project_inheritor VALUES (1,2,'辅助')")
        self.assert_columns("v_project_inheritors", """project_id project_code project_name inheritor_id
                            inheritor_code full_name participation_role""")
        self.assertEqual(self.rows("""
            SELECT project_id,inheritor_id,full_name,participation_role
            FROM v_project_inheritors ORDER BY project_id,inheritor_id
        """), [(1, 1, "虚构甲", "示范"), (1, 2, "虚构乙", "辅助"), (2, 2, "虚构乙", "示范")])

    def test_authorization_and_pending_views_distinguish_four_states(self):
        with write_transaction(self.db):
            pending, approved, rejected, withdrawn = [submit_application(self.db, n) for n in range(1, 5)]
            add_review(self.db, approved, "approved")
            issue_license(self.db, approved)
            add_review(self.db, rejected, "rejected")
            self.db.execute("UPDATE authorization_application SET withdrawn_at='2026-03-31 10:00:00' WHERE application_id=?",
                            (withdrawn,))
        self.assert_columns("v_work_authorization", """work_id work_code title project_id creator_id archive_status
            application_id application_no applicant_id application_status purpose usage_scope requested_start_on
            requested_end_on submitted_at withdrawn_at reviewer_id review_note reviewed_at license_id license_no
            valid_from valid_until issued_at license_status""")
        self.assert_columns("v_pending_reviews", """application_id application_no applicant_id work_id title purpose
                            usage_scope requested_start_on requested_end_on submitted_at""")
        actual = self.rows("""SELECT application_id,application_status,license_no FROM v_work_authorization
                           WHERE work_id=1 ORDER BY application_id""")
        self.assertEqual(actual, [(pending, "pending", None), (approved, "approved", "LIC-000001"),
                                  (rejected, "rejected", None), (withdrawn, "withdrawn", None)])
        self.assertEqual(self.rows("SELECT work_id,application_id FROM v_work_authorization WHERE work_id<>1 ORDER BY work_id"),
                         [(2, None), (3, None)])
        self.assertEqual(self.rows("SELECT application_id,work_id,applicant_id,title FROM v_pending_reviews"),
                         [(pending, 1, 3, "公开甲")])

    def test_recursive_region_statistics_include_descendants_and_empty_regions(self):
        self.db.execute("INSERT INTO region VALUES (3,'RGN-000003','模拟县','county',2)")
        self.db.execute("INSERT INTO region VALUES (4,'RGN-000004','空白省','province',NULL)")
        self.db.execute("""INSERT INTO ich_project(project_code,project_name,region_id,category,level)
                         VALUES ('PRJ-000003','模拟县项目',3,'传统美术','县级')""")
        self.assert_columns("v_region_statistics", """region_id region_code region_name region_level parent_id
                            direct_project_count subtree_project_count""")
        self.assertEqual(self.rows("""
            SELECT region_id,parent_id,direct_project_count,subtree_project_count
            FROM v_region_statistics ORDER BY region_id
        """), [(1, None, 1, 3), (2, 1, 1, 2), (3, 2, 1, 1), (4, None, 0, 0)])
