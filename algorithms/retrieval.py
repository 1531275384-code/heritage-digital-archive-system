"""四个字段的可配置融合，另设作品标题单列对照。"""
from dataclasses import dataclass
from hashlib import sha256
from heapq import nsmallest
import json
from math import isfinite

from algorithms.text_vectorizer import TfidfIndex

INDEX_SCHEMA = "tfidf-char-1-2-v1"
FIELDS = ("name", "technique", "summary", "tags")
DEFAULT_WEIGHTS = (0.35, 0.20, 0.20, 0.25)


@dataclass(frozen=True)
class Document:
    id: int
    name: str
    technique: str
    summary: str
    tags: str
    title: str = ""


def version(documents):
    digest = sha256(INDEX_SCHEMA.encode("ascii"))
    for doc in documents:
        digest.update(json.dumps([doc.id, doc.title, *(getattr(doc, f) for f in FIELDS)],
                                 ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        digest.update(b"\n")
    return f"{INDEX_SCHEMA}:{digest.hexdigest()}"


def weights_for(values):
    values = tuple(values)
    total = sum(values)
    if len(values) != len(FIELDS) or any(not isfinite(v) or v < 0 for v in values) or not isfinite(total) or total <= 0:
        raise ValueError("需要四个有限非负权重，且总和大于零")
    return tuple(value / total for value in values)


class ResourceIndex:
    def __init__(self, documents, fields=FIELDS):
        documents = tuple(documents)
        self.fields = {field: TfidfIndex((doc.id, getattr(doc, field)) for doc in documents)
                       for field in fields}

    def search_title(self, query, candidates, limit):
        by_id = {key: {"title": score} for key, score in self.fields["title"].score(query).items()
                 if key in candidates}
        return self._top(by_id, limit)

    def search(self, query, candidates, limit, weights=DEFAULT_WEIGHTS):
        by_id = {}
        for field, weight in zip(FIELDS, weights_for(weights), strict=True):
            if weight == 0:
                continue
            for key, score in self.fields[field].score(query).items():
                if key in candidates:
                    by_id.setdefault(key, {})[field] = weight * score
        return self._top(by_id, limit)

    @staticmethod
    def _top(by_id, limit):
        ranked = ((key, sum(parts.values()), parts) for key, parts in by_id.items())
        return nsmallest(limit, ranked, key=lambda hit: (-round(hit[1], 12), hit[0]))
