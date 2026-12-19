"""按公开业务键交换地区、项目、技艺和来源。命令行在本地管理环境运行。"""
import argparse
from contextlib import closing
import csv
from functools import lru_cache
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import connect_db, write_transaction
from scripts.export_data import spreadsheet_cell
from scripts.init_db import initialize

FIELDS = {
    "regions": ("region_code", "region_name", "region_level", "parent_code"),
    "projects": ("project_code", "project_name", "region_code", "category", "level", "description"),
    "techniques": ("project_code", "technique_code", "technique_name", "description", "materials", "process_steps"),
    "sources": ("project_code", "source_type", "provider", "external_id", "collected_on"),
}
NULLABLE = {"description", "parent_code", "materials", "process_steps"}
CODES = {"project_code": "PRJ", "region_code": "RGN", "parent_code": "RGN", "technique_code": "TEC"}
SELECTS = {
    "regions": """SELECT r.region_code,r.region_name,r.region_level,p.region_code AS parent_code
                  FROM region r LEFT JOIN region p ON p.region_id=r.parent_id
                  ORDER BY CASE r.region_level WHEN 'province' THEN 1 WHEN 'city' THEN 2 ELSE 3 END,r.region_code""",
    "projects": """SELECT project_code,project_name,region_code,category,level,description
                   FROM ich_project JOIN region USING(region_id) ORDER BY project_code""",
    "techniques": """SELECT project_code,technique_code,technique_name,t.description,materials,process_steps
                     FROM technique t JOIN ich_project USING(project_id) ORDER BY project_code,technique_code""",
    "sources": """SELECT project_code,source_type,provider,external_id,collected_on FROM project_source
                  JOIN ich_project USING(project_id) ORDER BY project_code,provider,external_id""",
}


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("JSON 含重复属性")
        result[name] = value
    return result


