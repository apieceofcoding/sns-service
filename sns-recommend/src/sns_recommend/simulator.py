import math
from datetime import UTC, datetime, timedelta
from random import Random

from .db import connection, source_connection
from .seed import AUTHORS, READERS, TOPICS, advance_identity, topic_of

FIRST_SIMULATED_USER = 101
SLOT = timedelta(minutes=6)
SHOWN = 10
REPLY_RATE = 0.08
REPOST_RATE = 0.12
REPLIES = (
    "좋은 글 잘 읽었어요.",
    "저도 비슷한 경험이 있어요.",
    "이건 저장해 둘게요.",
    "다음 이야기도 궁금해요.",
    "저도 한번 해 봐야겠어요.",
)


def readers(users: int = 300) -> list[int]:
    return list(READERS) + list(range(FIRST_SIMULATED_USER, FIRST_SIMULATED_USER + users))


def age_cost(shift: bool = False) -> float:
    with connection() as conn:
        row = conn.execute(
            """INSERT INTO simulation(shifted) VALUES (%s) ON CONFLICT (only_row)
            DO UPDATE SET shifted=simulation.shifted OR %s RETURNING shifted""",
            (shift, shift),
        ).fetchone()
    return 0.5 if row["shifted"] else 0.05


def taste(user_id: int) -> dict[str, float]:
    first, second = READERS.get(user_id) or Random(user_id * 7919).sample(TOPICS, 2)
    return {t: 1.0 if t == first else 0.6 if t == second else 0.0 for t in TOPICS}


def drift(rnd: Random, weights: dict[str, float], mood: str) -> str:
    if rnd.random() < 0.4:
        return rnd.choices(TOPICS, [weights[t] + 0.1 for t in TOPICS])[0]
    return mood


def react(rnd: Random, weight: float, in_mood: bool, aging: float) -> tuple[bool, ...]:
    logit = -3 + 2.5 * weight + 1.8 * in_mood - aging
    click = rnd.random() < 1 / (1 + math.exp(-logit))
    like = click and rnd.random() < 1 / (1 + math.exp(1 - 1.5 * weight))
    reply = click and rnd.random() < REPLY_RATE * weight
    repost = click and rnd.random() < REPOST_RATE * weight
    return click, like, reply, repost


def visit(rnd, user_id, posts, at, weights, mood, hourly_cost, rows) -> None:
    impressions, actions, likes, replies, reposts = rows
    for post in posts:
        topic = topic_of(post["user_id"])
        aging = hourly_cost * (at - post["created_at"]).total_seconds() / 3600
        click, like, reply, repost = react(rnd, weights[topic], topic == mood, aging)
        impressions.append((user_id, post["id"], "IMPRESSION", at, datetime.now(UTC)))
        if click:
            actions.append((user_id, post["id"], "CLICK", at + timedelta(seconds=5), datetime.now(UTC)))
        if like:
            likes.append((user_id, post["id"], at + timedelta(seconds=20), datetime.now(UTC)))
        if reply:
            text = rnd.choice(REPLIES)
            replied_at = at + timedelta(seconds=40)
            replies.append((user_id, text, post["id"], replied_at, datetime.now(UTC)))
        if repost:
            reposted_at = at + timedelta(seconds=30)
            reposts.append((user_id, "", post["id"], reposted_at, datetime.now(UTC)))


def visible_posts() -> list[dict]:
    with source_connection() as conn:
        return conn.execute(
            """SELECT id,user_id,created_at AT TIME ZONE 'UTC' AS created_at FROM posts
            WHERE deleted_at IS NULL AND parent_id IS NULL AND repost_id IS NULL
            AND user_id=ANY(%s)""",
            (list(AUTHORS),),
        ).fetchall()


def write(impressions: list, actions: list, likes: list, replies: list, reposts: list) -> None:
    with source_connection() as conn:
        with conn.cursor().copy(
            "COPY post_actions(user_id,post_id,action,created_at,recorded_at) FROM STDIN"
        ) as copy:
            for row in impressions + actions:
                copy.write_row(row)
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO likes(user_id,post_id,created_at,modified_at) VALUES (%s,%s,%s,%s)",
                likes,
            )
            cur.executemany(
                "UPDATE posts SET like_count=like_count+1 WHERE id=%s",
                [(post_id,) for _, post_id, _, _ in likes],
            )
            for link, count, rows in (
                ("parent_id", "reply_count", replies),
                ("repost_id", "repost_count", reposts),
            ):
                cur.executemany(
                    f"""INSERT INTO posts(user_id,content,{link},created_at,modified_at,
                    like_count,reply_count,repost_count,view_count)
                    VALUES (%s,%s,%s,%s,%s,0,0,0,0)""",
                    rows,
                )
                cur.executemany(
                    f"UPDATE posts SET {count}={count}+1 WHERE id=%s",
                    [(post_id,) for _, _, post_id, _, _ in rows],
                )


def simulate(users: int = 300, sessions: int = 15, hours: float = 4, shift: bool = False):
    now = datetime.now(UTC)
    start = now - timedelta(hours=hours)
    reader_ids = readers(users)
    hourly_cost = age_cost(shift)
    rnd = Random(f"{now:%Y%m%d%H}:{hourly_cost}")
    rows: tuple[list, ...] = ([], [], [], [], [])
    with source_connection() as conn:
        for user_id in reader_ids[len(READERS) :]:
            conn.execute(
                """INSERT INTO users(id,username,created_at,modified_at)
                VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (user_id, f"reader_{user_id}", now, now),
            )
        advance_identity(conn, "users")
        seen_rows = conn.execute(
            "SELECT user_id,post_id FROM post_actions WHERE action='IMPRESSION'"
        ).fetchall()
    posts = visible_posts()
    seen = {(r["user_id"], r["post_id"]) for r in seen_rows}
    slots = max(1, int((now - start) / SLOT))
    for user_id in reader_ids:
        weights = taste(user_id)
        mood = max(weights, key=weights.get)
        for slot in sorted(rnd.sample(range(slots), min(sessions, slots))):
            at = start + slot * SLOT + timedelta(seconds=rnd.uniform(0, 60))
            mood = drift(rnd, weights, mood)
            available = [
                p
                for p in posts
                if p["created_at"] < at
                and at - p["created_at"] < timedelta(hours=48)
                and (user_id, p["id"]) not in seen
            ]
            shown = rnd.sample(available, min(SHOWN, len(available)))
            seen.update((user_id, p["id"]) for p in shown)
            visit(rnd, user_id, shown, at, weights, mood, hourly_cost, rows)
    write(*rows)
    impressions, actions, likes, replies, reposts = rows
    return {
        "readers": len(reader_ids),
        "impressions": len(impressions),
        "clicks": len(actions),
        "likes": len(likes),
        "replies": len(replies),
        "reposts": len(reposts),
        "click_rate": round(len(actions) / max(1, len(impressions)), 3),
        "age_cost_per_hour": hourly_cost,
    }
