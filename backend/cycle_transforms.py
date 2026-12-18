"""Calendar-aligned transforms; no look-ahead or partial quarter substitution."""
from statistics import fmean, pstdev


def quarterly(points,rule):
    if rule not in {"mean","sum","end","ytd"}:
        raise ValueError("必须声明聚合口径")
    monthly = {p["period"]:p for p in points}
    if len(monthly)!=len(points):
        raise ValueError("重复月份")
    result = []
    for year,q in sorted({(t[:4],(int(t[-2:])-1)//3) for t in monthly}):
        months = [f"{year}-{i:02}" for i in range(q*3+1,q*3+4)]
        if rule=="end":
            months = months[-1:]
        if rule=="ytd" and q:
            months.insert(0,f"{year}-{q*3:02}")
        rows = [monthly.get(t,{}) for t in months]
        values = [r.get("value") for r in rows]
        value = None
        if (None not in values and not any(r.get("break") for r in rows)
                and len({r.get("definition") for r in rows})==1):
            if rule=="ytd":
                value = values[-1]-(values[0] if q else 0)
            elif rule=="end":
                value = values[-1]
            else:
                value = (sum if rule=="sum" else fmean)(values)
        result.append(dict(period=f"{year}-Q{q+1}",value=value,formula=rule,inputs=rows))
    return result


def trailing_z(prior,current,direction):
    if len(prior)!=20 or current is None or None in prior:
        return None
    sd = pstdev(prior)
    return direction*(current-fmean(prior))/sd if sd else None


def historical_rank(prior,current):
    if len(prior)!=20 or current is None or None in prior:
        return None
    return 100*(sum(v<current for v in prior)+prior.count(current)/2)/len(prior)


def shift(quarter,n):
    year,q = divmod(int(quarter[:4])*4+int(quarter[-1])-1+n,4)
    return f"{year}-Q{q+1}"
