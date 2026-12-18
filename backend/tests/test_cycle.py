def test_clock():
    from backend.cycle import clock
    assert [clock(g,p)["phase"] for g in [(4,5),(5,4)] for p in [(3,2),(2,3)]] == ["复苏","过热","双降","滞胀"]
    assert clock((4,4),(-1,-2))["phase"] == "方向未明"
    assert clock((4,5),(None,-2))["phase"] == "暂无法判断"


def test_foreign_model_not_imputed(db):
    from backend.main import create_app
    from fastapi.testclient import TestClient
    c = TestClient(create_app(db))
    result = c.get("/api/v2/cycle/CHN/2025-Q1").json()
    assert result["indices"]["LEI"]["gaps"] == ["缺少国别模型输入"]
    assert "AMTMNO" not in str(result)
