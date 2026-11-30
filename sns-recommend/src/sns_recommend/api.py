from fastapi import FastAPI

from .feed import read_feed

app = FastAPI(title="SNS Recommend", version="0.1.0")


@app.get("/internal/feeds/{user_id}")
def feed(user_id: int):
    return read_feed(user_id)
