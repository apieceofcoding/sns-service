import os
from datetime import UTC, datetime

import pytest
from redis import Redis

from sns_recommend import seed
from sns_recommend.config import settings
from sns_recommend.db import clear_tables, connection, initialize, source_connection

READER = 7
POSTS = 240


def pytest_configure() -> None:
    os.environ.setdefault("MODEL_MODE", "fixture")


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> None:
    if not os.environ.get("SNS_TEST_DISPOSABLE_DB"):
        pytest.skip("needs disposable databases")
    initialize()
    with connection() as conn:
        clear_tables(conn)
    Redis.from_url(settings().redis_url).flushdb()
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
