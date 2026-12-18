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


def test_alfred_vintage(db):
    from backend.cycle_sync import archive_feeds,parse_release
    from backend.vintages import save_releases
    from backend.main import create_app
    from fastapi.testclient import TestClient
    source,url,meta = next(archive_feeds(["2024-05-15"]))
    raw = b"observation_date,GDPC1_20240515\n2023-01-01,100\n2024-01-01,105\n"
    with pytest.raises(ValueError):
        parse_release(source,raw.replace(b"20240515",b"20250515"),meta)
    save_releases(db,parse_release(source,raw,meta),raw,url)
    c = TestClient(create_app(db))
    path = "/api/v2/cycle/USA/2024-Q1?mode=as_of&as_of=2024-05-16T"
    assert c.get(path+"04:59:59Z").json()["clock"]["growth"] is None
    assert c.get(path+"05:00:00Z").json()["clock"]["growth"] == pytest.approx(5)


def test_archive_omission_does_not_restore_stale_value(db):
    from backend.cycle_sync import archive_feeds,parse_release
    from backend.vintages import save_releases
    from backend.main import create_app
    from fastapi.testclient import TestClient
    for stamp,amount in [("2024-05-15","105"),("2024-08-15","")]:
        source,url,meta = next(archive_feeds([stamp]))
        raw = f"observation_date,GDPC1_{stamp.replace('-','')}\n2023-01-01,100\n2024-01-01,{amount}\n".encode()
        save_releases(db,parse_release(source,raw,meta),raw,url)
    c = TestClient(create_app(db))
    result = c.get("/api/v2/series/ARCH_GDPC1/USA?start=2024-Q1&mode=as_of&as_of=2024-09-01T00:00:00Z").json()
    assert result["points"][0]["value"] is None


def test_imf_currency_and_interrupted_download(db,monkeypatch):
    import json
    import httpx
    from backend import cycle_sync
    from backend.catalog import load_catalog
    from backend.vintages import load_releases
    source,url,meta = next(cycle_sync.feeds(load_catalog(),["CHN"]))
    dims = [dict(id=k,values=[{"id":v}]) for k,v in zip(
        ["COUNTRY","INDICATOR","PRICE_TYPE","S_ADJUSTMENT","TYPE_OF_TRANSFORMATION","FREQUENCY"],
        ["CHN","B1GQ","Q","NSA","USD","Q"])]
    series = {"0:0:0:0:0:0":{"observations":{"0":["100"]},"attributes":[]}}
    st = dict(dimensions=dict(series=dims,observation=[dict(id="TIME_PERIOD",values=[{"value":"2025-Q1"}])]),
              attributes={"series":[]})
    raw = json.dumps(dict(data=dict(structures=[st],dataSets=[dict(series=series)]))).encode()
    with pytest.raises(ValueError,match="口径"):
        cycle_sync.parse_release(source,raw,meta)
    raw = raw.replace(b"USD",b"XDC")
    cycle_sync.save_releases(db,cycle_sync.parse_release(source,raw,meta),raw,url)
    before = load_releases(db)
    def fail(*args,**kwargs):
        raise httpx.ReadTimeout("中断")
    monkeypatch.setattr(httpx.Client,"get",fail)
    with pytest.raises(RuntimeError,match="中断"):
        cycle_sync.sync(db,"CHN")
    assert before==load_releases(db)
