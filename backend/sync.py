"""Run offline relative to the API: python -m backend.sync."""
from datetime import date
from math import isfinite
from pathlib import Path

import duckdb
import httpx

from .catalog import DB, Catalog, load_catalog

START = 2000


def download(catalog: Catalog) -> list[dict]:
    rows = []
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for metric in catalog.indicators:
            for region in catalog.regions:
                url = f"https://api.worldbank.org/v2/country/{region.code}/indicator/{metric.indicator}"
                response = client.get(url, params={"format": "json", "per_page": 100})
                meta, records = response.raise_for_status().json()
                if meta["pages"] != 1 or len(records) != meta["total"]:
                    raise ValueError("响应不完整")
                for record in records:
                    if (record["countryiso3code"] != region.code
                            or record["indicator"]["id"] != metric.indicator):
                        raise ValueError("地区或指标与请求不符")
                    if int(record["date"]) >= START:
                        rows.append(record)
    return rows


def observations(catalog: Catalog, rows: list[dict]) -> list[tuple]:
    years = range(START, date.today().year + 1)
    expected = {(i.indicator, r.code): i for i in catalog.indicators for r in catalog.regions}
    values = {}
    populated = set()
    for row in rows:
        code, year, value = row["countryiso3code"], int(row["date"]), row["value"]
        series = (row["indicator"]["id"], code)
        key = (*series, year)
        if series not in expected or year not in years or key in values:
            raise ValueError(f"无效或重复观测: {key}")
        if value is not None:
            if (type(value) not in (float, int) or not isfinite(value)
                    or (expected[series].unit == "USD" and value < 0)):
                raise ValueError(f"无效 GDP: {key}")
            populated.add(series)
        values[key] = value
    missing = expected.keys() - populated
    if missing:
        raise ValueError(f"缺少有效数据: {missing}")
    return [(*pair, year, values.get((*pair, year))) for pair in expected for year in years]


def sync(db: Path = DB) -> None:
    catalog = load_catalog()
    points = observations(catalog, download(catalog))
    db.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db)) as conn:
        conn.begin()
        conn.execute("create or replace table regions(code varchar primary key, name varchar, parent varchar, note varchar)")
        conn.executemany("insert into regions values (?,?,?,?)",
                         [(r.code, r.name, r.parent, r.note) for r in catalog.regions])
        conn.execute("create or replace table indicator as select ? as catalog_json",
                     [catalog.model_dump_json()])
        conn.execute("""create or replace table observations(
            indicator varchar, region varchar, year int, amount double,
            primary key(indicator,region,year))""")
        conn.executemany("insert into observations values (?,?,?,?)", points)
        conn.execute("create or replace table refresh as select current_timestamp as synced_at")
        conn.commit()
    print(f"{len(catalog.indicators)} 项指标，{len(points)} 个年度位置，写入 {db}")


if __name__ == "__main__":
    sync()
