import csv
import json
import re
from datetime import datetime
from io import BytesIO
from python_calamine import CalamineWorkbook

PBC = "https://www.pbc.gov.cn/diaochatongjisi/attachDir/2026/"
URLS = {
    "DE_EURUSD":"https://api.statistiken.bundesbank.de/rest/download/BBEX3/M.USD.EUR.BB.AC.A01?format=csv&lang=en",
    "US_UPPER":"https://www.federalreserve.gov/monetarypolicy/openmarket.htm",
    "IN_REPO":"https://www.rbi.org.in/",
    "CN_MM2": PBC+"01/2026011517191991857.xlsx",
    "CN_SOC": PBC+"02/2026021616264071771.xlsx",
    "CN_RATE_M": PBC+"01/2026013017210166682.xlsx",
    "CA_RATE":"https://www.bankofcanada.ca/valet/observations/V39079/json?start_date=2015-01-01",
    "UK_CPI":"https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23/data",
    "BR_IPCA":"https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all",
    "KR_RATE":"https://www.bok.or.kr/eng/singl/baseRate/progress.do?dataSeCd=01&menuNo=400016",
    "RU_RATE":"https://www.cbr.ru/hd_base/KeyRate/?UniDbQuery.Posted=True&UniDbQuery.From=01.01.2020&UniDbQuery.To=31.12.2026",
    "FR_CPI":("https://api.insee.fr/melodi/data/DS_IPC_PRINC?GEO=2025-FRANCE-F&FREQ=M&COICOP_2018=00"
              "&TPH_CPI=_T&IDX_TYPE=CPI&UNIT_MEASURE=IX&IND_TYPE=IX&PRODUCT_GROUP=_Z&SEASONAL_ADJUST=N&BASE_PER=2025"),
}


def pboc(key,s):
    if key=="CN_SOC":
        if s[0][0]!="社会融资规模存量统计表" or "万亿元" not in s[2][0]:
            raise ValueError("社融口径变化")
        for i in range(12):
            col = 1+2*i
            if str(s[4][col])!=f"2025.{i+1}" or s[5][col]!="存量":
                raise ValueError("社融月份错位")
            for n,name,code in [(7,"社会融资规模存量",key),(9,"人民币贷款","CN_LOAN_M")]:
                if s[n][0].strip()!=name:
                    raise ValueError("社融行变化")
                yield code,"CHN",f"2025-{i+1:02}",s[n][col]
    elif key=="CN_MM2":
        if s[0][0]!="货币供应量" or "亿元人民币" not in "".join(s[2]) or len(s[5])!=15:
            raise ValueError("货币表口径变化")
        for col in range(3,15):
            if f"{float(s[5][col]):.2f}"!=f"2025.{col-2:02}":
                raise ValueError("仅支持新口径 2025 年表")
            for i in range(3):
                row = s[11-2*i]
                if f"（M{i}）" not in row[2-i]:
                    raise ValueError("货币行变化")
                yield f"CN_MM{i}","CHN",f"2025-{col-2:02}",row[col]
    else:
        if s[0][0]!="全国银行间同业拆借交易统计表" or s[5][-1]!="加权平均利率（%）":
            raise ValueError("拆借表口径变化")
        for m in range(1,13):
            row = s[m+8]
            if f"{float(row[0]):.2f}"!=f"2025.{m:02}":
                raise ValueError("拆借月份错位")
            yield key,"CHN",f"2025-{m:02}",row[-1]


