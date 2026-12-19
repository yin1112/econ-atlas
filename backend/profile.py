"""Project the resolved snapshot into comparable, period-labelled evidence."""
from fastapi import HTTPException
from .evaluation_rules import resolve_rule

GROUPS = (
    ("经济规模", "GDP_CURRENT_USD GDP_PC_CURRENT_USD", "GDP_PC_PPP", "美元规模受汇率影响，人均产出不等于个人收入。"),
    ("增长动力", "GDP_REAL_GROWTH GDP_CURRENT_LCU", "CONSUMPTION PUBLIC_CONSUMPTION CAPITAL EXPORTS IMPORTS", "支出占比是现价结构，不是实际增长贡献。"),
    ("产业结构", "MANUFACTURING SERVICES", "", "制造业是工业子集，两项不能代表全部产业。"),
    ("人口与劳动", "AGE65 UNEMPLOYMENT", "POPULATION PARTICIPATION EMPLOYMENT_RATIO", "失业率以劳动力为分母，就业人口比率以劳动年龄人口为分母。"),
    ("物价", "CPI_INFLATION GDP_DEFLATOR_INFLATION", "", "分别衡量消费价格与国内产出价格。"),
    ("收入与消费", "DISPOSABLE CONSUMPTION", "", "消费占比不表示购买力变化。"),
    ("货币与利率", "POLICY_RATE BROAD_MONEY_GROWTH", "LENDING_RATE REAL_RATE", "月末政策价格与年度货币增长分别解读。"),
    ("信贷与杠杆", "PRIVATE_NFC_CREDIT_GDP DSR", "", "杠杆率以 GDP 为分母，偿债比率以收入为分母。"),
    ("政府财政", "BALANCE GOV_DEBT", "", "一般政府 · 实绩状态未知，可能含估计或预测。赤字不能单独解释债务率变化。"),
    ("贸易与收支", "OPENNESS CURRENT_ACCOUNT", "EXPORTS IMPORTS", "贸易差额不等于经常账户余额。"),
    ("汇率与外部偿付", "FX_LCU_USD RESERVES", "", "本币/美元上升表示本币对美元贬值，储备不能保证偿债。"),
    ("金融稳定与资产", "NPL HOUSE_INDEX", "", "不良贷款率不能单独判断银行安全，实际房价按上年同季计算。"),
)
DERIVED = {
    "GDP_CURRENT_LCU": "本币名义 GDP 同比",
    "DISPOSABLE": "实际可支配收入同比",
    "FX_LCU_USD": "本币/美元同比",
    "HOUSE_INDEX": "实际住宅价格同比",
}
QUESTIONS = (
    ("体量","GDP_CURRENT_USD GDP_PC_CURRENT_USD","总量和人均分别衡量体量与平均产出。"),
    ("结构","MANUFACTURING SERVICES","不据现价比重推断增长贡献。"),
    ("周期","GDP_REAL_GROWTH CPI_INFLATION","增速与通胀同向变化不证明过热。"),
    ("风险","NPL CURRENT_ACCOUNT","还需银行资本和外债期限证据。"),
    ("潜力","AGE65 PARTICIPATION","还需工时与生产率，不能据此预测增速。"),
)


def previous(t):
    return str(int(t[:4])-1) + t[4:]


def yoy(values, t):
    base = values.get(previous(t))
    end = values.get(t)
    return 100*(end-base)/base if base and base > 0 and end is not None else None


def trade(exports, imports):
    if exports is None or imports is None:
        return None, None
    return exports+imports, exports-imports


def history_stats(values):
    sample = [v for v in values if v is not None]
    n = len(sample)
    rank = None
    if n >= 5 and values[-1] is not None:
        rank = 100*(sum(v < values[-1] for v in sample)+sample.count(values[-1])/2)/n
    return dict(count=n, mean=sum(sample)/n if n else None, rank=rank)


def projection(service, key, economy):
    info = service.series(key, economy)
    points = {p["period"]:p for p in info["points"]}
    values = {t:p["value"] for t,p in points.items()}
    if key in DERIVED:
        values = {t:yoy(values,t) for t in values}
    return info, points, values


