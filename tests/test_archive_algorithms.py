from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from algorithms.graph_builder import Node, adjacency
from algorithms.graph_traversal import traverse
from algorithms.provenance_verifier import license_window, verify_trace
from algorithms.retrieval import Document, ResourceIndex, weights_for
from algorithms.text_preprocessing import ngrams, normalize
from db import connect_db
from scripts.media_assets import register
from web_helpers import WebCase


class AlgorithmTests(unittest.TestCase):
    def test_chinese_normalization_and_sparse_exact_ties(self):
        self.assertEqual(normalize("  ＡＢ　 苏绣，针法\n"), "ab 苏绣 针法")
        self.assertEqual(list(ngrams("苏绣#针")), ["苏", "绣", "苏绣", "针"])
        index = ResourceIndex((Document(2, "苏绣", "", "", ""), Document(1, "苏绣", "", "", ""),
                               Document(3, "", "", "", "")))
        self.assertEqual(index.search("苏绣", {1, 2, 3}, 1)[0][:2], (1, 0.35))
        self.assertEqual(index.search("☃   ", {1, 2, 3}, 10), [])
        self.assertEqual(index.search("木雕", {1, 2, 3}, 10), [])

    def test_weights_change_order_and_reject_invalid_values(self):
        index = ResourceIndex((Document(1, "蜡染", "", "", ""), Document(2, "", "蜡染", "", "")))
        self.assertEqual(index.search("蜡染", {1, 2}, 2)[0][0], 1)
        best = index.search("蜡染", {1, 2}, 2, (1, 4, 0, 0))
        self.assertEqual(best[0], (2, .8, {"technique": .8}))
        for bad in ((0, 0, 0, 0), (-1, 2, 0, 0), (1, 1, 1), (float("inf"), 1, 1, 1)):
            with self.assertRaises(ValueError):
                weights_for(bad)

    def test_bfs_cycles_typed_paths_and_depth(self):
        keys = [("project", 1), ("work", 1), ("inheritor", 1), ("event", 1), ("region", 1)]
        nodes = {key: Node(*key, "", "") for key in keys}
        a, b, c, d, hidden = keys
        nodes.pop(hidden)
        graph = adjacency(nodes, [(a, b, "holds"), (b, c, "creator"), (c, a, "participates"),
                                  (c, d, "attends"), (a, hidden, "location")])
        nearby = list(traverse(graph, a, 1, 10))
        self.assertEqual({item[0] for item in nearby}, {b, c})
        far = list(traverse(graph, a, 3, 10))
        self.assertEqual(len(far), 3)
        self.assertEqual(far[-1][0:2], (d, 2))
        self.assertTrue(far[-1][2][0][1].reverse)
        self.assertEqual(len(list(traverse(graph, a, 4, 1))), 1)

    def test_license_boundaries_rejection_and_audit(self):
        request = {"application_id": 1, "applicant_id": 2, "submitted_at": "2026-02-01 00:00:00",
                   "withdrawn_at": None, "requested_start_on": "2026-02-10", "requested_end_on": "2026-02-20"}
        reviewed = {"application_id": 1, "decision": "approved", "reviewer_id": 3, "reviewed_at": "2026-02-02 00:00:00"}
        license = {"application_id": 1, "license_id": 1, "valid_from": "2026-02-10",
                   "valid_until": "2026-02-20", "issued_at": "2026-02-02 00:00:01"}
        for day, expected in ((9, "not_yet_valid"), (10, "active"), (20, "active"), (21, "expired")):
            self.assertEqual(license_window(license, request, reviewed, date(2026, 2, day))["status"], expected)
        denied = dict(reviewed, decision="rejected")
        self.assertEqual(license_window(None, request, denied, date(2026, 2, 10))["status"], "not_issued")
        self.assertEqual(license_window(None, request, reviewed, date(2026, 2, 10))["status"], "inconsistent")
        self.assertEqual(license_window(license, request, denied, date(2026, 2, 10))["status"], "inconsistent")
        self.assertEqual(verify_trace(request, reviewed, license, [])["status"], "incomplete")


