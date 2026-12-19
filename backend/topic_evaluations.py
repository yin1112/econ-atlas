"""Derive annual sign pairs only from comparable, same-snapshot observations."""
from .evaluation_rules import RULES
from .evaluation_history import track
from .analytics import evaluate


def sign(value):
    return 1 if value > 0 else -1 if value < 0 else 0


def check_nominal(points, levels):
    """Compare the reconstructed rate with same-vintage local-currency levels."""
    by_year = {p["year"]: p for p in levels}
    for p in points:
        p.update(residual=None, observed_nominal=None, nominal_inputs=[])
        if p["nominal"] is None:
            continue
        pair = [by_year.get(y, {}) for y in (p["year"]-1, p["year"])]
        if pair[0].get("definition") != pair[1].get("definition") or pair[1].get("break_before"):
            continue
        observed = evaluate("YOY", [v.get("value") for v in pair])
        if observed is not None:
            p.update(observed_nominal=observed, residual=observed-p["nominal"],
                     nominal_inputs=[{key: v.get(key) for key in
                                      ("period", "value", "unit", "source", "batch", "indicator", "fallback")}
                                     for v in pair])


def evaluate_topics(series: list[dict]) -> list[dict]:
    rows = {r["indicator"]: r for r in series}
    indexed = {key: {p["year"]: p for p in row["points"]} for key, row in rows.items()}
    years = sorted({y for points in indexed.values() for y in points})
    topics = []
    for rule in RULES.values():
        if rule.kind == "bands":
            continue
        bridge = rule.kind == "bridge"
        roles = ("实际产出" if bridge else "消费价格", "产出价格")
        contexts = {(rows[k]["economy"], rows[k]["snapshot_id"]) for k in rule.inputs if k in rows}
        points = []
        for year in years:
            inputs = [indexed.get(k, {}).get(year, {}) for k in rule.inputs]
            evidence = [dict(indicator=k, role=role, period=str(year), **{
                field: p.get(field) for field in ("value", "source", "batch", "direction", "fallback", "unit")
            }) for k, role, p in zip(rule.inputs, roles, inputs)]
            result = dict(period=str(year), evidence=evidence, state_code=None, value=None,
                          contribution=None, nominal=None, limitations=rule.limits,
                          break_before=any(p.get("break_before") for p in inputs))
            missing = [role for role, p in zip(roles, inputs) if p.get("status") != "available"]
            if len(contexts) != 1:
                result.update(status="incomparable", label="经济体或快照不一致", evidence=[])
            elif missing:
                result.update(status="missing", label="证据不足："+ "、".join(missing))
            else:
                a, b = (p["value"] for p in inputs)
                x, y = sign(a), sign(b)
                verbs = {1: "上涨", 0: "持平", -1: "下降"}
                first = "增长" if bridge and x == 1 else verbs[x]
                label = f"{roles[0]}{first}，产出价格{verbs[y]}"
                if not bridge and x and y:
                    label += " · " + ("分化" if x != y else "同涨" if x > 0 else "同降")
                result.update(status="available", state_code=f"{x}:{y}", label=label)
                if bridge and a > -100:
                    contribution = (1+a/100)*b
                    result.update(contribution=contribution, nominal=a+contribution)
                elif bridge:
                    result.update(status="incomparable", state_code=None, label="基数无效，实际增速须大于 −100%")
            points.append(result)
        topics.append(dict(id=rule.id, title=rule.title, basis=rule.basis, limits=rule.limits,
                           rule_version=rule.version, points=track(points),
                           next="汇率另查 SC-007" if bridge else "核对覆盖范围及下一年涨幅差异"))
    return topics
