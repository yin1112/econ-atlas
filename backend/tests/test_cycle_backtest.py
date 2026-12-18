def test_future_invariance():
    from backend.cycle_backtest import backtest
    assert backtest([],{})["status"] == "unknown_vintage"
    samples = [dict(quarter=f"2024-Q{i}",momentum=m,lei=l) for i,(m,l) in enumerate([(1,0),(2,-1),(-2,0)],1)]
    before = backtest(samples,{})
    assert before["n"] == 1 and before["hits"] == 1
    after = backtest(samples+[dict(quarter="2024-Q4",momentum=1,lei=100)],{})
    assert before["signals"] == after["signals"][:len(before["signals"])]
