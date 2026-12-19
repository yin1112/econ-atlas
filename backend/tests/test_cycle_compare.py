from fastapi.testclient import TestClient
from backend.main import create_app


def test_canada_sa_is_domestic_only(db):
    from backend.vintages import save_releases
    rows = [dict(source="QNEA",economy="CAN",indicator="GDP_REAL_SA_Q",frequency="Q",
                 basis={"adjustment":"SA"},period=q,value=v,release_id="test",unit="不变价本币")
            for q,v in [("2024-Q2",100),("2025-Q2",105)]]
    save_releases(db,rows,b"canada","https://api.imf.org")
    save_releases(db,[dict(r,indicator="FINAL_CONSUMPTION_SA_Q") for r in rows],b"p3","https://api.imf.org")
    c = TestClient(create_app(db))
    result = c.get("/api/v2/cycle/CAN/2025-Q2").json()
    assert round(result["clock"]["growth"],2)==5
    assert "季调实际 GDP" in result["basis"]
    assert round(result["dimensions"]["需求"]["value"],2)==5
    comparison = c.get("/api/v2/cycle-compare?quarter=2025-Q2&economies=CAN,CHN").json()
    assert comparison["rows"][0]["clock"]["growth"] is None


def test_common_cutoff(db):
    c = TestClient(create_app(db))
    url = "/api/v2/cycle-compare?quarter=2025-Q1&mode=as_of&as_of=2025-07-01T00:00:00Z&economies="
    response = c.get(url+"CHN,USA")
    assert response.status_code == 200
    rows = response.json()["rows"]
    assert len(rows)==2 and len({r["as_of"] for r in rows}) == 1
    assert all(r["clock"]["phase"]=="暂无法判断" for r in rows)
    assert c.get(url+"CHN,USA,CAN,MEX,GBR,FRA").status_code==422
