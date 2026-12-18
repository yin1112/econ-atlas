def test_no_backdating():
    from backend.cycle_history import turns
    rows = [dict(quarter=f"2025-Q{i}",momentum=m,visible_at=f"2025-{3*i+1:02}-01") for i,m in enumerate([1,-1,-2],1)]
    assert turns(rows[:2])[0]["confirmed_period"] is None
    assert turns(rows)[0]["confirmed_period"] == "2025-Q3"
    assert turns(rows)[0]["confirmed_at"] == "2025-10-01"
    revised = [dict(quarter=r["quarter"],momentum=r["momentum"],sampled_at=r["visible_at"]) for r in rows]
    assert turns(revised)[0]["confirmed_at"] is None
    rows[2]["momentum"] = None
    assert turns(rows)[0]["confirmed_period"] is None


def test_unconfirmed_latest_turn():
    from backend.cycle_history import turns
    rows = [dict(quarter=f"2025-Q{i}",momentum=m) for i,m in enumerate([1,-1,-1],1)]
    assert turns(rows)[0]["confirmed_at"] is None
    assert turns(rows)[0]["delay_quarters"] == 1
