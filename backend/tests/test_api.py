from fastapi.testclient import TestClient
from backend.main import create_app
from backend.sync import sync

URL = "/api/v2/series/GDP_CURRENT_USD/CHN"
GROWTH = "/api/v2/series/GDP_REAL_GROWTH/CHN"


def test_scope_missing_deflation_and_refresh_failure(db, rows, monkeypatch):
    import pytest
    next(r for r in rows if r["indicator"]["id"] == "FP.CPI.TOTL.ZG"
         and r["countryiso3code"] == "WLD")["value"] = -0.5
    sync(db)
    client = TestClient(create_app(db))
    metrics = client.get("/api/v2/regions").json()["indicators"]
    assert len(metrics) == 22
    for code in ["UNEMPLOYMENT", "PARTICIPATION", "EMPLOYMENT_RATIO"]:
        data = client.get(f"/api/v2/series/{code}/WLD").json()
        assert data["unit"] == "%" and data["points"][23]["value"] == 0
        assert data["synced_at"] == client.get("/api/v2/regions").json()["synced_at"]
    for code in ["GDP_CURRENT_LCU", "GDP_CONSTANT_LCU", "GDP_DEFLATOR", "CPI", "FX_LCU_USD"]:
        assert client.get(f"/api/v2/series/{code}/EAS").json()["status"] == "not_applicable"
        data = client.get(f"/api/v2/series/{code}/JPN").json()
        assert data["points"][22]["value"] is None and data["points"][23]["value"] == 1234
    assert client.get("/api/v2/series/CPI_INFLATION/WLD").json()["points"][23]["value"] == -0.5
    before = client.get(URL).json()
    def offline(catalog):
        raise TimeoutError()
    with monkeypatch.context() as m:
        m.setattr("backend.sync.download", offline)
        with pytest.raises(TimeoutError):
            sync(db)
    assert client.get("/api/v2/regions").json()["sync_failed"]
    assert client.get(URL).json() == before
    sync(db)
    assert not client.get("/api/v2/regions").json()["sync_failed"]


def test_same_year_distinct_metrics(db):
    sync(db)
    client = TestClient(create_app(db))
    assert [i["unit"] for i in client.get("/api/v2/regions").json()["indicators"]][:2] == ["USD", "%"]
    rate = client.get(GROWTH).json()
    assert (rate["points"][23]["year"],rate["points"][23]["value"]) == (2023,-1.25)
    assert rate["synced_at"] == client.get(URL).json()["synced_at"]
    assert client.get(GROWTH.replace("CHN", "WLD")).json()["points"][23]["value"] == 0


def test_unmigrated_snapshot_is_not_served(db):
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
    assert client.get("/api/v2/regions").json()["refresh_required"] == ["WDI"]
    assert client.get(URL).status_code == 409


def test_empty_and_unknown(db):
    client = TestClient(create_app(db))
    assert client.get("/api/health").is_success
    assert client.get("/api/regions").status_code == 404
    assert client.get(URL).json()["points"] == []
    assert client.get(URL.replace("CHN", "XXX")).status_code == 404
    assert client.get("/api/v2/series/unknown/CHN").status_code == 404
    assert not db.exists()


def test_finance_coverage_and_loss_guard(db, rows):
    import pytest
    lending = "FR.INR.LEND"
    def record(code):
        return next(r for r in rows if r["indicator"]["id"] == lending and r["countryiso3code"] == code)
    initial = TestClient(create_app(db)).get("/api/v2/coverage/KOR/2023").json()
    assert {s["status"] for s in initial["series"]} == {"not_synced"}
    record("DEU")["value"] = None
    record("KOR")["value"] = -0.5
    record("WLD")["value"] = None
    sync(db)
    client = TestClient(create_app(db))
    def coverage(code, year):
        data = client.get(f"/api/v2/coverage/{code}/{year}").json()
        return {s["source_code"]: s for s in data["series"]}
    assert coverage("DEU", 2023)[lending]["status"] == "uncovered"
    assert coverage("WLD", 2023)["NY.GDP.MKTP.CN"]["status"] == "not_applicable"
    assert coverage("KOR", 2022)[lending]["status"] == "missing"
    s = coverage("KOR", 2023)[lending]
    assert (s["status"], s["first"], s["last"], s["count"]) == ("available", "2023", "2023", 1)
    assert s["dataset"] == "WDI" and s["frequency"] == "A" and s["source_code"] == lending
    assert client.get("/api/v2/series/LENDING_RATE/DEU").json()["status"] == "uncovered"
    assert client.get("/api/v2/coverage/XYZ/2024").status_code == 404
    record("FRA")["value"] = None
    with pytest.raises(ValueError):
        sync(db)
    assert coverage("FRA", 2023)[lending]["status"] == "available"
    assert client.get("/api/v2/coverage/FRA/2023").json()["sync_failed"]
    rows.remove(record("DEU"))
    with pytest.raises(ValueError, match="缺少有效数据"):
        sync(db)


def test_hierarchy_and_series(db):
    sync(db)
    client = TestClient(create_app(db))
    parents = {r["code"]: r["parent"] for r in client.get("/api/v2/regions").json()["regions"]}
    assert parents == {"WLD": None, **{group: "WLD" for group in ("EAS","ECS","NAC","SAS","LCN")},
                       "CHN": "EAS", "JPN": "EAS", "KOR": "EAS", "IDN": "EAS",
                       "USA": "NAC", "CAN": "NAC", "DEU": "ECS", "FRA": "ECS",
                       "GBR": "ECS", "RUS": "ECS", "IND": "SAS", "BRA": "LCN", "MEX": "LCN"}
    result = client.get(URL).json()
    assert result["region"]["code"] == "CHN"
    assert result["unit"] == "USD" and result["synced_at"]
    assert [(p["year"],p["value"]) for p in result["points"][22:24]] == [
        (2022,None),(2023,18270356654533.2)]


def test_per_capita_units_and_population(db):
    sync(db)
    client = TestClient(create_app(db))
    for code, unit in [("POPULATION", "人"), ("GDP_PC_CURRENT_USD", "现价美元/人"),
                       ("GDP_PC_CONSTANT_USD", "2015年不变美元/人"),
                       ("GDP_PC_PPP", "2021年不变国际元/人")]:
        result = client.get(f"/api/v2/series/{code}/JPN").json()
        assert result["unit"] == unit
        assert result["points"][23]["value"] == 1234
