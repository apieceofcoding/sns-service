"""make a model version the serving model"""


def add_arguments(parser):
    parser.add_argument("--version", type=int, required=True)


def run(args):
    from ..ranker.model_store import CHAMPION, set_alias

    set_alias(CHAMPION, args.version)
    return {"champion": args.version}
