"""synthetic readers see posts and react"""


def add_arguments(parser):
    parser.add_argument("--users", type=int, default=300)
    parser.add_argument("--sessions", type=int, default=15)
    parser.add_argument("--hours", type=float, default=4)


def run(args):
    from ..simulator import simulate

    return simulate(args.users, args.sessions, args.hours)
