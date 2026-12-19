from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from db_cases import request_payload
from web_helpers import WebCase

SAMPLES = Path(__file__).resolve().parents[1] / "data/samples"


class WebIntegrationTests(WebCase):
    def upload(self, client, files, fmt="json", *, csrf=True):
        token = client.get("/api/session").json["csrf_token"]
        return client.post("/api/data/import", data={
            "format": fmt, "files": [(BytesIO(raw), name) for name, raw in files]
        }, headers={"X-CSRF-Token": token} if csrf else {})

    def test_admin_import_and_publication_refresh_live_search_then_authorize(self):
        admin, user, expert = (self.client_for(role) for role in ("admin", "user", "expert"))
        files = [("catalog.json", (SAMPLES / "json/catalog-web-v2.json").read_bytes())]
        params = {"q": "榆影纸纹"}
        before = user.get("/api/search", query_string=params).json
        response = self.upload(admin, files)
        self.assertEqual(response.status_code, 201, response.json)
        self.assertEqual(response.json["inserted"], 6)
        wid = response.json["draft_works"][0]["id"]
        self.assertEqual(user.get(f"/api/works/{wid}/context").status_code, 404)
        self.assertEqual(user.get("/api/search", query_string=params).json["index_version"], before["index_version"])
        self.assertEqual(self.mutate(admin, "patch", f"/api/works/{wid}/status", {"archive_status": "published"}).status_code, 200)
        search = user.get("/api/search", query_string=params).json
        self.assertNotEqual(search["index_version"], before["index_version"])
        self.assertEqual(search["items"][0]["work_id"], wid)
        context = user.get(f"/api/works/{wid}/context").json
        project = context["project"]["project_id"]
        self.assertNotIn("storage_path", context["work"])
        self.assertEqual(context["techniques"]["total"], 1)
        self.assertEqual(user.get(f"/api/projects/{project}/sources").json["items"][0]["external_id"], "WEB-920001")
        self.assertTrue(user.get(f"/api/relations/work/{wid}").json["items"])
        self.assertIn("发起授权申请", user.get(f"/ui/works/{wid}").get_data(as_text=True))
        response = self.mutate(user, "post", "/api/authorizations", request_payload(wid))
        self.assertEqual(response.status_code, 201)
        application = response.json["application_id"]
        approved = self.mutate(expert, "post", f"/api/authorizations/{application}/review",
                               {"decision": "approved", "review_note": "核对通过"})
        self.assertEqual(approved.status_code, 200)
        self.assertTrue(approved.json["license_no"])
        url = f"/api/authorizations/{application}/evidence"
        self.assertEqual(user.get(url).json["checks"]["audit"]["status"], "verified")
        self.assertEqual(self.client_for("other").get(url).status_code, 404)

    def test_quality_batch_rollback_and_diagnostics(self):
        admin = self.client_for("admin")
        broken = json.loads((SAMPLES / "json/catalog-web-v2.json").read_text(encoding="utf8"))
        broken["works"][0]["inheritor_code"] = "IHR-999999"
        response = self.upload(admin, [("broken.json", json.dumps(broken).encode())])
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json["location"], "works[0]")
        self.assertEqual(self.rows("SELECT count(*) FROM ich_project WHERE project_code='PRJ-920001'"), [(0,)])
        self.assertEqual(self.rows("SELECT count(*) FROM project_source"), [(0,)])
        data = admin.get("/api/data/batches?per_page=1").json
        self.assertEqual(data["counts"]["rejected"], 1)
        self.assertEqual(data["quality"]["foreign_key_errors"], 0)
        self.assertEqual(data["items"][0]["quality_result"]["location"], "works[0]")
        self.assertEqual(self.rows("SELECT action FROM operation_log WHERE action='web.data.import'"), [("web.data.import",)])

    def test_csv_import_whitelist_role_and_csrf(self):
        files = [(p.name, p.read_bytes()) for p in (SAMPLES / "csv").glob("*.csv")]
        admin, user = self.client_for("admin"), self.client_for("user")
        self.assertEqual(self.upload(user, files, "csv").status_code, 403)
        self.assertEqual(self.upload(admin, files, "csv", csrf=False).status_code, 400)
        self.assertEqual(self.upload(admin, [("../bad.csv", b"")], "csv").status_code, 400)
        self.assertEqual(self.upload(admin, files, "csv").json["inserted"], 4)
        self.assertEqual(user.get("/ui/data").status_code, 403)
        self.assertEqual(user.get("/api/data/batches").status_code, 403)
        self.assertEqual(self.app.test_client().get("/api/works/1/context").status_code, 401)

    def test_search_pagination_and_asset_role(self):
        admin, user = self.client_for("admin"), self.client_for("user")
        page1 = user.get("/api/search", query_string={"q":"公开","per_page":1}).json
        page2 = user.get("/api/search", query_string={"q":"公开","per_page":1,"page":2}).json
        self.assertEqual(page1["total"], 2)
        self.assertNotEqual(page1["items"][0]["work_id"], page2["items"][0]["work_id"])
        with TemporaryDirectory() as path:
            root = Path(path)
            (root / "fixture.png").write_bytes(b"archive test")
            self.app.config["ARCHIVE_MEDIA_ROOT"] = root
            data = {"path":"fixture.png","version":1}
            self.assertEqual(self.mutate(user, "post", "/api/works/1/assets", data).status_code, 403)
            self.assertEqual(self.mutate(admin, "post", "/api/works/1/assets", data).status_code, 201)
            assets = user.get("/api/works/1/context").json["assets"]
            self.assertEqual(assets["total"], 1)
            self.assertNotIn("relative_path", assets["items"][0])
            endpoint = "/api/works/1/assets/1/verify"
            self.assertEqual(self.mutate(user, "post", endpoint).status_code, 403)
            self.assertEqual(self.mutate(admin, "post", endpoint).json["status"], "matched")
            (root / "fixture.png").unlink()
            self.assertEqual(self.mutate(admin, "post", endpoint).json["status"], "missing")
