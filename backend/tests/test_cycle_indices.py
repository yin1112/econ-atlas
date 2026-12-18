import pytest


def test_minimum_coverage():
    from backend.cycle_indices import index_group
    values = {"a":1,"b":-1}
    assert index_group(values,dict(a=.4,b=.3,c=.3))["value"] == pytest.approx(1/7)
    assert index_group(values,dict(a=.39,b=.3,c=.31))["value"] is None
    assert index_group(values,dict(a=1))["value"] is None
