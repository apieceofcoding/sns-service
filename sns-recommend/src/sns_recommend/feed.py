import json
import time

from redis import Redis

from .config import settings
from .events import excluded_ids

WANTED = "recommend:wanted"


def redis_client():
    return Redis.from_url(settings().redis_url, decode_responses=True, socket_timeout=1)


def feed_key(user_id):
    return f"recommend:feed:{user_id}"


def publish(user_id, ids, strategy, model_version=None, experiment=None, arm=None):
    payload = {"ids": ids, "strategy": strategy, "model_version": model_version}
    payload |= {"experiment": experiment, "arm": arm}
    payload["created_at"] = time.time()
    redis_client().set(feed_key(user_id), json.dumps(payload), ex=settings().snapshot_ttl)


def created_at(user_id):
    raw = redis_client().get(feed_key(user_id))
    return json.loads(raw)["created_at"] if raw else None


def read_feed(user_id):
    raw = redis_client().get(feed_key(user_id))
    if raw is None:
        redis_client().sadd(WANTED, user_id)
        return {"ready": False, "post_ids": []}
    data = json.loads(raw)
    seen = excluded_ids(user_id)
    return {
        "ready": True,
        "post_ids": [i for i in data["ids"] if i not in seen],
        "strategy": data["strategy"],
        "model_version": data["model_version"],
        "experiment": data["experiment"],
        "arm": data["arm"],
    }
