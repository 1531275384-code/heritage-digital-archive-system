"""从只读快照预构建公开加权检索索引。"""
import argparse
from contextlib import closing
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import DEFAULT_DB_PATH, connect_db, read_snapshot
from services.index_artifact import save
from services.search_service import build_index
from services.snapshot_cache import scope_key


def build(database, destination):
    if not database.is_file():
        raise ValueError("请先初始化数据库")
    if destination.suffix.lower() != ".gz" or destination.resolve() == database.resolve():
        raise ValueError("请指定独立的 .gz 检索索引文件")
    with closing(connect_db(database)) as db, read_snapshot(db):
        scope = scope_key(db, None)
        snapshot = build_index(db, None, "weighted")
    save(destination, scope, snapshot)
    return {"version": snapshot[0], "works": len(snapshot[1]), "index_bytes": destination.stat().st_size}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_DB_PATH.parent / "public-search.json.gz")
    args = parser.parse_args()
    print(build(args.db, args.output))
