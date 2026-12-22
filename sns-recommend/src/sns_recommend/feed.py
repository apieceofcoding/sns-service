import json

from redis import Redis

from .config import settings
from .retrieval import seen_ids

WANTED = "recommend:wanted"
TTL_SECONDS = 1800


def redis_client():
    return Redis.from_url(settings().redis_url, decode_responses=True, socket_timeout=1)


def feed_key(user_id):
    return f"recommend:feed:{user_id}"


def publish(user_id, ids):
    redis_client().set(feed_key(user_id), json.dumps({"ids": ids}), ex=TTL_SECONDS)


def read_feed(user_id):
    raw = redis_client().get(feed_key(user_id))
    if raw is None:
        redis_client().sadd(WANTED, user_id)
        return {"ready": False, "post_ids": []}
    seen = seen_ids(user_id)
    return {"ready": True, "post_ids": [i for i in json.loads(raw)["ids"] if i not in seen]}
