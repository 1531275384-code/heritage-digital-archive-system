"""分离校准与测试的检索实验，标注由固定目录事实生成。"""
import argparse
from contextlib import closing
import csv
import json
from math import log2
from pathlib import Path
from statistics import mean
from time import perf_counter
from functools import partial

from app import create_app
from benchmarks.common import fixture
from benchmarks.stage6_environment import environment
from db import connect_db, read_snapshot
from scripts.calibrate_search import CANDIDATES
from services.search_service import search as catalog_search

HERE = Path(__file__).resolve().parent
METHODS = ("literal", "single", "weighted")


def facts(db):
    rows = db.execute("""SELECT w.work_code,w.title,w.media_type,p.project_name,p.category,
                          r.region_name,i.inheritor_code,p.project_id
                      FROM digital_work w JOIN ich_project p USING(project_id) JOIN region r USING(region_id)
                      JOIN inheritor i ON i.inheritor_id=w.creator_id WHERE w.archive_status='published'
                      ORDER BY w.work_code""")
    syllabus = {}
    for row in db.execute("SELECT project_id,technique_name FROM technique"):
        syllabus.setdefault(row[0], set()).add(row[1].removeprefix("【模拟】").split("·", 1)[0])
    items = {}
    for row in rows:
        item = dict(row)
        item["theme"] = item["project_name"].split("·", 1)[1].split("（", 1)[0]
        item["region"] = item.pop("region_name").removeprefix("【模拟】")
        item["technique_theme"] = syllabus.get(item["project_id"], set())
        items[item["work_code"]] = item
    return items


def matches(item, rule):
    return all(value in item[key] if isinstance(item[key], set) else item[key] == value for key,value in rule.items())


def judgments(items, specs):
    data = []
    for spec in specs:
        query = spec["query"] if "query" in spec else items[spec["query_from_title"]]["title"]
        qrels = {}
        for key, item in items.items():
            if matches(item,spec["exact"]):
                qrels[key] = 2
            elif "partial" in spec and matches(item,spec["partial"]):
                qrels[key] = 1
        if not any(value == 2 for value in qrels.values()):
            raise ValueError(f"{spec['id']} 缺少直接相关的公开记录")
        data.append({**spec,"query":query,"judgments":qrels})
    if len({row["query"] for row in data}) != len(data):
        raise ValueError("验证和测试查询需要去重")
    return data


def metrics(ranking, labels):
    scores = [labels.get(item["work_code"], 0) for item in ranking]
    ideal = sorted(labels.values(), reverse=True)
    def dcg(grades):
        return sum((2**grade - 1) / log2(i + 2) for i, grade in enumerate(grades[:10]))
    return {"precision_at_5": sum(bool(grade) for grade in scores[:5]) / 5,
            "recall_at_10": sum(bool(grade) for grade in scores[:10]) / len(ideal),
            "mrr": next((1 / rank for rank, grade in enumerate(scores, 1) if grade), 0.0),
            "ndcg_at_10": dcg(scores) / dcg(ideal)}


def rank(db, example, method, weights, size):
    ranking = catalog_search(db, None, example["query"], method=method, limit=size, weights=weights)["items"]
    return [{"work_code": item["work_code"], "score": item["score"],
             "grade": example["judgments"].get(item["work_code"], 0)} for item in ranking]


def percentile(samples):
    from math import ceil
    return sorted(samples)[ceil(.95 * len(samples)) - 1]


def benchmark(database, output, rounds):
    spec = json.loads((HERE / "fixtures/search_queries.json").read_text(encoding="utf8"))
    with closing(connect_db(database)) as db, read_snapshot(db):
        corpus = facts(db)
        qrels = judgments(corpus, spec["queries"])
        validation = [row for row in qrels if row["split"] == "validation"]
        test = [row for row in qrels if row["split"] == "test"]
        size = len(corpus)
        calibration = {}
        for name, weights in CANDIDATES.items():
            scores = []
            for row in validation:
                hits = rank(db, row, "weighted", weights, size)
                scores.append({"id": row["id"], **metrics(hits, row["judgments"]), "ranking": hits})
            calibration[name] = {"weights": weights, "mean_ndcg_at_10": mean(r["ndcg_at_10"] for r in scores),
                                 "queries": scores}
        selected = max(calibration, key=lambda name: calibration[name]["mean_ndcg_at_10"])
        weights = CANDIDATES[selected]
        records = []
        for row in test:
            for method in METHODS:
                ranking = rank(db, row, method, weights, size)
                records.append({"id":row["id"], "category":row["category"], "method":method,
                                **metrics(ranking,row["judgments"]), "ranking":ranking})
    app = create_app({"TESTING": True, "DATABASE": database, "ARCHIVE_SEARCH_WEIGHTS": weights})
    client = app.test_client()
    timing = []
    API = partial(client.get, "/api/search")
    for method in METHODS:
        for row in test[:3]:
            assert API(query_string={"q": row["query"], "method": method, "limit":10}).status_code == 200
    by_key = {(entry["id"], entry["method"]): entry for entry in records}
    for round_number in range(rounds):
        for index, row in enumerate(test):
            shift = (round_number + index) % len(METHODS)
            for method in METHODS[shift:] + METHODS[:shift]:
                start = perf_counter()
                response = API(query_string={"q": row["query"], "method": method, "limit":10})
                payload = response.json
                duration = (perf_counter()-start)*1000
                assert response.status_code == 200
                expected = [hit["work_code"] for hit in by_key[row["id"],method]["ranking"][:10]]
                assert [hit["work_code"] for hit in payload["items"]] == expected
                timing.append({"round":round_number+1,"id":row["id"],"method":method,"ms":duration})
    summary = []
    for method in METHODS:
        samples = [r["ms"] for r in timing if r["method"] == method]
        score_rows = [r for r in records if r["method"] == method]
        mean_scores = {key: mean(row[key] for row in score_rows) for key in
                       ("precision_at_5","recall_at_10","mrr","ndcg_at_10")}
        summary.append({"method":method,**mean_scores,"mean_ms":mean(samples),"p95_ms":percentile(samples),
                        "timed_requests":len(samples)})
    return {"corpus_works":size,"validation_count":len(validation),"test_count":len(test),
            "timing_rounds":rounds,"timing_warmups_per_method":3,"timing_result_limit":10,
            "validation_selection":"maximum mean NDCG@10; declaration order breaks ties",
            "selected":selected,"weights":weights,"calibration":calibration,"judgments":qrels,
            "test_records":records,"timing":timing,"summary":summary}


def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def write_csv(path, rows):
    with path.open("w",encoding="utf-8-sig",newline="") as handle:
        writer = csv.DictWriter(handle,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,default=HERE/"results/stage6")
    cli.add_argument("--rounds",type=int,default=3)
    args=cli.parse_args()
    if args.rounds<1:cli.error("至少执行一轮")
    args.output.mkdir(parents=True,exist_ok=True)
    env=environment()
    with fixture("small") as (db, data):
        result=benchmark(db,args.output,args.rounds)
    write_json(args.output/"retrieval_quality.json",{"environment":env,"dataset":data,**result})
    write_csv(args.output/"retrieval_summary.csv",result["summary"])
    write_csv(args.output/"retrieval_timing.csv",result["timing"])
    write_csv(args.output/"retrieval_by_query.csv",
              [{k:v for k,v in row.items() if k!="ranking"} for row in result["test_records"]])


if __name__=="__main__":
    main()
