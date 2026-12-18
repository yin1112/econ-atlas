from fastapi.testclient import TestClient
from backend.main import create_app
from backend.sync import sync

URL = "/api/series/NY.GDP.MKTP.CD/CHN"
GROWTH = "/api/series/NY.GDP.MKTP.KD.ZG/CHN"


def test_scope_missing_deflation_and_refresh_failure(db, rows, monkeypatch):
    import pytest
    next(r for r in rows if r["indicator"]["id"] == "FP.CPI.TOTL.ZG"
         and r["countryiso3code"] == "WLD")["value"] = -0.5
    sync(db)
    client = TestClient(create_app(db))
    metrics = client.get("/api/regions").json()["indicators"]
    assert len(metrics) == 16
    for code in ["SL.UEM.TOTL.ZS", "SL.TLF.CACT.ZS", "SL.EMP.TOTL.SP.ZS"]:
        data = client.get(f"/api/series/{code}/WLD").json()
        assert data["unit"] == "%" and data["points"][23]["value"] == 0
        assert data["synced_at"] == client.get("/api/regions").json()["synced_at"]
    for code in ["NY.GDP.MKTP.CN", "NY.GDP.MKTP.KN", "NY.GDP.DEFL.ZS", "FP.CPI.TOTL", "PA.NUS.FCRF"]:
        assert client.get(f"/api/series/{code}/EAS").json()["status"] == "not_applicable"
        data = client.get(f"/api/series/{code}/JPN").json()
        assert data["points"][22]["value"] is None and data["points"][23]["value"] == 1234
    assert client.get("/api/series/FP.CPI.TOTL.ZG/WLD").json()["points"][23]["value"] == -0.5
    before = client.get(URL).json()
    def offline(catalog):
        raise TimeoutError()
    with monkeypatch.context() as m:
        m.setattr("backend.sync.download", offline)
        with pytest.raises(TimeoutError):
            sync(db)
    assert client.get("/api/regions").json()["sync_failed"]
    assert client.get(URL).json() == before
    sync(db)
    assert not client.get("/api/regions").json()["sync_failed"]


def test_same_year_distinct_metrics(db):
    sync(db)
    client = TestClient(create_app(db))
    assert [i["unit"] for i in client.get("/api/regions").json()["indicators"]][:2] == ["USD", "%"]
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
    parents = {r["code"]: r["parent"] for r in client.get("/api/regions").json()["regions"]}
    assert parents == {"WLD": None, **{group: "WLD" for group in ("EAS","ECS","NAC","SAS","LCN")},
                       "CHN": "EAS", "JPN": "EAS", "KOR": "EAS", "IDN": "EAS",
                       "USA": "NAC", "CAN": "NAC", "DEU": "ECS", "FRA": "ECS",
                       "GBR": "ECS", "RUS": "ECS", "IND": "SAS", "BRA": "LCN", "MEX": "LCN"}
    result = client.get(URL).json()
    assert result["region"]["code"] == "CHN"
    assert result["unit"] == "USD" and result["synced_at"]
    assert result["points"][22:24] == [
        {"year": 2022, "value": None}, {"year": 2023, "value": 18270356654533.2}]


def test_per_capita_units_and_population(db):
    sync(db)
    client = TestClient(create_app(db))
    for code, unit in [("SP.POP.TOTL", "人"), ("NY.GDP.PCAP.CD", "现价美元/人"),
                       ("NY.GDP.PCAP.KD", "2015年不变美元/人"),
                       ("NY.GDP.PCAP.PP.KD", "2021年不变国际元/人")]:
        result = client.get(f"/api/series/{code}/JPN").json()
        assert result["unit"] == unit
        assert result["points"][23]["value"] == 1234
