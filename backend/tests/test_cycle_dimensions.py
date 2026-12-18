import pytest


def test_impulse():
    from backend.cycle_dimensions import credit_impulse
    assert credit_impulse([1]*4+[2]*4,[10]*8) == pytest.approx(10)
    assert credit_impulse([1]*7,[10]*8) is None
    assert credit_impulse([1]*8,[0]*8) is None


def test_inventory():
    from backend.cycle_dimensions import inventory
    assert inventory(2,-1) == "被动去库"
    assert inventory(0,-1) is None


def test_no_stock_proxy():
    from backend.cycle_dimensions import dimensions
    d = dimensions({"ISRATIO":{"2025-Q1":1.2},"RRSFS":{"2025-Q1":3}},"2025-Q1")
    assert d["库存"]["phase"] is None
    assert dimensions({"INVENTORY_YOY":{"2025-Q1":-1},"SALES_YOY":{"2025-Q1":3}},"2025-Q1")["库存"]["phase"]=="被动去库"


def test_us_credit_units():
    from backend.cycle_dimensions import dimensions
    periods = [f"{y}-Q{q}" for y in (2024,2025) for q in range(1,5)]
    s = {"BOGZ1FA144104005Q":dict(zip(periods,[500]*4+[1500]*4)),
         "BOGZ1FA154104005Q":dict.fromkeys(periods,500),"GDP":dict.fromkeys(periods,10)}
    assert dimensions(s,"2025-Q4")["信用"]["value"] == pytest.approx(10)
