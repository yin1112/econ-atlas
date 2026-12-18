"""Run offline relative to the API: python -m backend.sync."""
import csv
from datetime import date
from io import BytesIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import duckdb
import httpx

from .catalog import DB, Catalog, load_catalog
from .store import archive, initialized, save

START = 2000


def parse_archive(content: bytes, indicator: str, codes: set[str]) -> list[dict]:
    """Read only the WDI data file, skipping the metadata CSVs and preamble."""
    rows = []
    with ZipFile(BytesIO(content)) as archive:
        files = [n for n in archive.namelist() if n.startswith("API_") and n.endswith(".csv")]
        if len(files) != 1:
            raise ValueError(f"{indicator} 数据文件不唯一")
        with TextIOWrapper(archive.open(files[0]), encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            header = []
            version = None
            for line in reader:
                if line[:1] == ["Last Updated Date"]:
                    version = line[1] or None
                if line[:2] == ["Country Name", "Country Code"]:
                    header = line
                    break
            if header[2:4] != ["Indicator Name", "Indicator Code"]:
                raise ValueError(f"{indicator} 表头无效")
            years = [(j, int(y)) for j, y in enumerate(header[4:], 4) if y and int(y) >= START]
            for row in reader:
                if not row or row[1] not in codes:
                    continue
                if row[3] != indicator or not years or len(row) <= years[-1][0]:
                    raise ValueError(f"{indicator} 指标错误或记录截断")
                for j, year in years:
                    rows.append({"countryiso3code": row[1], "date": year,
                                 "indicator": {"id": indicator}, "upstream_date": version,
                                 "value": float(row[j]) if row[j] else None})
    return rows


class Download(list):
    def __init__(self):
        super().__init__()
        self.files = {}


def download(catalog: Catalog) -> list[dict]:
    rows = Download()
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        for metric in catalog.indicators:
            codes = {r.code for r in catalog.regions if metric.applies(r)}
            url = f"https://api.worldbank.org/v2/en/indicator/{metric.source_code}"
            try:
                response = client.get(url, params={"downloadformat": "csv"})
            except httpx.TimeoutException:
                # Same WDI indicator, alternate transport only for a timeout.
                url = f"https://api.worldbank.org/v2/country/all/indicator/{metric.source_code}"
                response = client.get(url, params={"format": "json", "per_page": 20000})
                meta, records = response.raise_for_status().json()
                if meta["pages"] != 1 or len(records) != meta["total"]:
                    raise ValueError(f"{metric.indicator} JSON 响应不完整")
                metric.upstream_date = meta.get("lastupdated")
                for record in records:
                    if record["indicator"]["id"] != metric.indicator:
                        raise ValueError("指标与请求不符")
                    if record["countryiso3code"] in codes and int(record["date"]) >= START:
                        rows.append(record)
            else:
                batch = parse_archive(response.raise_for_status().content, metric.indicator, codes)
                if batch:
                    metric.upstream_date = batch[0]["upstream_date"]
                rows.extend(batch)
            rows.files[metric.indicator] = (response.content, str(response.url))
    return rows


def observations(catalog: Catalog, rows: list[dict]) -> list[tuple]:
    years = range(START, date.today().year + 1)
    expected = {(i.indicator, r.code): i for i in catalog.indicators
                for r in catalog.regions if i.applies(r)}
    values = {}
    populated = set()
    for row in rows:
        code, year, value = row["countryiso3code"], int(row["date"]), row["value"]
        series = (row["indicator"]["id"], code)
        key = (*series, year)
        if series not in expected or year not in years or key in values:
            raise ValueError(f"无效或重复观测: {key}")
        if value is not None:
            if not expected[series].valid_value(value):
                raise ValueError(f"无效观测值: {key}")
            populated.add(series)
        values[key] = value
    received = {(indicator, code) for indicator, code, _ in values}
    missing = {pair for pair in expected.keys() - populated
               if pair not in received or pair[1] not in expected[pair].allow_empty}
    if missing:
        raise ValueError(f"缺少有效数据: {missing}")
    return [(*pair, year, values.get((*pair, year))) for pair in expected for year in years]


def sync(db: Path = DB) -> None:
    # Keep the last attempt separate from the last successful snapshot.
    marker = db.with_suffix(".sync-failed")
    db.parent.mkdir(parents=True, exist_ok=True)
    try:
        refresh(db)
    except Exception:
        marker.touch()
        raise
    marker.unlink(missing_ok=True)


def refresh(db: Path) -> None:
    catalog = load_catalog()
    rows = download(catalog)
    points = observations(catalog, rows)
    files = {code:(archive(db,content),url) for code,(content,url) in getattr(rows,"files",{}).items()}
    populated = {(i, r) for i, r, _, value in points if value is not None}
    empty = {(m.indicator, code) for m in catalog.indicators for code in m.allow_empty} - populated
    with duckdb.connect(str(db)) as conn:
        conn.begin()
        if empty and initialized(conn):
            previous = conn.sql("select distinct code, economy from standard.active where source='WDI' and amount is not null").fetchall()
            lost = empty.intersection(previous)
            if lost:
                raise ValueError(f"已覆盖序列丢失: {lost}")
        save(conn, "WDI", catalog, catalog, files, "download" if files else "records",
             [dict(code=r["indicator"]["id"],area=r["countryiso3code"],period=str(r["date"]),amount=r["value"])
              for r in rows])
        conn.commit()
    print(f"{len(catalog.indicators)} 项指标，{len(points)} 个年度位置，写入 {db}")


if __name__ == "__main__":
    sync()
