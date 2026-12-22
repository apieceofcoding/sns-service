from .experiment import assigned
from .feed import publish
from .ranking import rank
from .retrieval import retrieve_candidates


def generate(user_id: int) -> dict:
    group = assigned(user_id)
    ids = [c["id"] for c in retrieve_candidates(user_id)]
    ids = rank(user_id, ids, group["model_version"])
    publish(user_id, ids, group)
    return {"user_id": user_id, "ids": ids, **group}
