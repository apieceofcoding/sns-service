from sns_recommend.embedding.embeddings import embed_texts


def test_vectors_are_normalized_and_keep_topics():
    a, b, c = embed_texts(["Python 백엔드", "PostgreSQL FastAPI", "제주 여행"])

    def dot(x, y):
        return sum(i * j for i, j in zip(x, y, strict=True))

    assert len(a) == 768
    assert dot(a, b) > dot(a, c)
    assert abs(dot(a, a) - 1) < 1e-6
