"""run the A/B test of the current and the new model"""

from datetime import UTC, datetime


def add_arguments(parser):
    parser.add_argument("action", choices=["start", "run", "stop"])
    parser.add_argument("--rounds", type=int, default=3)


def run(args):
    from ..experiments import experiment

    if args.action == "start":
        return experiment.start(f"exp-{datetime.now(UTC):%m%d-%H%M}")
    if args.action == "run":
        from ..feed_simulator import simulate_feed

        return simulate_feed(args.rounds)
    return experiment.stop()
