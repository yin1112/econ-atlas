from backend.evaluation_rules import CPI
from backend.indicator_states import annotate


def test_segments():
    from backend.evaluation_history import segments
    points = annotate(CPI, [dict(period=str(2018+i), value=v, break_before=i == 5)
                            for i, v in enumerate([2, 2, 6, None, 4, 4, 1])])
    runs = segments(points)
    assert [(s["start"], s["end"], s["end_reason"]) for s in runs] == [
        (2018, 2019, "转档"), (2020, 2020, "缺期"), (2022, 2022, "不可比"),
        (2023, 2023, "转档"), (2024, 2024, "观察截止")]
    assert runs[1]["previous_state"] == "2"
    assert runs[2]["previous_state"] is runs[3]["previous_state"] is None


def test_as_selected():
    from backend.evaluation_history import segments
    values = [dict(period=str(y), value=v) for y, v in [(2023, .2), (2024, .1), (2025, 5)]]
    assert segments(annotate(CPI, values), 2024) == segments(annotate(CPI, values[:2]))
