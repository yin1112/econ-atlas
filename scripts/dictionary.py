"""Generate the reference from the same catalog used by the API."""
import argparse
from backend.catalog import ROOT, Catalog, load_catalog


def render(catalog: Catalog) -> str:
    lines = [
        "# 指标字典", "", "<!-- 由 catalog/atlas.yml 生成，请勿手改。 -->", "",
    ]
    for i in catalog.indicators:
        display = {"USD": "万亿美元（原值除以 10¹²）", "%": "%（原值，不再乘 100）",
                   "现价本币": "万亿现价本币", "不变价本币": "万亿不变价本币",
                   "人": "百万人（原值除以 10⁶）"}.get(i.unit, i.unit)
        scope = "仅经济体" if i.economy_only else "世界、区域及经济体"
        lines.extend([
            f"## {i.title}", "", f"统一编码：`{catalog.standard[i.indicator]}`。", "",
            f"[世界银行 {i.dataset} · {i.source_code}]({i.source})",
            "", f"频率：年度。适用范围：{scope}。原始单位：{i.unit}。图表单位：{display}。", "", i.note, "",
        ])
        if i.allow_empty:
            lines.extend([f"经核实允许来源未覆盖的地区：{'、'.join(i.allow_empty)}。实际覆盖以快照为准。", ""])
    if catalog.bis:
        for s in catalog.bis.series:
            frequency = "季度" if s.frequency == "Q" else "月度"
            lines.extend([f"## {s.title}", "", f"统一编码：`{catalog.standard[s.flow]}`。", "",
                          f"[国际清算银行 BIS · {s.flow}]({s.source})",
                          "", f"频率：{frequency}。适用范围：经济体。单位：%（原值）。", "", s.note, ""])
    for key,m in catalog.finance.metrics.items():
        sources = "、".join(f"[{s}]({catalog.finance.feeds[s]})" for s in sorted(m.feeds()))
        lines.extend([f"## {m.title}", "", f"统一编码：`{key}`。来源：{sources}。年度 · {m.unit}。", "", m.note, ""])
    for key,m in catalog.cycle["archives"].items():
        lines.extend([f"## {m['title']}（历史版本）","",
                      f"`ARCH_{key}` · [ALFRED](https://alfred.stlouisfed.org/series?seid={key}) · {m['frequency']} · {m['unit']} · {m['adjustment']}。",""])
    for family,agency in [("core","IMF"),("nbs","中国国家统计局"),("usa","FRED · 美国")]:
        for key,m in catalog.cycle[family].items():
            lines.extend([f"## {m['title']}（周期）","",
                          f"`{key}` · {agency} · {m['frequency']} · {m['unit']} · {m.get('adjustment','SA')}。见[发布档案](cycle-sources.md)。",""])
    lines += ["## 研究扩展（以实际快照为准）", "", "|编码|来源|口径|频率|单位|","|---|---|---|---|---|"]
    for key,fields in catalog.cycle["research"].items():
        lines.append("|"+"|".join([key,*fields])+"|")
    lines.append("")
    for key,m in catalog.profile.items():
        lines.extend([f"## {m.title}", "", f"统一编码：`{key}`。[{m.code}]({m.source}) · {m.frequency} · {m.unit}。", "", m.note, ""])
    lines += ["## 国别金融来源", "", "仅在相同指标内按下列顺序取值。参考机构不代表直接接入。", "",
              "| 经济体 | 本地参考机构 | 已配置来源 |","| --- | --- | --- |"]
    for economy,p in catalog.finance.policies.items():
        lines.append(f"| {economy} | {p.institution} | {' → '.join(p.order)} |")
    lines.append("")
    lines += [
        "## 地区口径", "",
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
