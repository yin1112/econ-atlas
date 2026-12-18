import duckdb
import pytest
from io import BytesIO
from zipfile import ZipFile


def snapshot(db):
    with duckdb.connect(str(db), read_only=True) as conn:
        return conn.sql("select indicator,economy,period,amount,batch from standard.active order by 1,2,3").fetchall()


@pytest.mark.parametrize("case", ["duplicate", "nan", "negative_amount", "missing", "wrong_year", "wrong_series"])
def test_failed_sync_preserves_snapshot(db, rows, case):
    from backend.sync import sync
    sync(db)
    before = snapshot(db)
    assert all(period == "2023" for _, _, period, _, _ in before)
    with duckdb.connect(str(db), read_only=True) as conn:
        assert not conn.sql("show tables").fetchall()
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


@pytest.mark.parametrize("metric,bad", [("SP.POP.TOTL", 0), ("NY.GDP.PCAP.PP.KD", -1),
                                       ("PA.NUS.FCRF", 0), ("FP.CPI.TOTL", -1)])
def test_invalid_population_or_per_capita(db, rows, metric, bad):
    from backend.sync import sync
    next(r for r in rows if r["indicator"]["id"] == metric)["value"] = bad
    with pytest.raises(ValueError):
        sync(db)
    assert not db.exists()


def test_labour_bounds(rows):
    from backend.catalog import load_catalog
    from backend.sync import observations
    catalog = load_catalog()
    for metric in ["SL.UEM.TOTL.ZS", "SL.TLF.CACT.ZS", "SL.EMP.TOTL.SP.ZS"]:
        row = next(r for r in rows if r["indicator"]["id"] == metric)
        for value in [-0.01, 100.01]:
            row["value"] = value
            with pytest.raises(ValueError, match="无效观测值"):
                observations(catalog, rows)
        row["value"] = 100
        observations(catalog, rows)


def test_money_and_credit_ratios(rows):
    from backend.catalog import load_catalog
    from backend.sync import observations
    catalog = load_catalog()
    for code in ["FR.INR.RINR", "FM.LBL.BMNY.ZG"]:
        next(r for r in rows if r["indicator"]["id"] == code)["value"] = -2
    observations(catalog, rows)
    for code in ["FM.LBL.BMNY.GD.ZS", "FS.AST.PRVT.GD.ZS", "FD.AST.PRVT.GD.ZS"]:
        row = next(r for r in rows if r["indicator"]["id"] == code)
        row["value"] = -1
        with pytest.raises(ValueError, match="无效观测值"):
            observations(catalog, rows)
        row["value"] = 150
    observations(catalog, rows)


def test_wdi_archive_filters_regions_and_preserves_missing():
    from backend import sync
    data = BytesIO()
    with ZipFile(data, "w") as z:
        z.writestr("API_SP.POP.TOTL_DS2_en_csv_v2_1.csv",
                   '\ufeff"Data Source","World Development Indicators",\n\n'
                   'Country Name,Country Code,Indicator Name,Indicator Code,1999,2000,2001,\n'
                   'China,CHN,"Population, total",SP.POP.TOTL,50,60,,\n'
                   'Other,OTH,"Population, total",SP.POP.TOTL,1,2,3,\n')
    rows = sync.parse_archive(data.getvalue(), "SP.POP.TOTL", {"CHN"})
    assert [(r["date"], r["value"]) for r in rows] == [(2000, 60), (2001, None)]
    with pytest.raises(ValueError):
        sync.parse_archive(data.getvalue(), "NY.GDP.PCAP.CD", {"CHN"})


def test_timeout_uses_complete_json_only(monkeypatch):
    import httpx
    from backend.sync import download, load_catalog
    catalog = load_catalog()
    catalog.indicators = [catalog.indicators[4]]
    meta = {"pages": 1, "total": 1}
    def get(self, url, params):
        if "downloadformat" in params:
            raise httpx.ReadTimeout("CSV timeout")
        record = dict(countryiso3code="CHN", indicator={"id": "NY.GDP.PCAP.KD"}, date="2023", value=987)
        return httpx.Response(200, json=[meta, [record]], request=httpx.Request("GET", url))
    monkeypatch.setattr(httpx.Client, "get", get)
    assert download(catalog)[0]["value"] == 987
    meta["pages"] = 2
    with pytest.raises(ValueError):
        download(catalog)
