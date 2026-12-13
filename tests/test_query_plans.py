"""保证查询计划对照实验可重复，并验证关键访问路径。"""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.analyze_query_plans import run_experiment


class QueryPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory(prefix="heritage-plan-tests-") as folder:
            cls.experiment = run_experiment(Path(folder))

    def test_catalog_indexes_replace_table_scans(self):
        self.assertEqual(self.experiment["fixture_rows"], 1317)
        for name, table in (("project_category", "ich_project"), ("project_level", "ich_project"),
                            ("work_project", "digital_work")):
            with self.subTest(query=name):
                query = self.experiment["queries"][name]
                self.assertTrue(any(line == "SCAN " + table for line in query["without"]))
                self.assertTrue(any(line.startswith("SEARCH " + table) and query["index"] in line for line in query["with"]))
                self.assertGreater(query["rows"], 0)

    def test_review_point_lookup_uses_primary_key_with_or_without_secondary_index(self):
        query = self.experiment["queries"]["review_application"]
        self.assertEqual(query["rows"], 1)
        self.assertTrue(all(any("USING PRIMARY KEY" in line for line in query[scenario]) for scenario in ("without", "with")))
        self.assertTrue(all(query["index"] not in line for line in query["with"]))

    def test_pending_queue_remains_equivalent_to_status_view(self):
        queries = self.experiment["queries"]
        self.assertEqual(queries["application_status"]["rows"], 30)
        self.assertEqual(queries["pending_queue"]["rows"], 30)
        queue = queries["pending_queue"]
        self.assertTrue(any(queue["index"] in line for line in queue["with"]))
        self.assertTrue(all(queue["index"] not in line for line in queue["without"]))

    def test_candidate_work_index_avoids_temporary_ordering(self):
        baseline = self.experiment["queries"]["work_project"]["with"]
        candidate = self.experiment["work_order_candidate"]["plan"]
        self.assertTrue(any("TEMP B-TREE" in line for line in baseline))
        self.assertTrue(any("idx_experiment_work_project_order" in line for line in candidate))
        self.assertTrue(all("TEMP B-TREE" not in line for line in candidate))
