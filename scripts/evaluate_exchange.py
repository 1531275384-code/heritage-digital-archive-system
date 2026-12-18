"""复查公开目录交换包、异常批次和四类文件。输出仅含样本数据。"""
from contextlib import closing
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import PROJECT_ROOT, connect_db
from scripts.catalog_exchange import export_catalog, import_catalog
from scripts.catalog_features import extract
from scripts.media_assets import register, verify
from scripts.seed_data import seed_database

SAMPLES = PROJECT_ROOT / "data" / "samples"


def evaluate(root):
    source = SAMPLES / "json" / "catalog.json"
    expected = json.loads(source.read_text(encoding="utf8"))
    first = root / "first.db"
    second = root / "second.db"
    json_batch = import_catalog(first, source, "json")
    export_catalog(first, root / "out-csv", "csv")
    csv_batch = import_catalog(second, root / "out-csv", "csv")
    export_catalog(second, root / "out-json", "json")
    actual = json.loads((root / "out-json" / "catalog.json").read_text(encoding="utf8"))
    if expected != actual:
        raise RuntimeError("往返结果不一致")

    invalid = json.loads(source.read_text(encoding="utf8"))
    invalid["projects"][0]["sources"][0]["source_type"] = "unknown"
    bad = root / "invalid.json"
    bad.write_text(json.dumps(invalid), encoding="utf8")
    rejected_db = root / "rejected.db"
    rejected = import_catalog(rejected_db, bad, "json")
    with closing(connect_db(rejected_db)) as db:
        retained = {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                    for t in ("region", "ich_project", "technique", "project_source", "import_batch")}
    if rejected["status"] != "rejected" or sum(retained.values()) != retained["import_batch"] or retained["import_batch"] != 1:
        raise RuntimeError("拒收批次未按预期回滚")

    media_db = root / "media.db"
    seed_database(media_db)
    media = []
    with closing(connect_db(media_db)) as db:
        for item in json.loads((SAMPLES / "media_manifest.json").read_text(encoding="utf8")):
            result = register(db, SAMPLES / "media", item["work_code"], item["version"], item["path"])
            result["status"] = verify(db, SAMPLES / "media", item["work_code"], item["version"])
            if result["status"] != "matched" or result["sha256"] != item["sha256"]:
                raise RuntimeError("样本指纹不一致")
            media.append(result)
    return {"json_import": json_batch, "csv_import": csv_batch, "round_trip_equal": actual == expected,
            "rejected": rejected, "retained_after_rejection": retained, "media": media, "features": extract(first)}


if __name__ == "__main__":
    with TemporaryDirectory(prefix="heritage-exchange-") as temp:
        print(json.dumps(evaluate(Path(temp)), ensure_ascii=False, indent=2))
