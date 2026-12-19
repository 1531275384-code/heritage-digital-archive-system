"""基准共用环境、统计与隔离数据库。"""
import argparse
from contextlib import contextmanager
from importlib.metadata import version
import json
from math import ceil
import os
from pathlib import Path
import platform
import sqlite3
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter, process_time
import tracemalloc

from scripts.seed_data import seed_database
from scripts.seed_validation import SCALE_FACTORS


def parser(description, samples):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("--size", choices=SCALE_FACTORS, default="large")
    cli.add_argument("--samples", type=int, default=samples)
    return cli


@contextmanager
def fixture(size):
    with TemporaryDirectory(prefix="heritage-bench-") as folder:
        database = Path(folder) / "benchmark.db"
        seed = seed_database(database, size=size)
        yield database, {"size": size, "counts": seed.report.counts,
                         "core_rows": sum(seed.report.counts.values()), "fingerprint": seed.report.fingerprint}


def storage(database):
    return {name: size(database.with_name(database.name + suffix))
            for name, suffix in (("database_bytes", ""), ("wal_bytes", "-wal"), ("shm_bytes", "-shm"))}


def size(path):
    return path.stat().st_size if path.exists() else 0


def summary(times, wall, cpu):
    ordered = sorted(times)
    return {"requests": len(times), "mean_ms": round(1000 * mean(times), 4),
            "p95_ms": round(1000 * ordered[ceil(.95 * len(times)) - 1], 4),
            "wall_seconds": round(wall, 6), "process_cpu_seconds": round(cpu, 6),
            "cpu_percent_of_one_core": round(100 * cpu / wall, 2),
            "throughput_per_second": round(len(times) / wall, 2)}


def measure(job, samples, warmup=3):
    if samples < 1:
        raise ValueError("--samples 必须大于零")
    for _ in range(warmup):
        job()
    times = []
    wall, cpu = perf_counter(), process_time()
    for _ in range(samples):
        start = perf_counter()
        job()
        times.append(perf_counter() - start)
    result = summary(times, perf_counter() - wall, process_time() - cpu)
    result["warmup_requests"] = warmup
    result["peak_python_allocated_bytes"] = memory_peak(job)
    return result


def memory_peak(job):
    # 独立重放，避免分配跟踪把计时样本拖慢。
    tracemalloc.start()
    try:
        job()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def emit(data, **results):
    metadata = {"os": platform.platform(), "processor": os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor(),
                "logical_cpus": os.cpu_count(), "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
                "flask": version("flask"), "waitress": version("waitress")}
    print(json.dumps({"environment": metadata, "dataset": data, **results}, ensure_ascii=False, indent=2))
