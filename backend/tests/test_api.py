from fastapi.testclient import TestClient
from backend.main import create_app
from backend.sync import sync

URL = "/api/series/NY.GDP.MKTP.CD/CHN"
GROWTH = "/api/series/NY.GDP.MKTP.KD.ZG/CHN"


def test_same_year_distinct_metrics(db):
    sync(db)
    client = TestClient(create_app(db))
    assert [i["unit"] for i in client.get("/api/regions").json()["indicators"]] == ["USD", "%"]
    rate = client.get(GROWTH).json()
    assert rate["points"][23] == {"year": 2023, "value": -1.25}
    assert rate["synced_at"] == client.get(URL).json()["synced_at"]
    assert client.get(GROWTH.replace("CHN", "WLD")).json()["points"][23]["value"] == 0


def test_v01_snapshot_is_readable_until_upgrade(db):
    import duckdb
    import json
    old = dict(indicator="NY.GDP.MKTP.CD", title="旧口径", unit="USD", note="旧说明",
               source="https://data.worldbank.org/indicator/NY.GDP.MKTP.CD",
               regions=[dict(code="WLD", name="世界"), dict(code="CHN", parent="WLD", name="中国")])
    with duckdb.connect(str(db)) as conn:
        conn.execute("create table indicator as select ? as catalog_json", [json.dumps(old)])
        conn.execute("create table refresh as select current_timestamp as synced_at")
        conn.execute("create table observations as select 'CHN' as region, 2020 as year, 42 as amount")
    client = TestClient(create_app(db))
    assert client.get("/api/regions").json()["legacy"]
    assert client.get(URL).json()["points"] == [{"year": 2020, "value": 42}]
    assert client.get(GROWTH).status_code == 404
    sync(db)
    assert TestClient(create_app(db)).get(GROWTH).is_success


def test_empty_and_unknown(db):
    client = TestClient(create_app(db))
    assert client.get("/api/health").is_success
    assert client.get(URL).json()["points"] == []
    assert client.get(URL.replace("CHN", "XXX")).status_code == 404
    assert client.get("/api/series/unknown/CHN").status_code == 404
    assert not db.exists()


def test_hierarchy_and_series(db):
    sync(db)
    client = TestClient(create_app(db))
    assert [r["parent"] for r in client.get("/api/regions").json()["regions"]] == [None, "WLD", "EAS"]
    result = client.get(URL).json()
    assert result["region"]["code"] == "CHN"
    assert result["unit"] == "USD" and result["synced_at"]
    assert result["points"][22:24] == [
        {"year": 2022, "value": None}, {"year": 2023, "value": 18270356654533.2}]
