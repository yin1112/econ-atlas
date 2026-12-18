from fastapi.testclient import TestClient
from backend.main import create_app
from backend.sync import sync

URL = "/api/series/NY.GDP.MKTP.CD/CHN"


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
