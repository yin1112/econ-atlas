from dataclasses import asdict
from datetime import date

from fastapi import HTTPException

from .analytics import evaluate
from .cycle_dimensions import dimensions
from .cycle_indices import indices
from .cycle_transforms import quarterly, shift


def clock(g,p):
    growth = evaluate("PP_CHANGE",g)
    prices = evaluate("PP_CHANGE",p)
    if None in (growth,prices):
        phase = "暂无法判断"
    elif not growth or not prices:
        phase = "方向未明"
    elif growth>0:
        phase = "复苏" if prices<0 else "过热"
    else:
        phase = "双降" if prices<0 else "滞胀"
    return dict(phase=phase,growth=g[-1],inflation=p[-1],momentum=growth,pressure=prices)


def prepare(service,economy,*,comparison=False):
    if economy not in service.bis.areas:
        raise HTTPException(404,"请选择单个经济体")
    groups = service.groups if economy=="USA" else {}
    inputs = {}
    archived = economy=="USA" and service.snapshot.mode=="as_of"
    nbs = economy=="CHN" and service.snapshot.mode=="as_of"
    canada = economy=="CAN" and not comparison
    for (ind,area,t),row in service.index.items():
        if row.get("frequency")=="A":
            continue
        if ind.startswith("ARCH_")!=archived:
            continue
        if (ind=="GDP_REAL_SA_Q" and not canada) or (ind=="GDP_REAL_Q" and canada):
            continue
        if (ind in ("CN_GDP_YOY","CN_CPI_YOY") and not nbs) or (nbs and ind in ("GDP_REAL_Q","CPI_YOY_M")):
            continue
        if area==economy and (ind in service.release_areas or ind in ("POLICY_RATE","PRIVATE_NFC_CREDIT_GDP","HOUSE_INDEX")):
            inputs.setdefault(ind,{})[t] = row
    series = {}
    if economy=="CHN" and "CN_ORDERS" in inputs:
        groups = service.china_groups
    for ind,points in inputs.items():
        rows = list(points.values())
        if archived:
            ind = {"ARCH_GDPC1":"GDP_REAL_Q","ARCH_CPIAUCNS":"CPI_YOY_M"}.get(ind,ind[5:])
            if ind=="CPI_YOY_M":
                rows = [dict(r,value=evaluate("YOY",[points.get(str(int(t[:4])-1)+t[4:],{}).get("value"),r["value"]]))
                        for t,r in points.items()]
        if rows[0]["frequency"]=="M":
            rule = "end" if ind in ("POLICY_RATE","M2SL","INVCMRMTSPL") else "sum" if ind=="CMRMTSPL" else "mean"
            rows = quarterly(rows,rule)
        values = {r["period"]:r["value"] for r in rows}
        if ind in ("GDP_REAL_Q","GDP_REAL_SA_Q","FINAL_CONSUMPTION_Q","FINAL_CONSUMPTION_SA_Q",
                   "AMTMNO","HOUST","INDPRO","PCECC96","CPILFESL","M2SL","RRSFS",
                   "USSTHPI","HOUSE_INDEX","CMRMTSPL","INVCMRMTSPL"):
            values = {q:evaluate("YOY",[values.get(shift(q,-4)),v]) for q,v in values.items()}
        target = {"GDP_REAL_Q":"GDP_YOY_Q","GDP_REAL_SA_Q":"GDP_YOY_Q","CN_GDP_YOY":"GDP_YOY_Q",
                  "CN_CPI_YOY":"CPI_YOY_M","CMRMTSPL":"SALES_YOY","INVCMRMTSPL":"INVENTORY_YOY"}.get(ind,ind)
        series[target] = values
    return series,inputs,groups


def study(prepared,quarter,cutoff):
    series,_,groups = prepared
    def pair(key):
        return tuple(series.get(key,{}).get(q) for q in (shift(quarter,-1),quarter))
    g,p = pair("GDP_YOY_Q"),pair("CPI_YOY_M")
    gaps = [name for name,data in [("季度实际 GDP 同比",g),("季度 CPI 同比均值",p)] if None in data]
    if (cutoff.year, (cutoff.month-1)//3+1) <= (int(quarter[:4]),int(quarter[-1])):
        gaps.append("季度尚未结束")
        g,p = (None,None),(None,None)
    return dict(quarter=quarter,clock=clock(g,p),indices=indices(series,quarter,groups),
                dimensions=dimensions(series,quarter),gaps=gaps)


def cycle(service,economy,quarter,snapshot):
    prepared = prepare(service,economy)
    result = study(prepared,quarter,snapshot.as_of or date.today())
    momentum = result["clock"]["momentum"]
    support,conflicts = [],[]
    for label in ("就业","需求","房地产"):
        dim = result["dimensions"][label]
        if dim and dim["delta"] and momentum:
            direction = -1 if dim["indicator"] in ("UNRATE","UNEMPLOYMENT_Q","ILO_UN") else 1
            (support if direction*dim["delta"]*momentum>0 else conflicts).append(label)
    evidence = []
    for ind,rows in prepared[1].items():
        for t,row in sorted(rows.items()):
            q = t if "Q" in t else f"{t[:4]}-Q{(int(t[-2:])-1)//3+1}"
            credit = ind in ("GDP","BOGZ1FA144104005Q","BOGZ1FA154104005Q") and shift(quarter,-7)<=q<=quarter
            if (credit or q in (quarter,shift(quarter,-1),shift(quarter,-4),shift(quarter,-5))) and row["value"] is not None:
                evidence.append({key:row.get(key) for key in ("indicator","title","period","unit","value","source","batch","url","published_at")})
    basis = "IMF · 未季调实际 GDP、月度 CPI 同比"
    if economy=="CAN":
        basis = "IMF · 季调实际 GDP、月度 CPI 同比（仅单国分析）"
    elif snapshot.as_of and economy=="USA":
        basis = "ALFRED · 季调实际 GDP、未季调 CPI（历史采样）"
    elif snapshot.as_of and economy=="CHN":
        basis = "国家统计局 · 当季实际 GDP 同比初步核算、全国月度 CPI 同比"
    return dict(result,**asdict(snapshot),economy=economy,basis=basis,model_version="0.9",support=support,
                conflicts=conflicts,evidence=evidence,reliability="核心不足" if result["gaps"] else "仅核心")


def compare(service,economies,quarter):
    if not 2<=len(economies)<=5 or len(set(economies))!=len(economies):
        raise HTTPException(422,"请选择 2 至 5 个不同经济体")
    if service.snapshot.as_of and "USA" in economies and any(r["source"]=="ALFRED" for r in service.releases):
        raise HTTPException(422,"美国历史采样与其他国家季调口径不同，不可并列比较")
    rows = []
    for economy in economies:
        prepared = prepare(service,economy,comparison=True)
        result = study(prepared,quarter,service.snapshot.as_of or date.today())
        if economy=="CAN":
            result["gaps"].append("加拿大仅有季调实际 GDP，不参与未季调比较")
        rows.append(dict(economy=economy,quarter=quarter,clock=result["clock"],gaps=result["gaps"],
                         cli=prepared[0].get("CLI",{}).get(quarter),
                         **asdict(service.snapshot)))
    return dict(rows=rows,**asdict(service.snapshot))
