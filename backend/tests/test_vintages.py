from fastapi.testclient import TestClient
import pytest

from backend.main import create_app
from backend.sync import sync


def test_snapshot_guard(db):
    sync(db)
    c = TestClient(create_app(db))
    url = "/api/v2/series/GDP_CURRENT_USD/CHN?start=2023&end=2023"
    assert c.get(url+"&snapshot_id=expired").status_code == 409
    assert c.get(url+"&mode=as_of&as_of=2025-01-01").status_code == 422
    query = "&mode=as_of&as_of=2025-01-01T00:00:00Z"
    result = c.get(url+query).json()
    assert result["points"][0]["value"] is None
    assert result["points"][0]["reason"] == "unknown_vintage"
    assert c.get("/api/v2/regions?"+query).json()["snapshot_id"] == result["snapshot_id"]


def releases(db, withdrawn=False):
    from backend.vintages import save_releases
    rows = [dict(indicator="GDP_YOY_Q", economy="CHN", period="2025-Q1", frequency="Q",
                 source="NBS", unit="%", basis={"adjustment":"NSA","kind":"yoy"},
                 release_id=str(i), published_at=date, value=v, withdrawn=v is None)
            for i,(date,v) in enumerate([("2025-04-20T00:00:00+08:00",5),
                                        ("2025-06-10T00:00:00Z",4.8),
                                        ("2025-07-10T00:00:00Z",None)][:3 if withdrawn else 2])]
    save_releases(db, rows, b"raw", "https://example.org")
    return rows


def test_revision_cutoff(db):
    from backend.vintages import save_releases
    rows = releases(db)
    with pytest.raises(ValueError):
        save_releases(db,[dict(rows[0],value=0)],b"other","https://example.org")
    c = TestClient(create_app(db))
    url = "/api/v2/series/GDP_YOY_Q/CHN?start=2025-Q1&end=2025-Q1&mode=as_of&as_of="
    assert [c.get(url+t).json()["points"][0]["value"] for t in (
        "2025-04-19T15:59:59Z","2025-04-19T16:00:00Z","2025-07-01T00:00:00Z")] == [None,5,4.8]


def test_withdrawn(db):
    releases(db,True)
    point = TestClient(create_app(db)).get("/api/v2/series/GDP_YOY_Q/CHN?start=2025-Q1").json()["points"][0]
    assert point["value"] is None and point["reason"] == "withdrawn"


def test_invalid_cutoff_and_zero_fallback(db):
    from backend.vintages import save_releases
    rows = releases(db)
    save_releases(db,[dict(rows[0],source="EXTRA",priority=20,published_at="2025-04-15T12:00:00Z",value=0)],b"zero","https://example.org")
    c = TestClient(create_app(db))
    url = "/api/v2/series/GDP_YOY_Q/CHN?start=2025-Q1&mode=as_of&as_of="
    assert c.get(url+"1700000000").status_code==422
    p = c.get(url+"2025-04-16T00:00:00Z").json()["points"][0]
    assert p["value"]==0 and p["fallback"]
