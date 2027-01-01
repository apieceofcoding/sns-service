import math
from copy import deepcopy

import torch
from torch import nn

from .dataset import build_training_data, encode, load_post_features, load_user_events
from .model import Ranker, score
from .model_store import CHALLENGER, CHAMPION, load_model, log_run, set_alias, version_of

EPOCHS = 40
BATCH_SIZE = 32
VALID_RATIO = 0.25
TOP_K = 10
RECENT_SESSIONS = 2400
RETRAIN_EPOCHS = 10


def split(sessions: list[dict]) -> tuple[list[dict], list[dict]]:
    cut = int(len(sessions) * (1 - VALID_RATIO))
    return sessions[:cut], sessions[cut:]


def fit(batch: dict[str, torch.Tensor], epochs: int, start: Ranker | None = None) -> Ranker:
    torch.manual_seed(0)
    model = deepcopy(start) if start else Ranker(dims=batch["table"].shape[1])
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
    shown = batch["candidates"] > 0
    for _ in range(epochs):
        model.train()
        for rows in torch.randperm(len(shown)).split(BATCH_SIZE):
            part = {k: v if k == "table" else v[rows] for k, v in batch.items()}
            logits = model(part)
            loss = nn.functional.binary_cross_entropy_with_logits(
                logits[shown[rows]], part["labels"][shown[rows]]
            )
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    return model


def ndcg(scores: torch.Tensor, batch: dict[str, torch.Tensor]) -> float | None:
    relevance = batch["labels"].sum(-1)
    values = []
    for row in range(len(scores)):
        shown = batch["candidates"][row] > 0
        rel = relevance[row][shown].tolist()
        if not any(rel):
            continue
        predicted = scores[row][shown].tolist()
        order = sorted(range(len(rel)), key=lambda i: -predicted[i])[:TOP_K]
        dcg = sum(rel[i] / math.log2(rank + 2) for rank, i in enumerate(order))
        ideal = sum(r / math.log2(i + 2) for i, r in enumerate(sorted(rel, reverse=True)[:TOP_K]))
        values.append(dcg / ideal)
    return round(sum(values) / len(values), 4) if values else None


def compare(batch: dict[str, torch.Tensor], models: dict[str, Ranker]) -> dict[str, float | None]:
    return {name: ndcg(score(model, batch), batch) for name, model in models.items()}


def prepare() -> tuple[list[dict], dict[int, dict]]:
    sessions = build_training_data(load_user_events())
    ids = {p for s in sessions for p in s["candidates"] + [h[0] for h in s["history"]]}
    return sessions, load_post_features(ids)


def train(epochs: int) -> dict:
    sessions, features = prepare()
    train_sessions, valid_sessions = split(sessions[-RECENT_SESSIONS:])
    champion = version_of(CHAMPION)
    current = load_model(champion) if champion else None
    model = fit(encode(train_sessions, features), RETRAIN_EPOCHS if current else epochs, current)
    models = {"new": model, "champion": current} if current else {"new": model}
    scores = compare(encode(valid_sessions, features), models)
    passed = champion is None or scores["new"] >= scores["champion"]
    version = log_run(model, scores, passed)
    if passed:
        set_alias(CHALLENGER if champion else CHAMPION, version)
    return {
        "sessions": {"train": len(train_sessions), "valid": len(valid_sessions)},
        "ndcg@10": scores,
        "passed": passed,
        "version": version,
    }
