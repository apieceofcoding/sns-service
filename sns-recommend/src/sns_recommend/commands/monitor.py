"""compare recent model metrics"""


def add_arguments(parser):
    parser.add_argument("--hours", type=float, default=1)


def run(args):
    from ..trainer import monitor

    return monitor(args.hours)
