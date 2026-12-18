import duckdb
import pytest


def snapshot(db):
    with duckdb.connect(str(db), read_only=True) as conn:
        return conn.sql("select * from observations cross join refresh order by indicator, region, year").fetchall()


@pytest.mark.parametrize("case", ["duplicate", "nan", "negative_amount", "missing", "wrong_year", "wrong_series"])
def test_failed_sync_preserves_snapshot(db, rows, case):
    from backend.sync import sync
    sync(db)
    before = snapshot(db)
    assert any(year == 2022 and value is None for _, _, year, value, _ in before)
    if case == "duplicate":
        rows.append(rows[0])
    elif case == "missing":
        rows.pop()
    else:
        rows[0].update({
            "nan": {"value": float("nan")},
            "negative_amount": {"value": -1},
            "wrong_year": {"date": "2999"},
            "wrong_series": {"indicator": {"id": "bad"}},
        }[case])
    with pytest.raises(ValueError):
        sync(db)
    assert snapshot(db) == before
