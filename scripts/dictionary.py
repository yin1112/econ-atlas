"""Generate the reference from the same catalog used by the API."""
import argparse
from backend.catalog import ROOT, Catalog, load_catalog


def render(catalog: Catalog) -> str:
    lines = [
        "# 指标字典", "", "<!-- 由 catalog/atlas.yml 生成，请勿手改。 -->", "",
        f"## {catalog.title}", "", f"[世界银行 · {catalog.indicator}]({catalog.source})",
        "", f"频率：年度。原始单位：{catalog.unit}。图表单位：万亿美元（原值除以 10¹²）。",
        "", catalog.note, "", "## 地区口径", "",
        "| 代码 | 地区 | 上级 | 说明 |", "| --- | --- | --- | --- |",
    ]
    for r in catalog.regions:
        lines.append(f"| {r.code} | {r.name} | {r.parent or '—'} | {r.note or '—'} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    target = ROOT / "docs/data/indicators.md"
    content = render(load_catalog())
    if parser.parse_args().check:
        if not target.exists() or target.read_text(encoding="utf8") != content:
            raise SystemExit("指标字典已过期，请执行 python -m scripts.dictionary")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf8")
