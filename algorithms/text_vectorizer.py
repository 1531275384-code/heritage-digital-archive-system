"""平滑 TF-IDF，倒排表按特征存放稀疏矩阵非零项。"""
from collections import Counter, defaultdict
from math import log

from algorithms.similarity import unit
from algorithms.text_preprocessing import ngrams


class TfidfIndex:
    def __init__(self, documents):
        counts = {key: Counter(ngrams(text)) for key, text in documents}
        frequency = Counter()
        for terms in counts.values():
            frequency.update(terms.keys())
        self.idf = {term: log((1 + len(counts)) / (1 + n)) + 1 for term, n in frequency.items()}
        self.postings = defaultdict(list)
        for key, terms in counts.items():
            for term, weight in self._vector(terms).items():
                self.postings[term].append((key, weight))

    def _vector(self, terms):
        return unit({term: (1 + log(n)) * self.idf[term] for term, n in terms.items() if term in self.idf})

    def score(self, query):
        scores = defaultdict(float)
        for term, weight in self._vector(Counter(ngrams(query))).items():
            for key, value in self.postings[term]:
                scores[key] += value * weight
        return {key: min(score, 1.0) for key, score in scores.items()}