def reading(key, series, benchmark, year, window, policy):
    info, points, values = series
    freq = info["frequency"]
    valid = [t for t,v in values.items() if v is not None]
    last = valid[-1] if valid else None
    actual = [t for t,p in points.items() if t[:4] == str(year) and p["value"] is not None]
    period = actual[-1] if actual else str(year)
    if policy == "latest" and last:
        period = last
    value = values.get(period)
    prior = previous(period)
    before = values.get(prior)
    unit = "%" if key in DERIVED else info["unit"]
    change = None
    if value is not None and before is not None:
        change = value-before if unit in ("%", "月") else yoy(values,period)
    start = 2000 if window == "all" else year-int(window)+1
    history = [{"year":t,"value":v} for t,v in values.items() if start <= int(t[:4]) <= year]
    stats = history_stats([p["value"] for p in history]) if freq == "A" else None
    status = info["status"]
    if status == "available":
        status = "missing" if value is None else "available"
    if key == "DISPOSABLE" and info["region"].code != "USA":
        status = "not_connected"
    periods = [period,prior] + ([previous(prior)] if key in DERIVED else [])
    inputs = [points[t] for t in periods if t in points and points[t]["value"] is not None]
    rule = resolve_rule(key, info["region"].code, freq, unit)
    return dict(id=key, title=DERIVED.get(key,info["title"]), value=value, unit=unit,
                evaluation=rule.version if rule else None,
                note=info["note"], frequency=freq, period=period, last=last, status=status,
                before=before, change=change, changeUnit={"%":"个百分点","月":"月"}.get(unit,"%"),
                formula="100 × (当期 / 上年同期 − 1)" if key in DERIVED else None,
                inputs=inputs, history=history, stats=stats, benchmark=benchmark.get(period),
                source=info.get("source"), version=info.get("upstream_date"))


def build_profile(service, economy, year, reference, window, policy):
    groups, core = [], []
    fixed = {}
    for title, keys, extra, note in GROUPS:
        group = dict(title=title,note=note,items=[],extra=[],common=None)
        groups.append(group)
        try:
            data = {k:projection(service,k,economy) for k in (keys+" "+extra).split()}
            annual = [{t for t,v in data[k][2].items() if v is not None}
                      for k in keys.split() if data[k][0]["frequency"] == "A"]
            group["common"] = max(set.intersection(*annual), default=None) if annual else None
            for key,series in data.items():
                benchmark = projection(service,key,reference)[2]
                fixed[key] = reading(key,series,benchmark,year,window,"fixed")
                target = year
                is_core = key in keys.split()
                if policy == "common" and annual and series[0]["frequency"] == "A":
                    target = int(group["common"] or year)
                item = reading(key,series,benchmark,target,window,policy)
                if policy == "common" and annual and not group["common"] and series[0]["frequency"] == "A":
                    item.update(value=None,change=None,before=None,benchmark=None,status="no_common")
                group["items" if is_core else "extra"].append(item)
            if "EXPORTS" in data:
                group["openness"],group["net"] = trade(*(data[k][2].get(str(year)) for k in ("EXPORTS","IMPORTS")))
                group["tradeInputs"] = [fixed[k] for k in ("EXPORTS","IMPORTS")]
            if "EMPLOYMENT_RATIO" in data and policy != "latest":
                changes = {i["id"]:i["change"] for i in group["items"]+group["extra"]}
                u, e = changes["UNEMPLOYMENT"], changes["EMPLOYMENT_RATIO"]
                if u is not None and e is not None and u < 0 and e <= 0:
                    group["finding"] = "失业率下降，但就业人口比率未提高。"
        except HTTPException as exc:
            group.update(error=exc.detail,items=[],extra=[])
        core.extend(group["items"])
    covered = sum(i["value"] is not None for i in core)
    total = 2*len(groups)-sum(i["status"] == "not_applicable" for i in core)
    insights = [dict(title=title, note=note, items=[fixed[k] for k in keys.split() if k in fixed])
                for title,keys,note in QUESTIONS]
    return dict(groups=groups, insights=insights, covered=covered,total=total, year=year, economy=economy,
                reference=reference, synced_at=service.stamps["A"])
