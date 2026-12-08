import pytest
from conftest import READER, trained

from sns_recommend import event_worker, generation, registry, simulator, trainer

pytestmark = pytest.mark.usefixtures("db", "fresh_registry")


def test_first_model_serves_and_later_ones_wait_for_an_experiment(monkeypatch) -> None:
    first = trained(monkeypatch)
    assert first["promoted"] is True and registry.active()["id"] == first["version"]
    assert registry.last_run()["outcome"] == "accepted"
    assert trainer.retrain()["trained"] is False
    served = generation.generate(READER)
    assert served["strategy"] == "model" and served["model_version"] == first["version"]
    second = trainer.retrain(force=True, epochs=2)
    third = trainer.retrain(force=True, epochs=2)
    assert second["promoted"] is False
    assert registry.newest_candidate()["id"] == third["version"]
    registry.promote(third["version"])
    assert registry.rollback() == {"active": first["version"]}
    with pytest.raises(LookupError):
        registry.rollback()


def test_rejected_model_is_logged_but_not_registered(monkeypatch) -> None:
    monkeypatch.setattr(trainer, "gate", lambda ndcg: (False, "rejected in this test"))
    simulator.simulate(users=40, sessions=6, hours=3)
    event_worker.drain()
    result = trainer.retrain(force=True, epochs=2)
    assert result["promoted"] is False and "version" not in result
    assert registry.last_run()["outcome"] == "rejected" and registry.active() is None
