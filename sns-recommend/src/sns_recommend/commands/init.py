"""create the tables"""

from ..db import initialize


def run(args):
    initialize()
    return {"schema": "ready"}
