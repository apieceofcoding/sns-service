import logging
from functools import lru_cache

import mlflow
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from ..config import settings
from .model import Ranker

logging.getLogger("mlflow").setLevel(logging.ERROR)
MODEL = "ranker"
CHAMPION = "champion"
CHALLENGER = "challenger"


def client() -> MlflowClient:
    mlflow.set_tracking_uri(settings().mlflow_tracking_uri)
    return MlflowClient()


def log_run(ranker: Ranker, scores: dict[str, float], passed: bool) -> int | None:
    client()
    mlflow.set_experiment(MODEL)
    with mlflow.start_run():
        mlflow.log_metrics({f"ndcg_{name}": value for name, value in scores.items()})
        logged = mlflow.pytorch.log_model(
            ranker,
            name="model",
            serialization_format="pickle",
            pip_requirements=["torch"],
            registered_model_name=MODEL if passed else None,
        )
    version = logged.registered_model_version
    return int(version) if version else None


def version_of(alias: str) -> int | None:
    try:
        return int(client().get_model_version_by_alias(MODEL, alias).version)
    except MlflowException:
        return None


def set_alias(alias: str, version: int) -> None:
    client().set_registered_model_alias(MODEL, alias, str(version))


@lru_cache(maxsize=4)
def load_model(version: int) -> Ranker:
    client()
    return mlflow.pytorch.load_model(f"models:/{MODEL}/{version}")
