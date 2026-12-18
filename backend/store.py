"""Append-only batches. Both source adapters use the same transactional schema."""
import csv
import hashlib
import io
import json
import re
from datetime import date
from pathlib import Path
from uuid import uuid4

import duckdb

from .catalog import DB, BisCatalog, load_catalog


def archive(db: Path, payload: bytes) -> str:
    digest = hashlib.sha256(payload).hexdigest()
    path = db.parent / "raw" / digest
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        temp = path.with_suffix(f".{uuid4()}")
        temp.write_bytes(payload)
        temp.replace(path)
    elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("原件指纹不匹配")
    return digest


def verify(db: Path) -> int:
    """Replay archived source files against the immutable source-keyed rows."""
    from .bis import parse
    from .sync import parse_archive
    with duckdb.connect(str(db),read_only=True) as conn:
        files = conn.sql("""select batch,source,metadata_json,code,sha256,origin
                            from raw.files join raw.batches using(batch)""").fetchall()
        for batch,source,meta,code,digest,origin in files:
            content = (db.parent/"raw"/digest).read_bytes()
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError(f"原件损坏: {digest}")
            rows = conn.execute("""select area,period,raw_value from raw.observations
                                  where batch=? and code=?""",[batch,code]).fetchall()
            areas = {r[0] for r in rows}
            if origin == "profile":
                from .profile_sync import parse as parse_profile
                replay = parse_profile(code,content,areas,json.loads(meta)["cutoff"])
            elif origin == "country":
                from .country import parse
                replay = [(a,t,v) for k,a,t,v in parse(source,content,areas) if k==code]
            elif source == "BIS":
                series = next(s for s in BisCatalog.model_validate_json(meta).series if s.flow==code)
                replay = [(a,t,v) for (_,a,t),v in parse(series,content,areas).items()]
            elif source == "WDI":
                if content.startswith(b"PK"):
                    data = parse_archive(content,code,areas)
                else:
                    data = json.loads(content)[1]
                replay = [(p["countryiso3code"],str(p["date"]),p["value"]) for p in data
                          if p["countryiso3code"] in areas and int(p["date"])>=2000]
            else:
                replay = [(r["area"],r["period"],float(r["value"]))
                          for r in csv.DictReader(io.StringIO(content.decode("utf-8-sig")))]
            if sorted(rows) != sorted(replay):
                raise ValueError(f"原始记录与原件不符: {batch}/{code}")
        return len({(b,digest) for b,_,_,_,digest,_ in files})


def resolve(candidates):
    keys = ("indicator", "definition", "unit", "economy", "frequency", "period")
    if len({tuple(c[k] for k in keys) for c in candidates}) != 1:
        raise ValueError("来源口径或时期不一致")
    ordered = sorted(candidates, key=lambda c: (c["priority"], c["source"]))
    chosen = next((c for c in ordered if c["value"] is not None), ordered[0])
    return {**chosen, "fallback": chosen is not ordered[0]}


def initialized(conn):
    return bool(conn.sql("select 1 from information_schema.tables where table_schema='raw' and table_name='batches'").fetchone())


