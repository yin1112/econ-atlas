"""Fixed dimensions: do not pool different surveys or adjustments."""
import csv
import itertools
import json
from urllib.parse import urlencode

EU = {
    "EU_IP": ("sts_inpr_m",dict(freq="M",indic_bt="PRD",nace_r2="B-D",s_adj="SCA",unit="I21")),
    "EU_RETAIL": ("sts_trtu_m",dict(freq="M",indic_bt="VOL_SLS",nace_r2="G47",s_adj="SCA",unit="I21")),
    "EU_GDP": ("namq_10_gdp",dict(freq="Q",na_item="B1GQ",s_adj="SCA",unit="CLV_PCH_SM")),
    "EU_EMP": ("namq_10_pe",dict(freq="Q",na_item="EMP_DC",s_adj="SCA",unit="THS_PER")),
    "EU_HICP": ("prc_hicp_manr",dict(freq="M",coicop="CP00",unit="RCH_A")),
    "EU_STOCK": ("ei_bsin_m_r2",dict(freq="M",indic="BS-ISFP",s_adj="SA",unit="BAL")),
}
ILO = {"ILO_UN":"UNE_DEAP_SEX_AGE_RT_Q","ILO_EMP":"EMP_DWAP_SEX_AGE_RT_Q",
       "ILO_LF":"EAP_DWAP_SEX_AGE_RT_Q","ILO_PAY":"EAR_EMTA_SEX_ECO_CUR_NB_A"}


def feeds(areas):
    oecd = "https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.STES,DSD_STES@DF_"
    for key,query in [("CLI","CLI,/.M.LI+CCICP+BCICP.IX._Z.AA.IX._Z.H"),
                      ("PRVM","INDSERV,/.M.PRVM.IX.BTE.Y._Z._Z.N")]:
        yield key,oecd+query+"?startPeriod=2015-01&format=csvfile"
    for key,(dataset,filters) in EU.items():
        yield key,("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
                   +dataset+"?geo=DE&geo=FR&sinceTimePeriod=2015-"+("Q1" if filters["freq"]=="Q" else "01")
                   +"&"+urlencode(filters))
    for key,code in ILO.items():
        yield key,("https://rplumber.ilo.org/data/indicator/?id="+code+
                   "&ref_area="+"+".join(sorted(areas))+"&timefrom=2015")


def parse(key,content,surveys):
    if key in EU:
        doc = json.loads(content)
        dims = doc["id"]
        filters = EU[key][1]
        if set(dims)!=set(filters)|{"geo","time"}:
            raise ValueError(f"Eurostat 维度变化 {dims}")
        axes = []
        for name,size in zip(dims,doc["size"],strict=True):
            index = doc["dimension"][name]["category"]["index"]
            if sorted(index.values())!=list(range(size)):
                raise ValueError("JSON-stat 索引异常")
            axes.append(sorted(index,key=index.get))
        for i,coords in enumerate(itertools.product(*axes)):
            row = dict(zip(dims,coords))
            value = doc["value"].get(str(i))
            if value is not None and filters.items()<=row.items() and row["geo"] in ("DE","FR"):
                yield key,{"DE":"DEU","FR":"FRA"}[row["geo"]],row["time"],value
        return
    for r in csv.DictReader(content.decode("utf-8-sig").splitlines()):
        if key in ILO:
            area = r["ref_area"]
            if (r["source"]!=surveys.get(area) or r["sex"]!="SEX_T" or not r["obs_value"]
                    or r["indicator"]!=ILO[key][:-2]):
                continue
            if key=="ILO_PAY":
                if r["classif1"]!="ECO_SECTOR_TOTAL" or r["classif2"]!="CUR_TYPE_LCU":
                    continue
            elif r["classif1"]!="AGE_YTHADULT_YGE15":
                continue
            yield key,area,r["time"].replace("Q","-Q"),r["obs_value"]
        else:
            area = r["REF_AREA"]
            if area not in surveys or not r["OBS_VALUE"]:
                continue
            basis = tuple(r[k] for k in ("FREQ","UNIT_MEASURE","ACTIVITY","ADJUSTMENT",
                                           "TRANSFORMATION","TIME_HORIZ","METHODOLOGY","UNIT_MULT"))
            measure = r["MEASURE"]
            if key=="PRVM":
                if measure!="PRVM" or basis!=("M","IX","BTE","Y","_Z","_Z","N","0") or r["BASE_PER"]!="2015":
                    continue
            elif measure not in ("LI","BCICP","CCICP") or basis!=("M","IX","_Z","AA","IX","_Z","H","0"):
                continue
            yield "CLI" if measure=="LI" else measure,area,r["TIME_PERIOD"],r["OBS_VALUE"]
