"""train the ranking model"""


def run(args):
    from ..training import EPOCHS, train

    return train(EPOCHS)