def save(conn, source, config, metadata, files, origin, records, mappings=None):
    """Inside caller's transaction. Raw keys stay in the publisher's namespace."""
    batch = uuid4().hex
    conn.execute("""
        create schema if not exists raw;
        create schema if not exists standard;
        create table if not exists raw.batches(
            batch varchar primary key, source varchar, synced_at timestamptz,
            origin varchar, metadata_json varchar, priority int);
        create table if not exists raw.observations(
            batch varchar, code varchar, area varchar, period varchar, raw_value double,
            primary key(batch,code,area,period));
        create table if not exists raw.files(
            batch varchar, code varchar, sha256 varchar, url varchar, primary key(batch,code));
        create table if not exists standard.mapping(
            batch varchar, code varchar, area varchar, indicator varchar, economy varchar,
            frequency varchar, unit varchar, definition varchar, transformation varchar,
            primary key(batch,indicator,economy));
        create or replace view standard.observations as
            select b.*, m.* exclude(batch), r.period, r.raw_value as amount, f.sha256, f.url
            from raw.observations r join standard.mapping m using(batch,code,area)
            join raw.batches b using(batch) left join raw.files f using(batch,code);
        create or replace view standard.active as
            select * from standard.observations where batch in (
                select batch from raw.batches
                qualify row_number() over(partition by source order by rowid desc)=1)
    """)
    conn.execute("insert into raw.batches values (?,?,current_timestamp,?,?,?)",
                 [batch,source,origin,metadata.model_dump_json(),config.priorities[source]])
    if files:
        conn.executemany("insert into raw.files values (?,?,?,?)",
                         [(batch,k,digest,url) for k,(digest,url) in files.items()])
    conn.execute("""insert into raw.observations
        select ?, x.code,x.area,x.period,x.amount from (
            select unnest(?::struct(code varchar,area varchar,period varchar,amount double)[]) x)""",
                 [batch, records])
    mapping = []
    if mappings is not None:
        mapping = mappings
    elif source == "BIS":
        for s in metadata.series:
            for economy, area in metadata.areas.items():
                mapping.append((s.flow,s.area(area),economy,s.frequency,"%",config.standard[s.flow]))
    else:
        for i in metadata.indicators:
            mapping.extend((i.indicator,r.code,r.code,"A",i.unit,config.standard[i.indicator])
                           for r in metadata.regions if i.applies(r))
    conn.executemany("insert into standard.mapping values (?,?,?,?,?,?,?,?,?)", [
        (batch,code,area,indicator,economy,freq,unit,indicator+":1","identity:1")
        for code,area,economy,freq,unit,indicator in mapping])
    if conn.execute("""select count(*) from raw.observations r where batch=? and not exists
            (select 1 from standard.mapping m where (m.batch,m.code,m.area)=(r.batch,r.code,r.area))""",
                    [batch]).fetchone()[0]:
        raise ValueError("存在未映射观测")


def supplement(db, path, *, source, code, indicator, definition, frequency, unit, priority):
    """Import one explicitly certified equivalent annual series per feed ID."""
    config = load_catalog()
    metric = next((m for m in config.indicators if config.standard[m.indicator] == indicator),None)
    if (not metric or definition != indicator+":1" or frequency != "A" or unit != metric.unit
            or not re.fullmatch("[A-Z][A-Z0-9_]{1,39}",source) or source in config.priorities
            or not code or priority <= config.priorities["WDI"]):
        raise ValueError("仅接受已核实的等价年度补充来源")
    areas = {r.code for r in config.regions if metric.applies(r)}
    payload = path.read_bytes()
    batch = uuid4().hex
    rows = []
    for row in csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))):
        area, period, v = row["area"],row["period"],float(row["value"])
        if (area not in areas or not re.fullmatch(r"\d{4}",period) or not 2000 <= int(period) <= date.today().year
                or not metric.valid_value(v)):
            raise ValueError("补充来源记录无效")
        rows.append((batch,code,area,period,v))
    if not rows or not db.exists():
        raise ValueError("缺少记录或主库")
    with duckdb.connect(str(db)) as conn:
        conn.begin()
        if not initialized(conn) or not conn.execute(
            """select 1 from standard.active where source='WDI' and indicator=? and definition=?
               and unit=? and code=? and priority<?""",
            [indicator,definition,unit,metric.indicator,priority]).fetchone():
            raise ValueError("请先更新主来源并核对优先级")
        old = conn.execute("select distinct code,indicator,priority,area,period from standard.active where source=?",
                           [source]).fetchall()
        if set(old) - {(code,indicator,priority,area,period) for _,_,area,period,_ in rows}:
            raise ValueError("补充来源映射变化或旧观测丢失")
        conn.execute("insert into raw.batches values (?,?,current_timestamp,'supplement',?,?)",
                     [batch,source,metric.model_dump_json(),priority])
        conn.execute("insert into raw.files values (?,?,?,?)",[batch,code,archive(db,payload),path.name])
        conn.executemany("insert into raw.observations values (?,?,?,?,?)",rows)
        conn.executemany("insert into standard.mapping values (?,?,?,?,?,?,?,?,?)",[
            (batch,code,area,indicator,area,frequency,unit,definition,"identity:1")
            for area in {r[2] for r in rows}])
        conn.commit()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--supplement",type=Path)
    parser.add_argument("--mapping",type=Path)
    parser.add_argument("--verify",action="store_true")
    args = parser.parse_args()
    if args.verify:
        from .cycle_sync import verify_releases
        print("发布档案",verify_releases(DB),"份原件回放一致")
        for path in (DB,DB.with_name("bis.duckdb")):
            if path.exists():
                print(path,verify(path),"份原件回放一致")
    elif args.supplement and args.mapping:
        supplement(DB,args.supplement,**json.loads(args.mapping.read_text()))
    elif args.supplement or args.mapping:
        parser.error("同时指定 --supplement 和 --mapping")
    else:
        parser.print_help()
