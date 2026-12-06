import argparse
import importlib
import json
import pkgutil

from . import commands


def main():
    parser = argparse.ArgumentParser(prog="sns-recommend")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for info in pkgutil.iter_modules(commands.__path__):
        command = importlib.import_module(f"{commands.__name__}.{info.name}")
        sub = subparsers.add_parser(info.name, help=command.__doc__)
        if hasattr(command, "add_arguments"):
            command.add_arguments(sub)
        sub.set_defaults(run=command.run)
    args = parser.parse_args()
    print(json.dumps(args.run(args), ensure_ascii=False, default=str))
