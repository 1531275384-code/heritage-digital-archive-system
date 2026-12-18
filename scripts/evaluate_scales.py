"""在临时目录独立重建各规模两次，输出可公开的统计 JSON。"""
import json
from pathlib import Path
import platform
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.seed_data import seed_database
from scripts.seed_validation import SCALE_FACTORS, SEED


def evaluate():
    results = {}
    for size in SCALE_FACTORS:
        runs = []
        for _ in range(2):
            with TemporaryDirectory(prefix="heritage-scale-") as folder:
                database = Path(folder) / "scale.db"
                start = perf_counter()
                report = seed_database(database, size=size).report
                runs.append({"seconds": round(perf_counter() - start, 3),
                             "database_bytes": database.stat().st_size, "fingerprint": report.fingerprint})
        if runs[0]["fingerprint"] != runs[1]["fingerprint"]:
            raise RuntimeError(f"{size} 业务指纹不一致")
        results[size] = {"rows": report.counts, "total": sum(report.counts.values()), "states": report.states,
                         "issues": report.issues, "runs": runs}
    return {"seed": SEED, "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "platform": platform.system(), "sizes": results}


if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
