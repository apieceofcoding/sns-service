from datetime import UTC, datetime
from random import Random

from . import simulator
from .db import source_connection
from .embedding import embedding_worker
from .events import event_worker
from .experiments.experiment import report, running
from .experiments.measurement import record_served
from .seed import advance_identity, post_fields
from .serving.feed import read_feed
from .serving.generation import generate

NEW_POSTS = 12


def publish_posts(count: int) -> int:
    now = datetime.now(UTC)
    with source_connection() as conn:
        first = conn.execute("SELECT max(id)+1 AS next FROM posts").fetchone()["next"]
        for post_id in range(first, first + count):
            author_id, body = post_fields(post_id)
            conn.execute(
                """INSERT INTO posts(id,user_id,content,like_count,repost_count,reply_count,
                view_count,created_at,modified_at) VALUES (%s,%s,%s,0,0,0,0,%s,%s)""",
                (post_id, author_id, body, now, now),
            )
        advance_identity(conn, "posts")
    return count


def simulate_feed(rounds: int = 3, users: int = 300) -> dict:
    if running() is None:
        raise LookupError("start an experiment first")
    rnd = Random(f"feed:{datetime.now(UTC):%Y%m%d%H%M}")
    tastes = {u: simulator.taste(u) for u in simulator.readers(users)}
    moods = {u: max(t, key=t.get) for u, t in tastes.items()}
    cost = simulator.age_cost()
    for _ in range(rounds):
        publish_posts(NEW_POSTS)
        event_worker.run_until_empty()
        embedding_worker.run_until_empty()
        posts = {p["id"]: p for p in simulator.visible_posts()}
        rows: tuple[list, ...] = ([], [], [], [], [])
        for user_id, taste in tastes.items():
            generate(user_id)
            feed = read_feed(user_id)
            feed["post_ids"] = feed["post_ids"][: simulator.SHOWN]
            record_served(user_id, feed)
            moods[user_id] = simulator.drift(rnd, taste, moods[user_id])
            shown = [posts[i] for i in feed["post_ids"] if i in posts]
            now = datetime.now(UTC)
            simulator.visit(rnd, user_id, shown, now, taste, moods[user_id], cost, rows)
        simulator.write(*rows)
    event_worker.run_until_empty()
    return {"rounds": rounds, **report()}
