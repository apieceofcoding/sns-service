"""fill the SNS DB with sample users and posts"""


def run(args):
    from ..seed import seed

    return seed()
