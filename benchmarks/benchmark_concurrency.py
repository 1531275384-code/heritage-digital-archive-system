"""在 Waitress 的本机 HTTP 端口上测量混合只读请求。"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from threading import Thread
from time import perf_counter, process_time
from urllib.request import urlopen

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from waitress import create_server

from app import create_app
from benchmarks.common import emit, fixture, memory_peak, parser, storage, summary
from scripts.build_search_index import build

PATHS = ("/api/search?q=%E4%BA%91%E7%AE%94&limit=10", "/api/relations/work/1?depth=2&limit=12",
         "/api/works?media_type=image&per_page=10")


def request(base, path):
    start = perf_counter()
    with urlopen(base + path, timeout=30) as response:
        if response.status != 200 or not response.read():
            raise RuntimeError(f"响应异常：{path}")
    return perf_counter() - start


def batch(base, workers, samples, pool):
    start, cpu = perf_counter(), process_time()
    times = list(pool.map(lambda path: request(base, path), (PATHS[i % len(PATHS)] for i in range(samples))))
    return summary(times, perf_counter() - start, process_time() - cpu)


def benchmark(database, samples):
    artifact = database.with_name("public-search.json.gz")
    snapshot = build(database, artifact)
    app = create_app({"TESTING": True, "DATABASE": database, "ARCHIVE_INDEX_FILE": artifact})
    server = create_server(app, host="127.0.0.1", port=0, threads=4, asyncore_loop_timeout=.1)
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.effective_port}"
    try:
        for path in PATHS:
            request(base, path)
        results = {}
        for workers in (1, 4, 8):
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results[str(workers)] = batch(base, workers, samples, pool)
                results[str(workers)]["peak_python_allocated_bytes"] = memory_peak(
                    lambda: batch(base, workers, min(samples, workers * 3), pool))
        return {"server_threads": 4, "successful_requests": samples * len(results), "clients": results,
                "paths": PATHS, "artifact": snapshot, "files": storage(database)}
    finally:
        server.task_dispatcher.shutdown()
        server.close()
        thread.join(timeout=5)


def main():
    args = parser(__doc__, 72).parse_args()
    if args.samples < 1:
        raise ValueError("--samples 必须大于零")
    with fixture(args.size) as (database, data):
        emit(data, concurrency=benchmark(database, args.samples))


if __name__ == "__main__":
    main()
