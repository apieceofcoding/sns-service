from ..db import connection


def record_served(user_id: int, feed: dict) -> None:
    group = (feed.get("model_version"), feed.get("experiment"), feed.get("arm"))
    with connection() as conn:
        conn.cursor().executemany(
            """INSERT INTO served_posts(user_id,post_id,model_version,experiment,arm)
            VALUES (%s,%s,%s,%s,%s) ON CONFLICT (user_id,post_id) DO UPDATE SET
            model_version=EXCLUDED.model_version,experiment=EXCLUDED.experiment,
            arm=EXCLUDED.arm,served_at=now()""",
            [(user_id, post_id, *group) for post_id in feed["post_ids"]],
        )
