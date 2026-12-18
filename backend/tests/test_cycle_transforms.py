def test_ytd():
    from backend.cycle_transforms import quarterly
    data = [dict(period=f"2025-0{i}",value=v) for i,v in enumerate([2,5,9,10,12,15],1)]
    assert [r["value"] for r in quarterly(data,"ytd")] == [9,6]
    assert quarterly(data[:1]+data[2:],"ytd")[0]["value"] is None
    assert quarterly(data[:2],"end")[0]["value"] is None
    data[1]["break"] = True
    assert quarterly(data,"mean")[0]["value"] is None


def test_z():
    from backend.cycle_transforms import trailing_z
    assert trailing_z([1.0]*20,2,1) is None
    assert trailing_z([0,2]*10,2,-1) == -1


def test_history_rank():
    from backend.cycle_transforms import historical_rank
    assert historical_rank([0,1,1,2]*5,1) == 50
    assert historical_rank([1,None]*10,2) is None
