"""轻量本地 TF-IDF 向量检索（余弦相似度）。

明确说明边界：这不是调用外部 embedding API、也不是神经网络语义向量——是信息检索里
标准的"向量空间模型"（TF-IDF + cosine），比此前纯字符重叠计分更准确（有逆文档频率加权、
有长度归一化），但不理解同义词/语义改写。语料规模是MVP级别（教学与试点活动），查询时
现算 IDF 完全够用，也避免了预计算索引过期不一致的问题（参考 activity_checks 全局指纹
曾经踩过的坑：缓存的中间结果和实际数据对不上）。
"""
import math
import re
from collections import Counter


def tokenize(text: str) -> list[str]:
    """英文/数字按词切分，中文按字符二元组（bigram）切分——没有分词词典依赖。"""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    for phrase in re.findall(r"[一-鿿]+", text):
        tokens += [phrase[i:i + 2] for i in range(max(1, len(phrase) - 1))]
    return tokens


def _vectorize(tokens: list[str], df: Counter, n_docs: int) -> dict[str, float]:
    tf = Counter(tokens)
    vec = {term: count * (math.log((n_docs + 1) / (df.get(term, 0) + 1)) + 1) for term, count in tf.items()}
    norm = math.sqrt(sum(weight * weight for weight in vec.values())) or 1.0
    return {term: weight / norm for term, weight in vec.items()}


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    """两个向量都已 L2 归一化，点积即余弦相似度。"""
    if len(a) > len(b):
        a, b = b, a
    return sum(weight * b.get(term, 0.0) for term, weight in a.items())


def rank(query_text: str, corpus_texts: list[str]) -> list[float]:
    """用候选语料自身的词频分布算 IDF，再把查询投影到同一个向量空间里算余弦相似度。
    corpus_texts 为空时返回空列表；corpus_texts 和返回值一一对应。"""
    if not corpus_texts:
        return []
    token_lists = [tokenize(text) for text in corpus_texts]
    df = Counter()
    for tokens in token_lists:
        df.update(set(tokens))
    n_docs = len(corpus_texts)
    vectors = [_vectorize(tokens, df, n_docs) for tokens in token_lists]
    query_vector = _vectorize(tokenize(query_text), df, n_docs)
    return [cosine(query_vector, vector) for vector in vectors]
