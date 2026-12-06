from uuid import uuid4

import pytest
from conftest import POSTS, READER

from sns_recommend import (
    event_worker,
    experiment,
    feed_simulator,
    generation,
    measurement,
    registry,
    simulator,
    trainer,
)
from sns_recommend.db import connection

pytestmark = pytest.mark.usefixtures("db")


@pytest.fixture(autouse=True)
def fresh_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "MODEL", f"ranker-{uuid4().hex[:8]}")


def trained(tmp_path, monkeypatch, users: int = 40) -> dict:
    monkeypatch.setattr(trainer.settings(), "model_dir", str(tmp_path))
    monkeypatch.setattr(trainer, "gate", lambda ndcg: (True, "accepted in this test"))
    simulator.simulate(users=users, sessions=6, hours=3)
    event_worker.drain()
    return trainer.retrain(force=True, epochs=2)


def test_experiment_serves_each_group_its_model_and_promotes_the_winner(
    tmp_path, monkeypatch
) -> None:
    first = trained(tmp_path, monkeypatch, users=20)
    second = trainer.retrain(force=True, epochs=2)
    started = experiment.start("ab-test", min_impressions=1)
    assert (started["control_model"], started["treatment_model"]) == (
        first["version"],
        second["version"],
    )
    with pytest.raises(ValueError, match="running"):
        experiment.start("ab-other")
    assert trainer.retrain(force=True)["trained"] is False
    result = feed_simulator.simulate_feed(rounds=1, users=20)
    assert all(a["readers"] and a["impressions"] for a in result["arms"].values())
    with connection() as conn:
        served = conn.execute("SELECT * FROM served_posts WHERE experiment='ab-test'").fetchall()
        newest = conn.execute("SELECT max(post_id) AS id FROM post_embeddings").fetchone()["id"]
    assert newest == POSTS + feed_simulator.NEW_POSTS
    models = {"control": first["version"], "treatment": second["version"]}
    assert all(
        row["arm"] == experiment.arm(row["user_id"], "ab-test")
        and row["model_version"] == models[row["arm"]]
        for row in served
    )
    monkeypatch.setattr(experiment, "verdict", lambda *args: "treatment wins")
    assert experiment.stop()["active_model"] == second["version"]
    assert generation.generate(READER)["model_version"] == second["version"]


def test_pipeline_step_starts_an_experiment_for_a_new_candidate(tmp_path, monkeypatch) -> None:
    trained(tmp_path, monkeypatch, users=20)
    monkeypatch.setattr(trainer.settings(), "retrain_min_sessions", 0)
    candidate = trainer.step()
    current = experiment.running()
    assert current["treatment_model"] == candidate["version"]
    assert trainer.step() == {"experiment": current["name"], "ready": False}
    with connection() as conn:
        conn.execute("UPDATE experiments SET min_impressions=0")
    assert trainer.step()["verdict"].startswith("inconclusive")
    assert experiment.running() is None
    assert registry.newest_candidate()["id"] == candidate["version"]


def test_report_counts_only_reactions_after_the_start(tmp_path, monkeypatch) -> None:
    trained(tmp_path, monkeypatch, users=20)
    trainer.retrain(force=True, epochs=2)
    experiment.start("ab-time", min_impressions=1)
    with connection() as conn:
        conn.execute(
            """INSERT INTO user_events(user_id,post_id,action,occurred_at)
            VALUES (%s,1,'impression',now()-interval '1 day')""",
            (READER,),
        )
    feed = {"post_ids": [1], "strategy": "model", "model_version": None}
    measurement.record_served(READER, feed | {"experiment": "ab-time", "arm": "control"})
    assert experiment.report()["arms"]["control"]["impressions"] == 0
