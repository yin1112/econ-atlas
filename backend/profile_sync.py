"""Independent, replayable profile feeds in the annual store."""
import csv
from datetime import date
import io
import json
from math import isfinite
import re

import duckdb
import httpx

from .catalog import DB, load_catalog
from .store import archive, initialized, save
from .sync import parse_archive
from pydantic import BaseModel


class Snapshot(BaseModel):
    cutoff: int
    feed: str


def parse(code, payload, areas, cutoff=None):
    if payload.startswith(b"PK"):
        return [(p["countryiso3code"], str(p["date"]), p["value"])
                for p in parse_archive(payload, code, areas) if p["value"] is not None]
    if code in {"GGXCNL_NGDP", "GGXWDG_NGDP"}:
        values = json.loads(payload).get("values", {}).get(code)
        if not values:
            raise ValueError("IMF 一般政府序列缺失")
        return [(a, t, float(v)) for a in areas for t, v in values.get(a, {}).items()
                if 2000 <= int(t) < (cutoff or date.today().year) and v is not None]
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
    if code == "A067RX1A020NBEA":
        return [("USA", r["observation_date"][:4], float(r[code])) for r in reader
                if r["observation_date"] >= "2000" and r[code] not in ("", ".")]
    area, dimension, sector, unit = {
        "WS_DSR": ("BORROWERS_CTY", "DSR_BORROWERS", "P", "367"),
        "WS_SPP": ("REF_AREA", "VALUE", "R", "628"),
    }[code]
    return [(r[area], r["TIME_PERIOD"], float(r["OBS_VALUE"])) for r in reader
            if r[area] in areas and r[dimension] == sector and r["UNIT_MEASURE"] == unit
            and r["FREQ"] == "Q" and r["UNIT_MULT"] == "0" and r["OBS_STATUS"] == "A"]


def refresh(db, feed, fetch=None):
    config = load_catalog()
    if feed not in {m.feed for m in config.profile.values()}:
        raise ValueError("未知画像来源")
    marker = db.with_suffix(f".{feed}.sync-failed")
    try:
        count = _refresh(db, feed, fetch, config)
    except Exception:
        marker.touch()
        raise
    marker.unlink(missing_ok=True)
    return count


def _refresh(db, feed, fetch, config):
    snapshot = Snapshot(cutoff=date.today().year,feed=feed)
    files, records, mapping = {}, [], []
    for key, metric in config.profile.items():
        if metric.feed != feed:
            continue
        code = metric.code
        if fetch:
            body = fetch(code)
        else:
            body = httpx.get(metric.source, timeout=60, follow_redirects=True).raise_for_status().content
        areas = {r.code:r.code for r in config.regions}
        if metric.frequency == "Q":
            areas = config.bis.areas
        elif feed in ("FISCAL", "BEA"):
            areas = {e:e for e in config.bis.areas if feed != "BEA" or e == "USA"}
        rows = parse(code, body, set(areas.values()),snapshot.cutoff)
        if not rows:
            raise ValueError(f"{code} 无有效行")
        pattern = r"\d{4}" if metric.frequency == "A" else r"\d{4}-Q[1-4]"
        for a,t,v in rows:
            if (not re.fullmatch(pattern,t) or not 2000 <= int(t[:4]) <= date.today().year
                    or not isfinite(v) or (key in {"NPL","AGE65"} and not 0 <= v <= 100)
                    or (key in {"RESERVES","DSR","DISPOSABLE","HOUSE_INDEX"} and v < 0)):
                raise ValueError(f"{code} 无效观测 {a}/{t}")
            records.append(dict(code=code, area=a, period=t, amount=v))
        files[code] = archive(db, body), metric.source
        mapping.extend((code,a,e,metric.frequency,metric.unit,key) for e,a in areas.items())
    if not files or not db.exists():
        raise ValueError("请核对来源并先同步年度库")
    with duckdb.connect(str(db)) as conn:
        conn.begin()
        if not initialized(conn):
            raise ValueError("缺少统一观测")
        old = conn.execute("select code,area,period from standard.active where source=?", [feed]).fetchall()
        if set(old) - {(r["code"],r["area"],r["period"]) for r in records}:
            raise ValueError("旧观测丢失，拒绝替换")
        save(conn, feed, config, snapshot, files, "profile", records, mapping)
        conn.commit()
    return len(records)


if __name__ == "__main__":
    failures = []
    for feed in dict.fromkeys(m.feed for m in load_catalog().profile.values()):
        try:
            print(feed, refresh(DB, feed))
        except Exception as exc:
            failures.append(feed)
            print(feed, exc)
    if failures:
        raise SystemExit(f"未更新：{failures}")
