def test_clock():
    from backend.cycle import clock
    assert [clock(g,p)["phase"] for g in [(4,5),(5,4)] for p in [(3,2),(2,3)]] == ["复苏","过热","双降","滞胀"]
    assert clock((4,4),(-1,-2))["phase"] == "方向未明"
    assert clock((4,5),(None,-2))["phase"] == "暂无法判断"
