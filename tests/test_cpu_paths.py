from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from db import connect_db, read_snapshot, write_transaction
from scripts.build_search_index import build
from services import index_artifact, relation_service, search_service
from services.snapshot_cache import scope_key
from web_helpers import WebCase


class CpuPathsTests(WebCase):
    def test_revision_is_atomic_across_write_connections(self):
        with closing(connect_db(self.database)) as reader, closing(connect_db(self.database)) as writer:
            initial = scope_key(reader, None)
            with self.assertRaises(RuntimeError), write_transaction(writer):
                writer.execute("UPDATE digital_work SET title='临时标题' WHERE work_id=1")
                self.assertNotEqual(scope_key(writer, None), initial)
                self.assertEqual(scope_key(reader, None), initial)
                raise RuntimeError("roll back")
            self.assertEqual(scope_key(reader, None), initial)
            writer.execute("UPDATE digital_work SET title='正式标题' WHERE work_id=1")
            self.assertNotEqual(scope_key(reader, None), initial)

    def test_prebuilt_index_used_and_rebuilt_after_mutation(self):
        visitor = self.app.test_client()
        with TemporaryDirectory() as folder:
            artifact = Path(folder) / "test.json.gz"
            info = build(self.database, artifact)
            self.app.config["ARCHIVE_INDEX_FILE"] = artifact
            with patch("services.search_service.build_index", side_effect=AssertionError("unexpected rebuild")):
                first = visitor.get("/api/search", query_string={"q": "公开"}).json
                self.assertEqual(first["index_version"], info["version"])
                self.assertEqual(first["total"], 2)
            with closing(connect_db(self.database)) as db:
                db.execute("UPDATE digital_work SET title='补录藤编' WHERE work_id=1")
                self.assertIsNone(index_artifact.load(artifact, scope_key(db, None)))
            after = visitor.get("/api/search", query_string={"q": "藤编"}).json
            self.assertNotEqual(first["index_version"], after["index_version"])
            self.assertEqual(after["items"][0]["work_id"], 1)

    def test_repeat_graph_and_search_reuse_read_snapshot(self):
        with closing(connect_db(self.database)) as db, read_snapshot(db):
            trace = []
            db.set_trace_callback(trace.append)
            first = relation_service.relations(db, None, "work", 1, 2, 10)
            trace.clear()
            self.assertEqual(first, relation_service.relations(db, None, "work", 1, 2, 10))
            self.assertEqual(len(trace), 1)
            response = search_service.search(db, None, "公开")
            trace.clear()
            self.assertEqual(response, search_service.search(db, None, "公开"))
            self.assertFalse(any("FROM technique" in sql for sql in trace))
            self.assertEqual(len(trace), 2)
