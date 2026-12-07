"""模拟数据、重置保护和导出的 SQLite 集成测试。"""

from contextlib import closing
import csv
from pathlib import Path
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

from werkzeug.security import check_password_hash

from db import connect_db
from scripts.export_data import EXPORT_COLUMNS, export_database, spreadsheet_cell
from scripts.seed_data import seed_database, verify_database
from scripts.seed_validation import TARGET_COUNTS, TARGET_STATES, dataset_digest, row_counts


def inspect_schema(database: Path) -> list[tuple]:
    with closing(connect_db(database)) as connection:
        return [tuple(row) for row in connection.execute(
            "SELECT type, name, sql FROM sqlite_schema ORDER BY type, name"
        )]


class SeedIntegrationTests(unittest.TestCase):
    def test_repeatability_reset_and_export(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            database = root / "first.db"
            first = seed_database(database)
            second = seed_database(root / "independent.db")
            self.assertEqual(first.report.counts, TARGET_COUNTS)
            self.assertEqual(first.report.states, TARGET_STATES)
            self.assertEqual(first.report.fingerprint, second.report.fingerprint)

            with self.assertRaisesRegex(RuntimeError, "已有数据"):
                seed_database(database)
            schema = inspect_schema(database)
            with closing(connect_db(database)) as connection:
                original_full_digest = dataset_digest(connection, include_hashes=True)

            # 模拟凭据文件无法写入。应回到重置前的行与哈希。
            with patch("scripts.seed_data.save_credentials", side_effect=OSError("injected write failure")):
                with self.assertRaises(OSError):
                    seed_database(database, reset=True)
            with closing(connect_db(database)) as connection:
                self.assertEqual(dataset_digest(connection, include_hashes=True), original_full_digest)

            reset = seed_database(database, reset=True)
            self.assertEqual(inspect_schema(database), schema)
            self.assertEqual(reset.report.fingerprint, first.report.fingerprint)
            self.assertEqual(reset.report.fingerprint, verify_database(database).fingerprint)
            self.assertNotEqual(reset.credentials_file, first.credentials_file)
            local_secrets = dict(line.split("=", 1) for line in
                                 reset.credentials_file.read_text(encoding="utf-8").splitlines()
                                 if line and not line.startswith("#"))
            self.assertEqual(len(local_secrets), 12)
            with closing(connect_db(database)) as connection:
                self.assertNotEqual(dataset_digest(connection, include_hashes=True), original_full_digest)
                for user, hashed in connection.execute("SELECT username, password_hash FROM system_user"):
                    self.assertTrue(hashed.startswith("scrypt:") and check_password_hash(hashed, local_secrets[user.upper()]))
                self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])

            directory = root / "exports"
            self.assertEqual(export_database(database, directory), TARGET_COUNTS)
            for table, columns in EXPORT_COLUMNS.items():
                with (directory / f"{table}.csv").open(encoding="utf-8-sig", newline="") as output:
                    reader = csv.reader(output)
                    self.assertEqual(next(reader), columns.split(","))
                    self.assertEqual(sum(1 for _ in reader), TARGET_COUNTS[table])
                text = (directory / f"{table}.csv").read_text(encoding="utf-8-sig")
                self.assertFalse(any(secret in text for secret in local_secrets.values()))
                self.assertNotIn("scrypt:", text)
            self.assertNotIn("password_hash", EXPORT_COLUMNS["system_user"])
            self.assertNotIn("storage_path", EXPORT_COLUMNS["digital_work"])
            self.assertNotIn("detail", EXPORT_COLUMNS["operation_log"])

            with closing(connect_db(database)) as connection:
                connection.execute("UPDATE inheritor SET biography = ? WHERE inheritor_id = 1", ("本地编辑",))
            with self.assertRaisesRegex(RuntimeError, "已取消重置"):
                seed_database(database, reset=True)
            with closing(connect_db(database)) as connection:
                self.assertEqual(connection.execute("SELECT biography FROM inheritor WHERE inheritor_id = 1").fetchone()[0], "本地编辑")

    def test_failed_first_seed_does_not_leave_partial_rows(self) -> None:
        with TemporaryDirectory() as temp:
            directory = Path(temp).resolve()
            database = directory / "failed.db"
            with patch("scripts.seed_data.save_credentials", side_effect=OSError("injected write failure")):
                with self.assertRaises(OSError):
                    seed_database(database)
            with closing(connect_db(database)) as connection:
                self.assertEqual(sum(row_counts(connection).values()), 0)
                self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(list(directory.glob(".env.demo-*.local")), [])

    def test_export_treats_formula_like_strings_as_text(self) -> None:
        self.assertEqual(spreadsheet_cell("  =1+2"), "'  =1+2")
        self.assertEqual(spreadsheet_cell("【模拟】档案"), "【模拟】档案")
        self.assertIsNone(spreadsheet_cell(None))
        self.assertEqual(spreadsheet_cell(12), 12)


if __name__ == "__main__":
    unittest.main()
