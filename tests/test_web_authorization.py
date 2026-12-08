from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from web_helpers import WebCase


class AuthorizationTests(WebCase):
    def apply(self, client, work=1):
        today = datetime.now(timezone.utc).date()
        return self.mutate(client, "post", "/api/authorizations", {
            "work_id": work, "purpose": "课程教学", "usage_scope": "仅课程展示",
            "requested_start_on": (today + timedelta(days=2)).isoformat(),
            "requested_end_on": (today + timedelta(days=12)).isoformat(),
        })

    def test_approval_visibility_and_license_trace(self):
        requester = self.client_for("user")
        outsider = self.client_for("other")
        creator = self.client_for("inheritor")
        other_creator = self.client_for("second")
        expert = self.client_for("expert")
        admin = self.client_for("admin")

        self.assertEqual(self.apply(requester, work=2).status_code, 404)
        self.assertEqual(self.apply(creator).status_code, 403)
        created = self.apply(requester)
        self.assertEqual(created.status_code, 201, created.json)
        self.assertEqual(created.json["status"], "pending")
        aid = created.json["application_id"]
        url = f"/api/authorizations/{aid}"
        self.assertEqual(outsider.get(url).status_code, 404)
        self.assertEqual(other_creator.get(url).status_code, 404)
        self.assertEqual(creator.get(url).status_code, 200)
        self.assertEqual(requester.get("/api/authorizations/pending").status_code, 403)
        self.assertEqual(expert.get("/api/authorizations/pending").json["total"], 1)
        decision = {"decision": "approved", "review_note": "课程用途符合范围"}
        self.assertEqual(self.mutate(requester, "post", url + "/review", decision).status_code, 403)
        self.assertEqual(self.mutate(admin, "post", url + "/review", decision).status_code, 403)
        approved = self.mutate(expert, "post", url + "/review", decision)
        self.assertEqual(approved.status_code, 200, approved.json)
        self.assertEqual(approved.json["status"], "approved")
        license_url = "/api/authorizations/licenses/" + approved.json["license_no"]
        self.assertEqual(requester.get(license_url).json["application_id"], aid)
        self.assertEqual(outsider.get(license_url).status_code, 404)
        self.assertEqual(self.mutate(expert, "post", url + "/review", decision).status_code, 409)
        self.assertEqual(admin.get("/api/authorizations?status=approved").json["total"], 1)
        logs = requester.get(url + "/history").json["items"]
        self.assertEqual([r["action"] for r in logs], ["application.pending","application.approved","license.issue"])
        self.assertTrue(all(r["detail"] and r["source"] == "sqlite_trigger" for r in logs))
        self.assertEqual(self.rows("SELECT count(*) FROM license_record"), [(1,)])

    def test_rejection_withdraw_and_snapshot_protection(self):
        requester = self.client_for("user")
        expert = self.client_for("expert")
        outsider = self.client_for("other")
        original = self.apply(requester).json
        url = f"/api/authorizations/{original['application_id']}"
        self.assertEqual(self.mutate(outsider, "post", url + "/withdraw").status_code, 404)
        result = self.mutate(expert, "post", url + "/review", {"decision": "rejected", "review_note": "范围需补充"})
        self.assertEqual(result.json["status"], "rejected")
        self.assertIsNone(result.json["license_no"])
        self.assertEqual(self.rows("SELECT count(*) FROM license_record"), [(0,)])
        self.assertEqual(self.mutate(requester, "post", url + "/withdraw").status_code, 409)
        pending = self.apply(requester).json
        withdrawn = f"/api/authorizations/{pending['application_id']}"
        self.assertEqual(self.mutate(requester, "post", withdrawn + "/withdraw").json["status"], "withdrawn")
        self.assertEqual(self.mutate(expert, "post", withdrawn + "/review", {
            "decision": "approved", "review_note": "课程用途",
        }).status_code, 409)
        self.assertEqual(self.rows("SELECT application_id,decision FROM review_record"), [(original["application_id"], "rejected")])

    def test_license_constraint_failure_rolls_back_and_allows_retry(self):
        requester = self.client_for("user")
        expert = self.client_for("expert")
        aid = self.apply(requester).json["application_id"]
        url = f"/api/authorizations/{aid}"
        decision = {"decision": "approved", "review_note": "课堂使用"}
        with patch("services.authorization_service.next_code", return_value="invalid"):
            self.assertEqual(self.mutate(expert, "post", url + "/review", decision).status_code, 409)
        self.assertEqual(requester.get(url).json["status"], "pending")
        self.assertEqual(self.rows("SELECT count(*) FROM review_record"), [(0,)])
        self.assertEqual(self.rows("SELECT count(*) FROM license_record"), [(0,)])
        self.assertEqual([r["action"] for r in requester.get(url + "/history").json["items"]], ["application.pending"])
        self.assertEqual(self.mutate(expert, "post", url + "/review", decision).status_code, 200)

    def test_concurrent_reviews_commit_only_once(self):
        requester = self.client_for("user")
        experts = [self.client_for("expert"), self.client_for("reviewer")]
        aid = self.apply(requester).json["application_id"]
        uri = f"/api/authorizations/{aid}/review"
        with ThreadPoolExecutor(2) as executor:
            responses = list(executor.map(lambda client: self.mutate(
                client, "post", uri, {"decision": "approved", "review_note": "课堂使用"},
            ).status_code, experts))
        self.assertEqual(sorted(responses), [200,409])
        self.assertEqual(self.rows("SELECT count(*) FROM review_record"), [(1,)])
        self.assertEqual(self.rows("SELECT count(*) FROM license_record"), [(1,)])
        self.assertEqual(self.rows("SELECT count(*) FROM operation_log WHERE action='license.issue'"), [(1,)])
