import logging
import time

from ..db import connection
from .feed import WANTED, redis_client
from .generation import generate

logger = logging.getLogger(__name__)


def due_users() -> set[int]:
    with connection() as conn:
        rows = conn.execute(
            """SELECT DISTINCT user_id FROM user_events
            WHERE occurred_at>now()-interval '1 minute'"""
        ).fetchall()
    waiting = redis_client().spop(WANTED, 100)
    return {row["user_id"] for row in rows} | {int(user_id) for user_id in waiting}


def run_once() -> int:
    generated = 0
    for user_id in due_users():
        try:
            generate(user_id)
            generated += 1
        except Exception as exc:
            logger.warning("User %s failed: %s", user_id, type(exc).__name__)
    return generated


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    while True:
        try:
            if generated := run_once():
                logger.info("generated=%s", generated)
        except Exception as exc:
            logger.warning("Feed worker retry: %s", type(exc).__name__)
        time.sleep(10)
