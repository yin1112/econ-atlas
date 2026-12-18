import re
from math import isfinite
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/atlas.duckdb"
LABOUR_RATES = {"SL.UEM.TOTL.ZS", "SL.TLF.CACT.ZS", "SL.EMP.TOTL.SP.ZS"}
FINANCE_RATIOS = {"FM.LBL.BMNY.GD.ZS", "FS.AST.PRVT.GD.ZS", "FD.AST.PRVT.GD.ZS"}
UNITS = {
    **dict.fromkeys(FINANCE_RATIOS, "%"),
    "FR.INR.LEND": "%", "FR.INR.RINR": "%", "FM.LBL.BMNY.ZG": "%",
    **dict.fromkeys(LABOUR_RATES, "%"),
    "NY.GDP.MKTP.CD": "USD", "NY.GDP.MKTP.KD.ZG": "%", "SP.POP.TOTL": "人",
    "NY.GDP.PCAP.CD": "现价美元/人", "NY.GDP.PCAP.KD": "2015年不变美元/人",
    "NY.GDP.PCAP.PP.KD": "2021年不变国际元/人",
    "NY.GDP.MKTP.CN": "现价本币", "NY.GDP.MKTP.KN": "不变价本币",
    "NY.GDP.DEFL.ZS": "指数（基年各异）", "NY.GDP.DEFL.KD.ZG": "%",
    "FP.CPI.TOTL": "指数（2010=100）", "FP.CPI.TOTL.ZG": "%", "PA.NUS.FCRF": "本币/美元",
}


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_min_length=1)


class Region(Entry):
    code: str = Field(pattern=r"^[A-Z]{3}$")
    name: str
    parent: str | None = None
    note: str | None = None


class SourceSeries(Entry):
    dataset: Literal["WDI"] = "WDI"
    frequency: Literal["A"] = "A"
    source_code: str | None = None
    source: str
    upstream_date: str | None = None


class Indicator(SourceSeries):
    indicator: str = Field(pattern=r"^[A-Z0-9.]+$")
    title: str
    unit: str
    note: str
    economy_only: bool = False
    allow_empty: list[str] = Field(default_factory=list)

    def applies(self, region: Region) -> bool:
        return not self.economy_only or region.parent not in (None, "WLD")

    def valid_value(self, value) -> bool:
        if type(value) not in (float,int) or not isfinite(value):
            return False
        if self.indicator in LABOUR_RATES:
            return 0 <= value <= 100
        if self.unit in {"人","本币/美元","指数（基年各异）","指数（2010=100）"}:
            return value > 0
        return value >= 0 or (self.unit == "%" and self.indicator not in FINANCE_RATIOS)

    @model_validator(mode="after")
    def validate_metric(self):
        if UNITS.get(self.indicator) != self.unit:
            raise ValueError("指标与单位不一致")
        if self.economy_only != (self.unit in {
            "现价本币", "不变价本币", "指数（基年各异）", "指数（2010=100）", "本币/美元"
        }):
            raise ValueError("指标与适用范围不一致")
        self.source_code = self.source_code or self.indicator
        if self.source_code != self.indicator or self.source != f"https://data.worldbank.org/indicator/{self.source_code}":
            raise ValueError("来源与指标不一致")
        return self


class BisSeries(Entry):
    flow: Literal["WS_TC", "WS_CBPOL"]
    frequency: Literal["Q", "M"]
    title: str
    note: str

    @property
    def source(self) -> str:
        key = "WS_TC/Q..P.A.M.770.A" if self.flow == "WS_TC" else "WS_CBPOL/M."
        return f"https://stats.bis.org/api/v1/data/{key}?format=csv&startPeriod=2000"

    def area(self, code: str) -> str:
        return "XM" if self.flow == "WS_CBPOL" and code in {"DE", "FR"} else code


class BisCatalog(Entry):
    areas: dict[str, str]
    series: list[BisSeries] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def validate_flows(self):
        if {(s.flow, s.frequency) for s in self.series} != {("WS_TC", "Q"), ("WS_CBPOL", "M")}:
            raise ValueError("BIS 频率与数据流不一致")
        if len(set(self.areas.values())) != len(self.areas) or any(
            len(v) != 2 or not v.isupper() or not v.isalpha() for v in self.areas.values()
        ):
            raise ValueError("BIS 地区映射无效")
        return self


class FinanceMetric(Entry):
    code: str
    title: str
    unit: Literal["万亿元","%","现价本币"]
    note: str
    frequency: Literal["A"] = "A"
    economy_only: Literal[True] = True

    def feeds(self):
        if self.code == "BM_MAI":
            return {"IMF_MA"}
        if self.code == "MMRT_RT_PT_A_PT":
            return {"IMF_IR"}
        return {"PBOC","NBS"}


