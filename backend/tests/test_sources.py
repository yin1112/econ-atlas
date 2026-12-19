import json
from datetime import date, datetime, UTC
import pytest
from backend.vintages import load_releases, freeze, released_index
from backend.cycle_sync import verify_releases


def test_failed_feed_keeps_batch(tmp_path):
    from backend.source_sync import ingest
    db = tmp_path/"atlas.duckdb"
    def put(months):
        payload = dict(description=dict(title="CPI ANNUAL RATE 00: ALL ITEMS 2015=100"),
                       months=[dict(date="2024 "+m,value="0") for m in months])
        ingest(db,"UK_CPI",json.dumps(payload).encode(),"https://example.org")
    put(["JAN","FEB"])
    put(["JAN","FEB"])
    for invalid in ([],["JAN"],["JAN","JAN","FEB"]):
        with pytest.raises(ValueError):
            put(invalid)
    assert len(load_releases(db)) == 2
    assert verify_releases(db) == 1
    past = freeze("as_of",datetime(2026,1,1,tzinfo=UTC),[],{})
    assert all(r["value"] is None for r in released_index(load_releases(db),past,{}).values())


def test_dimensions():
    from backend.source_sync import parse
    text = """ref_area,source,indicator,sex,classif1,time,obs_value
USA,BA:453,UNE_DEAP_SEX_AGE_RT,SEX_T,AGE_YTHADULT_YGE15,2024Q1,0
USA,BA:453,UNE_DEAP_SEX_AGE_RT,SEX_T,AGE_YTHADULT_Y15-24,2024Q1,7
USA,BA:123,UNE_DEAP_SEX_AGE_RT,SEX_T,AGE_YTHADULT_YGE15,2024Q1,8"""
    assert [r["value"] for r in parse("ILO_UN",text.encode())] == [0]
    dims = dict(freq=["M"],indic_bt=["PRD"],nace_r2=["B-D"],s_adj=["NSA","SCA"],
                unit=["I21","I15"],geo=["EU27","DE"],time=["2024-01","2024-02"])
    doc = dict(id=list(dims),size=list(map(len,dims.values())),value={"0":1,"8":9,"11":0,"15":4},
               dimension={k:{"category":{"index":{code:i for i,code in enumerate(axis)}}}
                          for k,axis in dims.items()})
    rows = parse("EU_IP",json.dumps(doc).encode())
    assert [(r["economy"],r["period"],r["value"]) for r in rows]==[("DEU","2024-02",0)]


def test_domestic_priority():
    from backend.sources.domestic import pboc
    with pytest.raises(ValueError):
        list(pboc("CN_SOC",[["社会融资规模增量统计表"]]))
    with pytest.raises(ValueError):
        list(pboc("CN_MM2",[["货币供应量"],[],["单位：亿元人民币"],[],[],["","","",2024.01]]))


def test_policy_observations():
    from backend.source_sync import parse
    table = b'<h4>2024</h4><table><tr><td>May 1</td><td>25</td><td>0</td><td>4.00-4.25</td></tr></table>'
    assert parse("US_UPPER",table)[0]["value"] == 4.25
    assert parse("US_UPPER",table.replace(b'May 1',b'May 1<a href="#fn2">*</a>'))[0]["period"]=="2024-05"
    assert parse("IN_REPO",b'Policy Repo Rate : 6.00% Website last updated date: Dec 18, 2026')[0]["period"]=="2026-12"
    with pytest.raises(ValueError):
        parse("DE_EURUSD",b'wrong,EUR\n2025-01,1.2')


def test_chart_endpoint_is_not_a_rate_change():
    from backend.source_sync import parse
    content = b'var chartObj2_s = [["2025/05/29 ", 2.50],["2025/06/10", 2.50]]'
    assert [r["period"] for r in parse("KR_RATE",content)] == ["2025-05"]


def test_insee_rejects_partial_pages():
    from backend.source_sync import parse
    with pytest.raises(ValueError,match="截断"):
        parse("FR_CPI",b'{"observations":[],"paging":{"next":"more"}}')


def test_stock_survey_and_ilo_are_distinct_evidence():
    from backend.cycle_dimensions import dimensions
    d = dimensions({"EU_STOCK":{"2025-Q1":-1},"ILO_UN":{"2025-Q1":0}},"2025-Q1")
    assert d["库存"]["phase"] is None
    assert d["就业"]["indicator"] == "ILO_UN"


def test_vintage_invariance():
    from backend.sources.surveys import score
    rows = [dict(period=f"2024-Q{i}",indicator=key,value=v) for i,a,b in
            [(1,4,7),(2,6,5),(3,3,1)] for key,v in [("TANKAN",a),("TANKAN_NEXT",b)]]
    assert score(rows)["hits"] == 2
    assert score(rows[:4])["n"] == 1
    assert score(rows[:2]+rows[4:])["n"] == 0
    cutoff = freeze("as_of",datetime(2024,4,1,15,tzinfo=UTC),[],{})
    base = dict(indicator="TANKAN",series_id="survey",definition="survey",source="BoJ",frequency="Q",
                period="2024-Q1",unit="DI点",economy="JPN",timezone="Asia/Tokyo")
    versions = [dict(base,release_id=d,published_at=d,value=v)
                for d,v in [("2024-04-01",11),("2024-07-01",15)]]
    assert released_index(versions,cutoff,{})["TANKAN","JPN","2024-Q1"]["value"] == 11


def test_survey_basis():
    from backend.sources.surveys import zew
    rows = [["Date","ZEW Indicator of Economic Sentiment Germany, balances"],[date(2024,1,3),-4]]
    assert list(zew(rows)) == [("ZEW_DE","DEU","2024-01",-4)]
    rows[0][1] = "Situation"
    with pytest.raises(ValueError):
        list(zew(rows))


def test_trade_share():
    from backend.sources.trade import shares
    def point(code,value):
        return dict(flow="X",partner=0,chapter=code,value=value,hs="H6",period="2024",economy="CHN",batch="b")
    part = point("27",20)
    assert shares([part,point("TOTAL",100)])[0]["share"] == 20
    for total in [[],[point("TOTAL",0)],[dict(point("TOTAL",100),hs="H5")]]:
        assert shares([part,*total])[0]["share"] is None
    from backend.source_sync import parse
    with pytest.raises(ValueError,match="截断"):
        parse("TRADE_CHN_2024",b'{"count":500,"data":[]}')


def test_sources_scope():
    from backend.platform_api import StandardService
    service = object.__new__(StandardService)
    service.index = {(key,area,t):dict(research_feed=key,indicator=key,economy=area,period=t,value=0)
                     for key,area,t in [("GOLD","WLD","2024-03"),("CLI","CHN","2024-01"),
                                        ("CLI","USA","2024-01"),("CLI","CHN","2025-01")]}
    assert {p["indicator"] for p in service.research("CHN",2024)["points"]} == {"CLI","GOLD"}
    gold = next(p for p in service.research("USA",2024)["points"] if p["indicator"]=="GOLD")
    assert gold is service.index["GOLD","WLD","2024-03"]


def test_global_price():
    from backend.sources.commodities import prices
    table = [[],[],[],[],["","Gold"],["","($/troy oz)"],["2024M01",0],["2024M03",2]]
    assert list(prices(table,{"Gold":("GOLD","($/troy oz)")})) == [
        ("GOLD","WLD","2024-01",0),("GOLD","WLD","2024-03",2)]
    table[5][1]="($/mt)"
    with pytest.raises(ValueError):
        list(prices(table,{"Gold":("GOLD","($/troy oz)")}))
