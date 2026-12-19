import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.sync import sync


def test_snapshot_conflict(db, rows):
    sync(db)
    client = TestClient(create_app(db))
    assert client.get("/api/v2/regions", params={"snapshot_id": "stale"}).status_code == 409


def test_v1_reuses_frozen_latest_view(db, rows, monkeypatch):
    from backend import platform_api

    sync(db)
    client = TestClient(create_app(db))
    snapshot = client.get("/api/v2/regions").json()["snapshot_id"]
    monkeypatch.setattr(platform_api, "released_index", lambda *_: pytest.fail("重复构造发布索引"))
    response = client.get("/api/v2/series/GDP_CURRENT_USD/CHN", params={"snapshot_id": snapshot})
    assert response.json()["snapshot_id"] == snapshot
    schema = client.get("/openapi.json").json()
    assert schema["info"]["version"] == "1.2.0"
    assert "/api/v2/indicator-states/{economy}" in schema["paths"]
    assert "/api/v2/sources/{economy}/{year}" in schema["paths"]
    assert "/api/v2/trade/{economy}" in schema["paths"]


def test_gdp_alignment(db, rows):
    usd = "NY.GDP.MKTP.CD"
    growth = "NY.GDP.MKTP.KD.ZG"
    for row in rows:
        if row["countryiso3code"] == "CHN" and row["indicator"]["id"] == usd:
            row["value"] = 1e12
    rows.extend(dict(countryiso3code="CHN", indicator={"id": code}, date="2024", value=value)
                for code, value in [(usd, 1.2e12), (growth, 4)])
    sync(db)
    client = TestClient(create_app(db))
    snapshot = client.get("/api/v2/regions").json()["snapshot_id"]

    def get(path):
        result = client.get("/api/v2/" + path, params={"snapshot_id": snapshot})
        assert result.status_code == 200
        assert result.json()["snapshot_id"] == snapshot
        return result.json()

    point = next(p for p in get("series/GDP_CURRENT_USD/CHN")["points"] if p["year"] == 2024)
    lineage = get("lineage/GDP_CURRENT_USD/CHN/2024")
    item = get("profile/CHN/2024")["insights"][0]["items"][0]
    assert item["value"] == point["value"] == lineage["raw_value"] == 1.2e12
    assert item["inputs"][0]["batch"] == point["batch"] == lineage["batch"]
    assert get("analysis/CHN/2024/2015/WLD")["yoy"]["GDP_CURRENT_USD"] == pytest.approx(20)
    assert get("profile/CHN/2024")["insights"][0]["title"] == "体量"
    # Both views must compare against the same world observation.
    board = get("profile/CHN/2023")
    summary = board["insights"][0]["items"][0]
    detail = board["groups"][0]["items"][0]
    assert summary["benchmark"] == detail["benchmark"] == 107497875590360