class Policy(Entry):
    institution: str
    order: list[str]
    overrides: dict[str,list[str]] = Field(default_factory=dict)

    def sources(self, indicator, metric):
        return [s for s in self.overrides.get(indicator,self.order) if s in metric.feeds()]


class Finance(Entry):
    feeds: dict[str,str]
    metrics: dict[str,FinanceMetric]
    policies: dict[str,Policy]


class ProfileMetric(Entry):
    feed: str
    code: str
    title: str
    note: str
    unit: str = "%"
    frequency: Literal["A","Q"] = "A"

    @property
    def source(self):
        if self.feed == "FISCAL":
            return f"https://www.imf.org/external/datamapper/api/v1/{self.code}"
        if self.feed == "BEA":
            return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={self.code}"
        if self.frequency == "Q":
            key = {"WS_DSR":"P","WS_SPP":"R"}[self.code]
            return f"https://stats.bis.org/api/v1/data/{self.code}/Q..{key}?format=csv&startPeriod=2000"
        return f"https://api.worldbank.org/v2/en/indicator/{self.code}?downloadformat=csv"


class Catalog(Entry):
    cycle: dict = Field(default_factory=dict,exclude=True)
    profile: dict[str,ProfileMetric] = Field(default_factory=dict, exclude=True)
    finance: Finance | None = Field(default=None,exclude=True)
    standard: dict[str,str] = Field(default_factory=dict, exclude=True)
    priorities: dict[str,int] = Field(default_factory=dict, exclude=True)
    # Stored in the independent BIS snapshot, not the WDI catalog JSON.
    bis: BisCatalog | None = Field(default=None, exclude=True)
    indicators: list[Indicator] = Field(min_length=1)
    regions: list[Region] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_links(self):
        if self.profile and (set(self.profile) & (set(self.standard.values()) | set(self.finance.metrics))
                             or any(m.feed not in self.priorities for m in self.profile.values())):
            raise ValueError("画像指标冲突或缺少来源")
        if self.standard:
            codes = {i.indicator for i in self.indicators}
            if self.bis:
                codes.update(s.flow for s in self.bis.series)
            if set(self.standard) != codes or len(set(self.standard.values())) != len(codes):
                raise ValueError("统一指标映射缺失或重复")
            if not {"WDI","BIS"} <= self.priorities.keys() or min(self.priorities.values()) < 1:
                raise ValueError("来源优先级无效")
        if len({i.indicator for i in self.indicators}) != len(self.indicators):
            raise ValueError("重复指标")
        if self.regions[0].code != "WLD" or self.regions[0].parent is not None:
            raise ValueError("根节点必须是世界")
        seen = set()
        for region in self.regions:
            if region.code in seen or (seen and region.parent not in seen):
                raise ValueError(f"重复地区或父节点错误: {region.code}")
            seen.add(region.code)
        for metric in self.indicators:
            if not set(metric.allow_empty) <= {r.code for r in self.regions if metric.applies(r)}:
                raise ValueError("未覆盖地区代码无效")
        if self.bis and set(self.bis.areas) != {r.code for r in self.regions if r.parent not in (None, "WLD")}:
            raise ValueError("BIS 映射必须覆盖所有经济体")
        if self.finance:
            f = self.finance
            if not self.bis or f.policies.keys()!=self.bis.areas.keys() or set(f.metrics)&set(self.standard.values()):
                raise ValueError("国别策略或统一编码无效")
            if set(f.feeds)!={"PBOC","NBS","IMF_MA","IMF_IR"} or not set(f.feeds)<=self.priorities.keys():
                raise ValueError("金融来源配置不完整")
            annual = {self.standard[i.indicator] for i in self.indicators}
            for economy,p in f.policies.items():
                for ind,order in p.overrides.items():
                    if ind in annual:
                        if ("WDI" not in order or len(set(order)) != len(order)
                                or any(not re.fullmatch("[A-Z][A-Z0-9_]{1,39}",s)
                                       or (s != "WDI" and s in self.priorities) for s in order)):
                            raise ValueError("年度指标仅允许 WDI 和等价补充来源")
                    elif ind not in f.metrics or not set(order)<=f.metrics[ind].feeds():
                        raise ValueError("未知国别指标或来源不适用")
                for order in [p.order,*(v for k,v in p.overrides.items() if k in f.metrics)]:
                    if (not order or len(order)!=len(set(order)) or not set(order)<=self.priorities.keys()
                            or (economy!="CHN" and set(order)&{"PBOC","NBS"})):
                        raise ValueError("国别来源顺序无效")
        return self


def load_catalog(path: Path = ROOT / "catalog/atlas.yml") -> Catalog:
    config = Catalog.model_validate(yaml.safe_load(path.read_text(encoding="utf8")))
    if not config.standard or not config.bis or not config.finance:
        raise ValueError("统一指标与来源配置不完整")
    return config
