"""fill the SNS DB with sample users and posts"""

from ..db import clear_tables, connection, initialize


def run(args):
    from ..seed import seed
    from ..serving.feed import redis_client

    initialize()
    with connection() as conn:
        clear_tables(conn)
    redis_client().flushdb()
    return seed()
