"""make a model version the current one"""


def add_arguments(parser):
    parser.add_argument("--version", type=int, required=True)


def run(args):
    from ..registry import promote

    return promote(args.version)
