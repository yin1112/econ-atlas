"""Walk forward over first observable readings, never the latest revision."""


def backtest(snapshots,model):
    signals = []
    for previous,current,target in zip(snapshots,snapshots[1:],snapshots[2:]):
        if (None in (previous["lei"],current["lei"]) or not current["momentum"]
                or not target["momentum"] or current["lei"]==previous["lei"]):
            continue
        forecast = current["lei"]>previous["lei"]
        actual = target["momentum"]>0
        signals.append(dict(quarter=current["quarter"],forecast_up=forecast,actual_up=actual,
                            hit=forecast==actual,baseline=(current["momentum"]>0)==actual,
                            cutoff=current.get("visible_at"),target=target["quarter"]))
    n = len(signals)
    hits = sum(s["hit"] for s in signals)
    return dict(status="available" if n else "unknown_vintage",n=n,hits=hits,
                hit_rate=hits/n if n else None,model=model,
                baseline=sum(s["baseline"] for s in signals)/n if n else None,
                false_positive=sum(s["forecast_up"] and not s["actual_up"] for s in signals),
                missed=sum(not s["forecast_up"] and s["actual_up"] for s in signals),signals=signals)
