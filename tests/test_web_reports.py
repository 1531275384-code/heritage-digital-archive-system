from datetime import datetime, timedelta, timezone

from web_helpers import WebCase


class ReportTests(WebCase):
    def test_live_sql_statistics_filters_and_log_source(self):
        admin = self.client_for("admin")
        regular = self.client_for("user")
        expert = self.client_for("expert")
        self.assertEqual(regular.get("/api/reports/summary").status_code, 403)
        self.assertEqual(expert.get("/api/reports/logs").status_code, 403)
        starting = admin.get("/api/reports/summary").json
        self.assertEqual(starting["totals"], {"projects": 2, "inheritors": 2, "works": 3, "events": 0})
        self.assertIsNone(starting["applications"]["approval_rate_pct"])
        today = datetime.now(timezone.utc).date()
        for decision in ("approved", "rejected", None):
            submitted = self.mutate(regular, "post", "/api/authorizations", {
                "work_id": 1, "purpose": "统计测试", "usage_scope": "校内",
                "requested_start_on": (today + timedelta(days=1)).isoformat(),
                "requested_end_on": (today + timedelta(days=5)).isoformat(),
            })
            self.assertEqual(submitted.status_code, 201, submitted.json)
            if decision:
                path = f"/api/authorizations/{submitted.json['application_id']}/review"
                result = self.mutate(expert, "post", path, {"decision": decision, "review_note": "模拟决定"})
                self.assertEqual(result.status_code, 200, result.json)

        for year in (2031, 2031, 2032):
            response = self.mutate(admin, "post", "/api/events", {
                "event_name": "活动", "event_type": "lecture", "venue": "讲堂",
                "starts_at": f"{year}-01-01 10:00:00", "ends_at": f"{year}-01-01 11:00:00",
            })
            self.assertEqual(response.status_code, 201, response.json)
        report = admin.get("/api/reports/summary?min_events=2").json
        self.assertEqual(report["applications"], {
            "pending": 1, "approved": 1, "rejected": 1, "withdrawn": 0, "decided": 2, "approval_rate_pct": 50.0,
        })
        self.assertEqual(report["totals"]["events"], 3)
        self.assertEqual(report["annual_events"], [{"year": 2031, "event_count": 2}])
        self.assertEqual(sum(row["project_count"] for row in report["categories"]), 2)
        self.assertEqual(report["regions"][0]["subtree_project_count"], 2)
        audit = admin.get("/api/reports/logs?source=sqlite_trigger").json
        self.assertEqual(audit["total"], 6)
        self.assertTrue(all(r["source"] == "sqlite_trigger" and r["detail"] for r in audit["items"]))
        web_log = admin.get("/api/reports/logs?source=web&actor_id=1").json
        self.assertEqual(web_log["items"][0]["actor_name"], "lab_admin")
