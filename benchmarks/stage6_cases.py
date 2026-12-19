"""以独立 SQLite 场景验证关系图、授权证据及数据质量。"""
import argparse
from contextlib import closing
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

from app import create_app
from benchmarks.stage6_environment import environment
from benchmarks.stage6_search import write_csv, write_json
from db import PROJECT_ROOT, connect_db, read_snapshot, write_transaction
from scripts.catalog_exchange import export_catalog, import_catalog
from scripts.export_data import export_database
from scripts.init_db import initialize
from scripts.media_assets import register
from scripts.seed_data import seed_database
from scripts.seed_validation import row_counts
from services.provenance_service import evidence
from services.relation_service import build_graph

SAMPLES=PROJECT_ROOT/"data/samples"


def record(results, name, expected, actual):
    results.append({"case":name,"expected":expected,"actual":actual,"passed":actual==expected})


def graph_case(root):
    path=root/"graph.db"
    initialize(path)
    with closing(connect_db(path)) as db,write_transaction(db):
        db.execute("INSERT INTO region(region_code,region_name,region_level) VALUES ('RGN-000001','模拟省','province')")
        db.execute("INSERT INTO ich_project(project_code,project_name,region_id,category,level) VALUES ('PRJ-000001','实验项目',1,'技艺','县级')")
        db.execute("INSERT INTO inheritor(inheritor_code,full_name) VALUES ('IHR-000001','示例传承人')")
        db.execute("INSERT INTO project_inheritor VALUES (1,1,'示范')")
        db.execute("INSERT INTO technique(technique_code,project_id,technique_name) VALUES ('TEC-000001',1,'实验技艺')")
        for code in ("WRK-000001","WRK-000002"):
            db.execute("""INSERT INTO digital_work(work_code,project_id,creator_id,title,media_type,summary,storage_path)
                          VALUES (?,1,1,?,'image','样本','sample.png')""",(code,code))
        db.execute("UPDATE digital_work SET archive_status='published' WHERE work_id=1")
        db.execute("""INSERT INTO event(event_code,event_name,event_type,venue,starts_at,ends_at)
                     VALUES ('EVT-000001','实验活动','workshop','课程场地','2026-01-01 09:00:00','2026-01-01 10:00:00')""")
        db.execute("INSERT INTO event_project VALUES (1,1)")
    expected_edges=[
        ("event","project","features_project"),("project","inheritor","has_inheritor"),
        ("project","region","located_in"),("technique","project","belongs_to_project"),
        ("work","inheritor","created_by"),("work","project","belongs_to_project"),
    ]
    with closing(connect_db(path)) as db,read_snapshot(db):
        nodes,graph=build_graph(db,None)
        actual_edges=sorted((k[0],arc.target[0],arc.relation) for k,arcs in graph.items() for arc in arcs if not arc.reverse)
    client=create_app({"TESTING":True,"DATABASE":path}).test_client()
    results=[]
    record(results,"visible_graph_nodes",
           ["event:1","inheritor:1","project:1","region:1","technique:1","work:1"],
           sorted(f"{kind}:{key}" for kind,key in nodes))
    record(results,"database_edges",expected_edges,actual_edges)
    paths={}
    for depth in (1,2,4):
        response=client.get(f"/api/relations/work/1?depth={depth}&limit=25")
        assert response.status_code==200
        paths[str(depth)]=response.json
    distilled=lambda depth: {x["node"]["kind"]:x["distance"] for x in paths[str(depth)]["items"]}
    record(results,"one_hop",{"inheritor":1,"project":1},distilled(1))
    record(results,"two_hops",{"inheritor":1,"project":1,"event":2,"region":2,"technique":2},distilled(2))
    record(results,"cycle_and_hidden_draft",[5,5,False],[
        len(paths["4"]["items"]),len(distilled(4)),any(item["node"]["code"]=="WRK-000002" for item in paths["4"]["items"])])
    region=next(item for item in paths["2"]["items"] if item["node"]["kind"]=="region")
    record(results,"shortest_typed_path",["belongs_to_project","located_in"],[edge["relation"] for edge in region["path"]])
    bounded=client.get("/api/relations/work/1?depth=2&limit=1").json["items"]
    record(results,"bounded_result",1,len(bounded))
    record(results,"maximum_depth_validation",400,client.get("/api/relations/work/1?depth=5").status_code)
    return {"results":results,"paths":paths,"fixture":{"visible_nodes":len(nodes),"visible_edges":len(actual_edges),
            "hidden_drafts":1,"cycle":"work → project → inheritor → work"}}


