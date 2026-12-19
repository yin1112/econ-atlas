import pytest

from backend.evaluation_rules import CPI, DEFLATOR, GROWTH
from backend.indicator_states import annotate


def series(key, values, snapshot="S1"):
    points = [dict(period=str(i+2023), value=x, batch="B", source="WDI", unit="%")
              for i, x in enumerate(values)]
    return dict(indicator=key, economy="CHN", snapshot_id=snapshot, points=annotate(key, points))


def test_price_relationship():
    from backend.topic_evaluations import evaluate_topics
    rows = [series(CPI, [.23, .22, .06, -.5, None, 0]), series(DEFLATOR, [-.51, -.76, -.92, 1, 1, 0])]
    p = evaluate_topics(rows)[0]["points"]
    assert [x["years_in_state"] for x in p] == [1, 2, 3, 1, None, 1]
    assert "分化" in p[2]["label"] and p[2]["state_code"] != p[3]["state_code"]
    assert p[2]["evidence"][0]["direction"] == "下降"
    assert "证据不足" in p[4]["label"] and "持平" in p[5]["label"]


def test_growth_price_bridge():
    from backend.topic_evaluations import evaluate_topics
    growth = series(GROWTH, [5, -100, -102, 0])
    prices = series(DEFLATOR, [-1, 1, 1])
    p = evaluate_topics([growth, prices])[1]["points"]
    assert p[0]["contribution"] == pytest.approx(-1.05)
    assert p[0]["nominal"] == pytest.approx(3.95)
    assert all(x["contribution"] is None for x in p[1:])
    assert evaluate_topics([growth, series(DEFLATOR, [-1], "S2")])[1]["points"][0]["state_code"] is None
    prices["economy"] = "USA"
    assert evaluate_topics([growth, prices])[1]["points"][0]["nominal"] is None
