import math

from .model_api import embed


def normalize(vector):
    norm = math.sqrt(sum(x * x for x in vector)) or 1
    return [x / norm for x in vector]


def embed_texts(texts):
    return [normalize(vector) for vector in embed(texts)]


def vector_sql(vector):
    return "[" + ",".join(str(float(x)) for x in vector) + "]"
