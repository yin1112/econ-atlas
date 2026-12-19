import pytest


def test_nbs_release_dates_and_quarter_not_ytd(db):
    from backend.cycle_sync import parse_release
    from backend.vintages import save_releases
    from backend.main import create_app
    from fastapi.testclient import TestClient
    raw = """2025/07/16 09:30 2025年二季度GDP初步核算数据
    <tr><td>绝对额（亿元）</td><td>比上年同期增长（%）</td></tr>
    <tr><td>二季度</td><td>上半年</td><td>二季度</td><td>上半年</td></tr>
    <tr><td>GDP</td><td>341778</td><td>660536</td><td>5.2</td><td>5.3</td></tr>""".encode()
    rows = parse_release("NBS_CYCLE",raw,{})
    save_releases(db,rows,raw,"https://www.stats.gov.cn/")
    client = TestClient(create_app(db))
    path = "/api/v2/cycle/CHN/2025-Q2?mode=as_of&as_of=2025-07-16T"
    assert client.get(path+"01:29:59Z").json()["clock"]["growth"] is None
    assert client.get(path+"01:30:00Z").json()["clock"]["growth"] == 5.2
    assert client.get("/api/v2/cycle/CHN/2025-Q2").json()["clock"]["growth"] is None
    with pytest.raises(ValueError):
        parse_release("NBS_CYCLE",raw.replace(b"2025/07/16",b"2025/04/16"),{})


def test_nbs_cpi_negative_and_zero():
    from backend.cycle_sync import parse_release
    for v in ("0.0","-0.8"):
        raw = f"""2024/02/08 09:30 2024年1月份居民消费价格
        <tr><td></td><td>环比涨跌幅</td><td>同比涨跌幅</td></tr>
        <tr><td>居民消费价格</td><td>0.3</td><td>{v}</td></tr>""".encode()
        row, = parse_release("NBS_CYCLE",raw,{})
        assert (row["period"],row["value"])==("2024-01",float(v))


def test_nbs_pmi_distinct_survey_columns():
    from backend.cycle_nbs import parse_nbs
    months = ["2023年12月"]+[f"2024年{i}月" for i in range(1,13)]
    table = [["单位"],["PMI"],["生产","新订单","原材料库存","从业人员","供应商配送时间"]]
    table += [[m,50,51,52,53,54,55] for m in months]
    table += [["单位"],["","新出口订单","进口","采购量","购进价格","出厂价格","产成品库存","在手订单"]]
    table += [[m,41,42,43,44,45,46,47] for m in months]
    text = "2024/12/31 09:30 制造业采购经理指数"+"".join(
        "<tr>"+"".join(f"<td>{v}</td>" for v in row)+"</tr>" for row in table)
    rows = parse_nbs(text.encode())
    assert {r["indicator"]:r["value"] for r in rows if r["period"]=="2024-10"}=={
        "CN_ORDERS":52,"CN_PURCHASES":43,"CN_JOBS":54,"CN_STOCK":46}
    with pytest.raises(ValueError):
        parse_nbs(text.replace("采购量","在手订单").encode())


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
