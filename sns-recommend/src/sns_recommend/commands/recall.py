"""measure candidate recall@30"""


def add_arguments(parser):
    parser.add_argument("--hours", type=float, default=1)


def run(args):
    from ..retrieval import candidate_recall

    return candidate_recall(args.hours)
