from .cycle_transforms import historical_rank, shift, trailing_z


def index_group(values,weights):
    if not weights or min(weights.values())<=0:
        raise ValueError("权重必须为正")
    valid = {k:w for k,w in weights.items() if values.get(k) is not None}
    total = sum(valid.values())
    coverage = total/sum(weights.values())
    inputs = {k:dict(z=values[k],weight=w/total,contribution=values[k]*w/total) for k,w in valid.items()}
    score = sum(i["contribution"] for i in inputs.values()) if coverage>=.7 and len(valid)>=2 else None
    return dict(value=score,coverage=coverage,inputs=inputs,gaps=[k for k in weights if k not in valid])


def indices(series,quarter,groups):
    if not groups:
        return {name:dict(value=None,coverage=0,inputs={},gaps=["缺少国别模型输入"])
                for name in ("LEI","CEI","LAG")}
    result = {}
    for name,weights in groups.items():
        scores = {}
        ranks = {}
        for key in weights:
            values = series.get(key,{})
            prior = [values.get(shift(quarter,-i)) for i in range(20,0,-1)]
            scores[key] = trailing_z(prior,values.get(quarter),-1 if key=="UNRATE" else 1)
            ranks[key] = historical_rank(prior,values.get(quarter))
        result[name] = index_group(scores,weights)
        for key,item in result[name]["inputs"].items():
            item.update(percentile=ranks[key],start=shift(quarter,-20),end=shift(quarter,-1))
    return result
