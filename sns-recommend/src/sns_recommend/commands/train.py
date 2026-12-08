"""train the ranking model"""


def run(args):
    from ..trainer import retrain

    return retrain(force=True)
