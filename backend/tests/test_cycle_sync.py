import pytest


def test_release_basis(db):
    from backend.cycle_sync import parse_release
    from backend.vintages import load_releases, save_releases
    meta = dict(code="INDPRO",economy="USA",indicator="INDPRO",frequency="M",
                unit="指数",title="工业生产",basis={"adjustment":"SA"})
    raw = b"observation_date,INDPRO\n2024-01-01,100\n2024-02-01,102\n"
    for adjustment in ("SA","NSA"):
        rows = parse_release("FRED",raw,dict(meta,basis={"adjustment":adjustment}))
        save_releases(db,rows,raw,"https://example.org")
    assert len({r["series_id"] for r in load_releases(db)}) == 2
    with pytest.raises(ValueError):
        parse_release("FRED",raw.replace(b"INDPRO",b"CPI"),meta)
    with pytest.raises(ValueError):
        save_releases(db,rows[:1],b"short","https://example.org")
    assert len(load_releases(db)) == 4
