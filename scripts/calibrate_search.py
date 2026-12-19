"""在独立的六条人工判断上选择权重，输出可复查的目标名次。"""
from contextlib import closing
import json
from pathlib import Path
from statistics import mean
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import PROJECT_ROOT, connect_db, read_snapshot
from scripts.seed_data import seed_database
from services.search_service import search

CANDIDATES = {
    "initial": (0.35, 0.30, 0.25, 0.10),
    "balanced": (0.35, 0.25, 0.25, 0.15),
    "associations": (0.35, 0.20, 0.20, 0.25),
    "name": (0.55, 0.20, 0.15, 0.10),
}
K = 5


def calibrate(database, specification):
    corpus = specification["corpus"]
    report = seed_database(database, size=corpus["size"]).report
    if report.fingerprint != corpus["fingerprint"]:
        raise RuntimeError("校准语料与人工判断的版本不一致")
    result = {}
    with closing(connect_db(database)) as db, read_snapshot(db):
        for name, weights in CANDIDATES.items():
            ranks = []
            for test in specification["reviews"]:
                query = search(db, None, test["query"], limit=K, weights=weights)
                codes = [row["work_code"] for row in query["items"]]
                ranks.append(codes.index(test["target"]) + 1 if test["target"] in codes else None)
            result[name] = {"weights": weights, "target_ranks": ranks,
                            "mrr_at_5": round(mean(1 / rank if rank else 0 for rank in ranks), 8)}
    best = max(result, key=lambda name: result[name]["mrr_at_5"])
    return {"corpus": corpus, "k": K, "validation_queries": len(specification["reviews"]),
            "results": result, "selected": best}


if __name__ == "__main__":
    specification = json.loads((PROJECT_ROOT / "data/evaluation/search_calibration.json").read_text(encoding="utf-8"))
    with TemporaryDirectory(prefix="heritage-calibration-") as folder:
        result = calibrate(Path(folder) / "catalog.db", specification)
        print(json.dumps(result, ensure_ascii=False, indent=2))
