"""Official annual releases and IMF SDMX. Run after WDI, with the API stopped."""
import argparse
import html
import json
import math
import re
from datetime import date
from pathlib import Path

import duckdb
import httpx

from .catalog import DB, load_catalog
from .store import archive, initialized, save


def parse_report(source, content):
    text = html.unescape(re.sub(r"<[^>]*>", "", content.decode("utf-8-sig")))
    text = re.sub(r"\s|\[\d+\]", "", text).replace("（","(").replace("）",")")
    title = "2025年金融统计数据报告" if source=="PBOC" else "2025年国民经济和社会发展统计公报"
    if title not in text or "中国人民银行" not in text:
        raise ValueError("报告年份或来源不符")
    rows = []

    def numbers(pattern):
        match = re.search(pattern,text)
        if not match:
            raise ValueError(f"{source} 报告字段缺失: {pattern}")
        return [float(v) for v in match.groups()]

    for code in ("M2","M1","M0"):
        amount,rate = numbers(rf"\({code}\)余额(\d+(?:\.\d+)?)万亿元，(?:同比|比上年末)?增长(-?\d+(?:\.\d+)?)%")
        rows.extend([(code,"CHN","2025",amount),(code+"_YOY","CHN","2025",rate)])
    amount,rate = numbers(r"年末社会融资规模存量为?(\d+(?:\.\d+)?)万亿元，(?:同比|按可比口径计算，比上年末)增长(-?\d+(?:\.\d+)?)%")
    rows.extend([("TSF","CHN","2025",amount),("TSF_YOY","CHN","2025",rate)])
    for code,pattern in [("TSF_FLOW","全年社会融资规模增量(?:累计为)?"),
                         ("RMB_LOANS","(?:月末人民币贷款余额|其中人民币各项贷款余额)")]:
        rows.append((code,"CHN","2025",numbers(pattern+r"(\d+(?:\.\d+)?)万亿元")[0]))
    return rows


def parse_imf(source,content,areas):
    data = json.loads(content)["data"]
    if len(data["dataSets"]) != 1 or len(data["structures"]) != 1:
        raise ValueError("IMF 数据集结构变化")
    dims = data["structures"][0]["dimensions"]
    series = dims["series"]
    expected = {"FREQUENCY":"A","INDICATOR":"MMRT_RT_PT_A_PT"}
    if source=="IMF_MA":
        expected.update(UNIT="XDC",INDICATOR="BM_MAI")
    if ([d["id"] for d in dims["observation"]] != ["TIME_PERIOD"]
            or {d["id"] for d in series} != set(expected)|{"COUNTRY"}):
        raise ValueError("IMF 维度不符")
    times = dims["observation"][0]["values"]
    rows = []
    for key,item in data["dataSets"][0].get("series",{}).items():
        indexes = key.split(":")
        if not all(i.isdigit() for i in indexes):
            raise ValueError("IMF 序列索引无效")
        values = {d["id"]:d["values"][int(i)]["id"] for d,i in zip(series,indexes,strict=True)}
        area = values.pop("COUNTRY")
        if area not in areas:
            continue
        if values != expected:
            raise ValueError("IMF 指标、频率或单位不符")
        for i,obs in item["observations"].items():
            if not i.isdigit():
                raise ValueError("IMF 观测索引无效")
            period = times[int(i)]["value"]
            if not re.fullmatch(r"\d{4}",period) or int(period)>date.today().year:
                raise ValueError("IMF 时期无效")
            if int(period)<2000 or obs[0] is None:
                continue
            # SDMX JSON observations are already in national currency, not millions.
            rows.append((values["INDICATOR"],area,period,float(obs[0])))
    return rows


def parse(source,content,areas):
    return parse_imf(source,content,areas) if source.startswith("IMF_") else parse_report(source,content)


def ingest(db: Path, source: str, content: bytes):
    config = load_catalog()
    finance = config.finance
    metrics = {m.code:(key,m) for key,m in finance.metrics.items() if source in m.feeds()}
    expected = {(code,area) for area,p in finance.policies.items() for code,(key,m) in metrics.items()
                if source in p.sources(key,m)}
    rows = parse(source,content,{area for _,area in expected})
    keys = {(code,a,t) for code,a,t,_ in rows}
    if not rows or len(keys)!=len(rows) or {(k,a) for k,a,_ in keys}!=expected:
        raise ValueError(f"{source} 重复观测或地区覆盖不符")
    if any(not math.isfinite(v) or (metrics[k][1].unit!="%" and v<0) for k,_,_,v in rows):
        raise ValueError("金融观测无效")
    if not db.exists():
        raise ValueError("请先同步 WDI")
    with duckdb.connect(str(db)) as conn:
        conn.begin()
        if not initialized(conn):
            raise ValueError("缺少统一数据层")
        previous = conn.execute("select code,area,period from standard.active where source=?",[source]).fetchall()
        if set(previous)-keys:
            raise ValueError(f"{source} 已有时期丢失")
        digest = archive(db,content)
        save(conn,source,config,finance,{k:(digest,finance.feeds[source]) for k in metrics},"country",
             [dict(code=k,area=a,period=t,amount=v) for k,a,t,v in rows],
             [(k,a,a,"A",metrics[k][1].unit,metrics[k][0]) for k,a in expected])
        conn.commit()
    return len(rows)


def sync_country(db=DB, sources=None):
    feeds = load_catalog().finance.feeds
    failed = []
    for source in sources or feeds:
        marker = db.with_suffix(f".{source}.sync-failed")
        try:
            content = httpx.get(feeds[source],timeout=40,follow_redirects=True).raise_for_status().content
            print(source,ingest(db,source,content),"条观测")
            marker.unlink(missing_ok=True)
        except Exception as exc:
            marker.touch()
            failed.append(f"{source}: {exc}")
    if failed:
        raise RuntimeError("；".join(failed))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",choices=list(load_catalog().finance.feeds),action="append")
    sync_country(sources=parser.parse_args().source)
