"""train the ranking model"""


def add_arguments(parser):
    parser.add_argument("--epochs", type=int, default=40)


def run(args):
    from ..trainer import retrain

    return retrain(force=True, epochs=args.epochs)
