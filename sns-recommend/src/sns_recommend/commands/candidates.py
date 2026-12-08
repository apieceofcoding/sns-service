"""collect candidate posts for a user"""


def add_arguments(parser):
    parser.add_argument("--user", type=int, required=True)


def run(args):
    from ..profiles import build_user_vector
    from ..retrieval import retrieve_candidates

    rows = retrieve_candidates(args.user, user_vector=build_user_vector(args.user))
    keys = ("id", "author_id", "similarity", "sources")
    return [{k: row[k] for k in keys} for row in rows]
