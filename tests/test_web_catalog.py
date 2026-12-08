from contextlib import closing

from db import connect_db, write_transaction
from scripts.init_db import SQL_DIR, SQL_FILES, execute_sql_file, initialize
from web_helpers import WebCase


class CatalogTests(WebCase):
    def test_projects_filter_paginate_own_scope_and_audit(self):
        visitor = self.app.test_client()
        results = visitor.get("/api/projects?q=云箔&region_id=1&category=传统技艺&level=省级&per_page=1")
        self.assertEqual(results.status_code, 200, results.json)
        self.assertEqual(results.json["total"], 1)
        self.assertEqual([p["project_id"] for p in results.json["items"]], [1])
        self.assertEqual(visitor.get("/api/projects?page=2&per_page=1").json["items"][0]["project_id"], 2)
        self.assertEqual(visitor.get("/api/projects?q=%27%20OR%201%3D1").json["total"], 0)
        inheritor = self.client_for("inheritor")
        self.assertEqual(inheritor.get("/api/projects").json["total"], 1)
        self.assertEqual(inheritor.get("/api/projects/2").status_code, 404)
        self.assertEqual(self.mutate(inheritor, "patch", "/api/projects/1", {"project_name": "越权"}).status_code, 403)
        admin = self.client_for("admin")
        created = self.mutate(admin, "post", "/api/projects", {
            "project_name": "模拟新目录", "region_id": 1, "category": "曲艺", "level": "县级",
        })
        self.assertEqual(created.status_code, 201, created.json)
        pid = created.json["project_id"]
        url = f"/api/projects/{pid}"
        self.assertEqual(self.mutate(admin, "patch", url, {"project_name": "模拟新名称"}).json["project_name"], "模拟新名称")
        self.assertEqual(self.mutate(admin, "delete", "/api/projects/1").status_code, 409)
        self.assertEqual(self.mutate(admin, "delete", url).status_code, 204)
        self.assertEqual(visitor.get(url).status_code, 404)
        self.assertEqual(self.rows("SELECT action FROM operation_log WHERE target_key=? AND action LIKE 'web.project.%' ORDER BY log_id", (str(pid),)),
                         [("web.project.create",),("web.project.update",),("web.project.delete",)])

    def test_person_level_affiliation_protection_and_technique_crud(self):
        admin = self.client_for("admin")
        ordinary = self.client_for("user")
        result = self.mutate(admin, "post", "/api/inheritors", {"full_name": "虚构新传承人", "inheritor_level": "县级"})
        self.assertEqual(result.status_code, 201, result.json)
        iid = result.json["inheritor_id"]
        person = f"/api/inheritors/{iid}"
        self.assertEqual(self.mutate(admin, "patch", person, {"inheritor_level": "市级"}).json["inheritor_level"], "市级")
        self.assertEqual(ordinary.get("/api/inheritors?level=市级").json["total"], 1)
        self.assertEqual(ordinary.get("/api/inheritors/1").json["projects"][0]["project_id"], 1)
        self.assertEqual(self.mutate(admin, "delete", "/api/inheritors/1").status_code, 409)
        self.assertEqual(self.mutate(admin, "delete", person).status_code, 204)

        affiliation = self.mutate(admin, "put", "/api/projects/1/inheritors", {
            "inheritors": [{"inheritor_id": 1, "participation_role": "教授"}, {"inheritor_id": 2, "participation_role": "协作"}],
        })
        self.assertEqual(len(affiliation.json["inheritors"]), 2)
        self.assertEqual(self.mutate(admin, "put", "/api/projects/1/inheritors", {"inheritors": []}).status_code, 409)
        self.assertEqual(len(admin.get("/api/projects/1").json["inheritors"]), 2)

        fields = {"project_id": 1, "technique_name": "模拟编织"}
        self.assertEqual(self.mutate(ordinary, "post", "/api/techniques", fields).status_code, 403)
        result = self.mutate(admin, "post", "/api/techniques", fields)
        self.assertEqual(result.status_code, 201, result.json)
        url = f"/api/techniques/{result.json['technique_id']}"
        self.assertEqual(ordinary.get(url).json["project_code"], "PRJ-000001")
        self.assertEqual(self.mutate(admin, "patch", url, {"project_id": 2}).json["project_code"], "PRJ-000002")
        self.assertEqual(admin.get("/api/techniques?project_id=2").json["total"], 1)
        self.assertEqual(self.mutate(admin, "delete", url).status_code, 204)
        self.assertEqual(ordinary.get(url).status_code, 404)

    def test_version_one_data_survives_additive_migration(self):
        old_path = self.database.with_name("legacy.db")
        with closing(connect_db(old_path)) as db:
            with write_transaction(db):
                for name in SQL_FILES:
                    execute_sql_file(db, SQL_DIR / name)
                db.execute("INSERT INTO inheritor(inheritor_code, full_name) VALUES (?, ?)", ("IHR-000001", "原有虚构档案"))
                db.execute("PRAGMA user_version=1")
        self.assertFalse(initialize(old_path))
        with closing(connect_db(old_path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
            self.assertEqual(tuple(db.execute("SELECT full_name, inheritor_level FROM inheritor").fetchone()),
                             ("原有虚构档案", "未定级"))
