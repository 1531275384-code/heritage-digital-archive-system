"""阶段五页面入口、角色范围和真实数据库统计的回归验收。"""

from web_helpers import WebCase


class FrontendTests(WebCase):
    def test_page_authentication_and_role_navigation(self):
        protected = ("/", "/ui/projects", "/ui/projects/1", "/ui/inheritors",
                     "/ui/techniques", "/ui/works", "/ui/events", "/ui/applications",
                     "/ui/reviews", "/ui/licenses", "/ui/statistics", "/ui/account")
        visitor = self.app.test_client()
        self.assertEqual(visitor.get("/login").status_code, 200)
        for path in protected:
            with self.subTest(path=path):
                self.assertEqual(visitor.get(path).location, "/login")

        ordinary = self.client_for("user")
        for path in protected:
            with self.subTest(path=path):
                expected = 403 if path in ("/ui/reviews", "/ui/statistics") else 200
                self.assertEqual(ordinary.get(path).status_code, expected)
        nav = ordinary.get("/").get_data(as_text=True)
        self.assertNotIn('href="/ui/reviews"', nav)
        self.assertNotIn('href="/ui/statistics"', nav)
        self.assertIn("提交新申请", ordinary.get("/ui/applications").get_data(as_text=True))

        expert = self.client_for("expert")
        self.assertEqual(expert.get("/ui/reviews").status_code, 200)
        self.assertEqual(expert.get("/api/authorizations?reviewed=1").json["total"], 0)
        self.assertEqual(ordinary.get("/api/authorizations?reviewed=1").status_code, 403)

    def test_dashboard_respects_signed_in_role_and_sqlite_data(self):
        self.assertEqual(self.app.test_client().get("/api/reports/dashboard").status_code, 401)
        admin = self.client_for("admin")
        ordinary = self.client_for("user")
        expected = self.rows("SELECT count(*), count(*) FILTER (WHERE archive_status='published') FROM digital_work")[0]
        self.assertEqual(admin.get("/api/reports/dashboard").json["totals"]["works"], expected[0])
        self.assertEqual(ordinary.get("/api/reports/dashboard").json["totals"]["works"], expected[1])
        self.assertEqual(admin.get("/api/reports/summary").status_code, 200)
        self.assertEqual(ordinary.get("/api/reports/summary").status_code, 403)
