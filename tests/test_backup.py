"""用 sqlite3 Backup API 备份 WAL 测试库并恢复到独立文件。"""

from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from db import PROJECT_ROOT, connect_db, write_transaction
from db_cases import DatabaseCase, add_review, issue_license, submit_application
from scripts.init_db import REQUIRED_OBJECTS


class BackupTests(DatabaseCase):
    def test_backup_restore_keeps_schema_data_and_operational_triggers(self):
        self.db.execute("PRAGMA wal_autocheckpoint=0")
        with write_transaction(self.db):
            aid = submit_application(self.db, 1)
            add_review(self.db, aid, "approved")
            issue_license(self.db, aid)
        self.assertGreater(Path(str(self.database) + "-wal").stat().st_size, 0)

        directory = PROJECT_ROOT / "backups"
        directory.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=directory, prefix="stage6-") as folder:
            backup = Path(folder) / "snapshot.db"
            restore = Path(folder) / "restored.db"
            with closing(connect_db(backup)) as saved:
                self.db.backup(saved)
                with closing(connect_db(restore)) as restored:
                    saved.backup(restored)
            self.assertTrue(backup.is_file() and restore.is_file())

            with closing(connect_db(restore)) as recovered:
                schema = """SELECT type,name,tbl_name,sql FROM sqlite_schema
                            WHERE name NOT GLOB 'sqlite_*' ORDER BY type,name"""
                self.assertEqual(recovered.execute(schema).fetchall(), self.db.execute(schema).fetchall())
                for name in (*REQUIRED_OBJECTS["table"], *REQUIRED_OBJECTS["view"]):
                    with self.subTest(object=name):
                        query = "SELECT * FROM " + name
                        self.assertEqual(Counter(map(tuple, recovered.execute(query))),
                                         Counter(map(tuple, self.db.execute(query))))
                self.assertEqual([row[0] for row in recovered.execute("PRAGMA integrity_check")], ["ok"])
                self.assertEqual(recovered.execute("PRAGMA foreign_key_check").fetchall(), [])
                original_logs = recovered.execute("SELECT count(*) FROM operation_log").fetchone()[0]
                new_application = submit_application(recovered, 2)
                self.assertEqual(recovered.execute("SELECT application_id FROM v_pending_reviews").fetchone()[0],
                                 new_application)
                self.assertEqual(recovered.execute("SELECT count(*) FROM operation_log").fetchone()[0], original_logs + 1)
                self.assertEqual(self.rows("SELECT count(*) FROM authorization_application"), [(1,)])
