"""build the user vector"""


def add_arguments(parser):
    parser.add_argument("--user", type=int, default=7)


def run(args):
    from ..profiles import build_user_vector

    vector = build_user_vector(args.user)
    return {"user_id": args.user, "ready": vector is not None}
