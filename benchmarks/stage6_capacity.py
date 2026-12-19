"""一次独立规模实验。每轮使用新进程、新 SQLite 和相同请求顺序。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter, process_time
from urllib.parse import urlencode
from urllib.request import urlopen

from waitress import create_server

from app import create_app
from benchmarks.benchmark_sql import benchmark as sql_benchmark
from benchmarks.common import memory_peak, storage, summary
from benchmarks.stage6_environment import environment, peak_rss
from benchmarks.stage6_search import write_json
from db import connect_db, read_snapshot
from scripts.build_search_index import build
from scripts.init_db import initialize
from scripts.seed_data import seed_database
from scripts.seed_validation import SCALE_FACTORS
from services.relation_service import GRAPH_CACHE, build_graph
from services.search_service import INDEX_CACHE


def measured(job, samples, warmup=3, *, memory=True):
    for _ in range(warmup):
        job()
    times = []
    start, cpu = perf_counter(), process_time()
    for _ in range(samples):
        t = perf_counter()
        job()
        times.append(perf_counter() - t)
    result = summary(times, perf_counter() - start, process_time() - cpu)
    return {**result, "samples_ms": [x*1000 for x in times], "warmups": warmup,
            "peak_python_new_bytes": memory_peak(job) if memory else None}


def once(job):
    start, cpu = perf_counter(), process_time()
    value = job()
    return value, {"ms": (perf_counter() - start)*1000, "cpu_seconds":process_time()-cpu,
                   "process_peak_rss_bytes":peak_rss()}


def response_get(client,path,**params):
    result = client.get(path, query_string=params)
    if result.status_code != 200 or not isinstance(result.json, dict):
        raise RuntimeError(f"{path}: {result.status_code}")
    return result.json


def concurrent(app,samples):
    routes=("/api/search?" + urlencode({"q":"云箔","limit":10}),"/api/relations/work/1?depth=2&limit=12",
            "/api/works?media_type=image&per_page=10")
    server=create_server(app,host="127.0.0.1",port=0,threads=4,asyncore_loop_timeout=.1)
    runner=Thread(target=server.run,daemon=True)
    runner.start()
    base=f"http://127.0.0.1:{server.effective_port}"
    def request(path):
        start=perf_counter()
        with urlopen(base+path,timeout=30) as resp:
            if resp.status!=200 or not resp.read():
                raise RuntimeError(path)
        return perf_counter()-start

    try:
        for route in routes:
            request(route)
        output={}
        workload=[routes[i%len(routes)] for i in range(samples)]
        for workers in (1,4,8):
            with ThreadPoolExecutor(max_workers=workers) as pool:
                wall,cpu=perf_counter(),process_time()
                times=list(pool.map(request,workload))
                totals=summary(times,perf_counter()-wall,process_time()-cpu)
            output[str(workers)]={**totals,"samples_ms":[v*1000 for v in times]}
        return {"server_threads":4,"clients":output,"workload_order":workload,"warmup_requests":len(routes)}
    finally:
        server.task_dispatcher.shutdown()
        server.close()
        runner.join(timeout=5)


def run(folder, size, repetitions):
    database=folder/"capacity.db"
    _, initialization=once(lambda:initialize(database))
    seed,generation=once(lambda:seed_database(database,size=size))
    archive=folder/"public.json.gz"
    artifact,indexing=once(lambda:build(database,archive))
    app=create_app({"TESTING":True,"DATABASE":database,"ARCHIVE_INDEX_FILE":archive})
    client=app.test_client()
    _,cold_weighted=once(lambda:response_get(client,"/api/search",q="云箔",method="weighted",limit=10))
    _,cold_single=once(lambda:response_get(client,"/api/search",q="云箔",method="single",limit=10))
    with closing(connect_db(database)) as db,read_snapshot(db):
        (nodes, graph), graph_build=once(lambda:build_graph(db,None))
        graph_build.update(vertices=len(nodes),edges=sum(map(len,graph.values()))//2)
    del graph,nodes
    retrieval={}
    for method in ("literal","single","weighted"):
        job=lambda:response_get(client,"/api/search",q="云箔",method=method,limit=10)
        retrieval[method]=measured(job,repetitions)
    links={}
    for depth in (1,2,4):
        job=lambda:response_get(client,"/api/relations/work/1",depth=depth,limit=25)
        links[str(depth)]={"returned_nodes":len(job()["items"]),**measured(job,repetitions)}
    relation_peak=peak_rss()
    multi=concurrent(app,repetitions)
    graph_cache=len(GRAPH_CACHE.entries)
    index_cache=len(INDEX_CACHE.entries)
    db_storage=storage(database)
    sql,files=sql_benchmark(database,repetitions,measure_case=measured)
    return {"dataset":{"size":size,"core_rows":sum(seed.report.counts.values()),"counts":seed.report.counts,
                       "fingerprint":seed.report.fingerprint},
            "configuration":{"query":"云箔","retrieval_top_k":10,"graph_start":"work/1","graph_top_n":25,
                             "samples_per_measurement":repetitions,"isolated_process":True},
            "initialization":initialization,"generation":generation,"index_build_store":indexing,"artifact":artifact,
            "graph_build":graph_build,"cold_api":{"weighted_from_disk":cold_weighted,"single":cold_single},
            "warm_search":retrieval,"warm_graph":links,"concurrency":multi,
            "db_before_sql_experiment":db_storage,"sql":sql,"sql_files":files,
            "process_peak_after_graph_bytes":relation_peak,"process_peak_rss_bytes":peak_rss(),
            "index_cache_entries":index_cache,"graph_cache_entries":graph_cache}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--size",choices=SCALE_FACTORS,required=True)
    cli.add_argument("--round",type=int,required=True)
    cli.add_argument("--samples",type=int,default=30)
    cli.add_argument("--output",type=Path,required=True)
    args=cli.parse_args()
    if args.samples<1 or args.round<1:cli.error("轮次和样本数须为正整数")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    env=environment()
    with TemporaryDirectory(prefix="heritage-capacity-") as root:
        result=run(Path(root),args.size,args.samples)
    write_json(args.output,{"environment":env,"round":args.round,**result})
    print(f"{args.size} round {args.round} {result['dataset']['core_rows']} core rows")


if __name__=="__main__":
    main()
