"""在一次性模拟库上测量档案查询 API 的单进程串行延迟。"""

from contextlib import closing
from importlib.metadata import version
import json
import platform
from pathlib import Path
import sqlite3
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from db import connect_db
from scripts.seed_data import seed_database

WARMUP = 10
SAMPLES = 100
PATHS = (
    "/api/projects?q=PRJ-00000",
    "/api/projects/1",
    "/api/works?per_page=20",
)


def measure(client, path):
    samples = []
    for i in range(WARMUP + SAMPLES):
        start = perf_counter_ns()
        response = client.get(path, buffered=True)
        elapsed_ms = (perf_counter_ns() - start) / 1_000_000
        if response.status_code != 200 or not response.is_json:
            raise RuntimeError(f"查询未成功 {path} HTTP {response.status_code}")
        if i >= WARMUP:
            samples.append(elapsed_ms)
    ordered = sorted(samples)
    return {
        "p50_ms": round(median(ordered), 4),
        "p95_ms": round(ordered[94], 4),
        "samples_ms": [round(value, 4) for value in samples],
    }


def run(directory):
    path = directory / "baseline.db"
    report = seed_database(path).report
    app = create_app({"TESTING": True, "DATABASE": path})
    with closing(connect_db(path)) as db:
        objects = dict(db.execute("""
            SELECT type, count(*) FROM sqlite_schema
            WHERE name NOT GLOB 'sqlite_*' GROUP BY type
        """))
        schema_version = db.execute("PRAGMA user_version").fetchone()[0]
    client = app.test_client()
    return {
        "python": platform.python_version(),
        "flask": version("flask"),
        "werkzeug": version("werkzeug"),
        "sqlite": sqlite3.sqlite_version,
        "os": platform.system(),
        "machine": platform.machine(),
        "schema_version": schema_version,
        "objects": objects,
        "database_bytes": path.stat().st_size,
        "rows": report.counts,
        "application_states": report.states,
        "validation_issues": report.issues,
        "dataset_sha256": report.fingerprint,
        "warmup_per_path": WARMUP,
        "samples_per_path": SAMPLES,
        "requests": {path: measure(client, path) for path in PATHS},
    }


if __name__ == "__main__":
    with TemporaryDirectory(prefix="heritage-baseline-") as folder:
        print(json.dumps(run(Path(folder)), ensure_ascii=False, indent=2))
