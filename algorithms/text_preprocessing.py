"""Unicode 规范化与字符特征。"""
import unicodedata

NGRAM_RANGE = (1, 2)


def normalize(text):
    value = unicodedata.normalize("NFKC", text or "").casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in value).split())


def ngrams(text, bounds=NGRAM_RANGE):
    for word in normalize(text).split():
        for size in range(bounds[0], bounds[1] + 1):
            yield from (word[i:i + size] for i in range(len(word) - size + 1))