def parse(key,content):
    if key=="DE_EURUSD":
        rows = csv.reader(content.decode("utf-8-sig").splitlines())
        if next(rows)[1]!="BBEX3.M.USD.EUR.BB.AC.A01":
            raise ValueError("汇率口径变化")
        for r in rows:
            if r and re.fullmatch(r"\d{4}-\d\d",r[0]) and r[1] not in ("","."):
                yield key,"DEU",r[0],r[1]
    elif key=="IN_REPO":
        text = re.sub(r"\s+"," ",re.sub("<[^>]*>"," ",content.decode()))
        stamp = re.search(r"Website last updated date: (\w+ \d+, \d{4})",text)
        value = re.search(r"Policy Repo Rate : ([\d.]+)%",text)
        if not stamp or not value:
            raise ValueError("缺少官网更新日或政策利率")
        yield key,"IND",datetime.strptime(stamp[1],"%b %d, %Y").strftime("%Y-%m"),value[1]
    elif key=="US_UPPER":
        events = []
        for year,table in re.findall(r"<h4>(\d{4})</h4>(.*?)</table>",content.decode(),re.S):
            if int(year)<2015:
                continue
            for row in re.findall(r"<tr[^>]*>(.*?)</tr>",table,re.S):
                cells = re.findall(r"<td[^>]*>(.*?)</td>",row,re.S)
                if cells:
                    day = re.sub(r'<a href="#fn\d+"[^>]*>\*</a>',"",cells[0])
                    stamp = datetime.strptime(year+" "+day,"%Y %B %d")
                    low,high = cells[3].split("-")
                    if float(low)>=float(high):
                        raise ValueError("利率区间错误")
                    events.append((stamp,high))
        for month,value in {d.strftime("%Y-%m"):v for d,v in sorted(events)}.items():
            yield key,"USA",month,value
    elif key.startswith("CN_"):
        yield from pboc(key,CalamineWorkbook.from_filelike(BytesIO(content)).get_sheet_by_index(0).to_python())
    elif key=="UK_CPI":
        data = json.loads(content)
        if not data["description"]["title"].startswith("CPI ANNUAL RATE 00: ALL ITEMS"):
            raise ValueError("ONS 口径变化")
        for r in data["months"]:
            if r["value"]!="":
                yield key,"GBR",datetime.strptime(r["date"],"%Y %b").strftime("%Y-%m"),r["value"]
    elif key=="BR_IPCA":
        for r in json.loads(content)[1:]:
            if r["D2C"]=="2266" and r["D1N"]=="Brasil":
                yield key,"BRA",r["D3C"][:4]+"-"+r["D3C"][4:],r["V"]
    elif key=="FR_CPI":
        target = dict(GEO="2025-FRANCE-F",SEASONAL_ADJUST="N",BASE_PER="2025",PRODUCT_GROUP="_Z",
                      COICOP_2018="00",IDX_TYPE="CPI",TPH_CPI="_T",FREQ="M",UNIT_MEASURE="IX",IND_TYPE="IX")
        data = json.loads(content)
        if data.get("paging",{}).get("next") or len(data["observations"])>=10000:
            raise ValueError("INSEE 响应截断")
        for r in data["observations"]:
            if target.items()<=r["dimensions"].items():
                yield key,"FRA",r["dimensions"]["TIME_PERIOD"],r["measures"]["OBS_VALUE_INDICE_DE_PRIX"]["value"]
    else:
        if key=="CA_RATE":
            area = "CAN"
            data = json.loads(content)
            if data["seriesDetail"]["V39079"]["metadata"]["unit"]!="Percent":
                raise ValueError("BoC 单位变化")
            pairs = [(r["d"],r["V39079"]["v"]) for r in data["observations"]]
        elif key=="KR_RATE":
            area = "KOR"
            chart = re.search(r"^\s*var chartObj2_s\s*=\s*(\[.*\])",content.decode(),re.M)
            rates = json.loads(chart[1])
            # Chart extends the last rate to today's date even without a decision.
            pairs = [(d.strip().replace("/","-"),v) for i,(d,v) in enumerate(rates)
                     if not i or v!=rates[i-1][1]]
        else:
            area = "RUS"
            pairs = [(datetime.strptime(d,"%d.%m.%Y").date().isoformat(),v.replace(",","."))
                     for d,v in re.findall(r"<td>(\d\d\.\d\d\.\d{4})</td>\s*<td>([\d,]+)</td>",content.decode())]
        for month,value in {d[:7]:v for d,v in sorted(pairs)}.items():
            yield key,area,month,value
