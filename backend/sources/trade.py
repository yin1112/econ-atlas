import json

REPORTERS = dict(CHN=156,USA=842,JPN=392,DEU=276,FRA=251,CAN=124,GBR=826,KOR=410,
                 IDN=360,IND=699,BRA=76,MEX=484,RUS=643)


def url(area,year):
    partners = [0,*[n for n in (842,392,276,156) if n!=REPORTERS[area]][:3]]
    return ("https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
            f"period={year}&reporterCode={REPORTERS[area]}&cmdCode=TOTAL,27,84,85,87"
            "&partnerCode="+",".join(map(str,partners))+"&flowCode=X,M&partner2Code=0&customsCode=C00&motCode=0")


def parse(key,content):
    _,area,year = key.split("_")
    doc = json.loads(content)
    if doc.get("error") or doc["count"]!=len(doc["data"]) or doc["count"]>=500:
        raise ValueError("贸易响应截断或失败")
    totals = set()
    for r in doc["data"]:
        flow,partner,code,hs = (r[k] for k in ("flowCode","partnerCode","cmdCode","classificationCode"))
        if (r["reporterCode"]!=REPORTERS[area] or r["period"]!=year or r["typeCode"]!="C" or
                r["freqCode"]!="A" or r["customsCode"]!="C00" or r["partner2Code"] or r["motCode"]
                or not hs.startswith("H") or code not in ("TOTAL","27","84","85","87") or flow not in ("X","M")):
            raise ValueError("贸易口径变化")
        if not partner and code=="TOTAL":
            totals.add(flow)
        yield f"TRADE_{hs}_{flow}_{partner}_{code}",area,year,r["primaryValue"]
    if totals!={"X","M"}:
        raise ValueError("缺少全球进出口总额")


def shares(rows):
    def key(r):
        return tuple(r[k] for k in ("economy","period","hs","flow","batch"))
    totals = {key(r):r["value"] for r in rows if not r["partner"] and r["chapter"]=="TOTAL"}
    return [dict(r,share=100*r["value"]/totals[key(r)] if totals.get(key(r)) else None) for r in rows]
