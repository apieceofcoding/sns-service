"""fill the SNS DB with sample users and posts"""

from redis import Redis

from ..config import settings
from ..db import clear_tables, connection, initialize


def run(args):
    from ..seed import seed

    initialize()
    with connection() as conn:
        clear_tables(conn)
    Redis.from_url(settings().redis_url).flushdb()
    return seed()
