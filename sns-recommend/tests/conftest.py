import os
from datetime import UTC, datetime

import pytest

from sns_recommend import seed
from sns_recommend.config import settings
from sns_recommend.db import clear_tables, connection, initialize, source_connection
from sns_recommend.embedding import embeddings
from sns_recommend.serving.feed import redis_client

READER = 7
POSTS = 240
TOPICS = [
    ["python", "fastapi", "postgresql", "백엔드", "데이터베이스"],
    ["서울", "제주", "여행", "사진", "맛집"],
    ["운동", "러닝", "건강", "근력", "훈련"],
    ["llm", "ai", "모델", "프롬프트", "임베딩"],
    ["영상", "브이로그", "촬영", "편집"],
    ["식단", "단백질", "밀프렙", "닭가슴살"],
]


def fake_embed(texts: list[str]) -> list[list[float]]:
    vectors = []
    for text in texts:
        counts = [float(sum(word in text.lower() for word in topic)) for topic in TOPICS]
        vectors.append(counts + [0.01] * (settings().dimensions - len(counts)))
    return vectors


@pytest.fixture(autouse=True)
def no_model_api(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(embeddings, "embed", fake_embed)


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.environ.get("SNS_TEST_DISPOSABLE_DB"):
        pytest.skip("needs disposable databases")
    initialize()
    with connection() as conn:
        clear_tables(conn)
    redis_client().flushdb()
    monkeypatch.setattr(seed, "POSTS", POSTS)
    seed.seed()


def rows(action: str, user_id: int = READER) -> list[dict]:
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM user_events WHERE user_id=%s AND action=%s ORDER BY occurred_at",
            (user_id, action),
        ).fetchall()


def add_like(post_id: int = 1) -> int:
    now = datetime.now(UTC)
    with source_connection() as conn:
        return conn.execute(
            """INSERT INTO likes(user_id,post_id,created_at,modified_at)
            VALUES (%s,%s,%s,%s) RETURNING id""",
            (READER, post_id, now, now),
        ).fetchone()["id"]
