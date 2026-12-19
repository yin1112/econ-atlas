"""国家统计局季度 GDP 初步核算、全国 CPI 与制造业 PMI 发布表。"""
import base64
from datetime import datetime
from html import unescape
import re
import subprocess
from zoneinfo import ZoneInfo

from .catalog import ROOT, load_catalog


def documents(config):
    for key in config.cycle["nbs_documents"].split():
        yield "NBS_CYCLE",f"https://www.stats.gov.cn/sj/zxfb/{key[1:7]}/{key}.html",dict(indicator=key)


def browser_document(key):
    result = subprocess.run(["node",ROOT/"frontend/nbs.mjs",key],capture_output=True,timeout=50,check=True)
    return base64.b64decode(result.stdout.strip(),validate=True)


def clean(text):
    return re.sub(r"\s+","",unescape(re.sub(r"<[^>]*>","",text)))


def parse_nbs(content):
    text = content.decode("utf-8")
    stamps = set(re.findall(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}",text))
    if len(stamps)!=1:
        raise ValueError("公报发布时间不明确")
    stamp = datetime.strptime(stamps.pop(),"%Y/%m/%d %H:%M").replace(tzinfo=ZoneInfo("Asia/Shanghai"))
    tables = [[clean(cell) for cell in re.findall(r"<td\b[^>]*>(.*?)</td>",tr,re.I|re.S)]
              for tr in re.findall(r"<tr\b[^>]*>(.*?)</tr>",text,re.I|re.S)]
    config = load_catalog().cycle["nbs"]
    rows = []

    def add(key,period,value):
        m = config[key]
        rows.append(dict(m,indicator=key,source="NBS_CYCLE",economy="CHN",period=period,
                         basis=dict(code=key,adjustment=m["adjustment"]),value=float(value),
                         release_id=stamp.isoformat(),published_at=stamp.isoformat(),full_series=False))

    body = clean(text)
    gdp = re.search(r"(\d{4})年([一二三四])季度(?:和上半年|和全年)?GDP初步核算数据",body)
    cpi = re.search(r"(\d{4})年(\d{1,2})月份居民消费价格",body)
    if not tables:
        raise ValueError("未取得公报表格")
    if gdp and "比上年同期增长（%）" in tables[0]:
        q = "一二三四".index(gdp[2])+1
        if (int(gdp[1]),q)>=(stamp.year,(stamp.month-1)//3+1):
            raise ValueError("GDP 核算季度未结束")
        row = tables[1 if q==1 else 2]
        if row[0]!="GDP" or len(row)!=(3 if q==1 else 5) or (q!=1 and tables[1][2]!=gdp[2]+"季度"):
            raise ValueError("GDP 当季同比列不符")
        add("CN_GDP_YOY",f"{gdp[1]}-Q{q}",row[2 if q==1 else 3])
    elif cpi and tables[1][0]=="居民消费价格" and tables[0][2].startswith("同比涨跌幅"):
        period = f"{cpi[1]}-{int(cpi[2]):02}"
        if period>=stamp.strftime("%Y-%m"):
            raise ValueError("CPI 月份未结束")
        add("CN_CPI_YOY",period,tables[1][2])
    elif "制造业采购经理指数" in body:
        for prefix,offset,columns in [
            (["生产","新订单"],2,[(3,"新订单","CN_ORDERS"),(5,"从业人员","CN_JOBS")]),
            (["","新出口订单"],0,[(6,"产成品库存","CN_STOCK"),(3,"采购量","CN_PURCHASES")]),
        ]:
            header = next((i for i,r in enumerate(tables[:20]) if r[:2]==prefix),None)
            if header is None or len(tables)<header+14:
                raise ValueError("缺少制造业 PMI 表")
            for col,label,key in columns:
                if tables[header][col-offset]!=label:
                    raise ValueError("制造业 PMI 表头不符")
                for lag,row in enumerate(tables[header+1:header+14],-12):
                    month = datetime.strptime(row[0],"%Y年%m月")
                    if (month.year-stamp.year)*12+month.month-stamp.month!=lag or not 0<=float(row[col])<=100:
                        raise ValueError("PMI 日期或读数不符")
                    add(key,month.strftime("%Y-%m"),row[col])
    if not rows or len({(r["indicator"],r["period"]) for r in rows})!=len(rows):
        raise ValueError("国家统计局公报无效或月份重复")
    return rows
