import pytest
from backend.evaluation_rules import CPI, GROWTH


def test_band_boundaries():
    from backend.indicator_states import band_index
    assert [band_index(CPI, x) for x in [None, -1, 0, .9999, 1, 3, 5, 99]] == [None, 0, 1, 1, 2, 3, 4, 4]
    assert [band_index(GROWTH, x) for x in [0, 3, 6, 9]] == [1, 2, 3, 4]


def test_runs_stop_at_gap():
    from backend.indicator_states import annotate
    data = [dict(period=str(2020+i), value=x) for i, x in enumerate([2, .8, .5, None, .4, .3])]
    p = annotate(CPI, data[::-1])
    assert [x["years_in_state"] for x in p] == [1, 1, 2, None, 1, 2]
    assert p[2]["since"] == 2021 and p[2]["previous_state"] == "2"
    assert p[4]["previous_state"] is p[4]["delta_pp"] is None
    assert p[5]["delta_pp"] == pytest.approx(-.1)
    assert annotate(CPI, data[:3]) == p[:3]
    assert annotate(CPI, [data[2], data[4]])[-1]["since"] == 2024
    assert annotate(CPI, [data[1], dict(data[2], break_before=True)])[-1]["since"] == 2022
    assert annotate("UNKNOWN", data)[0]["status"] == "unrated"
    with pytest.raises(ValueError):
        annotate(CPI, data * 2)
