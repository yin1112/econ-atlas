def test_future_invariance():
    from backend.cycle_backtest import backtest
    assert backtest([],{})["status"] == "unknown_vintage"
    samples = [dict(quarter=f"2024-Q{i}",momentum=m,lei=l) for i,(m,l) in enumerate([(1,0),(2,-1),(-2,0)],1)]
    before = backtest(samples,{})
    assert before["n"] == 1 and before["hits"] == 1
    after = backtest(samples+[dict(quarter="2024-Q4",momentum=1,lei=100)],{})
    assert before["signals"] == after["signals"][:len(before["signals"])]


def test_expanding_calibration_is_not_fit_to_the_target():
    from backend.cycle_backtest import backtest
    samples = [dict(quarter=str(i),momentum=-1,lei=i) for i in range(8)]
    result = backtest(samples,{})
    assert result["signals"][4]["training_size"] == 4
    assert result["signals"][4]["calibrated_up"] is False
    samples[6]["momentum"] = 1
    assert backtest(samples,{})["signals"][4]["calibrated_up"] is False
