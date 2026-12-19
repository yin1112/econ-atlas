"""Annual percent values are classified before any display rounding."""
from bisect import bisect_right
from dataclasses import asdict
from fastapi import HTTPException

from .evaluation_rules import RULES, VERSION, EvaluationPoint, resolve_rule
from .topic_evaluations import evaluate_topics


def band_index(indicator, value):
    rule = RULES.get(indicator)
    if value is not None and rule and rule.kind == "bands":
        return bisect_right(rule.cuts, value)
    return None


def track(points):
    previous = None
    result = []
    for point in sorted(points, key=lambda p: int(p["period"])):
        year = int(point["period"])
        if result and year == result[-1]["year"]:
            raise ValueError("重复观测年")
        p = dict(point, year=year, since=None, years_in_state=None, previous_state=None,
                 direction=None, delta_pp=None)
        if previous and (previous["year"] + 1 != year or p.get("break_before")):
            previous = None
        if p["state_code"] is not None:
            p.update(since=year, years_in_state=1)
            if previous:
                if previous["state_code"] == p["state_code"]:
                    p.update(since=previous["since"], years_in_state=previous["years_in_state"]+1,
                             previous_state=previous["previous_state"])
                else:
                    p["previous_state"] = previous["state_code"]
                if p["value"] is not None and previous["value"] is not None:
                    delta = p["value"] - previous["value"]
                    p.update(delta_pp=delta, direction="上升" if delta > 0 else "下降" if delta < 0 else "持平")
            previous = p
        else:
            previous = None
        result.append(p)
    return result


def annotate(indicator: str, points: list[dict]) -> list[EvaluationPoint]:
    rule = RULES.get(indicator)
    result = []
    for p in points:
        band = band_index(indicator, p["value"])
        status = "available"
        reason = None
        if p["value"] is None:
            status, reason = "missing", "当年缺值"
        elif p.get("status") == "incomparable":
            status, reason, band = "incomparable", "口径不可比", None
        elif band is None:
            status, reason = "unrated", "尚无评价规则"
        evidence = {k: p.get(k) for k in ("period", "value", "unit", "source", "batch", "fallback")}
        result.append(dict(p, status=status, reason=reason, state_code=None if band is None else str(band),
                           evidence=[dict(evidence, indicator=indicator, role="原值")],
                           limitations=rule.limits if rule else reason))
    return track(result)


def build_states(service, economy: str) -> dict:
    if economy not in service.bis.areas:
        raise HTTPException(404, "请选择经济体")
    if service.snapshot.mode != "latest":
        raise HTTPException(422, "年度评价仅支持当前快照")
    series = []
    for key, rule in RULES.items():
        if rule.kind != "bands":
            continue
        row = service.series(key, economy)
        applicable = resolve_rule(key, economy, row["frequency"], row["unit"])
        points = annotate(key if applicable else "", row["points"])
        series.append(dict(row, title=rule.title, economy=economy,
                           snapshot_id=service.snapshot.snapshot_id, points=points,
                           cuts=rule.cuts if applicable else (), labels=rule.labels if applicable else (),
                           basis=rule.basis, limits=rule.limits, rule_version=rule.version))
    return dict(economy=economy, name=service.regions[economy].name, **asdict(service.snapshot),
                rule_version=VERSION, series=series, topics=evaluate_topics(series))
