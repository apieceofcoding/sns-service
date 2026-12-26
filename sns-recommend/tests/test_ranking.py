from sns_recommend.ranker import ranking


def test_without_a_model_retrieval_order_is_kept():
    assert ranking.rank(7, [3, 1, 2], None) == [3, 1, 2]
