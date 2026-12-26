import pytest

from sns_recommend.ranker import ranking


def test_without_a_model_retrieval_order_is_kept(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ranking, "serving_model", lambda *_: None)
    assert ranking.rank(7, [3, 1, 2]) == [3, 1, 2]