def mutation(client, verb, url, body):
    token=client.get("/api/session").json["csrf_token"]
    return client.open(url,method=verb,json=body,headers={"X-CSRF-Token":token})


def evidence_case(root):
    path=root/"evidence.db"
    fixture=seed_database(path)
    secrets=dict(line.split("=",1) for line in fixture.credentials_file.read_text(encoding="utf8").splitlines() if line and not line.startswith("#"))
    media=root/"proof.png"
    raw=(SAMPLES/"media/grid.png").read_bytes()
    media.write_bytes(raw)
    app=create_app({"TESTING":True,"DATABASE":path,"ARCHIVE_MEDIA_ROOT":root})
    def login(user):
        client=app.test_client()
        response=mutation(client,"POST","/api/login",{"username":user,"password":secrets[user.upper()]})
        assert response.status_code==200
        return client

    user,expert,other=[login(name) for name in ("demo_user01","demo_expert01","demo_user02")]
    today=datetime.now(timezone.utc).date()
    payload={"work_id":1,"purpose":"证据独立实验","usage_scope":"课程模拟","requested_start_on":today.isoformat(),
             "requested_end_on":(today+timedelta(days=10)).isoformat()}
    def submit(decision=None):
        result=mutation(user,"POST","/api/authorizations",payload)
        assert result.status_code==201
        aid=result.json["application_id"]
        if decision:
            verdict=mutation(expert,"POST",f"/api/authorizations/{aid}/review",
                             {"decision":decision,"review_note":"固定实验用例"})
            assert verdict.status_code==200
        return aid

    pending=submit()
    denied=submit("rejected")
    approved=submit("approved")
    items={}
    results=[]
    def read(name, aid, client=user):
        response=client.get(f"/api/authorizations/{aid}/evidence")
        items[name]={"http":response.status_code,"response":response.json}
        return response.json.get("checks",{})

    record(results,"pending","not_issued",read("pending",pending)["license_period"]["status"])
    record(results,"rejected","not_issued",read("rejected",denied)["license_period"]["status"])
    complete=read("active_unregistered",approved)
    record(results,"complete_active_chain",["verified","verified","active","verified","unbound","unregistered"],
           [complete[key]["status"] for key in ("catalog","authorization","license_period","audit","license_asset_binding","work_asset")])
    with closing(connect_db(path)) as db:
        actor=dict(db.execute("SELECT user_id,role,inheritor_id FROM system_user WHERE username='demo_user01'").fetchone())
        for name,when,expected in (("future",today-timedelta(days=1),"not_yet_valid"),
                                   ("expired",today+timedelta(days=11),"expired")):
            result=evidence(db,actor,approved,root,today=when)
            items[name]=result
            record(results,name,expected,result["checks"]["license_period"]["status"])
        register(db,root,"WRK-000001",1,"proof.png")
    record(results,"file_matched","matched",read("file_matched",approved)["work_asset"]["status"])
    media.write_bytes(raw+b" altered")
    record(results,"file_modified","mismatch",read("file_modified",approved)["work_asset"]["status"])
    media.unlink()
    record(results,"file_missing","missing",read("file_missing",approved)["work_asset"]["status"])
    read("unowned",approved,other)
    record(results,"unauthorized",404,items["unowned"]["http"])
    # 仅在独立实验库制造日志缺项，以实际 API 检查诊断。
    with closing(connect_db(path)) as db:
        flag=sqlite3.SQLITE_DBCONFIG_ENABLE_TRIGGER
        db.setconfig(flag,False)
        try:
            db.execute("""DELETE FROM operation_log
                          WHERE target_type='authorization_application' AND target_key=? AND action='application.pending'""",
                       (str(approved),))
        finally:
            db.setconfig(flag,True)
    record(results,"audit_gap","incomplete",read("audit_gap",approved)["audit"]["status"])
    return {"results":results,"evidence":items,"date_basis":"UTC; future/expired use injected as-of dates"}


