import duckdb
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.sync import sync


def test_standard_and_calculation(db, rows):
    rows.extend([dict(countryiso3code="CHN", date=y, value=v, indicator={"id":"NY.GDP.MKTP.KN"})
                 for y,v in [(2020,100),(2022,121)]])
    sync(db)
    client = TestClient(create_app(db))
    args = dict(indicator="GDP_CONSTANT_LCU", economy="CHN", start="2020", end="2022")
    result = client.get("/api/v2/series", params=args)
    assert result.status_code == 200
    assert [p["value"] for p in result.json()["points"]] == [100,None,121]
    calc = client.post("/api/v2/calculate",json={**args,"operation":"CAGR"}).json()
    assert calc["value"] == pytest.approx(10)
    assert calc["inputs"][0]["batch"]
    assert client.post("/api/v2/calculate",json={**args,"operation":"YOY"}).json()["value"] is None
    assert client.get("/api/v2/series",params={**args,"frequency":"Q"}).status_code == 422
    first = client.get("/api/v2/lineage/GDP_CONSTANT_LCU/CHN/2022").json()
    assert first["raw_value"] == 121
    rows[-1]["value"] = None
    sync(db)
    client = TestClient(create_app(db))
    assert client.get("/api/v2/series", params=args).json()["points"][-1]["value"] is None
    old = client.get("/api/v2/lineage/GDP_CONSTANT_LCU/CHN/2022",params={"batch":first["batch"]})
    assert old.json()["raw_value"] == 121
    with duckdb.connect(str(db),read_only=True) as con:
        assert con.sql("select count(*) from raw.batches").fetchone()[0] == 2


def test_priority_is_per_period_and_definition():
    from backend.store import resolve
    a = dict(indicator="LENDING_RATE", definition="loan", frequency="A", unit="%", economy="CHN",
             period="2025", priority=1, source="a", value=0)
    b = {**a,"priority":2,"source":"b","value":-1}
    assert resolve([b,a])["value"] == 0
    assert resolve([{**a,"value":None},b])["fallback"]
    for key in ("definition","unit","frequency","period","economy","indicator"):
        with pytest.raises(ValueError):
            resolve([a,{**b,key:"wrong"}])


def test_bis_original_and_policy_area(tmp_path):
    from backend.bis import sync_bis
    from test_bis import sample
    sync_bis(tmp_path/"bis.duckdb",lambda s:sample(s.flow).encode())
    c = TestClient(create_app(tmp_path/"atlas.duckdb"))
    for code in ["DEU","FRA"]:
        line = c.get(f"/api/v2/lineage/POLICY_RATE/{code}/2024-01").json()
        assert line["area"] == "XM" and line["raw_value"] == -0.5
        assert (tmp_path/"raw"/line["sha256"]).read_bytes() == sample("WS_CBPOL").encode()
    assert line["period_end"] == "2024-01-31"
    result = c.post("/api/v2/calculate",json=dict(indicator="POLICY_RATE",economy="DEU",
                                                  operation="RESAMPLE",end="2024-12")).json()
    assert result["value"] is None
    from backend.store import verify
    assert verify(tmp_path/"bis.duckdb") == 2
    (tmp_path/"raw"/line["sha256"]).write_bytes(b"bad")
    with pytest.raises(ValueError):
        verify(tmp_path/"bis.duckdb")


def test_math_and_missing():
    from backend.analytics import evaluate
    assert evaluate("CAGR",[100,121],2) == pytest.approx(10)
    assert evaluate("CAGR",[100,121],0) is None
    assert evaluate("CHANGE",[100,0]) == -100
    assert evaluate("SHARE",[120,30]) == 25
    assert evaluate("REBASE",[100,120]) == 120
    assert evaluate("YOY",[0,1]) is None
    assert evaluate("GDP_DECOMPOSITION",[0,0,25]) == pytest.approx(-20)
    assert evaluate("GDP_DECOMPOSITION",[10,-5,0]) == pytest.approx(4.5)
    assert evaluate("GDP_DECOMPOSITION",[2,3,-100]) is None
    assert evaluate("PP_CHANGE",[None,0]) is None


def test_equivalent_supplement(db,tmp_path):
    from backend.store import supplement
    sync(db)
    csv = tmp_path/"sample.csv"
    csv.write_text("area,period,value\nCHN,2023,10\nCHN,2024,-1\n")
    opts = dict(source="SAMPLE",code="RATE",indicator="UNEMPLOYMENT",definition="UNEMPLOYMENT:1",
                frequency="A",unit="%",priority=20)
    with pytest.raises(ValueError):
        supplement(db,csv,**opts)
    csv.write_text("area,period,value\nCHN,2023,10\nCHN,2024,3\n")
    with pytest.raises(ValueError):
        supplement(db,csv,**{**opts,"definition":"policy"})
    supplement(db,csv,**opts)
    client = TestClient(create_app(db))
    points = client.get("/api/v2/series/UNEMPLOYMENT/CHN?start=2023&end=2024").json()["points"]
    assert [(p["value"],p["source"],p["fallback"]) for p in points] == [(0,"WDI",False),(3,"SAMPLE",True)]
    assert client.get("/api/v2/analysis/CHN/2024/2023/WLD").json()["delta"]["UNEMPLOYMENT"] == 3
    coverage = client.get("/api/v2/coverage/CHN/2024").json()["series"]
    assert next(i for i in coverage if i["indicator"]=="UNEMPLOYMENT")["selected_source"] == "SAMPLE"
    assert client.get("/api/v2/regions").json()["synced_at"] == client.get("/api/v2/series/UNEMPLOYMENT/CHN").json()["synced_at"]


def test_mapping_drift_cannot_relabel_existing_data(db,monkeypatch):
    from backend.catalog import load_catalog
    sync(db)
    config = load_catalog()
    ids = config.standard
    ids["FR.INR.LEND"],ids["FR.INR.RINR"] = ids["FR.INR.RINR"],ids["FR.INR.LEND"]
    monkeypatch.setattr("backend.main.load_catalog",lambda:config)
    c = TestClient(create_app(db))
    assert c.get("/api/v2/regions").json()["update_available"]
    assert c.get("/api/v2/series/LENDING_RATE/CHN").json()["source_code"] == "FR.INR.LEND"
