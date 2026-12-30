from datetime import UTC, datetime

from ..db import connection
from .dataset import HISTORY, POSITIVE, encode, load_post_features
from .model import score
from .model_store import load_model


def recent_history(user_id: int) -> list[tuple[int, str, datetime]]:
    with connection() as conn:
        rows = conn.execute(
            """SELECT post_id,action,occurred_at FROM user_events
            WHERE user_id=%s AND action=ANY(%s) AND deleted_at IS NULL
            ORDER BY occurred_at DESC,post_id DESC LIMIT %s""",
            (user_id, list(POSITIVE), HISTORY),
        ).fetchall()
    return [(r["post_id"], r["action"], r["occurred_at"]) for r in reversed(rows)]


def rank(user_id: int, ids: list[int], version: int | None) -> list[int]:
    if version is None:
        return ids
    history = recent_history(user_id)
    features = load_post_features(ids + [h[0] for h in history])
    known = [i for i in ids if i in features]
    session = {
        "start": datetime.now(UTC),
        "history": history,
        "candidates": known,
        "labels": [[0.0] * len(POSITIVE)] * len(known),
    }
    scores = score(load_model(version), encode([session], features))[0].tolist()
    return [i for _, i in sorted(zip(scores, known), reverse=True)]
