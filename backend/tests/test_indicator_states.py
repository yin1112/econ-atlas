import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.sync import sync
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


@pytest.fixture
def client(db):
    sync(db)
    return TestClient(create_app(db))


def test_state_snapshot(client):
    snapshot = client.get("/api/v2/regions").json()["snapshot_id"]
    response = client.get("/api/v2/indicator-states/CHN", params={"snapshot_id": snapshot})
    assert response.status_code == 200
    body = response.json()
    assert body["snapshot_id"] == snapshot and len(body["series"]) == 3
    for row in body["series"]:
        key = row["indicator"]
        original = client.get(f"/api/v2/series/{key}/CHN").json()
        raw = client.get(f"/api/v2/lineage/{key}/CHN/2023").json()
        point = row["points"][23]
        assert point["value"] == raw["raw_value"] == original["points"][23]["value"]
        assert row["unit"] == raw["unit"] == "%"
        assert point["batch"] == raw["batch"] and point["source"] == raw["source"]
        assert point.get("fallback") == original["points"][23].get("fallback")


def test_state_rejections(client):
    path = "/api/v2/indicator-states/"
    for query, status in [("CHN?snapshot_id=old", 409), ("WLD", 404), ("XXX", 404),
                          ("CHN?mode=as_of&as_of=2025-01-01T00:00:00Z", 422)]:
        assert client.get(path+query).status_code == status
