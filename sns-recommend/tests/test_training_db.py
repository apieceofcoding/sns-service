import pytest
from conftest import READER

from sns_recommend import simulator
from sns_recommend.embedding import embedding_worker
from sns_recommend.events import event_worker
from sns_recommend.ranker import model_store, training
from sns_recommend.serving import generation, retrieval

pytestmark = pytest.mark.usefixtures("db", "fresh_models")


def test_first_model_serves_and_a_worse_one_is_only_logged(monkeypatch) -> None:
    simulator.simulate(users=40, sessions=6, hours=3)
    event_worker.run_until_empty()
    embedding_worker.run_until_empty()
    order = [c["id"] for c in retrieval.retrieve_candidates(READER)]
    assert generation.generate(READER)["ids"] == order
    first = training.train(epochs=2)
    assert first["passed"] and model_store.version_of(model_store.CHAMPION) == first["version"]
    served = generation.generate(READER)
    assert served["model_version"] == first["version"] and served["arm"] is None
    assert sorted(served["ids"]) == sorted(order) and served["ids"] != order
    monkeypatch.setattr(training, "compare", lambda *_: {"new": 0.4, "champion": 0.5})
    worse = training.train(epochs=2)
    assert not worse["passed"] and worse["version"] is None
    assert model_store.version_of(model_store.CHALLENGER) is None
