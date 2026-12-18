import pytest
from fastapi.testclient import TestClient

from backend.main import create_app


def sample(flow):
    areas = "CN JP KR ID IN US CA GB MX BR RU".split()
    if flow == "WS_TC":
        return ("FREQ,BORROWERS_CTY,TC_BORROWERS,TC_LENDERS,VALUATION,UNIT_TYPE,TC_ADJUST,"
                "COLLECTION,UNIT_MULT,UNIT_MEASURE,TIME_PERIOD,OBS_VALUE,OBS_STATUS,OBS_CONF\n" +
                "".join(f"Q,{area},P,A,M,770,A,E,0,367,2024-Q1,{i+100},A,F\n"
                        for i, area in enumerate(areas + ["DE", "FR"])))
    return ("FREQ,REF_AREA,UNIT_MULT,UNIT_MEASURE,TIME_PERIOD,OBS_VALUE,OBS_STATUS,OBS_CONF\n" +
            "".join(f"M,{area},0,368,2024-01,-0.5,A,F\n" for area in areas + ["XM"]) +
            "M,KR,0,368,2024-03,0,A,F\n")


def test_bis_periods_and_rollback(tmp_path):
    db = tmp_path / "atlas.duckdb"
    client = TestClient(create_app(db))
    url = "/api/v2/group/finance/KOR"
    assert client.get(url).json()["status"] == "not_synced"
    from backend.bis import sync_bis
    target = tmp_path / "bis.duckdb"
    sync_bis(target, lambda spec: sample(spec.flow).encode())
    client = TestClient(create_app(db))
    assert not db.exists()
    data = client.get(url).json()
    rate = next(s for s in data["series"] if s["frequency"] == "M")
    assert rate["count"] == 2 and len(rate["sha256"]) == 64
    assert [(p["period"],p["value"]) for p in rate["points"] if p["value"] is not None] == [
        ("2024-01",-0.5),("2024-03",0)]
    assert next(p for p in rate["points"] if p["period"]=="2024-02")["value"] is None
    for code, area in [("DEU","DE"),("FRA","FR")]:
        series = client.get("/api/v2/group/finance/"+code).json()["series"]
        assert {s["frequency"]:s["area"] for s in series} == {"M":"XM","Q":area}
    assert client.get("/api/v2/group/finance/WLD").json()["status"] == "not_applicable"
    assert client.get("/api/v2/group/finance/XXX").status_code == 404
    with pytest.raises(ValueError):
        sync_bis(target, lambda spec: sample(spec.flow).replace("2024-03,0,A,F\n","2024-03,,M,F\n").encode())
    assert client.get(url).json() == {**data,"sync_failed":True}
    assert not client.get("/api/v2/regions").json()["sync_failed"]


@pytest.mark.parametrize("bad",["dimensions","duplicate","truncated","nan","period"])
def test_bad_bis_rejected(tmp_path,bad):
    from backend.bis import sync_bis
    def fetch(spec):
        text = sample(spec.flow)
        if spec.flow == "WS_TC":
            text = {"dimensions":text.replace(",770,",",771,"),
                    "duplicate":text+text.splitlines()[1],
                    "truncated":text.rsplit("\n",2)[0],
                    "nan":text.replace(",100,A",",NaN,A"),
                    "period":text.replace("2024-Q1","2024-Q5")}[bad]
        return text.encode()
    with pytest.raises(ValueError):
        sync_bis(tmp_path / "bis.duckdb", fetch)
