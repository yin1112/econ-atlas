from fastapi.testclient import TestClient
from backend.main import create_app
from backend.sync import sync


def test_rank():
    from backend.profile import history_stats
    assert history_stats([1,2,2,3,2]) == {"mean": 2, "rank": 50, "count": 5}
    assert history_stats([1,2,2,3])["rank"] is None
    assert history_stats([1,2,2,3,2,None])["rank"] is None


def test_profile(db):
    sync(db)
    api = TestClient(create_app(db))
    url = "/api/v2/profile/CHN/2023"
    p = api.get(url).json()
    assert len(p["groups"]) == 12
    assert len({m["id"] for group in p["groups"] for m in group["items"]}) == 24
    assert p["covered"] == sum(m["value"] is not None for g in p["groups"] for m in g["items"])
    assert p["groups"][0]["items"][0]["inputs"][0]["batch"]
    assert len(p["insights"]) == 5
    assert p["insights"][2]["items"][0]["value"] == -1.25
    latest = api.get(url.replace("2023","2024")+"?policy=latest").json()
    assert latest["groups"][0]["items"][0]["period"] == "2023"
    assert latest["insights"][0]["items"][0]["value"] is None
    assert api.get(url.replace("2023","2024")).json()["covered"] == 0
    assert api.get(url+"?window=4").status_code == 422
    assert api.get(url.replace("CHN","WLD")).status_code == 404


def test_comparable_periods():
    from backend.profile import yoy, trade
    assert yoy({"2023-Q4":100,"2024-Q3":120,"2024-Q4":95},"2024-Q4") == -5
    assert yoy({"2024-Q3":120,"2024-Q4":95},"2024-Q4") is None
    assert trade(80,70) == (150,10)
    assert trade(70,80) == (150,-10)
    assert trade(None,80) == (None,None)


def test_quarterly_units():
    from backend.profile_sync import parse
    header = b"FREQ,REF_AREA,VALUE,UNIT_MEASURE,UNIT_MULT,TIME_PERIOD,OBS_VALUE,OBS_STATUS\n"
    rows = header + b"Q,CN,R,628,0,2024-Q4,95,A\nQ,CN,R,771,0,2024-Q4,-5,A\n"
    assert parse("WS_SPP",rows,{"CN"}) == [("CN","2024-Q4",95)]
    assert not parse("WS_SPP",rows.replace(b",R,",b",N,"),{"CN"})


def test_fiscal_snapshot(db,monkeypatch):
    from datetime import date
    from backend.profile_sync import refresh
    from backend.store import verify
    import pytest
    sync(db)
    def fetch(code):
        return ('{"values":{"%s":{"CHN":{"2022":50,"2023":48,"%s":100}}}}' % (code,date.today().year)).encode()
    refresh(db,"FISCAL",fetch)
    with pytest.raises(ValueError):
        refresh(db,"FISCAL",lambda c:b'{}')
    class Later(date):
        @classmethod
        def today(cls):
            return date(date.today().year+1,1,1)
    monkeypatch.setattr("backend.profile_sync.date",Later)
    assert verify(db) == 2
    api = TestClient(create_app(db))
    data = api.get("/api/v2/profile/CHN/2023").json()
    debt = data["groups"][8]["items"][1]
    assert debt["change"] == -2 and "未知" in debt["note"]
    assert debt["last"] == "2023"
    assert api.get("/api/v2/lineage/GOV_DEBT/CHN/2023").json()["raw_value"] == 48
    assert "FISCAL" in data["failed_feeds"]


def test_annual_common_and_income(db):
    from backend.profile_sync import refresh
    sync(db)
    refresh(db,"BEA",lambda c:f"observation_date,{c}\n2022-01-01,100\n2023-01-01,105\n".encode())
    api = TestClient(create_app(db))
    url = "/api/v2/profile/USA/2023"
    income = api.get(url).json()["groups"][5]["items"][0]
    assert income["value"] == 5 and len(income["inputs"]) == 2
    assert api.get(url+"?policy=common").json()["groups"][5]["items"][0]["value"] is None
    assert api.get(url.replace("USA","CHN")).json()["groups"][5]["items"][0]["status"] == "not_connected"


def test_employment_evidence_does_not_conflate_denominators(db, rows):
    for code,old,new in [("SL.UEM.TOTL.ZS",1000/70,500/65),
                         ("SL.TLF.CACT.ZS",70,65),("SL.EMP.TOTL.SP.ZS",60,60)]:
        example = next(r for r in rows if r["countryiso3code"]=="CHN" and r["indicator"]["id"]==code)
        example["value"] = new
        rows.append(dict(example,date="2022",value=old))
    sync(db)
    p = TestClient(create_app(db)).get("/api/v2/profile/CHN/2023").json()
    labour = p["groups"][3]
    assert labour["items"][1]["change"] < 0
    assert labour["extra"][-1]["change"] == 0
    assert labour["finding"] == "失业率下降，但就业人口比率未提高。"
