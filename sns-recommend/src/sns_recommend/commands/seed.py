"""fill the SNS DB with sample users and posts"""

from ..db import clear_tables, connection, initialize, recommend_ddl


def run(args):
    from ..seed import seed

    initialize()
    if recommend_ddl():
        with connection() as conn:
            clear_tables(conn)
    return seed()
