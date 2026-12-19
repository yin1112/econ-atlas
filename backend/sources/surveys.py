import calendar
from datetime import date
from io import BytesIO
import re
from zipfile import ZipFile
from python_calamine import CalamineWorkbook
from ..cycle_transforms import shift

URLS = {"ZEW_DE":"https://www.zew.de/fileadmin/FTP/div/konjunktur.xls",
        "IFO_DE":"https://www.ifo.de/en/facts/2026-12-17/ifo-business-climate-rises-slightly-december-2026"}
# Release calendar: /en/statistics/tk/gaiyo/{2021,2026}/index.htm
DATES = {}
for year,days in [(23,("04-03","07-03","10-02","12-13")),(24,("04-01","07-01","10-01","12-13")),
                  (25,("04-01","07-01","10-01","12-15")),(26,("04-01","07-01","10-01","12-14"))]:
    for q,day in enumerate(days,1):
        name = f"BJ{year}{3*q:02}"
        DATES[name] = f"20{year}-{day}"
        URLS[name] = f"https://www.boj.or.jp/en/statistics/tk/gaiyo/{2021 if year<26 else 2026}/tka{name[2:]}.zip"


def zew(rows):
    if rows[0][:2]!=["Date","ZEW Indicator of Economic Sentiment Germany, balances"]:
        raise ValueError("ZEW 表头变化")
    for r in rows[1:]:
        if isinstance(r[0],date):
            yield "ZEW_DE","DEU",r[0].strftime("%Y-%m"),r[1]


def parse(key,content):
    if key=="ZEW_DE":
        yield from zew(CalamineWorkbook.from_filelike(BytesIO(content)).get_sheet_by_name("data").to_python())
    elif key=="IFO_DE":
        page = content.decode()
        if "2015 = 100, seasonally adjusted" not in page:
            raise ValueError("ifo 基期变化")
        table = next(t for t in page.split("</table>") if "<td>Climate</td>" in t)
        months = re.findall(r"<th [^>]*>(\d\d/\d\d)</th>",table)
        values = re.findall(r"<td>([\d.]+)</td>",table.split("<td>Climate</td>")[1].split("</tr>")[0])
        for m,v in zip(months,values,strict=True):
            yield key,"DEU","20"+m[3:]+"-"+m[:2],v
    else:
        with ZipFile(BytesIO(content)) as z:
            book = CalamineWorkbook.from_filelike(BytesIO(z.read("GA_E1.xlsx")))
        s = book.get_sheet_by_name("TABLE1").to_python()
        y,m = DATES[key][:4],int(key[-2:])
        quarter = f"{y}-Q{m//3}"
        if (f"{calendar.month_name[m]} {y}" not in s[0][0] or s[18][0]!="Manufacturing"
                or s[14][2]!="Large Enterprises" or s[16][4]!="Actual result" or s[16][6]!="Forecast"):
            raise ValueError("短观季度或调查对象不符")
        yield "TANKAN","JPN",quarter,s[18][4]
        yield "TANKAN_NEXT","JPN",quarter,s[18][6]
        cap = book.get_sheet_by_name("TABLE5").to_python()
        if (cap[3][4]!=f"FY {y}" or cap[7][1]!="All industries" or
                "including Land" not in cap[2][0] or cap[4][4]!="(Forecast)"):
            raise ValueError("投资调查口径变化")
        yield "TANKAN_CAPEX","JPN",quarter,cap[7][4]


def score(rows):
    points = {(r["indicator"],r["period"]):r["value"] for r in rows}
    results = []
    for (key,q),actual in sorted(points.items()):
        if key!="TANKAN":
            continue
        forecast = points.get(("TANKAN_NEXT",q))
        target = points.get(("TANKAN",shift(q,1)))
        prior = points.get(("TANKAN",shift(q,-1)))
        if None in (actual,forecast,target) or actual in (forecast,target):
            continue
        results.append(dict(quarter=q,hit=(forecast-actual)*(target-actual)>0,
                            baseline=None if prior is None else (actual-prior)*(target-actual)>0))
    baseline = [r["baseline"] for r in results if r["baseline"] is not None]
    return dict(n=len(results),hits=sum(r["hit"] for r in results),baseline_n=len(baseline),
                baseline_hits=sum(baseline),signals=results)