def quality_case(root):
    path=root/"quality.db"
    destination=root/"quality-roundtrip"
    root.mkdir()
    pristine=json.loads((SAMPLES/"json/catalog.json").read_text(encoding="utf8"))
    results,batches=[],[]
    def run(name, transform, expected):
        value=json.loads(json.dumps(pristine))
        transform(value)
        path_in=root/(name+".json")
        path_in.write_text(json.dumps(value,ensure_ascii=False),encoding="utf8")
        outcome=import_catalog(path,path_in,"json")
        batches.append({"case":name,**outcome})
        record(results,name,expected,[outcome["status"],outcome["inserted"]])

    run("valid_json",lambda data:None,["accepted",4])
    run("duplicate_business_codes",lambda data:None,["rejected",0])
    def new_catalog(value):
        value["regions"][0]["region_code"]="RGN-900002"
        value["projects"][0]["region_code"]="RGN-900002"
        value["projects"][0]["project_code"]="PRJ-900002"
        value["projects"][0]["techniques"][0]["technique_code"]="TEC-900002"
        value["projects"][0]["sources"][0]["external_id"]="CAT-002"
    for name, mutate in (
        ("missing_required",lambda p:p.pop("project_name")),
        ("wrong_field_type",lambda p:p.update(project_name=7)),
        ("foreign_key_missing",lambda p:p.update(region_code="RGN-999999")),
        ("invalid_enum",lambda p:p["sources"][0].update(source_type="invalid")),
    ):
        def transform(data):
            new_catalog(data)
            mutate(data["projects"][0])
        run(name,transform,["rejected",0])
    csv_dir=root/"bad-csv"
    csv_dir.mkdir()
    (csv_dir/"regions.csv").write_text("wrong\n",encoding="utf8")
    invalid=import_catalog(path,csv_dir,"csv")
    batches.append({"case":"malformed_csv",**invalid})
    record(results,"malformed_csv",["rejected",0],[invalid["status"],invalid["inserted"]])
    export_catalog(path,destination,"csv")
    recovered=root/"recovered.db"
    csv_result=import_catalog(recovered,destination,"csv")
    batches.append({"case":"csv_roundtrip",**csv_result})
    record(results,"valid_csv",["accepted",4],[csv_result["status"],csv_result["inserted"]])
    export_catalog(recovered,root/"nested","json")
    restored=json.loads((root/"nested/catalog.json").read_text(encoding="utf8"))
    record(results,"csv_json_roundtrip",pristine,restored)
    with closing(connect_db(path)) as db:
        fk=len(db.execute("PRAGMA foreign_key_check").fetchall())
        integrity=db.execute("PRAGMA integrity_check").fetchone()[0]
        table_counts=row_counts(db)
        actual=db.execute("SELECT count(*) FROM project_source").fetchone()[0]
        duplicate_groups=db.execute("""SELECT count(*) FROM (SELECT project_code FROM ich_project
            GROUP BY project_code HAVING count(*)>1)""").fetchone()[0]
    record(results,"database_integrity",["ok",0,0,1],[integrity,fk,duplicate_groups,actual])
    destination=root/"core"
    counts=export_database(path,destination)
    separate={}
    for table in counts:
        with (destination/(table+".csv")).open(encoding="utf-8-sig",newline="") as file:
            reader=csv.reader(file)
            header=next(reader)
            assert "password_hash" not in header
            separate[table]=sum(1 for row in reader)
    record(results,"csv_export_count",table_counts,separate)
    return {"results":results,"batches":batches,"accepted_batches":sum(x["status"]=="accepted" for x in batches),
            "total_batches":len(batches),"valid_batch_count":2,"successful_valid_batches":sum(x["status"]=="accepted" for x in batches),
            "exported_table_counts":counts}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    env=environment()
    with TemporaryDirectory(prefix="heritage-cases-") as dir:
        root=Path(dir)
        for name,case in (("graph_correctness",graph_case),("provenance_cases",evidence_case),("quality_cases",quality_case)):
            t=perf_counter()
            result=case(root if name!="quality_cases" else root/"quality-sandbox")
            write_json(args.output/(name+".json"),{"environment":env,"seconds":perf_counter()-t,**result})
            write_csv(args.output/(name+".csv"),[{**r,"expected":json.dumps(r["expected"],ensure_ascii=False),
                       "actual":json.dumps(r["actual"],ensure_ascii=False)} for r in result["results"]])
            if not all(record["passed"] for record in result["results"]):
                raise AssertionError(f"{name}: 预期与实测不一致")


if __name__=="__main__":
    main()
