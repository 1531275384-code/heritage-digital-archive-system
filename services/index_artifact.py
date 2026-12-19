"""可选的公开检索索引快照。只在受控部署目录中读写。"""
from gzip import open as gzip_open
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import zlib

from algorithms.retrieval import FIELDS, INDEX_SCHEMA, ResourceIndex
from algorithms.text_vectorizer import TfidfIndex

FORMAT = "field-jsonl-v1"


def save(path, scope, snapshot):
    index_version, ids, index = snapshot
    header = {"format": FORMAT, "schema": INDEX_SCHEMA, "scope": scope, "version": index_version, "ids": sorted(ids)}
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with gzip_open(temporary, "wt", encoding="utf-8") as output:
            output.write(json.dumps(header, ensure_ascii=False, separators=(",", ":")) + "\n")
            for field, column in index.fields.items():
                output.write(json.dumps([field, len(column.idf)], ensure_ascii=False) + "\n")
                for term, idf in column.idf.items():
                    output.write(json.dumps([term, idf, column.postings[term]],
                                            ensure_ascii=False, separators=(",", ":")) + "\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def load(path, scope):
    if not path or scope[1:] != ("public",):
        return None
    try:
        with gzip_open(path, "rt", encoding="utf-8") as source:
            header = json.loads(source.readline())
            if header["format"] != FORMAT or header["schema"] != INDEX_SCHEMA or tuple(header["scope"]) != scope:
                return None
            index = ResourceIndex((), fields=())
            for expected in FIELDS:
                field, count = json.loads(source.readline())
                if field != expected or type(count) is not int or count < 0:
                    return None
                column = TfidfIndex(())
                for _ in range(count):
                    term, idf, postings = json.loads(source.readline())
                    column.idf[term] = idf
                    column.postings[term] = postings
                index.fields[field] = column
            if source.read(1):
                return None
        return header["version"], frozenset(header["ids"]), index
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, zlib.error):
        return None
