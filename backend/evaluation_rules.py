"""Versioned research conventions, independent of data vintages."""
from dataclasses import dataclass
from math import isfinite
from typing import TypedDict

from .catalog import load_catalog

VERSION = "annual-bands-v1"
ECONOMIES = tuple(load_catalog().bis.areas)
CPI, DEFLATOR, GROWTH = "CPI_INFLATION", "GDP_DEFLATOR_INFLATION", "GDP_REAL_GROWTH"


class EvaluationPoint(TypedDict):
    period: str
    value: float | None
    status: str
    state_code: str | None
    direction: str | None
    delta_pp: float | None
    since: int | None
    years_in_state: int | None
    previous_state: str | None
    evidence: list[dict]
    limitations: str


@dataclass(frozen=True)
class EvaluationRule:
    id: str
    title: str
    inputs: tuple[str, ...]
    cuts: tuple[float, ...]
    labels: tuple[str, ...]
    basis: str
    limits: str
    kind: str = "bands"
    version: str = VERSION
    frequency: str = "A"
    unit: str = "%"
    economies: tuple[str, ...] = ECONOMIES

    def __post_init__(self):
        if not self.basis.strip() or not self.limits.strip() or not self.inputs:
            raise ValueError("缺少规则依据、限制或输入")
        if self.kind == "bands" and (
            len(self.labels) != len(self.cuts) + 1 or not self.cuts
            or not all(map(isfinite, self.cuts))
            or any(a >= b for a, b in zip(self.cuts, self.cuts[1:]))
        ):
            raise ValueError("区间边界和标签不匹配")


def registry(rules):
    result = {}
    for rule in rules:
        if rule.id in result:
            raise ValueError("重复评价编码")
        result[rule.id] = rule
    return result


def bands(key, title, cuts, labels):
    return EvaluationRule(key, title, (key,), cuts, labels, "原型示例分档，原值左闭右开",
                          "不是官方标准、政策目标或历史分位；同档不代表变化方向相同。")


RULES = registry([
    bands(CPI, "CPI 通胀率", (0, 1, 3, 5), ("价格下降", "低通胀", "温和上涨", "涨幅偏高", "高通胀")),
    bands(DEFLATOR, "GDP 平减指数涨幅", (0, 1, 3, 5), ("价格下降", "低涨幅", "温和上涨", "涨幅偏高", "高涨幅")),
    bands(GROWTH, "实际 GDP 增速", (0, 3, 6, 9), ("产出收缩", "低速增长", "中速增长", "较快增长", "高速增长")),
    EvaluationRule("price_alignment", "消费价格与产出价格是否同向？", (CPI, DEFLATOR), (), (),
                   "同年两项涨幅分别与零比较，按正、零、负配对。",
                   "覆盖范围不同，同向不等于涨幅相同，分化不能说明原因。", kind="signs"),
    EvaluationRule("growth_price_mix", "价格如何影响本币名义增速？", (GROWTH, DEFLATOR), (), (),
                   "价格贡献 = (1 + 实际增速 / 100) × 平减指数涨幅；本币名义增速 = 实际增速 + 价格贡献。",
                   "仅为算术分解，不说明因果或美元增速。", kind="bridge"),
])


def resolve_rule(rule_id: str, economy: str, frequency: str, unit: str) -> EvaluationRule | None:
    rule = RULES.get(rule_id)
    if rule and economy in rule.economies and (frequency, unit) == (rule.frequency, rule.unit):
        return rule
    return None
