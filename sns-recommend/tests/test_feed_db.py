import pytest
from conftest import READER, add_like

from sns_recommend import (
    event_worker,
    events,
    feed,
    generation,
    profiles,
    ranking,
    retrieval,
    simulator,
    training,
    worker,
)
from sns_recommend.db import source_connection

pytestmark = pytest.mark.usefixtures("db")


def test_cancelled_like_leaves_the_user_vector() -> None:
    like_id = add_like()
    event_worker.poll_once()
    assert profiles.build_user_vector(READER) is not None
    with source_connection() as conn:
        conn.execute("UPDATE likes SET deleted_at=now(),modified_at=now() WHERE id=%s", (like_id,))
    event_worker.sync_events()
    assert profiles.build_user_vector(READER) is None


def test_shown_post_is_excluded() -> None:
    with source_connection() as conn:
        conn.execute(
            "INSERT INTO post_actions(user_id,post_id,action,created_at,recorded_at) VALUES (%s,5,'IMPRESSION',now(),now())",
            (READER,),
        )
    event_worker.sync_events()
    assert events.excluded_ids(READER) == {5}


def test_worker_rebuilds_lists_only_for_active_users_without_a_fresh_list() -> None:
    event_worker.drain()
    assert worker.due_users() == []
    with source_connection() as conn:
        conn.execute(
            "INSERT INTO post_actions(user_id,post_id,action,created_at,recorded_at) VALUES (%s,5,'IMPRESSION',now(),now())",
            (READER,),
        )
    event_worker.sync_events()
    assert worker.due_users() == [READER]
    assert worker.run_once() == 1
    assert worker.due_users() == []


def test_reading_without_a_list_asks_the_worker() -> None:
    assert feed.read_feed(READER)["ready"] is False
    assert worker.due_users() == [READER]
    built = generation.generate(READER)
    assert feed.read_feed(READER)["post_ids"] == built["ids"]


def test_candidate_recall_uses_only_what_was_known_before() -> None:
    simulator.simulate(users=40, sessions=10, hours=3)
    event_worker.drain()
    report = retrieval.candidate_recall(hours=1)
    recall = report["recall@30"]
    assert report["targets"] > 0
    assert all(0 <= value <= 1 for value in recall.values())
    assert recall["candidates"] > recall["random"]


def test_history_skips_cancelled_likes() -> None:
    keep, cancel = add_like(1), add_like(2)
    with source_connection() as conn:
        conn.execute("UPDATE likes SET deleted_at=now(),modified_at=now() WHERE id=%s", (cancel,))
    event_worker.poll_once()
    assert keep and [h[0] for h in ranking.recent_history(READER)] == [1]


def test_without_a_model_the_retrieval_order_is_published() -> None:
    event_worker.drain()
    add_like()
    event_worker.sync_events()
    result = generation.generate(READER)
    assert result["strategy"] == "embedding"


def test_trained_model_is_served(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(training.settings(), "model_dir", str(tmp_path))
    simulator.simulate(users=40, sessions=6, hours=3)
    event_worker.drain()
    report = training.train(epochs=2)
    served = generation.generate(READER)
    assert served["strategy"] == "model" and served["model_version"] == report["trained_until"]
