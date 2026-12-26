"""train the ranking model"""


def run(args):
    from ..ranker.training import EPOCHS, train

    return train(EPOCHS)
