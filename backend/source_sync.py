"""One independently retryable publication per transaction."""
import argparse
from functools import lru_cache
from hashlib import sha256

import httpx

from .catalog import DB, load_catalog
from .sources import commodities, domestic, international, surveys, trade
from .vintages import save_releases


@lru_cache
def config():
    return load_catalog().cycle


def feeds(economy,year):
    yield from international.feeds(config()["ilo_surveys"])
    yield from domestic.URLS.items()
    yield from surveys.URLS.items()
    yield "BRENT",commodities.URL
    for area in ([economy] if economy else trade.REPORTERS):
        yield f"TRADE_{area}_{year}",trade.url(area,year)


def parse(key,content):
    if key.startswith("TRADE_"):
        records = trade.parse(key,content)
    elif key in domestic.URLS:
        records = domestic.parse(key,content)
    elif key in surveys.URLS:
        records = surveys.parse(key,content)
    elif key=="BRENT":
        records = commodities.parse(content)
    else:
        records = international.parse(key,content,config()["ilo_surveys"])
    rows = []
    release = sha256(content).hexdigest()
    for ind,area,period,value in records:
        metric = "TRADE" if ind.startswith("TRADE_") else ind
        source,title,freq,unit = config()["research"][metric]
        basis = dict(code=ind)
        extra = {}
        if metric=="TRADE":
            _,hs,flow,partner,chapter = ind.split("_")
            extra.update(hs=hs,flow=flow,chapter=chapter,partner=int(partner))
            title += f" {hs} {flow} 伙伴{partner} {chapter}"
        if source=="ILOSTAT":
            basis["survey"] = config()["ilo_surveys"][area]
        if key in surveys.DATES:
            extra.update(published_at=surveys.DATES[key],timezone="Asia/Tokyo")
        if key=="IFO_DE":
            extra.update(published_at="2026-12-17",timezone="Europe/Berlin")
        rows.append(dict(indicator=ind,economy=area,period=period,value=float(value),basis=basis,
                         source=source,title=title,frequency=freq,unit=unit,release_id=surveys.DATES.get(key,release),
                         research_feed=key,**extra))
    if not rows or len(rows)!=len({(r["indicator"],r["economy"],r["period"]) for r in rows}):
        raise ValueError("无有效观测或重复键")
    return rows


def ingest(db,key,content,url):
    rows = parse(key,content)
    save_releases(db,rows,content,url)
    return len(rows)


def sync(db=DB,source=None,economy=None,year=2024):
    errors = []
    with httpx.Client(timeout=60,follow_redirects=True) as client:
        for key,url in feeds(economy,year):
            metric = "TRADE" if key.startswith("TRADE_") else "TANKAN" if key in surveys.DATES else key
            agency = config()["research"][metric][0]
            if source and source not in (key,agency):
                continue
            flag = db.with_suffix(f".{key}.sync-failed")
            try:
                content = client.get(url).raise_for_status().content
                print(key,ingest(db,key,content,url),flush=True)
                flag.unlink(missing_ok=True)
            except Exception as exc:
                flag.write_text(str(exc))
                errors.append(f"{key}: {exc}")
    if errors:
        raise RuntimeError("\n".join(errors))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",choices=sorted({m[0] for m in config()["research"].values()} |
                                                 {k for k,_ in feeds(None,2024) if not k.startswith("TRADE_")}))
    parser.add_argument("--economy",choices=list(trade.REPORTERS),help="限定 Comtrade 报告国")
    parser.add_argument("--year",type=int,default=2024,help="Comtrade 年度")
    sync(**vars(parser.parse_args()))
