"""Pure operations and annual research projections over resolved observations."""
from math import isfinite

FORMULAS = {
    "CAGR":"100*((end/start)^(1/years)-1)", "CHANGE":"100*(end/start-1)",
    "YOY":"100*(end/prior_year-1)", "POP":"100*(end/prior_period-1)",
    "PP_CHANGE":"end-start", "REBASE":"100*end/start", "SHARE":"100*value/reference",
    "GDP_DECOMPOSITION":"100*((1+real/100)*(1+prices/100)/(1+fx/100)-1)",
    "MOVING_AVG":"sum(values)/count", "RESAMPLE":"last calendar period",
}


def evaluate(op, values, years=1):
    if not values or None in values:
        return None
    if op == "MOVING_AVG":
        result = sum(values)/len(values)
    elif op == "RESAMPLE":
        result = values[-1]
    elif op == "GDP_DECOMPOSITION":
        real, prices, fx = values
        if fx <= -100:
            return None
        result = 100*((1+real/100)*(1+prices/100)/(1+fx/100)-1)
    else:
        start, end = values
        if op == "PP_CHANGE":
            result = end-start
        elif start <= 0:
            return None
        elif op == "CAGR":
            if years <= 0 or end < 0:
                return None
            result = 100*((end/start)**(1/years)-1)
        elif op in ("REBASE","SHARE"):
            result = 100*end/start
        elif op in ("POP","YOY","CHANGE"):
            result = 100*(end/start-1)
        else:
            raise ValueError(op)
    return result if isfinite(result) else None


def research(index, economy, year, base, reference):
    def at(ind, y=year, region=economy):
        return index.get((ind,region,str(y)),{}).get("value")

    def pair(op, ind, start=year-1):
        if start >= year:
            return None
        return evaluate(op,[at(ind,start),at(ind)],year-start)

    def share(ind, region):
        return evaluate("SHARE",[at(ind,year,region),at(ind)])

    usd, nominal, real = "GDP_CURRENT_USD","GDP_CURRENT_LCU","GDP_CONSTANT_LCU"
    yoy = {i:pair("YOY",i) for i in [usd,nominal,"FX_LCU_USD","GDP_PC_CONSTANT_USD"]}
    fx = yoy["FX_LCU_USD"]
    model = evaluate("GDP_DECOMPOSITION",[at("GDP_REAL_GROWTH"),at("GDP_DEFLATOR_INFLATION"),fx])
    rates = {i for (i,c,t),p in index.items() if c == economy and t == str(year) and p["unit"] == "%"}
    return {
        "yoy":yoy, "delta":{i:pair("PP_CHANGE",i) for i in rates},
        "model":model, "residual":evaluate("PP_CHANGE",[model,yoy[usd]]),
        "converted":evaluate("GDP_DECOMPOSITION",[yoy[nominal],0,fx]),
        "world":share(usd,"WLD"), "relative":share("GDP_PC_PPP",reference),
        "five":pair("CAGR",real,year-5), "change":pair("CHANGE",real,base),
        "cagr":pair("CAGR",real,base),
        "rebased":{i:{y:evaluate("REBASE",[at(i,base),at(i,y)]) for y in range(base,year+1)}
                   for i in [real,nominal]},
    }
