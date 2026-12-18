"""Independent BIS snapshot: python -m backend.bis."""
import csv
import io
import math
import re
from datetime import date
from pathlib import Path

import duckdb
import httpx

from .catalog import DB, BisSeries, load_catalog
from .store import archive, initialized, save

BIS_DB = DB.with_name("bis.duckdb")
QUARTERLY = {"TC_BORROWERS": "P", "TC_LENDERS": "A", "VALUATION": "M",
             "UNIT_TYPE": "770", "TC_ADJUST": "A", "COLLECTION": "E", "UNIT_MEASURE": "367"}


def download(spec: BisSeries) -> bytes:
    return httpx.get(spec.source, follow_redirects=True, timeout=45).raise_for_status().content


def parse(spec: BisSeries, payload: bytes, areas: set[str]) -> dict:
    quarterly = spec.frequency == "Q"
    area_field = "BORROWERS_CTY" if quarterly else "REF_AREA"
    pattern = r"\d{4}-Q[1-4]" if quarterly else r"\d{4}-(0[1-9]|1[0-2])"
    dimensions = QUARTERLY if quarterly else {"UNIT_MEASURE": "368"}
    expected = {**dimensions, "UNIT_MULT": "0", "FREQ": spec.frequency, "OBS_CONF": "F"}
    values = {}
    seen = set()
    for row in csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline="")):
        area = row[area_field]
        if area not in areas:
            continue
        period = row["TIME_PERIOD"]
        key = (spec.flow, area, period)
        if any(row.get(k) != v for k, v in expected.items()):
            raise ValueError(f"BIS 统计口径不符: {key}")
        if (not re.fullmatch(pattern, period) or not 2000 <= int(period[:4]) <= date.today().year
                or key in seen):
            raise ValueError(f"BIS 时期无效或重复: {key}")
        seen.add(key)
        if row["OBS_STATUS"] == "M" and row["OBS_VALUE"] == "":
            continue
        value = float(row["OBS_VALUE"])
        if row["OBS_STATUS"] != "A" or not math.isfinite(value) or (quarterly and value < 0):
            raise ValueError(f"BIS 观测无效: {key}")
        values[key] = value
    missing = areas - {area for _, area, _ in values}
    if missing:
        raise ValueError(f"{spec.flow} 缺少有效序列: {missing}")
    return values


def sync_bis(db: Path = BIS_DB, fetch=download) -> None:
    marker = db.with_suffix(".sync-failed")
    db.parent.mkdir(parents=True, exist_ok=True)
    try:
        config = load_catalog()
        catalog = config.bis
        if not catalog:
            raise ValueError("未配置 BIS 目录")
        points = {}
        hashes = {}
        for spec in catalog.series:
            content = fetch(spec)
            hashes[spec.flow] = archive(db, content)
            points.update(parse(spec, content, {spec.area(c) for c in catalog.areas.values()}))
        with duckdb.connect(str(db)) as conn:
            conn.begin()
            if initialized(conn):
                old = conn.sql("select distinct code,area,period from standard.active where source='BIS'").fetchall()
                lost = set(old) - points.keys()
                if lost:
                    raise ValueError(f"BIS 已有观测丢失 {len(lost)} 项，例如 {min(lost)}")
            save(conn, "BIS", config, catalog,
                 {s.flow:(hashes[s.flow],s.source) for s in catalog.series},"download",
                 [dict(code=flow,area=area,period=period,amount=value)
                  for (flow,area,period),value in points.items()])
            conn.commit()
    except Exception:
        marker.touch()
        raise
    marker.unlink(missing_ok=True)
    print(f"BIS：{len(points)} 个有效观测，写入 {db}")


if __name__ == "__main__":
    sync_bis()
