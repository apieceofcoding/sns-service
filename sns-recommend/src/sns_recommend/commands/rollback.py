"""go back to the previous model"""


def run(args):
    from ..registry import rollback

    return rollback()
