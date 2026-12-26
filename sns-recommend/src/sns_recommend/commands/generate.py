"""build and publish a feed for a user"""


def add_arguments(parser):
    parser.add_argument("--user", type=int, required=True)


def run(args):
    from ..serving.generation import generate

    return generate(args.user)
