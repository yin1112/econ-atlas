"""Immutable release evidence. Never infer a publication date from a download."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
import hashlib
import json
import math
import re
from zoneinfo import ZoneInfo

import duckdb
from pydantic import BaseModel

from .store import archive, resolve


class ReleaseMetric(BaseModel):
    title: str
    frequency: str
    unit: str
    economy_only: bool = True


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


@dataclass(frozen=True)
class Snapshot:
    mode: str
    as_of: datetime | None
    snapshot_id: str


def freeze(mode, as_of, batches, policy):
    if mode not in ("latest","as_of") or (mode=="as_of") != (as_of is not None):
        raise ValueError("历史查询须同时指定 mode=as_of 与 as_of")
    if as_of is not None:
        if as_of.utcoffset() is None:
            raise ValueError("截止时点需要时区")
        as_of = as_of.astimezone(UTC)
    return Snapshot(mode,as_of,digest([mode,as_of,batches,policy]))


@lru_cache(maxsize=4096)
def publication(value, zone=None):
    if not value:
        return None
    if len(value)==10:
        if not zone:
            return None
        day = date.fromisoformat(value)+timedelta(days=1)
        return datetime.combine(day,datetime.min.time(),ZoneInfo(zone)).astimezone(UTC)
    stamp = datetime.fromisoformat(value)
    return stamp.astimezone(UTC) if stamp.tzinfo else None


def save_releases(db, rows, content, url):
    if not rows:
        raise ValueError("空发布")
    sha = archive(db,content)
    with duckdb.connect(str(db.with_name("cycle.duckdb"))) as conn:
        conn.begin()
        conn.execute("""
        create schema if not exists raw;
        create schema if not exists standard;
        create table if not exists raw.files(batch varchar primary key, url varchar, synced_at timestamptz);
        create table if not exists standard.series(series_id varchar primary key, basis json);
        create table if not exists raw.releases(
            series_id varchar, source varchar, period varchar, release_id varchar,
            batch varchar, payload json, primary key(series_id,source,period,release_id));
        create or replace view standard.vintages as
            select * from raw.releases join raw.files using(batch) join standard.series using(series_id)
        """)
        conn.execute("insert into raw.files values (?,?,now()) on conflict do nothing",[sha,url])
        periods = defaultdict(set)
        series = {}
        pending = {}
        for row in rows:
            basis = {k:row[k] for k in ("indicator","economy","frequency","unit","basis")}
            sid = digest(basis)
            if row.get("full_series"):
                periods[sid,row["source"]].add(row["period"])
            if (not re.fullmatch({"M":r"\d{4}-(0[1-9]|1[0-2])","Q":r"\d{4}-Q[1-4]","A":r"\d{4}"}[row["frequency"]],row["period"])
                    or (row["value"] is not None and not math.isfinite(row["value"]))):
                raise ValueError("发布时期或值无效")
            publication(row.get("published_at"),row.get("timezone"))
            series[sid] = json.dumps(basis)
            key = (sid,row["source"],row["period"],row["release_id"])
            if key in pending and pending[key]!=row:
                raise ValueError("批内发布键冲突")
            pending[key] = row
        conn.executemany("insert into standard.series values (?,?) on conflict do nothing",list(series.items()))
        conn.execute("""create temp table incoming as select unnest(?) as series_id,unnest(?) as source,
                     unnest(?) as period,unnest(?) as release_id,? as batch,unnest(?)::json as payload""",
                     [*map(list,zip(*pending)),sha,[json.dumps(r,sort_keys=True) for r in pending.values()]])
        feed = rows[0].get("research_feed")
        if feed and feed!="IN_REPO" and conn.execute("""
            select 1 from raw.releases a anti join incoming b using(series_id,source,period)
            where a.payload->>'research_feed' = ? limit 1""",[feed]).fetchone():
            raise ValueError("已覆盖序列或时期丢失")
        conflicts = conn.sql("""select a.payload,b.payload from incoming a join raw.releases b
                              using(series_id,source,period,release_id) where a.payload<>b.payload""").fetchall()
        if any(json.loads(a)!=json.loads(b) for a,b in conflicts):
            raise ValueError("同一发布版本内容冲突")
        conn.execute("insert into raw.releases select * from incoming on conflict do nothing")
        for (sid,source),seen in periods.items():
            prior = conn.execute("select distinct period from raw.releases where series_id=? and source=?",[sid,source]).fetchall()
            if {p for p, in prior}-seen:
                raise ValueError("已覆盖时期丢失")
        conn.commit()


def load_releases(db):
    path = db.with_name("cycle.duckdb")
    if not path.exists():
        return []
    with duckdb.connect(str(path),read_only=True) as conn:
        rows = conn.sql("select payload,series_id,batch,synced_at,url from standard.vintages").fetchall()
    return [dict(json.loads(raw),series_id=sid,batch=b,sha256=b,synced_at=t,url=url,
                 definition=sid,kind="standard",origin="release") for raw,sid,b,t,url in rows]


def select_versions(rows,snapshot):
    groups = defaultdict(list)
    archive_dates = {}
    for r in rows:
        if r["source"]=="ALFRED":
            stamp = publication(r["published_at"],r["timezone"])
            if stamp and (snapshot.as_of is None or stamp<=snapshot.as_of):
                sid = r["series_id"]
                archive_dates[sid] = max(stamp,archive_dates.get(sid,stamp))
    for row in rows:
        groups[row["series_id"],row["source"],row["period"]].append(row)
    result = []
    for versions in groups.values():
        visible = []
        unknown = False
        for row in versions:
            stamp = publication(row.get("published_at"),row.get("timezone"))
            unknown |= stamp is None
            if snapshot.as_of and (stamp is None or stamp>snapshot.as_of):
                continue
            if row["source"]=="ALFRED" and stamp!=archive_dates.get(row["series_id"]):
                continue
            visible.append((stamp or row["synced_at"],row.get("sequence",0),row["release_id"],row))
        if not visible:
            result.append({**{k:versions[0][k] for k in ("indicator","economy","frequency","period","source","unit","definition")},
                           "value":None,"reason":"unknown_vintage" if unknown else "not_released"})
            continue
        selected = max(visible,key=lambda v:v[:3])[3]
        if selected.get("withdrawn"):
            selected = dict(selected,value=None,reason="withdrawn")
        result.append(selected)
    return result


def released_index(rows,snapshot,policies):
    grouped = defaultdict(list)
    for row in select_versions(rows,snapshot):
        ind,area = row["indicator"],row["economy"]
        order = policies.get(area,{}).get(ind,[])
        if order and row["source"] not in order:
            continue
        priority = order.index(row["source"]) if order else row.get("priority",10)
        grouped[ind,area,row["period"]].append(dict(row,priority=priority))
    result = {}
    for key,options in grouped.items():
        point = resolve(options)
        if point["value"] is not None and policies.get(key[1],{}).get(key[0]):
            point["fallback"] = point["priority"]>0
        result[key] = point
    return result
