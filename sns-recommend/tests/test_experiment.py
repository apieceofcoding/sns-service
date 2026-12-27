from sns_recommend.experiments.experiment import arm, judge, p_value


def readers(count: int, clicks: int) -> list[dict]:
    return [{"clicks": clicks, "shown": 10}] * count


def test_groups_are_stable_and_roughly_even() -> None:
    groups = [arm(user_id, "ab-1") for user_id in range(1000)]
    assert groups == [arm(user_id, "ab-1") for user_id in range(1000)]
    assert 400 < groups.count("treatment") < 600
    assert groups != [arm(user_id, "ab-2") for user_id in range(1000)]


def test_the_same_gap_convinces_only_when_most_readers_show_it() -> None:
    steady = p_value(readers(40, 2), readers(40, 3))
    lucky = p_value(readers(40, 2), readers(39, 2) + [{"clicks": 42, "shown": 10}])
    assert 0 < steady < 0.05 < lucky


def test_a_winner_needs_both_a_small_p_value_and_a_higher_rate() -> None:
    higher, lower = {"control": 0.1, "treatment": 0.2}, {"control": 0.2, "treatment": 0.1}
    assert judge(higher, 0.049) == "treatment wins"
    assert judge(lower, 0.049) == "control wins"
    assert judge(higher, 0.05) == "no clear difference"
