import pytest
from conftest import READER, add_like

from sns_recommend import simulator
from sns_recommend.db import source_connection
from sns_recommend.embedding import embedding_worker
from sns_recommend.events import event_worker
from sns_recommend.ranker import ranking, training
from sns_recommend.serving import feed, feed_worker, generation, retrieval

pytestmark = pytest.mark.usefixtures("db")


def show(post_id: int) -> None:
    with source_connection() as conn:
        conn.execute(
            """INSERT INTO post_actions(user_id,post_id,action,created_at,recorded_at)
            VALUES (%s,%s,'IMPRESSION',now(),now())""",
            (READER, post_id),
        )
    event_worker.sync_events()


def cancel(like_id: int) -> None:
    with source_connection() as conn:
        conn.execute("UPDATE likes SET deleted_at=now(),modified_at=now() WHERE id=%s", (like_id,))
    event_worker.sync_events()


def test_cancelled_like_leaves_the_user_vector_and_the_history() -> None:
    like_id = add_like()
    event_worker.sync_events()
    embedding_worker.run_until_empty()
    assert retrieval.build_user_vector(READER) is not None
    assert [h[0] for h in ranking.recent_history(READER)] == [1]
    cancel(like_id)
    assert retrieval.build_user_vector(READER) is None
    assert ranking.recent_history(READER) == []


def test_candidates_are_recent_unseen_and_not_mine() -> None:
    embedding_worker.run_until_empty()
    add_like()
    before = [c["id"] for c in retrieval.retrieve_candidates(READER)]
    assert len(before) == len(set(before)) == 30
    show(before[0])
    assert retrieval.seen_ids(READER) == {before[0]}
    assert before[0] not in [c["id"] for c in retrieval.retrieve_candidates(READER)]


def test_feed_worker_builds_lists_for_active_and_waiting_users() -> None:
    embedding_worker.run_until_empty()
    assert feed_worker.run_once() == 0
    assert feed.read_feed(READER) == {"ready": False, "post_ids": []}
    assert feed_worker.run_once() == 1
    built = feed.read_feed(READER)["post_ids"]
    assert len(built) == 30
    assert feed_worker.run_once() == 0
    show(built[0])
    assert feed.read_feed(READER)["post_ids"] == built[1:]
    assert feed_worker.run_once() == 1


def test_trained_model_reorders_the_candidates(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(training.settings(), "model_dir", str(tmp_path))
    simulator.simulate(users=40, sessions=6, hours=3)
    event_worker.run_until_empty()
    embedding_worker.run_until_empty()
    order = [c["id"] for c in retrieval.retrieve_candidates(READER)]
    assert generation.generate(READER)["ids"] == order
    training.train(epochs=2)
    ranked = generation.generate(READER)["ids"]
    assert sorted(ranked) == sorted(order) and ranked != order
