from datetime import UTC, datetime, timedelta

import pytest
from conftest import READER, add_like, rows

from sns_recommend import simulator
from sns_recommend.db import connection, source_connection
from sns_recommend.embedding import embedding_worker
from sns_recommend.events import event_worker
from sns_recommend.events.sync_cursor import load_position

pytestmark = pytest.mark.usefixtures("db")


def test_like_is_copied_once_and_cancel_is_recorded() -> None:
    like_id = add_like()
    event_worker.sync_events()
    assert event_worker.sync_events() == 0
    assert [r["source_id"] for r in rows("like")] == [like_id]

    with source_connection() as conn:
        conn.execute("UPDATE likes SET deleted_at=now(),modified_at=now() WHERE id=%s", (like_id,))
    assert event_worker.sync_events() == 1
    assert rows("like")[0]["deleted_at"] is not None


def test_reply_and_repost_target_the_original_post() -> None:
    now = datetime.now(UTC)
    with source_connection() as conn:
        conn.execute(
            """INSERT INTO posts(content,user_id,parent_id,like_count,repost_count,reply_count,
            view_count,created_at,modified_at) VALUES ('답글',%s,2,0,0,0,0,%s,%s)""",
            (READER, now, now),
        )
        conn.execute(
            """INSERT INTO posts(content,user_id,repost_id,like_count,repost_count,reply_count,
            view_count,created_at,modified_at) VALUES ('',%s,3,0,0,0,0,%s,%s)""",
            (READER, now, now),
        )
    event_worker.sync_events()
    assert rows("reply")[0]["post_id"] == 2
    assert rows("repost")[0]["post_id"] == 3


def test_impression_and_click_are_copied() -> None:
    with source_connection() as conn:
        conn.execute(
            "INSERT INTO post_actions(user_id,post_id,action,created_at,recorded_at) VALUES (%s,5,'IMPRESSION',now(),now())",
            (READER,),
        )
    event_worker.sync_events()
    assert [r["post_id"] for r in rows("impression")] == [5]
    with source_connection() as conn:
        conn.execute(
            "INSERT INTO post_actions(user_id,post_id,action,created_at,recorded_at) VALUES (%s,6,'CLICK',now(),now())",
            (READER,),
        )
    event_worker.sync_events()
    assert len(rows("click")) == 1


def test_only_new_or_edited_posts_are_embedded() -> None:
    embedding_worker.run_until_empty()
    with source_connection() as conn:
        conn.execute("UPDATE posts SET like_count=like_count+1 WHERE id=1")
    assert embedding_worker.run_until_empty() == {"indexed": 0}
    with source_connection() as conn:
        conn.execute("UPDATE posts SET content='새 본문' WHERE id=1")
    assert embedding_worker.run_until_empty() == {"indexed": 1}
    with source_connection() as conn:
        conn.execute("UPDATE posts SET deleted_at=now() WHERE id=1")
    embedding_worker.run_until_empty()
    with connection() as conn:
        gone = conn.execute("SELECT 1 FROM post_embeddings WHERE post_id=1").fetchone()
    assert gone is None


def age_source_rows() -> None:
    with source_connection() as conn:
        conn.execute("UPDATE posts SET modified_at=modified_at-interval '1 hour'")
        conn.execute("UPDATE likes SET modified_at=modified_at-interval '1 hour'")


def test_settled_rows_are_not_read_again_and_late_changes_still_arrive() -> None:
    like_id = add_like()
    age_source_rows()
    assert event_worker.sync_events() == 1
    with connection() as conn:
        cursor = conn.execute("SELECT * FROM user_event_cursors WHERE name='likes'").fetchone()
    assert cursor["last_id"] == like_id

    with connection() as conn:
        position = load_position(conn, "likes")
    with source_connection() as conn:
        query = event_worker.ACTION_SOURCES[0][1]
        assert conn.execute(query, (*position, 10)).fetchall() == []

    with source_connection() as conn:
        conn.execute("UPDATE likes SET deleted_at=now(),modified_at=now() WHERE id=%s", (like_id,))
    assert event_worker.sync_events() == 1
    assert rows("like")[0]["deleted_at"] is not None


def test_large_backlog_is_read_in_batches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(event_worker, "BATCH_SIZE", 2)
    for post_id in (1, 2, 3, 4, 5):
        add_like(post_id)
    age_source_rows()
    assert event_worker.sync_source(*event_worker.ACTION_SOURCES[0]) == 2
    assert len(rows("like")) == 2
    while event_worker.sync_source(*event_worker.ACTION_SOURCES[0]):
        pass
    assert len(rows("like")) == 5


def test_simulated_readers_become_events_once() -> None:
    result = simulator.simulate(users=40, sessions=10, hours=2)
    assert result["readers"] == len(simulator.READERS) + 40 and result["impressions"] > 0
    with source_connection() as conn:
        shown = conn.execute(
            "SELECT count(*) AS n FROM post_actions WHERE action='IMPRESSION'"
        ).fetchone()["n"]
    assert shown == result["impressions"]
    event_worker.run_until_empty()
    with connection() as conn:
        counts = conn.execute(
            "SELECT action,count(*) AS n FROM user_events GROUP BY action"
        ).fetchall()
    copied = {row["action"]: row["n"] for row in counts}
    made = {
        "impression": result["impressions"],
        "click": result["clicks"],
        "like": result["likes"],
        "reply": result["replies"],
        "repost": result["reposts"],
    }
    assert copied == {action: n for action, n in made.items() if n}
    assert event_worker.run_until_empty()["events"] == 0


def test_late_event_keeps_its_time_and_is_still_copied() -> None:
    event_worker.run_until_empty()
    with source_connection() as conn:
        conn.execute(
            """INSERT INTO post_actions(user_id,post_id,action,created_at,recorded_at)
            VALUES (%s,5,'IMPRESSION',now()-interval '3 hours',now())""",
            (READER,),
        )
    event_worker.sync_events()
    [late] = rows("impression")
    assert late["occurred_at"] < datetime.now(UTC) - timedelta(hours=2)
