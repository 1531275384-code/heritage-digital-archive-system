from contextlib import closing
import csv
import json
import shutil
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from db import connect_db
from scripts.catalog_features import extract
from scripts.catalog_exchange import export_catalog, import_catalog
from scripts.init_db import schema_transaction, initialize, execute_sql_file, SQL_DIR, SQL_FILES, MIGRATIONS
from scripts.media_assets import inspect_file, register, verify
from scripts.seed_data import seed_database
from scripts.seed_validation import SCALE_FACTORS, expected_counts

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "test.db"
        self.data = json.loads((SAMPLES / "json/catalog.json").read_text(encoding="utf8"))

    def load(self):
        path = self.root / "batch.json"
        path.write_text(json.dumps(self.data), encoding="utf8")
        return import_catalog(self.path, path, "json")

    def test_v5_migration_retains_core_records_and_objects(self):
        with closing(connect_db(self.path)) as db, schema_transaction(db, rebuild_user_table=True):
            for name in (*SQL_FILES, *(MIGRATIONS[n] for n in range(2, 6))):
                execute_sql_file(db, SQL_DIR / name)
            db.execute("PRAGMA user_version=5")
            db.execute("INSERT INTO region VALUES (17,'RGN-900017','原有地区','province',NULL)")
            objects = dict(db.execute("SELECT name, sql FROM sqlite_schema"))
        self.assertFalse(initialize(self.path))
        self.assertFalse(initialize(self.path))
        with closing(connect_db(self.path)) as db:
            updated = dict(db.execute("SELECT name, sql FROM sqlite_schema"))
            self.assertTrue(objects.items() <= updated.items())
            self.assertEqual(tuple(db.execute("SELECT * FROM region").fetchone()),
                             (17,"RGN-900017","原有地区","province",None))
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 6)

    def test_csv_json_round_trip_and_duplicate_batch(self):
        for fmt in ("csv", "json"):
            source = SAMPLES / "csv" if fmt == "csv" else SAMPLES / "json/catalog.json"
            path = self.root / (fmt + ".db")
            self.assertEqual(import_catalog(path, source, fmt)["inserted"], 4)
            folder = self.root / ("export-" + fmt)
            export_catalog(path, folder, "json")
            self.assertEqual(json.loads((folder/"catalog.json").read_text(encoding="utf8")), self.data)
            self.assertEqual(import_catalog(path, source, fmt)["status"], "rejected")
            with closing(connect_db(path)) as db:
                self.assertEqual([tuple(r) for r in db.execute("SELECT status, inserted_rows FROM import_batch ORDER BY batch_id")],
                                 [("accepted",4),("rejected",0)])
                self.assertEqual(db.execute("SELECT count(*) FROM project_source").fetchone()[0],1)
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_reversible_spreadsheet_quoting(self):
        self.data["projects"][0].update(project_name=" =1+2",description="'原文前缀")
        self.assertEqual(self.load()["status"], "accepted")
        folder = self.root / "csv"
        export_catalog(self.path, folder, "csv")
        with (folder/"projects.csv").open(encoding="utf-8-sig",newline="") as handle:
            p = next(csv.DictReader(handle))
            self.assertEqual(p["project_name"], "' =1+2")
            self.assertEqual(p["description"], "''原文前缀")
        copy = self.root/"copy.db"
        self.assertEqual(import_catalog(copy, folder, "csv")["inserted"],4)
        with closing(connect_db(copy)) as db:
            self.assertEqual(tuple(db.execute("SELECT project_name,description FROM ich_project").fetchone()),
                             (" =1+2","'原文前缀"))

    def test_invalid_child_rolls_back_parents_and_records_diagnostic(self):
        self.data["projects"][0]["sources"][0]["source_type"] = "unknown"
        result = self.load()
        self.assertEqual((result["inserted"], result["location"]), (0, "projects[0].sources[0]"))
        with closing(connect_db(self.path)) as db:
            for table in ("region","ich_project","technique","project_source"):
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT status FROM import_batch").fetchone()[0],"rejected")

    def test_csv_error_reports_failing_file_after_valid_parent_rows(self):
        folder = shutil.copytree(SAMPLES / "csv", self.root / "csv")
        (folder / "sources.csv").write_text("invalid\n", encoding="utf8")
        result = import_catalog(self.path, folder, "csv")
        self.assertEqual(result["location"], "sources.csv:1")
        self.assertEqual(result["inserted"], 0)
        with closing(connect_db(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM ich_project").fetchone()[0], 0)

    def test_nested_input_reports_missing_array_and_duplicate_inside_batch(self):
        project = self.data["projects"][0]
        sources = project.pop("sources")
        self.assertEqual(self.load()["location"], "projects[0].sources")
        project["sources"] = sources * 2
        result = self.load()
        self.assertEqual(result["location"], "projects[0].sources[1]")
        self.assertEqual(result["inserted"], 0)
        self.assertIn("UNIQUE", result["error"])

    def test_bad_reference_type_key_and_malformed_inputs(self):
        p = self.data["projects"][0]
        for field,value in (("region_code","RGN-900099"),("level","未知"),("category",False),
                            ("project_code","bad"),("project_name"," ")):
            old = p[field]
            p[field] = value
            self.assertEqual(self.load()["status"],"rejected")
            p[field] = old
        bad = self.root/"bad.json"
        bad.write_text('{"x":1,"x":2}',encoding="utf8")
        self.assertEqual(import_catalog(self.path,bad,"json")["inserted"],0)
        (self.root/"regions.csv").write_text("wrong\n",encoding="utf8")
        self.assertEqual(import_catalog(self.path,self.root,"csv")["status"],"rejected")

    def test_media_versions_integrity_and_controlled_paths(self):
        seed_database(self.path)
        manifest = json.loads((SAMPLES/"media_manifest.json").read_text(encoding="utf8"))
        with closing(connect_db(self.path)) as db:
            for item in manifest:
                ref = register(db,SAMPLES/"media",item["work_code"],1,item["path"])
                self.assertEqual((ref["bytes"],ref["sha256"]), (item["bytes"],item["sha256"]))
                self.assertEqual(verify(db,SAMPLES/"media",item["work_code"],1),"matched")
            with self.assertRaises(sqlite3.IntegrityError):
                register(db,SAMPLES/"media","WRK-000001",1,"grid.png")
            with self.assertRaises(ValueError):
                register(db,SAMPLES/"media","WRK-000001",2,"tone.wav")
            self.assertEqual(verify(db,self.root,"WRK-000001",1),"missing")
            (self.root/"grid.png").write_bytes(b"other")
            self.assertEqual(verify(db,self.root,"WRK-000001",1),"mismatch")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE digital_work SET media_type='audio' WHERE work_id=1")
        for invalid in ("../grid.png","/grid.png","C:/test.txt","a:b.txt","CON.txt"):
            with self.assertRaises(ValueError):
                inspect_file(self.root,invalid)
        with (self.root/"large.txt").open("wb") as file:
            file.truncate(16*1024*1024+1)
        with self.assertRaises(ValueError):
            inspect_file(self.root,"large.txt")

    def test_sparse_features_reconstruct_public_project(self):
        self.assertEqual(self.load()["status"], "accepted")
        matrix = extract(self.path)
        self.assertEqual(matrix["row_keys"], ["PRJ-900001"])
        self.assertEqual(matrix["shape"], [1, 3])
        self.assertEqual(matrix["indptr"], [0, 3])
        self.assertEqual(matrix["data"], [1, 1, 1])
        self.assertEqual([matrix["columns"][i] for i in matrix["indices"]],
                         ["category=传统技艺", "level=县级", "materials=纸带"])

    def test_scaled_seed_counts_and_checks(self):
        for size in ("medium","large"):
            result = seed_database(self.root/(size+".db"),size=size)
            self.assertEqual(result.report.counts,expected_counts(SCALE_FACTORS[size]))
            self.assertFalse(any(result.report.issues.values()))
