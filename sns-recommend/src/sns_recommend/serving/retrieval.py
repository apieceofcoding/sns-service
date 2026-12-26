import json
from datetime import UTC, datetime

from .. import source
from ..db import connection
from ..embedding.embeddings import normalize, vector_sql


def seen_ids(user_id: int) -> set[int]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT post_id FROM user_events WHERE user_id=%s AND action='impression'",
            (user_id,),
        ).fetchall()
    return {row["post_id"] for row in rows}


def build_user_vector(user_id: int) -> list[float] | None:
    with connection() as conn:
        row = conn.execute(
            """SELECT avg(embedding)::text AS mean FROM (
            SELECT p.embedding FROM user_events e JOIN post_embeddings p USING (post_id)
            WHERE e.user_id=%s AND e.action<>'impression' AND e.deleted_at IS NULL
            GROUP BY p.post_id ORDER BY max(e.occurred_at) DESC LIMIT 5) recent""",
            (user_id,),
        ).fetchone()
    return normalize(json.loads(row["mean"])) if row["mean"] else None


def similarities(user_vector: list[float], post_ids: list[int]) -> dict[int, float]:
    with connection() as conn:
        rows = conn.execute(
            """SELECT post_id,1-(embedding <=> %s::vector) AS similarity
            FROM post_embeddings WHERE post_id=ANY(%s)""",
            (vector_sql(user_vector), post_ids),
        ).fetchall()
    return {row["post_id"]: row["similarity"] for row in rows}


def retrieve_candidates(user_id: int) -> list[dict]:
    seen = seen_ids(user_id)
    posts = [p for p in source.recent_posts(user_id, datetime.now(UTC)) if p["id"] not in seen]
    user_vector = build_user_vector(user_id)
    similar = similarities(user_vector, [p["id"] for p in posts]) if user_vector else {}
    extra = 5 if similar else 15
    picked = {}
    for name, score, count in (
        ("embedding", lambda p: similar.get(p["id"], -1), 20 if similar else 0),
        ("latest", lambda p: p["created_at"], extra),
        ("popular", lambda p: p["like_count"], extra),
    ):
        rest = [p for p in posts if p["id"] not in picked]
        for post in sorted(rest, key=score, reverse=True)[:count]:
            picked[post["id"]] = {
                "id": post["id"],
                "source": name,
                "similarity": similar.get(post["id"]),
            }
    return list(picked.values())
