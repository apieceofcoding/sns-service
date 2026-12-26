from fastapi import FastAPI

from .serving.feed import read_feed

app = FastAPI()


@app.get("/internal/feeds/{user_id}")
def feed(user_id: int):
    return read_feed(user_id)
