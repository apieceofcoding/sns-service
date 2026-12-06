"""fill the SNS DB with sample users and posts"""

from ..db import clear_tables, connection, initialize


def run(args):
    from ..seed import seed

    initialize()
    with connection() as conn:
        clear_tables(conn)
    return seed()
