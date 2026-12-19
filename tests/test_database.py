"""核心结构与常见 SQL 查询的实际结果。"""

from collections import Counter
from contextlib import closing

from db import connect_db, write_transaction
from db_cases import DatabaseCase
from scripts.init_db import MIGRATIONS, REQUIRED_OBJECTS, SCHEMA_VERSION, SQL_DIR, SQL_FILES, execute_sql_file, initialize
from web_helpers import _HASHED_VALUE


class DatabaseTests(DatabaseCase):
    def test_core_schema_and_integrity(self):
        objects = Counter(row[0] for row in self.db.execute(
            "SELECT type FROM sqlite_schema WHERE name NOT GLOB 'sqlite_*'"
        ))
        self.assertEqual(dict(objects), {kind: len(names) for kind, names in REQUIRED_OBJECTS.items()})
        self.assertEqual(objects["table"], 17)
        self.assertEqual(self.rows("PRAGMA user_version"), [(SCHEMA_VERSION,)])
        self.assertEqual([tuple(row) for row in self.db.execute("PRAGMA integrity_check")], [("ok",)])
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_select_where_and_order_have_exact_rows(self):
        self.assertEqual(self.rows("SELECT count(*), min(work_id), max(work_id) FROM digital_work"), [(3, 1, 3)])
        self.assertEqual(self.rows(
            "SELECT work_id,title FROM digital_work WHERE archive_status=? ORDER BY work_id DESC", ("published",)
        ), [(3, "公开乙"), (1, "公开甲")])

    def test_joins_preserve_cardinality_and_unmatched_parent(self):
        self.db.execute("""INSERT INTO ich_project(project_code,project_name,region_id,category,level)
                         VALUES ('PRJ-000003','模拟无作品项目',2,'传统美术','县级')""")
        self.assertEqual(self.rows("""
            SELECT w.work_id,p.project_code,i.full_name
            FROM digital_work w JOIN ich_project p USING(project_id) JOIN inheritor i ON i.inheritor_id=w.creator_id
            ORDER BY w.work_id
        """), [(1, "PRJ-000001", "虚构甲"), (2, "PRJ-000001", "虚构甲"), (3, "PRJ-000002", "虚构乙")])
        self.assertEqual(self.rows("""
            SELECT p.project_id,count(w.work_id) FROM ich_project p LEFT JOIN digital_work w USING(project_id)
            GROUP BY p.project_id ORDER BY p.project_id
        """), [(1, 2), (2, 1), (3, 0)])

    def test_subqueries_grouping_having_and_aggregates(self):
        self.assertEqual(self.rows("""
            SELECT project_id FROM ich_project p
            WHERE EXISTS (SELECT 1 FROM digital_work w WHERE w.project_id=p.project_id)
            ORDER BY project_id
        """), [(1,), (2,)])
        self.assertEqual(self.rows("""
            SELECT project_id,count(*) AS quantity,min(work_id),max(work_id)
            FROM digital_work GROUP BY project_id HAVING count(*) >= ? ORDER BY quantity DESC,project_id
        """, (2,)), [(1, 2, 1, 2)])

    def test_chinese_username_migration_preserves_reference_and_sequence(self):
        old_db = self.database.with_name("version4.db")
        with closing(connect_db(old_db)) as db:
            with write_transaction(db):
                for file in (*SQL_FILES, *(MIGRATIONS[version] for version in range(2, 5))):
                    execute_sql_file(db, SQL_DIR / file)
                db.execute("PRAGMA user_version=4")
                db.executemany("INSERT INTO system_user(user_id,username,password_hash,role) VALUES (?,?,?,'user')",
                               [(1, "old_user", _HASHED_VALUE), (9, "old_highest", _HASHED_VALUE)])
                db.execute("INSERT INTO operation_log(actor_id,action) VALUES (1,'test.migration')")
                db.execute("DELETE FROM system_user WHERE user_id=9")
        self.assertFalse(initialize(old_db))
        with closing(connect_db(old_db)) as db:
            db.execute("UPDATE system_user SET username='测试' WHERE user_id=1")
            issued_id = db.execute("INSERT INTO system_user(username,password_hash,role) VALUES ('测试员',?,'user')",
                                   (_HASHED_VALUE,)).lastrowid
            self.assertEqual(issued_id, 10)
            self.assertEqual(tuple(db.execute("""
                SELECT u.username,u.role FROM operation_log o JOIN system_user u ON u.user_id=o.actor_id
            """).fetchone()), ("测试", "user"))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
