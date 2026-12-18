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
