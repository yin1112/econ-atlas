"""Common, forward-only phase tracking for indicators and topics."""


def track(points):
    previous = None
    result = []
    for point in sorted(points, key=lambda p: int(p["period"])):
        year = int(point["period"])
        if result and year == result[-1]["year"]:
            raise ValueError("重复观测年")
        p = dict(point, year=year, since=None, years_in_state=None, previous_state=None,
                 direction=None, delta_pp=None)
        if previous and previous.get("definition") != p.get("definition"):
            p["break_before"] = True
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


def segments(points: list[dict], through: int | None = None) -> list[dict]:
    """Summarize runs identified by track, without inferring a future end."""
    result = []
    for p in points:
        year = p["year"]
        if through is not None and year > through:
            break
        if result and result[-1]["end_reason"] == "观察截止":
            last = result[-1]
            if p["since"] == last["start"]:
                last.update(end=year, count=p["years_in_state"])
                continue
            if year != last["end"]+1 or p["status"] == "missing":
                last["end_reason"] = "缺期"
            elif p.get("break_before") or p["state_code"] is None:
                last["end_reason"] = "不可比"
            else:
                last["end_reason"] = "转档"
        if p["state_code"] is None:
            continue
        result.append(dict(start=year, end=year, count=1, previous_state=p["previous_state"],
                           label=p["label"], state_code=p["state_code"], end_reason="观察截止"))
    return result
