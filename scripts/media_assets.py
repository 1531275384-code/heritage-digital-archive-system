"""登记和复核作品文件版本。根目录由本机档案管理人员指定。"""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import connect_db, write_transaction

MAX_BYTES = 16 * 1024 * 1024
TYPES = {".png": "image", ".jpg": "image", ".jpeg": "image", ".wav": "audio", ".ogg": "audio",
         ".mp4": "video", ".y4m": "video", ".pdf": "document", ".txt": "document"}


def inspect_file(root, relative):
    parts = relative.split("/")
    if (not re.fullmatch(r"[A-Za-z0-9_./-]+", relative)
            or any(p in ("", ".", "..") or p.endswith(".") or PureWindowsPath(p).is_reserved() for p in parts)):
        raise ValueError("需要受控的相对文件路径")
    root = root.resolve(strict=True)
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("文件超出媒体根目录或不是普通文件")
    kind = TYPES.get(PurePosixPath(relative).suffix.lower())
    if not kind:
        raise ValueError("不支持的媒体扩展名")
    if not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("文件须为 1 字节至 16 MiB")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(65536), b""):
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError("文件超过 16 MiB")
            digest.update(chunk)
    if size == 0:
        raise ValueError("空文件")
    return kind, size, digest.hexdigest()


def register(db, root, work_code, version, relative):
    kind, size, digest = inspect_file(root, relative)
    with write_transaction(db):
        work = db.execute("SELECT work_id,media_type FROM digital_work WHERE work_code=?", (work_code,)).fetchone()
        if not work or work["media_type"] != kind:
            raise ValueError("作品不存在或媒体类型不一致")
        db.execute("""INSERT INTO work_asset(work_id,version,relative_path,media_type,byte_size,sha256)
                      VALUES (?,?,?,?,?,?)""", (work["work_id"], version, relative, kind, size, digest))
    return {"work_code": work_code, "version": version, "bytes": size, "sha256": digest}


def verify(db, root, work_code, version):
    row = db.execute("""SELECT a.* FROM work_asset a JOIN digital_work w USING(work_id)
                        WHERE w.work_code=? AND a.version=?""", (work_code, version)).fetchone()
    if row is None:
        return "unregistered"
    try:
        values = inspect_file(root, row["relative_path"])
    except FileNotFoundError:
        return "missing"
    return "matched" if values == (row["media_type"], row["byte_size"], row["sha256"]) else "mismatch"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "verify"))
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument("--path")
    args = parser.parse_args()
    if not args.db.is_file() or (args.action == "register" and not args.path):
        parser.error("请指定已有项目库及登记文件路径")
    with closing(connect_db(args.db)) as db:
        if args.action == "verify":
            result = verify(db, args.root, args.work, args.version)
            print(result)
            return int(result != "matched")
        print(json.dumps(register(db, args.root, args.work, args.version, args.path), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
