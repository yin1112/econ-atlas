from fastapi.testclient import TestClient
from backend.main import create_app


def test_common_cutoff(db):
    c = TestClient(create_app(db))
    url = "/api/v2/cycle-compare?quarter=2025-Q1&mode=as_of&as_of=2025-07-01T00:00:00Z&economies="
    response = c.get(url+"CHN,USA")
    assert response.status_code == 200
    rows = response.json()["rows"]
    assert len(rows)==2 and len({r["as_of"] for r in rows}) == 1
    assert all(r["clock"]["phase"]=="暂无法判断" for r in rows)
    assert c.get(url+"CHN,USA,CAN,MEX,GBR,FRA").status_code==422
