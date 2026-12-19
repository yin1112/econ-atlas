"""Annual percent values are classified before any display rounding."""
from bisect import bisect_right
from dataclasses import asdict

from fastapi import HTTPException

from .evaluation_history import segments, track
from .evaluation_rules import RULES, VERSION, EvaluationPoint, resolve_rule
from .topic_evaluations import check_nominal, evaluate_topics


def band_index(indicator, value):
    rule = RULES.get(indicator)
    if value is not None and rule and rule.kind == "bands":
        return bisect_right(rule.cuts, value)
    return None


def annotate(indicator: str, points: list[dict], *, applicable=True) -> list[EvaluationPoint]:
    rule = RULES.get(indicator) if applicable else None
    result = []
    for p in points:
        band = band_index(indicator, p["value"]) if rule else None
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
                           label=rule.labels[band] if band is not None else reason,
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
        points = annotate(key, row["points"], applicable=bool(applicable))
        series.append(dict(row, title=rule.title, economy=economy,
                           snapshot_id=service.snapshot.snapshot_id, points=points,
                           cuts=rule.cuts if applicable else (), labels=rule.labels if applicable else (),
                           basis=rule.basis, limits=rule.limits, rule_version=rule.version))
    topics = evaluate_topics(series)
    for topic in topics:
        if topic["id"] == "growth_price_mix":
            check_nominal(topic["points"], service.series("GDP_CURRENT_LCU", economy)["points"])
    end = max((p["year"] for r in series for p in r["points"] if p["value"] is not None), default=0)
    for row in series + topics:
        row["segments"] = segments(row["points"], end)
    return dict(economy=economy, name=service.regions[economy].name, **asdict(service.snapshot),
                rule_version=VERSION, series=series, topics=topics)