def check_keys(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise ValueError("字段集合与交换模式不一致")


def array(value):
    if not isinstance(value, list):
        raise ValueError("应为 JSON 数组")
    return value


class InputError(ValueError):
    """解析失败时保留源对象或文件位置，避免误报上一条成功记录。"""

    def __init__(self, location, message):
        self.location = location
        super().__init__(message)


WEB_FIELDS = {
    "memberships": ("project_code", "inheritor_code", "participation_role"),
    "works": ("project_code", "inheritor_code", "work_code", "title", "media_type", "summary"),
}


def read_json(path, *, works=False):
    with path.open(encoding="utf-8-sig") as handle:
        document = json.load(handle, object_pairs_hook=unique_fields)
    schema_version = document.get("schema_version") if isinstance(document, dict) else None
    groups = ("memberships", "works") if works and schema_version == 2 else ()
    check_keys(document, ("schema_version", "regions", "projects", *groups))
    if type(schema_version) is not int or schema_version not in ((1, 2) if works else (1,)):
        raise ValueError("不支持的交换版本")
    regions = array(document["regions"])
    projects = array(document["projects"])
    for i, record in enumerate(regions):
        yield "regions", f"regions[{i}]", record
    for i, project in enumerate(projects):
        loc = f"projects[{i}]"
        if not isinstance(project, dict):
            raise InputError(loc, "应为项目对象")
        record = project.copy()
        children = {name: record.pop(name, None) for name in ("techniques", "sources")}
        yield "projects", loc, record
        for name, group in children.items():
            if not isinstance(group, list):
                raise InputError(f"{loc}.{name}", "应为数组")
            for j, child in enumerate(group):
                at = f"{loc}.{name}[{j}]"
                if not isinstance(child, dict) or "project_code" in child:
                    raise InputError(at, "子项字段不合法")
                yield name, at, {"project_code": record["project_code"], **child}


    for group in groups:
        for i, record in enumerate(array(document[group])):
            yield group, f"{group}[{i}]", record


def csv_text(value):
    if isinstance(value, str) and value.startswith("'"):
        return "'" + value
    return spreadsheet_cell(value)


def decode_cell(value):
    if value.startswith("'") and (value.startswith("''") or spreadsheet_cell(value[1:]) == value):
        return value[1:]
    return value or None


def read_csv(folder):
    for group, fields in FIELDS.items():
        path = folder / (group + ".csv")
        try:
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.reader(handle, strict=True)
                if next(reader, None) != list(fields):
                    raise InputError(f"{path.name}:1", "表头不一致")
                for values in reader:
                    loc = f"{path.name}:{reader.line_num}"
                    if len(values) != len(fields):
                        raise InputError(loc, "列数不符")
                    yield group, loc, dict(zip(fields, map(decode_cell, values)))
        except csv.Error as error:
            raise InputError(f"{path.name}:{reader.line_num}", str(error)) from error
        except (OSError, UnicodeError) as error:
            raise InputError(path.name, "文件不可读或编码错误") from error


def validated(group, record):
    check_keys(record, (FIELDS | WEB_FIELDS)[group])
    code_prefixes = CODES | {"inheritor_code": "IHR", "work_code": "WRK"}
    for key, value in record.items():
        if value is None and key in NULLABLE:
            continue
        if not isinstance(value, str) or not value.strip() or "\0" in value:
            raise ValueError(f"{key} 需要非空文本")
        if key in code_prefixes and not re.fullmatch(code_prefixes[key] + r"-[0-9]{6}", value):
            raise ValueError(f"{key} 编号格式不符")
    return dict(record)


def insert_record(db, group, record, batch, refer):
    data = validated(group, record)
    if group == "regions":
        code = data.pop("parent_code")
        if code:
            data["parent_id"] = refer("region", "region_code", "region_id", code)
        table = "region"
    elif group == "projects":
        data["region_id"] = refer("region", "region_code", "region_id", data.pop("region_code"))
        table = "ich_project"
    else:
        data["project_id"] = refer("ich_project", "project_code", "project_id", data.pop("project_code"))
        table = {"techniques": "technique", "sources": "project_source",
                 "memberships": "project_inheritor", "works": "digital_work"}[group]
        if group == "sources":
            data["batch_id"] = batch
        if group in WEB_FIELDS:
            person = refer("inheritor", "inheritor_code", "inheritor_id", data.pop("inheritor_code"))
            data["inheritor_id" if group == "memberships" else "creator_id"] = person
        if group == "works":
            data["storage_path"] = "imports/metadata/" + data["work_code"]
            if len(data["title"]) > 120 or len(data["summary"]) > 1500:
                raise ValueError("作品标题或摘要超出长度限制")
    columns = ",".join(data)
    placeholders = ",".join("?" for _ in data)
    return db.execute(f"INSERT INTO {table}({columns}) VALUES ({placeholders})", tuple(data.values())).lastrowid


def lookup(db, table, key, pk, value):
    row = db.execute(f"SELECT {pk} FROM {table} WHERE {key}=?", (value,)).fetchone()
    if not row:
        raise ValueError(f"{key} 引用不存在")
    return row[0]


def import_catalog(database, path, fmt):
    if fmt not in ("json", "csv"):
        raise ValueError("未知导入格式")
    path = path.resolve()
    initialize(database)
    with closing(connect_db(database)) as db:
        return apply_batch(db, path, fmt, path.name)


def apply_batch(db, path, fmt, source_name, *, actor_id=None):
    counts = dict.fromkeys(FIELDS, 0)
    draft_works = []
    location = source_name
    with write_transaction(db):
        batch = db.execute("""INSERT INTO import_batch(source_file,format,status,inserted_rows,quality_result)
                              VALUES (?,?,'accepted',0,'{}')""", (source_name, fmt)).lastrowid
        @lru_cache(maxsize=4096)
        def refer(table, key, pk, value):
            return lookup(db, table, key, pk, value)

        db.execute("SAVEPOINT catalog_rows")
        try:
            source = read_csv(path) if fmt == "csv" else read_json(path, works=actor_id is not None)
            for group, location, record in source:
                key = insert_record(db, group, record, batch, refer)
                if group == "works":
                    draft_works.append({"id": key, "code": record["work_code"], "title": record["title"]})
                counts[group] = counts.get(group, 0) + 1
        except (ValueError, OSError, csv.Error, sqlite3.IntegrityError) as error:
            db.execute("ROLLBACK TO catalog_rows")
            if isinstance(error, InputError):
                location = error.location
            result = {"location": location, "error": str(error), "inserted": 0}
            status = "rejected"
        else:
            result = {"counts": counts, "inserted": sum(counts.values())}
            if draft_works:
                result["draft_works"] = draft_works
            status = "accepted"
        finally:
            db.execute("RELEASE catalog_rows")
        db.execute("UPDATE import_batch SET status=?, inserted_rows=?, quality_result=? WHERE batch_id=?",
                   (status, result["inserted"], json.dumps(result, ensure_ascii=False), batch))
        if actor_id is not None:
            db.execute("""INSERT INTO operation_log(actor_id,action,detail) VALUES (?,'web.data.import',?)""",
                       (actor_id, json.dumps({"batch_id": batch, "status": status})))
    return {"batch_id": batch, "status": status, **result}


def export_catalog(database, destination, fmt):
    if fmt not in ("json", "csv"):
        raise ValueError("未知导出格式")
    if not database.is_file() or destination.exists():
        raise ValueError("需要已有数据库及新的导出目录")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as temp, closing(connect_db(database)) as db:
        folder = Path(temp) / "catalog"
        folder.mkdir()
        db.execute("BEGIN")
        if fmt == "csv":
            for group, fields in FIELDS.items():
                with (folder / (group + ".csv")).open("w", encoding="utf-8-sig", newline="") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(fields)
                    writer.writerows([csv_text(value) for value in row] for row in db.execute(SELECTS[group]))
        else:
            regions = [dict(r) for r in db.execute(SELECTS["regions"])]
            projects = {r["project_code"]: dict(r, techniques=[], sources=[]) for r in db.execute(SELECTS["projects"])}
            for group in ("techniques", "sources"):
                for row in db.execute(SELECTS[group]):
                    child = dict(row)
                    projects[child.pop("project_code")][group].append(child)
            document = {"schema_version": 1, "regions": regions, "projects": list(projects.values())}
            (folder / "catalog.json").write_text(json.dumps(document, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
        folder.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("import", "export"))
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--format", choices=("csv", "json"), required=True)
    parser.add_argument("--path", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "export":
        export_catalog(args.db, args.path, args.format)
        return 0
    result = import_catalog(args.db, args.path, args.format)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "accepted")


if __name__ == "__main__":
    raise SystemExit(main())
