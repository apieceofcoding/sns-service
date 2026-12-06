from uuid import uuid4

import pytest
from conftest import READER

from sns_recommend import event_worker, generation, registry, simulator, trainer

pytestmark = pytest.mark.usefixtures("db")


@pytest.fixture(autouse=True)
def fresh_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "MODEL", f"ranker-{uuid4().hex[:8]}")


def test_trained_model_is_registered_promoted_and_served(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(trainer.settings(), "model_dir", str(tmp_path))
    monkeypatch.setattr(trainer, "gate", lambda ndcg: (True, "accepted in this test"))
    simulator.simulate(users=40, sessions=6, hours=3)
    event_worker.drain()
    result = trainer.retrain(force=True, epochs=2)
    assert result["promoted"] is True and registry.active()["id"] == result["version"]
    assert registry.last_run()["outcome"] == "accepted"
    assert trainer.retrain()["trained"] is False
    served = generation.generate(READER)
    assert served["strategy"] == "model" and served["model_version"] == result["version"]
    second = trainer.retrain(force=True, epochs=2)
    registry.promote(second["version"])
    assert registry.rollback() == {"active": result["version"]}
    with pytest.raises(LookupError):
        registry.rollback()


def test_rejected_model_is_logged_but_not_registered(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(trainer.settings(), "model_dir", str(tmp_path))
    monkeypatch.setattr(trainer, "gate", lambda ndcg: (False, "rejected in this test"))
    simulator.simulate(users=40, sessions=6, hours=3)
    event_worker.drain()
    result = trainer.retrain(force=True, epochs=2)
    assert result["promoted"] is False and "version" not in result
    assert registry.last_run()["outcome"] == "rejected" and registry.active() is None
