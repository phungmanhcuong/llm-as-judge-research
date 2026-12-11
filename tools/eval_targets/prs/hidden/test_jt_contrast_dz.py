import stats


def test_a_single_item_has_no_effect_size():
    c = stats.contrast([0.5])
    assert c["n"] == 1 and c["mean"] == 0.5 and c["dz"] is None
