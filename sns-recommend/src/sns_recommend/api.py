import logging

import psycopg
from fastapi import FastAPI

from .feed import read_feed
from .measurement import record_served

app = FastAPI()
logger = logging.getLogger(__name__)


@app.get("/internal/feeds/{user_id}")
def feed(user_id: int):
    result = read_feed(user_id)
    try:
        record_served(user_id, result)
    except psycopg.Error as exc:
        logger.warning("Served posts not recorded: %s", type(exc).__name__)
    return result
