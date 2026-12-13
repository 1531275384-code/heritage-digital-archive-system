"""核对接口身份和归属校验、SQL 字面输入及作品元数据边界。"""

from io import BytesIO

from db_cases import request_payload
from web_helpers import WebCase


class RouteSecurityTests(WebCase):
    def test_anonymous_and_regular_roles_are_enforced_at_http_boundary(self):
        visitor = self.app.test_client()
        ordinary = self.client_for("user")
        self.assertEqual(visitor.get("/ui/account").location, "/login")
        self.assertEqual(visitor.get("/api/users").status_code, 401)
        for route in ("/ui/statistics", "/ui/reviews", "/api/reports/summary", "/api/users", "/api/authorizations/pending"):
            with self.subTest(route=route):
                self.assertEqual(ordinary.get(route).status_code, 403)
        self.assertEqual(self.mutate(ordinary, "patch", "/api/projects/1", {"project_name": "测试"}).status_code, 403)
        self.assertEqual(self.mutate(ordinary, "patch", "/api/users/5", {"is_active": 0}).status_code, 403)
        self.assertEqual(self.rows("SELECT is_active FROM system_user WHERE user_id=5"), [(1,)])

    def test_ownership_is_enforced_on_reviews_withdrawals_and_works(self):
        applicant = self.client_for("user")
        other = self.client_for("other")
        other_creator = self.client_for("second")
        application = self.mutate(applicant, "post", "/api/authorizations", request_payload())
        self.assertEqual(application.status_code, 201)
        path = f"/api/authorizations/{application.json['application_id']}"
        self.assertEqual(self.mutate(applicant, "post", path + "/review", {
            "decision": "approved", "review_note": "测试",
        }).status_code, 403)
        self.assertEqual(self.mutate(other, "post", path + "/withdraw").status_code, 404)
        self.assertEqual(self.mutate(other_creator, "patch", "/api/works/2", {"title": "测试"}).status_code, 404)
        self.assertEqual(self.rows("SELECT status FROM v_application_status"), [("pending",)])
        self.assertEqual(self.rows("SELECT count(*) FROM review_record"), [(0,)])
        self.assertEqual(self.rows("SELECT title FROM digital_work WHERE work_id=2"), [("草稿甲",)])

    def test_punctuation_in_text_is_literal_and_invalid_id_is_rejected(self):
        admin = self.client_for("admin")
        literal = "模拟书名 O'Neill 100%_版"
        response = self.mutate(admin, "post", "/api/projects", {
            "project_name": literal, "region_id": 1, "category": "传统技艺", "level": "省级",
        })
        self.assertEqual(response.status_code, 201)
        result = admin.get("/api/projects", query_string={"q": "O'Neill 100%_"})
        self.assertEqual([row["project_name"] for row in result.json["items"]], [literal])
        self.assertEqual(admin.get("/api/projects", query_string={"q": "%"}).json["total"], 1)
        self.assertEqual(admin.get("/api/projects", query_string={"region_id": "非整数"}).status_code, 400)
        self.assertEqual(self.rows("SELECT project_name FROM ich_project ORDER BY project_id"),
                         [("模拟云箔",), ("模拟纸纹",), (literal,)])

    def test_media_type_size_and_multipart_rejection_preserve_work_rows(self):
        owner = self.client_for("inheritor")
        regular = self.client_for("user")
        token = owner.get("/api/session").json["csrf_token"]
        data = {"project_id": 1, "title": "上传边界测试", "summary": "元数据", "media_type": "image"}
        self.assertEqual(self.mutate(owner, "post", "/api/works", {
            **data, "media_type": "unsupported",
        }).status_code, 400)
        self.assertEqual(self.mutate(owner, "post", "/api/works", {
            **data, "storage_path": "invalid name.png",
        }).status_code, 400)
        self.assertEqual(self.mutate(owner, "post", "/api/works", {
            **data, "summary": "x" * (65 * 1024),
        }).status_code, 413)
        self.assertEqual(owner.post("/api/works", data={"file": (BytesIO(b"fixture"), "sample.png")},
                                    headers={"X-CSRF-Token": token}).status_code, 415)
        self.assertEqual(owner.post("/api/works/upload", headers={"X-CSRF-Token": token}).status_code, 404)
        self.assertNotIn("storage_path", regular.get("/api/works/1").json)
        self.assertEqual(self.rows("SELECT count(*) FROM digital_work"), [(3,)])
