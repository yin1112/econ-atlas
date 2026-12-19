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
from .cycle_nbs import browser_document, documents, parse_nbs
from .vintages import load_releases, save_releases

IMF = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/"
BEA = "https://www.bea.gov/news/2025/gross-domestic-product-1st-quarter-2025-"


def parse_release(source,content,manifest):
    if source=="NBS_CYCLE":
        return parse_nbs(content)
    meta = dict(manifest)
    rows = []
    sha = hashlib.sha256(content).hexdigest()

    def add(period,value,**extra):
        if period[:4] >= "2000" and value not in ("",None):
            release = meta.get("published_at",sha) if source=="ALFRED" else sha
            rows.append(dict(meta,source=source,release_id=release,period=period,value=float(value),
                             full_series=source not in ("BEA","ALFRED"),**extra))

    if source in ("FRED","ALFRED"):
        table = csv.reader(io.StringIO(content.decode("utf-8-sig")))
        code = meta["code"]
        if source=="ALFRED":
            code += "_"+meta["published_at"].replace("-","")
        if next(table) != ["observation_date",code]:
            raise ValueError("FRED 序列代码不符")
        for t,value in table:
            dt = date.fromisoformat(t)
            if source=="ALFRED" and dt>date.fromisoformat(meta["published_at"]):
                raise ValueError("历史版本包含未来时期")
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
        expected = {
            "QNEA":["COUNTRY","INDICATOR","PRICE_TYPE","S_ADJUSTMENT","TYPE_OF_TRANSFORMATION","FREQUENCY"],
            "LS":["COUNTRY","INDICATOR","TYPE_OF_TRANSFORMATION","FREQUENCY"],
            "CPI":["COUNTRY","INDEX_TYPE","COICOP_1999","TYPE_OF_TRANSFORMATION","FREQUENCY"],
        }[source]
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
        selected = [a for a in areas if a in m.get("countries",areas) and not (ind=="GDP_REAL_Q" and a=="CAN")]
        if selected:
            key = "*" if len(selected)>1 else selected[0]
            yield m["code"],IMF+m["code"]+"/~/"+key+"."+m["key"],dict(m,indicator=ind,areas=selected)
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


def archive_feeds(dates):
    config = load_catalog()
    for stamp in dates:
        for code,m in config.cycle["archives"].items():
            url = f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={code}&vintage_date={stamp}"
            yield "ALFRED",url,dict(m,indicator="ARCH_"+code,code=code,economy="USA",
                basis=dict(adjustment=m["adjustment"],code=code),published_at=stamp,timezone="America/Chicago")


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
                "published_at","timezone","date_label","economy","basis") if k in sample}
        if sample["source"] in ("CPI","QNEA","LS"):
            meta["areas"] = {s["economy"] for s in stored}
        if "research_feed" in sample:
            from .source_sync import parse
            replay = parse(sample["research_feed"],content)
            expected = {(r["indicator"],r["economy"],r["period"]):r for r in stored}
            for r in replay:
                original = expected.get((r["indicator"],r["economy"],r["period"]),{})
                if any(original.get(k)!=v for k,v in r.items()):
                    raise ValueError(f"扩展原件口径不一致: {url}")
        else:
            replay = parse_release(sample["source"],content,meta)
        def keys(rows):
            return sorted((s["indicator"],s["economy"],s["period"],s["value"],s.get("published_at")) for s in rows)
        if keys(replay)!=keys(stored):
            raise ValueError(f"发布原件回放不一致: {url}")
    return len(groups)


def sync(db=DB,economy=None,archives=False):
    config = load_catalog()
    areas = [economy] if economy else list(config.bis.areas)
    errors = []
    with httpx.Client(timeout=45,follow_redirects=True) as client:
        dates = [f"{year}-{month:02}-15" for year in range(2018,date.today().year+1) for month in (2,5,8,11)
                 if date(year,month,15)<date.today()]
        sources = list(feeds(config,areas)) if not archives else []
        if archives and "CHN" in areas:
            sources.extend(documents(config))
        if archives and "USA" in areas:
            sources.extend(archive_feeds(dates))
        for source,url,meta in sources:
            try:
                if source=="NBS_CYCLE" and meta["indicator"].startswith("t2023"):
                    content = browser_document(meta["indicator"])
                else:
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
    parser.add_argument("--archives",action="store_true")
    args = parser.parse_args()
    if args.archives and args.economy not in (None,"USA","CHN"):
        parser.error("历史采样仅支持 USA、CHN")
    sync(economy=args.economy,archives=args.archives)
