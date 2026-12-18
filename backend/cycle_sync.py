"""Independent release archive for public quarterly and monthly series."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
import re

import httpx

from .catalog import DB, load_catalog
from .vintages import load_releases, save_releases

IMF = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/"
BEA = "https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-"


def parse_release(source,content,manifest):
    meta = dict(manifest)
    rows = []
    sha = hashlib.sha256(content).hexdigest()

    def add(period,value,**extra):
        if period[:4] >= "2000" and value not in ("",None):
            rows.append(dict(meta,source=source,release_id=sha,period=period,value=float(value),
                             full_series=source!="BEA",**extra))

    if source=="FRED":
        table = csv.reader(io.StringIO(content.decode("utf-8-sig")))
        if next(table) != ["observation_date",meta["code"]]:
            raise ValueError("FRED 序列代码不符")
        for t,value in table:
            dt = date.fromisoformat(t)
            if dt.day!=1 or (meta["frequency"]=="Q" and dt.month%3!=1):
                raise ValueError("时期不是自然月或季度起始")
            add(t[:7] if meta["frequency"]=="M" else f"{dt.year}-Q{1+dt.month//3}",value)
    elif source=="BEA":
        text = re.sub(r"\s+"," ",re.sub("<[^>]*>"," ",content.decode()))
        if meta["date_label"] not in text or "8:30 a.m. EDT" not in text:
            raise ValueError("BEA 发布时间不符")
        match = re.search(r"Real gross domestic product \(GDP\) (decreased|increased) at an annual rate of ([\d.]+) percent in the first quarter of 2025",text)
        if not match:
            raise ValueError("BEA 季调折年率字段不符")
        add("2025-Q1",float(match[2])*(-1 if match[1]=="decreased" else 1))
    else:
        data = json.loads(content)["data"]
        st, = data["structures"]
        ds, = data["dataSets"]
        dims = st["dimensions"]
        expected = (["COUNTRY","INDICATOR","PRICE_TYPE","S_ADJUSTMENT","TYPE_OF_TRANSFORMATION","FREQUENCY"]
                    if source=="QNEA" else ["COUNTRY","INDEX_TYPE","COICOP_1999","TYPE_OF_TRANSFORMATION","FREQUENCY"])
        if [d["id"] for d in dims["series"]]!=expected or dims["observation"][0]["id"]!="TIME_PERIOD":
            raise ValueError("IMF 维度变化")
        times = dims["observation"][0]["values"]
        areas = meta.pop("areas")
        for key,s in ds.get("series",{}).items():
            area,*labels = [d["values"][int(i)]["id"] for d,i in zip(dims["series"],key.split(":"),strict=True)]
            if area not in areas:
                continue
            if ".".join(labels)!=meta["key"]:
                raise ValueError("IMF 口径不符")
            attrs = dict(zip([a["id"] for a in st["attributes"]["series"]],s["attributes"]))
            meta["basis"] = dict(key=meta["key"],base=attrs.get("REFERENCE_PERIOD_REPORTED"),
                                 adjustment=meta["adjustment"])
            for i,obs in s.get("observations",{}).items():
                add(times[int(i)]["value"].replace("-M","-"),obs[0],economy=area)
    if not rows or len(rows)!=len({(r["economy"],r["period"]) for r in rows}):
        raise ValueError("无观测或重复时期")
    return rows


def feeds(config,areas):
    for ind,m in config.cycle["core"].items():
        yield m["code"],IMF+m["code"]+"/~/"+("*" if len(areas)>1 else areas[0])+"."+m["key"],dict(m,indicator=ind,areas=areas)
    if "USA" not in areas:
        return
    for code,m in config.cycle["usa"].items():
        yield "FRED","https://fred.stlouisfed.org/graph/fredgraph.csv?id="+code,dict(
            m,indicator=code,code=code,economy="USA",basis=dict(adjustment=m.get("adjustment","SA"),code=code))
    for slug,label,stamp in [("advance-estimate","April 30","04-30"),
                              ("second-estimate-and-corporate-profits-preliminary","May 29","05-29")]:
        yield "BEA",BEA+slug,dict(indicator="GDP_SAAR_Q",frequency="Q",economy="USA",unit="%",
            basis=dict(adjustment="SA",kind="qoq_annualized"),title="实际 GDP 环比折年率（发布档案）",
            date_label=label+", 2025",published_at=f"2025-{stamp}T08:30:00-04:00")


def verify_releases(db):
    groups = {}
    for row in load_releases(db):
        groups.setdefault((row["batch"],row["url"]),[]).append(row)
    for (sha,url),stored in groups.items():
        content = (db.parent/"raw"/sha).read_bytes()
        if hashlib.sha256(content).hexdigest()!=sha:
            raise ValueError("发布原件损坏")
        sample = stored[0]
        meta = {k:sample[k] for k in ("indicator","frequency","unit","code","title","key","adjustment",
                "published_at","date_label","economy","basis") if k in sample}
        if sample["source"] in ("CPI","QNEA"):
            meta["areas"] = {s["economy"] for s in stored}
        replay = parse_release(sample["source"],content,meta)
        def keys(rows):
            return sorted((s["economy"],s["period"],s["value"]) for s in rows)
        if keys(replay)!=keys(stored):
            raise ValueError(f"发布原件回放不一致: {url}")
    return len(groups)


def sync(db=DB,economy=None):
    config = load_catalog()
    areas = [economy] if economy else list(config.bis.areas)
    errors = []
    with httpx.Client(timeout=45,follow_redirects=True) as client:
        for source,url,meta in feeds(config,areas):
            try:
                content = client.get(url).raise_for_status().content
                rows = parse_release(source,content,meta)
                save_releases(db,rows,content,url)
                print(meta["indicator"],len(rows),flush=True)
            except Exception as exc:
                errors.append(f"{url}: {exc}")
    if errors:
        raise RuntimeError("; ".join(errors))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--economy",choices=list(load_catalog().bis.areas))
    sync(economy=parser.parse_args().economy)
