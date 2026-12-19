import json
from collections import Counter
from math import log2
import unittest

from benchmarks.stage6_search import HERE, judgments, metrics


class EvaluationMetricsTests(unittest.TestCase):
    def test_graded_metrics_and_fixed_precision_cutoff(self):
        scores = metrics([{"work_code": key} for key in ("n", "a", "b")], {"a": 1, "b": 2})
        self.assertEqual(scores["precision_at_5"], 0.4)
        self.assertEqual(scores["recall_at_10"], 1)
        self.assertEqual(scores["mrr"], 0.5)
        self.assertAlmostEqual(scores["ndcg_at_10"], (1/log2(3) + 3/log2(4))/(3 + 1/log2(3)))

    def test_no_hits_and_mrr_beyond_cutoff(self):
        labels = {"a": 2}
        self.assertEqual(set(metrics([], labels).values()), {0})
        scores = metrics([{"work_code": "n"}] * 10 + [{"work_code": "a"}], labels)
        self.assertEqual(scores, {"precision_at_5": 0, "recall_at_10": 0, "mrr": 1/11, "ndcg_at_10": 0})

    def test_fixture_splits_and_independent_predicates(self):
        queries = json.loads((HERE / "fixtures/search_queries.json").read_text(encoding="utf8"))["queries"]
        self.assertEqual(set(Counter((q["category"], q["split"]) for q in queries).values()), {2, 6})
        self.assertEqual(len({q["id"] for q in queries}), 48)
        records = {"a": {"theme": "纸", "media": "image"}, "b": {"theme": "纸", "media": "video"},
                   "c": {"theme": "布", "media": "image"}}
        labels = judgments(records, [{"id": "1", "query": "素材", "exact": {"theme": "纸", "media": "image"},
                                     "partial": {"theme": "纸"}}])
        self.assertEqual(labels[0]["judgments"], {"a": 2, "b": 1})
