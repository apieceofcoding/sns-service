from fastapi import FastAPI

from .experiments.measurement import record_served
from .serving.feed import read_feed

app = FastAPI()


@app.get("/internal/feeds/{user_id}")
def feed(user_id: int):
    result = read_feed(user_id)
    record_served(user_id, result)
    return result
