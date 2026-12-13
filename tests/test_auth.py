"""Flask 会话、口令和 CSRF 的防御性回归检查。"""

import secrets

from werkzeug.security import check_password_hash

from web_helpers import WebCase, _LOGIN_VALUE


class AuthenticationTests(WebCase):
    def test_chinese_username_password_hash_and_session(self):
        administrator = self.client_for("admin")
        password = secrets.token_urlsafe(18)
        created = self.mutate(administrator, "post", "/api/users",
                              {"username": "测试", "password": password, "role": "user"})
        self.assertEqual(created.status_code, 201)
        user_id = created.json["user_id"]
        stored = self.rows("SELECT password_hash FROM system_user WHERE user_id=?", (user_id,))[0][0]
        self.assertNotEqual(stored, password)
        self.assertTrue(stored.startswith("scrypt:"))
        self.assertTrue(check_password_hash(stored, password))
        self.assertNotIn("password_hash", created.json)
        visitor = self.app.test_client()
        with visitor:
            before_login = visitor.get("/api/session").json["csrf_token"]
            wrong = visitor.post("/api/login", json={"username": "测试", "password": secrets.token_urlsafe(18)},
                                 headers={"X-CSRF-Token": before_login})
            self.assertEqual(wrong.status_code, 401)
            login = visitor.post("/login", data={
                "username": "测试", "password": password, "csrf_token": before_login,
            })
            self.assertEqual(login.status_code, 303)
            cookie = login.headers.get("Set-Cookie")
            self.assertIn("HttpOnly", cookie)
            self.assertIn("SameSite=Lax", cookie)
            session = visitor.get("/api/session").json
            self.assertEqual(session["user"]["username"], "测试")
            self.assertEqual(session["user"]["role"], "user")
            self.assertNotEqual(session["csrf_token"], before_login)
            self.assertNotIn("password_hash", session["user"])

    def test_invalid_and_cross_session_csrf_leave_database_unchanged(self):
        admin = self.client_for("admin")
        other_session = self.client_for("admin")
        data = {"project_name": "模拟校验项目", "region_id": 1, "category": "传统技艺", "level": "省级"}
        token = other_session.get("/api/session").json["csrf_token"]
        for headers in ({}, {"X-CSRF-Token": token}):
            self.assertEqual(admin.post("/api/projects", json=data, headers=headers).status_code, 400)
        self.assertEqual(self.rows("SELECT count(*) FROM ich_project"), [(2,)])
        self.assertEqual(self.mutate(admin, "post", "/api/projects", data).status_code, 201)

    def test_password_change_revokes_existing_session_and_old_password(self):
        administrator = self.client_for("admin")
        user = self.client_for("user")
        replacement = secrets.token_urlsafe(24)
        self.assertEqual(self.mutate(administrator, "patch", "/api/users/3", {"password": replacement}).status_code, 200)
        self.assertIsNone(user.get("/api/session").json["user"])
        self.assertEqual(user.get("/ui/account").status_code, 302)
        self.assertEqual(self.mutate(user, "post", "/api/login", {
            "username": "lab_user", "password": _LOGIN_VALUE,
        }).status_code, 401)
        self.assertEqual(self.mutate(user, "post", "/api/login", {
            "username": "lab_user", "password": replacement,
        }).status_code, 200)
