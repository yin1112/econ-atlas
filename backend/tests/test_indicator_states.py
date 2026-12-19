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


def test_profile_separates_unrated_from_missing(client):
    board = client.get("/api/v2/profile/CHN/2023").json()
    readings = {item["id"]: item for g in board["groups"] for item in g["items"]}
    assert readings["GDP_CURRENT_USD"]["value"] and readings["GDP_CURRENT_USD"]["evaluation"] is None
    assert readings[CPI]["evaluation"] == "annual-bands-v1"


def test_nominal_check_keeps_residual_separate(db,rows):
    values = {"NY.GDP.MKTP.CN": 104, "NY.GDP.MKTP.KD.ZG": 5, "NY.GDP.DEFL.KD.ZG": -1}
    for r in rows:
        if r["countryiso3code"] == "CHN" and r["indicator"]["id"] == "NY.GDP.MKTP.CN":
            r["value"] = 100
    rows.extend(dict(countryiso3code="CHN",date="2024",indicator={"id":key},value=v)
                for key,v in values.items())
    sync(db)
    body = TestClient(create_app(db)).get("/api/v2/indicator-states/CHN").json()
    p = body["topics"][1]["points"]
    assert p[23]["residual"] is None
    assert p[24]["nominal"] == pytest.approx(3.95)
    assert p[24]["observed_nominal"] == pytest.approx(4)
    assert p[24]["residual"] == pytest.approx(.05)
    assert [e["value"] for e in p[24]["nominal_inputs"]] == [100,104]


def test_state_rejections(client):
    path = "/api/v2/indicator-states/"
    for query, status in [("CHN?snapshot_id=old", 409), ("WLD", 404), ("XXX", 404),
                          ("CHN?mode=as_of&as_of=2025-01-01T00:00:00Z", 422)]:
        assert client.get(path+query).status_code == status


def test_coverage_and_fourth_rule(client, monkeypatch):
    from backend.evaluation_rules import RULES, bands, ECONOMIES
    key = "UNEMPLOYMENT"
    monkeypatch.setitem(RULES, key, bands(key, "测试规则", (0, 1, 2, 3), tuple("甲乙丙丁戊")))
    assert len(ECONOMIES) == 13
    for country in ECONOMIES:
        body = client.get("/api/v2/indicator-states/"+country).json()
        assert len(body["series"]) == 4
        for row in body["series"]:
            assert row["points"][23]["since"] == 2023
            assert row["points"][24]["state_code"] is None
        fourth = body["series"][3]
        assert fourth["points"][23]["state_code"] == "1"
        assert fourth["points"][23]["evidence"][0]["indicator"] == key
    assert client.get(f"/api/v2/lineage/{key}/CHN/2023").json()["raw_value"] == 0


def test_empty_and_unsynced(db,monkeypatch):
    from backend.catalog import load_catalog
    from backend.platform_api import StandardService
    from backend.indicator_states import build_states
    service = StandardService(db,load_catalog()).at()
    blank = build_states(service,"CHN")
    assert all(r["status"]=="not_synced" and not r["segments"] for r in blank["series"])
    assert all(not t["segments"] for t in blank["topics"])
    original = service.series

    def partial(key,economy):
        row = original(key,economy)
        if key == CPI:
            row.update(status="available",points=[dict(period="2024",value=999,definition="a"),
                                                dict(period="2025",value=998,definition="b")])
        return row

    monkeypatch.setattr(service,"series",partial)
    changed = build_states(service,"CHN")
    assert changed["series"][0]["points"][1]["since"] == 2025
    assert changed["topics"][0]["points"][0]["status"] == "missing"
