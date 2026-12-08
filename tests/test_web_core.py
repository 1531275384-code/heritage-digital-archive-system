import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app import create_app
from db import get_db
from scripts.init_db import initialize


class ApplicationTests(unittest.TestCase):
    def test_reads_real_separate_connections_and_closes_them(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "web.db"
            initialize(path)
            app = create_app({"TESTING": True, "DATABASE": path})
            seen = []

            @app.after_request
            def observe(response):
                connection = get_db()
                self.assertIs(connection, get_db())
                self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
                self.assertEqual(connection.execute("PRAGMA busy_timeout").fetchone()[0], 5000)
                seen.append(connection)
                return response

            client = app.test_client()
            self.assertEqual(client.get("/health").json["projects"], 0)
            self.assertEqual(client.get("/health").json["database"], "sqlite")
            self.assertIsNot(seen[0], seen[1])
            for connection in seen:
                with self.assertRaises(sqlite3.ProgrammingError):
                    connection.execute("SELECT 1")
            self.assertEqual(client.get("/").status_code, 302)
            self.assertIn("非遗数字档案", client.get("/login").get_data(as_text=True))

    def test_missing_database_does_not_create_a_file(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "missing.db"
            app = create_app({"TESTING": True, "DATABASE": path})
            self.assertEqual(app.test_client().get("/health").status_code, 503)
            self.assertFalse(path.exists())

    def test_demo_database_cannot_be_used_by_test_app(self):
        with self.assertRaises(RuntimeError):
            create_app({"TESTING": True})
