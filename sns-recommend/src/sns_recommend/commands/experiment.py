"""run the A/B test of the current and the candidate model"""

from datetime import UTC, datetime


def add_arguments(parser):
    parser.add_argument("action", choices=["start", "run", "report", "stop"])
    parser.add_argument("--min-impressions", type=int, default=3000)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--users", type=int, default=300)


def run(args):
    from .. import experiment

    if args.action == "start":
        name = f"exp-{datetime.now(UTC):%m%d-%H%M}"
        return experiment.start(name, args.min_impressions)
    if args.action == "run":
        from ..feed_simulator import simulate_feed

        return simulate_feed(args.rounds, args.users)
    if args.action == "stop":
        return experiment.stop()
    return experiment.report()
