def test_no_backdating():
    from backend.cycle_history import turns
    rows = [dict(quarter=f"2025-Q{i}",momentum=m,visible_at=f"2025-{3*i+1:02}-01") for i,m in enumerate([1,-1,-2],1)]
    assert turns(rows[:2])[0]["confirmed_period"] is None
    assert turns(rows)[0]["confirmed_period"] == "2025-Q3"
    rows[2]["momentum"] = None
    assert turns(rows)[0]["confirmed_period"] is None
