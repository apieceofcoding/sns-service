"""fill the SNS DB with sample users and posts"""

from ..db import initialize


def run(args):
    from ..seed import seed

    initialize()
    return seed()
