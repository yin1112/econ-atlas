import json

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.sync import sync
from backend.store import verify


def report(source, m2):
    title = "2025年金融统计数据报告 来源：中国人民银行" if source=="PBOC" else "2025年国民经济和社会发展统计公报 国家统计局 数据来自中国人民银行"
    return (title+f" 年末广义货币（M2）余额{m2}万亿元，同比增长8.5%。狭义货币（M1）余额115.51万亿元，同比增长3.8%。"
            "流通中货币（M0）余额14.13万亿元，同比增长10.2%。年末社会融资规模存量为442.12万亿元，同比增长8.3%。"
            "全年社会融资规模增量累计为35.6万亿元。月末人民币贷款余额271.91万亿元。").encode()


def test_country_priority_and_failure(db):
    from backend.country import ingest
    sync(db)
    url = "/api/v2/series/CN_M2/CHN?start=2025&end=2025"
    ingest(db,"NBS",report("NBS",340.3))
    first = TestClient(create_app(db)).get(url).json()["points"][0]
    assert first["fallback"] and first["source"] == "NBS"
    ingest(db,"PBOC",report("PBOC",340.29))
    with pytest.raises(ValueError):
        ingest(db,"PBOC",b"truncated")
    client = TestClient(create_app(db))
    point = client.get(url).json()["points"][0]
    assert not point["fallback"] and point["value"] == 340.29
    assert client.get("/api/v2/series/CN_TSF_GROWTH/CHN?start=2025").json()["points"][0]["value"] == 8.3
    assert client.get("/api/v2/series/CN_M2/JPN").json()["status"] == "not_applicable"
    assert "CN_M2" not in {s["indicator"] for s in client.get("/api/v2/coverage/KOR/2025").json()["series"]}
    assert client.get("/api/v2/series/BROAD_MONEY_GROWTH/CHN?start=2025").json()["points"][0]["value"] is None
    assert client.get("/api/v2/lineage/CN_M2/CHN/2025").json()["source"] == "PBOC"
    assert verify(db) == 2


def test_country_override_applies_only_to_named_economy(db,tmp_path,monkeypatch):
    from backend.catalog import load_catalog
    from backend.store import supplement
    sync(db)
    csv = tmp_path/"sample.csv"
    csv.write_text("area,period,value\nJPN,2023,2.4\nUSA,2023,3.7\n")
    supplement(db,csv,source="EXAMPLE",code="RATE",indicator="UNEMPLOYMENT",
               definition="UNEMPLOYMENT:1",frequency="A",unit="%",priority=20)
    config = load_catalog()
    config.finance.policies["JPN"].overrides["UNEMPLOYMENT"] = ["EXAMPLE","WDI"]
    config.validate_links()
    monkeypatch.setattr("backend.main.load_catalog",lambda:config)
    client = TestClient(create_app(db))
    for area,source in [("JPN","EXAMPLE"),("USA","WDI")]:
        point = client.get(f"/api/v2/series/UNEMPLOYMENT/{area}?start=2023&end=2023").json()["points"][0]
        assert point["source"]==source and not point["fallback"]


def test_imf_keys_not_positions():
    from backend.country import parse_imf
    dims = [{"id":k,"values":[{"id":v}]} for k,v in [
        ("COUNTRY","KOR"),("INDICATOR","MMRT_RT_PT_A_PT"),("FREQUENCY","A")]]
    time = [{"id":"TIME_PERIOD","values":[{"value":"1999"},{"value":"2025"}]}]
    data = {"data":{"structures":[{"dimensions":{"series":dims,"observation":time}}],
                    "dataSets":[{"series":{"0:0:0":{"observations":{"0":["8"],"1":["-0.5"]}}}}]}}
    assert parse_imf("IMF_IR",json.dumps(data).encode(),{"KOR"}) == [("MMRT_RT_PT_A_PT","KOR","2025",-0.5)]
    dims[2]["values"][0]["id"] = "M"
    with pytest.raises(ValueError):
        parse_imf("IMF_IR",json.dumps(data).encode(),{"KOR"})
