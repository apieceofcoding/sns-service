"""build and publish a feed for a user"""


def add_arguments(parser):
    parser.add_argument("--user", type=int, default=7)


def run(args):
    from ..generation import generate

    return generate(args.user)
