"""collect candidate posts for a user"""


def add_arguments(parser):
    parser.add_argument("--user", type=int, default=7)


def run(args):
    from ..serving.retrieval import retrieve_candidates

    return retrieve_candidates(args.user)
