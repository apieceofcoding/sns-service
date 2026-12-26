from pathlib import Path

from ..config import settings
from .model import Ranker, load


def serving_model() -> Ranker | None:
    path = Path(settings().model_dir) / "latest.pt"
    return load(path) if path.is_file() else None
