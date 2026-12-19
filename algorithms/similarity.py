"""稀疏向量的 L2 归一化。单位向量点积即余弦值。"""
from math import sqrt


def unit(vector):
    length = sqrt(sum(weight * weight for weight in vector.values()))
    return {term: weight / length for term, weight in vector.items()} if length else {}
