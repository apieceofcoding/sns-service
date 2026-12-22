from datetime import UTC, datetime, timedelta

import pytest

from sns_recommend import retrieval

NOW = datetime(2026, 10, 10, 12, tzinfo=UTC)


def post(post_id, *, age_hours=24, likes=0):
    return {"id": post_id, "like_count": likes, "created_at": NOW - timedelta(hours=age_hours)}


@pytest.fixture
def candidates_from(monkeypatch):
    def run(posts, similar, seen=()):
        monkeypatch.setattr(retrieval.source, "recent_posts", lambda *_: posts)
        monkeypatch.setattr(retrieval, "seen_ids", lambda *_: set(seen))
        monkeypatch.setattr(retrieval, "build_user_vector", lambda *_: [1.0] if similar else None)
        monkeypatch.setattr(retrieval, "similarities", lambda *_: similar)
        return retrieval.retrieve_candidates(7)

    return run


def test_similar_posts_are_mixed_with_fresh_and_popular_ones(candidates_from):
    posts = [post(i) for i in range(1, 41)]
    posts += [post(100 + i, age_hours=1) for i in range(5)]
    posts += [post(200 + i, likes=1000) for i in range(5)]
    found = candidates_from(posts, {i: 0.9 - i / 100 for i in range(1, 41)})
    by_source = {name: [p["id"] for p in found if p["source"] == name] for name in ("embedding", "latest", "popular")}
    assert by_source["embedding"] == list(range(1, 21))
    assert sorted(by_source["latest"]) == list(range(100, 105))
    assert sorted(by_source["popular"]) == list(range(200, 205))


def test_new_user_starts_with_fresh_and_popular_posts(candidates_from):
    found = candidates_from([post(i, age_hours=i, likes=i) for i in range(1, 41)], {})
    assert len(found) == 30
    assert {p["source"] for p in found} == {"latest", "popular"}


def test_seen_posts_are_left_out(candidates_from):
    posts = [post(i) for i in range(1, 6)]
    found = candidates_from(posts, dict.fromkeys(range(1, 6), 0.5), seen=[2, 3])
    assert sorted(p["id"] for p in found) == [1, 4, 5]
