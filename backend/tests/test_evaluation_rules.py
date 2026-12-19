from dataclasses import replace
import pytest
from backend.evaluation_rules import resolve_rule, registry


def test_rule_contract():
    rule = resolve_rule("CPI_INFLATION", "CHN", "A", "%")
    assert rule.cuts == (0, 1, 3, 5)
    for change in (dict(cuts=(1, 0, 3, 5)), dict(labels=("少",)), dict(basis="")):
        with pytest.raises(ValueError):
            replace(rule, **change)
    with pytest.raises(ValueError):
        registry([rule, rule])


def test_scope_mismatch():
    for key, country, freq, unit in [
        ("HICP", "CHN", "A", "%"), ("CPI_INFLATION", "USA", "M", "%"),
        ("CPI_INFLATION", "WLD", "A", "%"), ("CPI_INFLATION", "CHN", "A", "指数")
    ]:
        assert resolve_rule(key, country, freq, unit) is None
