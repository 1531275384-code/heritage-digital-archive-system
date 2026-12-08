from contextlib import closing
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import unittest

from werkzeug.security import generate_password_hash

from app import create_app
from db import connect_db, write_transaction
from scripts.init_db import initialize


_LOGIN_VALUE = secrets.token_urlsafe(18)
_HASHED_VALUE = generate_password_hash(_LOGIN_VALUE)


class WebCase(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "test.db"
        initialize(self.database)
        with closing(connect_db(self.database)) as db:
            with write_transaction(db):
                db.execute("INSERT INTO region(region_id,region_code,region_name,region_level) VALUES (1,'RGN-000001','模拟省','province')")
                db.execute("INSERT INTO region VALUES (2,'RGN-000002','模拟市','city',1)")
                db.executemany("INSERT INTO inheritor(inheritor_id,inheritor_code,full_name) VALUES (?,?,?)",
                               [(1,"IHR-000001","虚构甲"),(2,"IHR-000002","虚构乙")])
                db.executemany("""INSERT INTO ich_project(project_id,project_code,project_name,region_id,category,level)
                                     VALUES (?,?,?,?,?,?)""",
                               [(1,"PRJ-000001","模拟云箔",1,"传统技艺","省级"),(2,"PRJ-000002","模拟纸纹",2,"传统美术","市级")])
                db.executemany("INSERT INTO project_inheritor VALUES (?,?,?)", [(1,1,"示范"),(2,2,"示范")])
                db.executemany("""INSERT INTO system_user(user_id,username,password_hash,role,inheritor_id)
                                     VALUES (?,?,?,?,?)""", [
                    (1,"lab_admin",_HASHED_VALUE,"admin",None),(2,"lab_expert",_HASHED_VALUE,"expert",None),
                    (3,"lab_user",_HASHED_VALUE,"user",None),(4,"lab_inheritor",_HASHED_VALUE,"inheritor",1),
                    (5,"lab_other",_HASHED_VALUE,"user",None),(6,"lab_second",_HASHED_VALUE,"inheritor",2),
                    (7,"lab_reviewer",_HASHED_VALUE,"expert",None),
                ])
                db.executemany("""INSERT INTO digital_work(work_id,work_code,project_id,creator_id,title,
                                   media_type,summary,storage_path,uploaded_at) VALUES (?,?,?,?,?,?,?,?,?)""",
                               [(1,"WRK-000001",1,1,"公开甲", "image","模拟","demo/1.png","2026-01-01 00:00:00"),
                                (2,"WRK-000002",1,1,"草稿甲", "image","模拟","demo/2.png","2026-01-01 00:00:00"),
                                (3,"WRK-000003",2,2,"公开乙", "image","模拟","demo/3.png","2026-01-01 00:00:00")])
                db.execute("UPDATE digital_work SET archive_status='published' WHERE work_id IN (1,3)")
        self.app = create_app({"TESTING": True, "DATABASE": self.database})

    def client_for(self, role):
        client = self.app.test_client()
        response = self.mutate(client, "post", "/api/login", {"username": f"lab_{role}", "password": _LOGIN_VALUE})
        self.assertEqual(response.status_code, 200, response.json)
        return client

    def mutate(self, client, method, url, data=None):
        csrf = client.get("/api/session").json["csrf_token"]
        return client.open(url, method=method.upper(), json=data, headers={"X-CSRF-Token": csrf})

    def rows(self, sql, params=()):
        with closing(connect_db(self.database)) as db:
            return [tuple(row) for row in db.execute(sql, params)]
