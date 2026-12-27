import pytest
from conftest import READER

from sns_recommend import feed_simulator
from sns_recommend.db import connection
from sns_recommend.experiments import experiment, measurement
from sns_recommend.ranker import model_store
from sns_recommend.serving import generation


def test_experiment_serves_each_group_its_model_and_promotes_the_winner(
    two_models, monkeypatch
) -> None:
    first, second = two_models
    started = experiment.start("ab-test")
    assert (started["control_model"], started["treatment_model"]) == two_models
    with pytest.raises(ValueError, match="running"):
        experiment.start("ab-other")
    result = feed_simulator.simulate_feed(rounds=1, users=20)
    assert all(a["readers"] and a["impressions"] for a in result["arms"].values())
    with connection() as conn:
        served = conn.execute("SELECT * FROM served_posts WHERE experiment='ab-test'").fetchall()
    models = {"control": first, "treatment": second}
    assert served and all(
        row["arm"] == experiment.arm(row["user_id"], "ab-test")
        and row["model_version"] == models[row["arm"]]
        for row in served
    )
    monkeypatch.setattr(experiment, "p_value", lambda *_: 0.01)
    rates = iter([0.1, 0.2])
    monkeypatch.setattr(experiment, "click_rate", lambda *_: next(rates))
    assert experiment.stop()["champion"] == second
    assert generation.generate(READER)["model_version"] == second
    with pytest.raises(LookupError, match="no running"):
        experiment.stop()
    with pytest.raises(ValueError, match="nothing to compare"):
        experiment.start("ab-again")


def test_only_reactions_after_the_start_count_and_no_gap_keeps_the_champion(two_models) -> None:
    experiment.start("ab-time")
    with connection() as conn:
        conn.execute(
            """INSERT INTO user_events(user_id,post_id,action,occurred_at)
            VALUES (%s,1,'impression',now()-interval '1 day')""",
            (READER,),
        )
    feed = {"post_ids": [1], "model_version": None, "experiment": "ab-time", "arm": "control"}
    measurement.record_served(READER, feed)
    result = experiment.stop()
    assert result["arms"]["control"]["impressions"] == 0
    assert result["verdict"] == "no clear difference"
    assert result["champion"] == two_models[0]
    assert model_store.version_of(model_store.CHALLENGER) == two_models[1]
