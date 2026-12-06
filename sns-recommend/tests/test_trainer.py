from sns_recommend.trainer import gate


def test_gate_rejects_a_model_worse_than_the_serving_one():
    assert gate({"model": 0.70})[0]
    assert gate({"model": 0.72, "active": 0.72})[0]
    assert not gate({"model": 0.70, "active": 0.72})[0]
    assert not gate({"model": None})[0]
