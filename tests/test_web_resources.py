from web_helpers import WebCase


class ResourceTests(WebCase):
    def test_work_visibility_ownership_and_lifecycle(self):
        regular = self.client_for("user")
        owner = self.client_for("inheritor")
        other = self.client_for("second")
        admin = self.client_for("admin")
        self.assertEqual(regular.get("/api/works").json["total"], 2)
        self.assertEqual(regular.get("/api/works/2").status_code, 404)
        self.assertNotIn("storage_path", regular.get("/api/works/1").json)
        self.assertEqual(owner.get("/api/works").json["total"], 2)
        self.assertEqual(other.get("/api/works/2").status_code, 404)
        self.assertEqual(self.mutate(other, "delete", "/api/works/2").status_code, 404)

        fields = {"project_id": 1, "title": "模拟档案", "summary": "演示描述", "media_type": "image"}
        self.assertEqual(self.mutate(regular, "post", "/api/works", fields).status_code, 403)
        self.assertEqual(self.mutate(owner, "post", "/api/works", {**fields, "creator_id": 2}).status_code, 403)
        self.assertEqual(self.mutate(owner, "post", "/api/works", {**fields, "project_id": 2}).status_code, 409)
        self.assertEqual(self.mutate(owner, "post", "/api/works", {**fields, "storage_path": "../outside"}).status_code, 400)
        created = self.mutate(owner, "post", "/api/works", fields)
        self.assertEqual(created.status_code, 201, created.json)
        self.assertEqual(created.json["creator_id"], 1)
        self.assertEqual(created.json["project_code"], "PRJ-000001")
        url = f"/api/works/{created.json['work_id']}"
        self.assertEqual(self.mutate(owner, "patch", url, {"title": "草稿修订"}).json["title"], "草稿修订")
        self.assertEqual(self.mutate(owner, "patch", url + "/status", {"archive_status": "published"}).status_code, 403)
        self.assertEqual(self.mutate(admin, "patch", url + "/status", {"archive_status": "published"}).status_code, 200)
        self.assertEqual(regular.get(url).json["title"], "草稿修订")
        self.assertEqual(self.mutate(owner, "patch", url, {"title": "重复编辑"}).status_code, 409)
        self.assertEqual(self.mutate(admin, "delete", url).status_code, 409)
        self.assertEqual(self.mutate(admin, "patch", url + "/status", {"archive_status": "archived"}).status_code, 200)
        self.assertEqual(regular.get(url).status_code, 404)
        self.assertEqual(self.mutate(owner, "delete", "/api/works/2").status_code, 204)
        self.assertEqual(self.rows("SELECT actor_id,action FROM operation_log WHERE target_type='digital_work' AND target_key=? ORDER BY log_id",
                                   (str(created.json["work_id"]),)),
                         [(4,"web.work.create"), (4,"web.work.update"), (1,"web.work.status"), (1,"web.work.status")])

    def test_event_filters_and_atomic_link_update(self):
        admin = self.client_for("admin")
        regular = self.client_for("user")
        data = {
            "event_name": "模拟跨日活动", "event_type": "exhibition", "venue": "课程展台",
            "starts_at": "2030-05-01 23:00:00", "ends_at": "2030-05-02 08:00:00",
            "project_ids": [1, 2],
        }
        self.assertEqual(self.mutate(regular, "post", "/api/events", data).status_code, 403)
        result = self.mutate(admin, "post", "/api/events", data)
        self.assertEqual(result.status_code, 201, result.json)
        path = f"/api/events/{result.json['event_id']}"
        self.assertEqual([p["project_id"] for p in regular.get(path).json["projects"]], [1, 2])
        self.assertEqual(regular.get("/api/events?from=2030-05-02&to=2030-05-02&event_type=exhibition").json["total"], 1)
        self.assertEqual(regular.get("/api/events?to=2030-04-30").json["total"], 0)
        self.assertEqual(self.mutate(admin, "patch", path, {"venue": "不应保存", "project_ids": [999]}).status_code, 409)
        self.assertEqual(regular.get(path).json["venue"], "课程展台")
        self.assertEqual([p["project_id"] for p in regular.get(path).json["projects"]], [1, 2])
        update = self.mutate(admin, "patch", path, {"venue": "模拟二号展台", "project_ids": [2]})
        self.assertEqual(update.json["venue"], "模拟二号展台")
        self.assertEqual([p["project_id"] for p in update.json["projects"]], [2])
