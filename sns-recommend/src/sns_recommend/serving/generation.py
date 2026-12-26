from ..ranker.ranking import rank
from .feed import publish
from .retrieval import retrieve_candidates


def generate(user_id: int) -> dict:
    ids = rank(user_id, [c["id"] for c in retrieve_candidates(user_id)])
    publish(user_id, ids)
    return {"user_id": user_id, "ids": ids}
