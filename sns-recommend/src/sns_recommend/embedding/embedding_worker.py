import argparse
import json
import logging
import time

from .indexing import index_changes

logger = logging.getLogger(__name__)


def run_until_empty() -> dict[str, int]:
    total = 0
    while indexed := index_changes():
        total += indexed
    return {"indexed": total}


def run_forever() -> None:
    while True:
        try:
            if index_changes():
                continue
        except Exception as exc:
            logger.warning("Embedding worker retry: %s", type(exc).__name__)
        time.sleep(3)


def main() -> None:
    parser = argparse.ArgumentParser(description="Embed SNS posts into the recommend database")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.once:
        print(json.dumps(run_until_empty()))
    else:
        run_forever()
