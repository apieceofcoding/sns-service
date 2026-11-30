from __future__ import annotations

import httpx

from .config import settings


def embed(texts: list[str]) -> list[list[float]]:
    cfg = settings()
    response = httpx.post(
        cfg.model_base_url + "/embeddings",
        headers={"Authorization": "Bearer " + cfg.model_api_key.get_secret_value()},
        json={"model": cfg.embedding_model, "input": texts, "dimensions": cfg.dimensions},
        timeout=120,
    )
    response.raise_for_status()
    return [row["embedding"] for row in response.json()["data"]]
