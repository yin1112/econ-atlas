from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/atlas.duckdb"


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_min_length=1)


class Region(Entry):
    code: str = Field(pattern=r"^[A-Z]{3}$")
    name: str
    parent: str | None = None
    note: str | None = None


class Catalog(Entry):
    indicator: str = Field(pattern=r"^[A-Z0-9.]+$")
    title: str
    unit: str = Field(pattern=r"^USD$")
    source: str
    note: str
    regions: list[Region] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_links(self):
        if self.source != f"https://data.worldbank.org/indicator/{self.indicator}":
            raise ValueError("来源与指标不一致")
        if self.regions[0].code != "WLD" or self.regions[0].parent is not None:
            raise ValueError("根节点必须是世界")
        seen = set()
        for region in self.regions:
            if region.code in seen or (seen and region.parent not in seen):
                raise ValueError(f"重复地区或父节点错误: {region.code}")
            seen.add(region.code)
        return self


def load_catalog(path: Path = ROOT / "catalog/atlas.yml") -> Catalog:
    return Catalog.model_validate(yaml.safe_load(path.read_text(encoding="utf8")))
