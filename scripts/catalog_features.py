"""从目录事实构造项目 × 离散属性的二值 CSR 实验输入。"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import connect_db


def extract(database):
    if not database.is_file():
        raise ValueError("需要已初始化的项目库")
    with closing(connect_db(database)) as db:
        db.execute("BEGIN")
        rows = {}
        for code, category, level in db.execute("SELECT project_code,category,level FROM ich_project ORDER BY project_code"):
            rows[code] = {"category=" + category, "level=" + level}
        for code, material in db.execute("""SELECT p.project_code,t.materials FROM technique t
                                            JOIN ich_project p USING(project_id) WHERE t.materials IS NOT NULL"""):
            rows[code].add("materials=" + material)
    columns = sorted({feature for record in rows.values() for feature in record})
    column_id = {name: i for i, name in enumerate(columns)}
    indptr = [0]
    indices = []
    for features in rows.values():
        indices.extend(sorted(column_id[f] for f in features))
        indptr.append(len(indices))
    return {"schema_version": 1, "format": "csr", "shape": [len(rows), len(columns)], "row_keys": list(rows),
            "columns": columns, "indptr": indptr, "indices": indices, "data": [1] * len(indices)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(extract(args.db), ensure_ascii=False, indent=2))
