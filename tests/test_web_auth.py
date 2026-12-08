import secrets

from web_helpers import WebCase, _LOGIN_VALUE


class AuthTests(WebCase):
    def test_csrf_login_failure_rotation_logout_and_audit(self):
        client = self.app.test_client()
        payload = {"username": "lab_user", "password": _LOGIN_VALUE}
        self.assertEqual(client.post("/api/login", json=payload).status_code, 400)
        old = client.get("/api/session").json["csrf_token"]
        self.assertEqual(self.mutate(client, "post", "/api/login", {
            **payload, "password": secrets.token_urlsafe(24),
        }).status_code, 401)
        success = self.mutate(client, "post", "/api/login", payload)
        self.assertEqual(success.status_code, 200)
        self.assertNotEqual(old, success.json["csrf_token"])
        self.assertEqual(client.post("/api/logout", headers={"X-CSRF-Token": old}).status_code, 400)
        self.assertEqual(self.mutate(client, "post", "/api/logout").status_code, 200)
        self.assertIsNone(client.get("/api/session").json["user"])
        self.assertEqual(self.rows("SELECT actor_id,action FROM operation_log"), [(3,"web.user.login")])

    def test_html_form_redirects(self):
        client = self.app.test_client()
        self.assertIn("csrf_token", client.get("/login").get_data(as_text=True))
        csrf = client.get("/api/session").json["csrf_token"]
        response = client.post("/login", data={
            "username": "lab_user", "password": _LOGIN_VALUE, "csrf_token": csrf,
        })
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/")
        self.assertIn("lab_user", client.get("/").get_data(as_text=True))

    def test_user_admin_only_and_deactivation_rechecks_database(self):
        ordinary = self.client_for("user")
        admin = self.client_for("admin")
        self.assertEqual(ordinary.get("/api/users/1").status_code, 403)
        self.assertEqual(self.mutate(ordinary, "patch", "/api/users/1", {"is_active": 0}).status_code, 403)
        new_account = self.mutate(admin, "post", "/api/users", {
            "username": "test_account", "password": secrets.token_urlsafe(24), "role": "user",
        })
        self.assertEqual(new_account.status_code, 201)
        self.assertNotIn("password_hash", new_account.json)
        self.assertEqual(self.mutate(admin, "patch", "/api/users/3", {"is_active": 0}).status_code, 200)
        self.assertIsNone(ordinary.get("/api/session").json["user"])
        self.assertEqual(ordinary.get("/api/users").status_code, 401)
        self.assertEqual(self.mutate(admin, "patch", "/api/users/1", {"is_active": 0}).status_code, 400)
