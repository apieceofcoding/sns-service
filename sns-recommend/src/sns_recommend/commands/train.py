"""train the ranking model"""


def add_arguments(parser):
    parser.add_argument("--epochs", type=int, default=40)


def run(args):
    from ..training import train

    return train(args.epochs)