class AlgorithmApiTests(WebCase):
    def test_three_methods_exact_filters_and_permissions(self):
        visitor = self.app.test_client()
        for method in ("literal", "single", "weighted"):
            query = {"q": "公开", "method": method, "region_id": 1, "media_type": "image", "limit": 1}
            response = visitor.get("/api/search", query_string=query)
            self.assertEqual(response.status_code, 200)
            self.assertEqual([item["work_id"] for item in response.json["items"]], [1])
        endpoint = "/api/search?q=WRK-000002"
        self.assertEqual(visitor.get(endpoint).json["items"], [])
        self.assertEqual(self.client_for("user").get(endpoint).json["items"], [])
        self.assertEqual(self.client_for("expert").get(endpoint).json["items"], [])
        for role in ("admin", "inheritor"):
            self.assertEqual(self.client_for(role).get(endpoint).json["items"][0]["work_id"], 2)
        self.assertEqual(len(visitor.get("/api/search?q=prj-000002").json["items"]), 1)
        self.assertEqual(visitor.get("/api/search?q=").json["items"], [])
        query = {"q": "云箔"}
        self.assertEqual(visitor.get("/api/search", query_string={**query, "method": "single"}).json["items"], [])
        self.assertEqual(visitor.get("/api/search", query_string=query).json["items"][0]["work_id"], 1)

    def test_index_refreshes_after_catalog_change(self):
        visitor = self.app.test_client()
        query = {"q": "缂丝", "method": "weighted"}
        before = visitor.get("/api/search", query_string=query).json
        self.assertEqual(before["items"], [])
        with closing(connect_db(self.database)) as db:
            db.execute("INSERT INTO technique(technique_code,project_id,technique_name) VALUES ('TEC-000001',1,'缂丝')")
        after = visitor.get("/api/search", query_string=query).json
        self.assertNotEqual(before["index_version"], after["index_version"])
        self.assertEqual(after["items"][0]["matched_fields"], ["technique"])

    def test_relation_paths_never_use_hidden_work_or_project(self):
        visitor = self.app.test_client()
        self.assertEqual(visitor.get("/api/relations/work/2").status_code, 404)
        self.assertEqual(self.client_for("admin").get("/api/relations/work/2").status_code, 200)
        entries = self.client_for("inheritor").get("/api/relations/region/1?depth=4&limit=100").json["items"]
        for entry in entries:
            for step in entry["path"]:
                for node in (step["from"], step["to"]):
                    self.assertNotIn(node["code"], ("PRJ-000002", "WRK-000003"))

    def test_provenance_approval_scope_and_file_states(self):
        owner, expert = self.client_for("user"), self.client_for("expert")
        from db_cases import request_payload

        response = self.mutate(owner, "post", "/api/authorizations", request_payload())
        self.assertEqual(response.status_code, 201)
        application_id = response.json["application_id"]
        url = f"/api/authorizations/{application_id}/evidence"
        self.assertEqual(self.app.test_client().get(url).status_code, 401)
        self.assertEqual(self.client_for("other").get(url).status_code, 404)
        pending = expert.get(url).json["checks"]
        self.assertEqual(pending["license_period"]["status"], "not_issued")
        self.assertEqual(pending["audit"]["status"], "verified")
        review = self.mutate(expert, "post", f"/api/authorizations/{application_id}/review",
                             {"decision": "approved", "review_note": "同意测试用途"})
        self.assertEqual(review.status_code, 200)
        self.assertEqual(owner.get(url).json["checks"]["work_asset"]["status"], "unregistered")
        self.assertEqual(self.client_for("reviewer").get(url).status_code, 404)
        with TemporaryDirectory() as folder:
            media = Path(folder)
            asset = media / "asset.png"
            asset.write_bytes(b"fixture")
            self.app.config["ARCHIVE_MEDIA_ROOT"] = media
            with closing(connect_db(self.database)) as db:
                register(db, media, "WRK-000001", 1, "asset.png")
            for client in (owner, expert, self.client_for("admin"), self.client_for("inheritor")):
                evidence = client.get(url).json
                self.assertEqual(evidence["checks"]["work_asset"]["status"], "matched")
                self.assertEqual(evidence["checks"]["authorization"]["status"], "verified")
                self.assertEqual(evidence["checks"]["license_asset_binding"]["status"], "unbound")
                self.assertEqual(evidence["checks"]["audit"]["status"], "verified")
                self.assertFalse(any(edge["from"].startswith("license:") and edge["to"].startswith("asset:")
                                     for edge in evidence["edges"]))
                self.assertNotIn("asset.png", str(evidence))
            asset.write_bytes(b"changed")
            self.assertEqual(owner.get(url).json["checks"]["work_asset"]["status"], "mismatch")
            asset.unlink()
            self.assertEqual(owner.get(url).json["checks"]["work_asset"]["status"], "missing")
