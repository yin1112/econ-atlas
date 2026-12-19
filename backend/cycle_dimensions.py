from .cycle_transforms import shift


def credit_impulse(flows,gdp):
    if len(flows)!=8 or len(gdp)!=8 or None in flows or None in gdp:
        return None
    old,new = sum(gdp[:4]),sum(gdp[4:])
    if min(old,new)<=0:
        return None
    return 100*(sum(flows[4:])/new-sum(flows[:4])/old)


def inventory(demand,stock):
    if not demand or not stock:
        return None
    if demand>0:
        return "主动补库" if stock>0 else "被动去库"
    return "被动补库" if stock>0 else "主动去库"


def dimensions(series,quarter):
    result = {}
    for label,keys in {
        "增长":["GDP_YOY_Q","INDPRO"],"通胀":["CPI_YOY_M","CPILFESL"],
        "货币":["M2SL","POLICY_RATE"],"信用":["PRIVATE_NFC_CREDIT_GDP"],
        "库存":["INVENTORY_YOY","ISRATIO","CN_STOCK","EU_STOCK"],"就业":["UNRATE","UNEMPLOYMENT_Q","CN_JOBS","ILO_UN"],"房地产":["HOUST","HOUSE_INDEX","USSTHPI"],
        "需求":["PCECC96","FINAL_CONSUMPTION_Q","FINAL_CONSUMPTION_SA_Q","CN_ORDERS","RRSFS","AMTMNO"],
    }.items():
        for key in keys:
            values = series.get(key,{})
            current,previous = values.get(quarter),values.get(shift(quarter,-1))
            delta = current-previous if None not in (current,previous) else None
            if current is not None:
                result[label] = dict(indicator=key,value=current,previous=previous,delta=delta)
                if label=="库存":
                    result[label]["phase"] = inventory(series.get("SALES_YOY",{}).get(quarter),
                                                       series.get("INVENTORY_YOY",{}).get(quarter))
                break
        else:
            result[label] = None
    window = [shift(quarter,i) for i in range(-7,1)]
    # US Financial Accounts flows in millions and GDP in billions, both SAAR.
    firms,households,gdp = (series.get(k,{}) for k in ("BOGZ1FA144104005Q","BOGZ1FA154104005Q","GDP"))
    if all(firms.get(q) is not None and households.get(q) is not None for q in window):
        impulse = credit_impulse([(firms[q]+households[q])/1000 for q in window],[gdp.get(q) for q in window])
        if impulse is not None:
            result["信用"] = dict(indicator="CREDIT_IMPULSE",value=impulse,delta=None)
    return result
