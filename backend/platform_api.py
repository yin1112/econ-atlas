"""One immutable, resolved read model per API process. Restart after offline refresh."""
from collections import defaultdict
from copy import copy
from dataclasses import asdict
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Literal
import re

import duckdb
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from .analytics import FORMULAS, evaluate, research
from .catalog import BisCatalog, Catalog, FinanceMetric
from .store import initialized, resolve
from .vintages import ReleaseMetric, freeze, load_releases, released_index

SIZE = {"A":1,"Q":4,"M":12}


def ordinal(period, frequency):
    pattern = {"A":r"\d{4}", "Q":r"\d{4}-Q[1-4]", "M":r"\d{4}-(0[1-9]|1[0-2])"}
    if not re.fullmatch(pattern[frequency],period) or not 2000 <= int(period[:4]) <= date.today().year:
        raise HTTPException(422,"时期超出范围或频率不符")
    return int(period[:4])*SIZE[frequency] + (int(period[-2:].strip("Q"))-1 if frequency!="A" else 0)


def label(n, freq):
    year, offset = divmod(n,SIZE[freq])
    return str(year) + {"A":"","Q":f"-Q{offset+1}","M":f"-{offset+1:02}"}[freq]


@lru_cache(maxsize=1024)
def boundaries(period, freq):
    year = int(period[:4])
    step = 12 // SIZE[freq]
    offset = 0 if freq=="A" else (int(period[-2:].strip("Q"))-1)*step
    end = offset+step
    return dict(period_start=date(year,offset+1,1),
                period_end=date(year+end//12,end%12+1,1)-timedelta(days=1))


class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    indicator: str
    economy: str
    operation: str
    end: str
    start: str | None = None
    reference: str = "WLD"
    frequency: str | None = None


class StandardService:
    def __init__(self, db, config):
        self.catalog = config
        self.finance = config.finance
        self.profile = config.profile
        self.profile_stamps = {}
        self.loaded = set()
        self.ids = dict(config.standard)
        self.changed = False
        self.bis = config.bis
        self.stamps = {"A":None,"Q":None,"M":None}
        self.hashes = {}
        candidates = defaultdict(list)
        self.pending = set()
        for source,path in [("WDI",db),("BIS",db.with_name("bis.duckdb"))]:
            if not path.exists():
                continue
            with duckdb.connect(str(path),read_only=True) as conn:
                if not initialized(conn):
                    self.pending.add(source)
                    continue
                batch, stamp, raw = conn.execute("""select batch,synced_at,metadata_json
                    from raw.batches where source=? order by rowid desc limit 1""",[source]).fetchone()
                mapping = conn.execute("""select distinct code,indicator,priority
                    from standard.mapping join raw.batches using(batch) where batch=?""",[batch]).fetchall()
                for code,indicator,priority in mapping:
                    if config.standard.get(code) != indicator or config.priorities[source] != priority:
                        self.changed = True
                    self.ids[code] = indicator
                if source == "BIS":
                    self.stamps.update(M=stamp,Q=stamp)
                    self.bis = BisCatalog.model_validate_json(raw)
                    self.hashes = dict(conn.execute("select code,sha256 from raw.files where batch=?",[batch]).fetchall())
                else:
                    self.catalog = Catalog.model_validate_json(raw)
                    self.stamps["A"] = conn.sql("select max(synced_at) from raw.batches").fetchone()[0]
                rows = conn.sql("""select indicator,economy,period,frequency,unit,definition,
                    source,priority,amount as value,batch,code,area,sha256,url,origin,transformation,synced_at
                    from standard.active""")
                fields = rows.columns
                for row in rows.fetchall():
                    candidate = dict(zip(fields,row))
                    if candidate["origin"] == "profile":
                        metric = self.profile[candidate["indicator"]]
                        if (metric.code, metric.feed, metric.unit, metric.frequency) != (
                                candidate["code"], candidate["source"], candidate["unit"], candidate["frequency"]):
                            raise ValueError("画像口径与快照不符")
                        self.profile_stamps[metric.feed] = candidate["synced_at"]
                    if candidate["origin"] == "country":
                        self.loaded.add(candidate["source"])
                    candidates[row[:3]].append(candidate)
        self.regions = {r.code:r for r in self.catalog.regions}
        self.metrics = {self.ids[i.indicator]:i for i in self.catalog.indicators}
        self.metrics.update(self.finance.metrics)
        self.metrics.update(self.profile)
        if self.bis:
            self.metrics.update({self.ids[s.flow]:s for s in self.bis.series})
        self.index = {}
        for k, options in candidates.items():
            ind,area,_ = k
            policy = self.finance.policies.get(area)
            order = policy.overrides.get(ind) if policy else None
            if ind in self.finance.metrics:
                metric = self.finance.metrics[ind]
                order = policy.sources(ind,metric)
                for p in options:
                    if p["code"]!=metric.code or p["unit"]!=metric.unit or p["definition"]!=ind+":1":
                        raise ValueError("国别指标映射与快照不符")
            if order is not None:
                options = [p for p in options if p["source"] in order]
                if not options:
                    continue
                for p in options:
                    p["priority"] = order.index(p["source"])+1
                selected = resolve(options)
                selected["fallback"] = selected["value"] is not None and selected["source"]!=order[0]
                self.index[k] = selected
                continue
            selected = resolve(options)
            if selected["frequency"] == "A" and selected["source"] != "WDI" and ind not in self.profile:
                selected["fallback"] = True
            self.index[k] = selected

        self.releases = load_releases(db)
        self.groups = config.cycle["groups"]
        self.china_groups = config.cycle["china_groups"]
        self.release_areas = defaultdict(set)
        for row in self.releases:
            ind = row["indicator"]
            self.release_areas[ind].add(row["economy"])
            self.metrics[ind] = ReleaseMetric(title=row.get("title",ind),unit=row["unit"],frequency=row["frequency"])
        self.batches = sorted({p["batch"] for p in self.index.values()} | {p["batch"] for p in self.releases})
        self.policy = dict(model="0.9",catalog=str(config))
        self.orders = {k:v.overrides for k,v in self.finance.policies.items()}

    def at(self,mode="latest",as_of=None,snapshot_id=None,*,economy=None):
        view = copy(self)
        view.snapshot = freeze(mode,as_of,self.batches,self.policy)
        if snapshot_id and snapshot_id != view.snapshot.snapshot_id:
            raise HTTPException(409,"快照不可用，请重新选择")
        view.index = {} if as_of else self.index.copy()
        releases = self.releases
        if economy and as_of:
            releases = [r for r in releases if r["economy"]==economy and r.get("published_at")]
        view.index.update(released_index(releases,view.snapshot,self.orders))
        return view

    def metadata(self, indicator, economy, frequency=None):
        metric = self.metrics.get(indicator)
        if metric is None or economy not in self.regions:
            raise HTTPException(404,"未知统一指标或地区")
        freq = metric.frequency
        if frequency and frequency != freq:
            raise HTTPException(422,"指标频率不符")
        source = "WDI" if freq == "A" else "BIS"
        if source in self.pending:
            raise HTTPException(409,"数据格式不符，请备份移走原库并重新同步")
        place = self.regions[economy]
        info = dict(metric.model_dump(),indicator=indicator,region=place,synced_at=self.stamps[freq])
        if isinstance(metric,ReleaseMetric):
            return dict(info,status="available" if economy in self.release_areas[indicator] else "not_applicable",
                        dataset="发布档案",source_code=indicator)
        if indicator in self.profile:
            stamp = self.profile_stamps.get(metric.feed)
            applies = freq == "A" and metric.feed not in ("FISCAL","BEA") or economy in self.bis.areas
            status = "available" if stamp else "not_synced"
            if stamp and metric.feed == "BEA" and economy != "USA":
                status = "uncovered"
            return dict(info, dataset=metric.feed, source=metric.source, source_code=metric.code,
                        status=status if applies else "not_applicable", synced_at=stamp)
        if isinstance(metric,FinanceMetric):
            policy = self.finance.policies.get(economy)
            sources = policy.sources(indicator,metric) if policy else []
            applies = bool(sources)
            primary = next((s for s in sources if s in self.loaded),None)
            info.update(dataset=primary,source_code=metric.code,source=self.finance.feeds.get(primary),
                        source_order=sources)
            if applies and not primary:
                return dict(info,status="not_synced")
        elif freq == "A":
            applies = metric.applies(place)
            policy = self.finance.policies.get(economy)
            if policy and indicator in policy.overrides:
                info["source_order"] = policy.overrides[indicator]
        else:
            applies = economy in self.bis.areas
            info.update(source=metric.source,unit="%",dataset=source,source_code=metric.flow,
                        sha256=self.hashes.get(metric.flow),
                        area=metric.area(self.bis.areas[economy]) if applies else None)
        info["status"] = "not_applicable" if not applies else "available" if self.stamps[freq] else "not_synced"
        return info

    def point(self, ind, code, period):
        row = self.index.get((ind,code,period))
        freq = self.metrics[ind].frequency
        reason = "unknown_vintage" if self.snapshot.as_of and ind not in self.release_areas else "missing"
        return {**(row or {"indicator":ind,"economy":code,"period":period,"value":None,"reason":reason}),
                **boundaries(period,freq),"frequency":freq,"kind":"standard",
                "status":"available" if row and row["value"] is not None else "missing"}

    def series(self, indicator, economy, frequency=None, start=None, end=None):
        info = self.metadata(indicator,economy,frequency)
        freq = info["frequency"]
        low = ordinal(start,freq) if start else 2000*SIZE[freq]
        high = ordinal(end,freq) if end else (date.today().year+1)*SIZE[freq]-1
        if high < low:
            raise HTTPException(422,"区间反向")
        points = []
        if info["status"] == "available":
            for n in range(low,high+1):
                p = self.point(indicator,economy,label(n,freq))
                if freq == "A":
                    p["year"] = n
                points.append(p)
        valid = [p["period"] for p in points if p["value"] is not None]
        if not valid and info["status"] == "available":
            info["status"] = "missing" if start or end else "uncovered"
        return dict(info, points=points, count=len(valid),first=valid[0] if valid else None,
                    last=valid[-1] if valid else None)

    def research(self,economy,year):
        from .sources.trade import shares
        from .sources.surveys import score
        points,trade,survey = [],[],[]
        for (ind,area,t),row in self.index.items():
            if area not in (economy,"WLD") or not row.get("research_feed") or row["value"] is None:
                continue
            if ind in ("TANKAN","TANKAN_NEXT") and t[:4]<=str(year) and row.get("published_at"):
                survey.append(row)
            if t[:4]==str(year):
                (trade if ind.startswith("TRADE_") else points).append(row)
        return dict(points=sorted(points,key=lambda r:(r["indicator"],r["period"])),
                    trade=shares(sorted(trade,key=lambda r:r["indicator"])),
                    survey=score(survey) if survey else None)

    def calculate(self, req):
        ind,code,op = req.indicator,req.economy,req.operation
        info = self.metadata(ind,code,req.frequency)
        freq = info["frequency"]
        size = SIZE[freq]
        end = ordinal(req.end,freq)
        start = ordinal(req.start,freq) if req.start else end-1
        if op not in FORMULAS or start > end or info["status"] != "available":
            raise HTTPException(422,"不支持的计算或区间")
        if op == "PP_CHANGE" and info["unit"] != "%":
            raise HTTPException(422,"百分点仅适用于百分数")
        if op == "YOY":
            start = end-size
        if op == "POP":
            start = end-1
        if op in ("CAGR","CHANGE") and (not req.start or start == end):
            raise HTTPException(422,"需要早于截止期的基期")

        def point(n, metric=ind, region=code):
            return self.point(metric,region,label(n,freq))

        inputs = [point(start),point(end)]
        unit = "百分点" if op == "PP_CHANGE" else "%"
        if op == "GDP_DECOMPOSITION":
            if ind != "GDP_CURRENT_USD":
                raise HTTPException(422,"仅支持现价美元 GDP 分解")
            inputs = [point(end,"GDP_REAL_GROWTH"),point(end,"GDP_DEFLATOR_INFLATION"),
                      point(end-1,"FX_LCU_USD"),point(end,"FX_LCU_USD")]
        elif op == "SHARE":
            if info.get("economy_only") or freq != "A" or info["unit"] == "%":
                raise HTTPException(422,"不支持跨地区占比")
            self.metadata(ind,req.reference)
            inputs = [point(end,ind,req.reference),point(end)]
        elif op == "MOVING_AVG":
            inputs = [point(n) for n in range(start,end+1)]
            unit = info["unit"]
        elif op == "RESAMPLE":
            if size == 1 or (end+1)%size:
                raise HTTPException(422,"仅支持第 4 季度或 12 月期末转年末")
            inputs = [point(end)]
            unit = info["unit"]
        elif op == "REBASE":
            unit = "基期=100"
        values = [p["value"] for p in inputs]
        if op == "GDP_DECOMPOSITION":
            values = values[:2]+[evaluate("YOY",values[2:])]
        value = evaluate(op,values,(end-start)/size)
        return dict(kind="derived",operation=op,formula=FORMULAS[op],inputs=inputs,value=value,
                    status="available" if value is not None else "undefined",unit=unit,
                    period=req.end[:4] if op=="RESAMPLE" else req.end)


def install(app, db, config):
    router = APIRouter(prefix="/api/v2")
    base = StandardService(db,config)
    service = base.at()

    def context(mode: str="latest", as_of: str|None=None, snapshot_id: str|None=None):
        if mode == "latest" and as_of is None and snapshot_id in (None, service.snapshot.snapshot_id):
            return service
        try:
            return base.at(mode,datetime.fromisoformat(as_of) if as_of is not None else None,snapshot_id)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
    exclude = {"indicators":{"__all__":{"upstream_date"}}}
    changed = service.catalog.model_dump(exclude=exclude) != config.model_dump(exclude=exclude)

    @router.get("/regions")
    def directory(service=Depends(context)):
        result = service.catalog.model_dump()
        result["update_available"] = changed or service.changed or service.bis != config.bis
        result["sync_failed"] = db.with_suffix(".sync-failed").exists()
        result["synced_at"] = service.stamps["A"]
        result["indicators"] = [dict(i,indicator=service.ids[i["indicator"]]) for i in result["indicators"]]
        result["refresh_required"] = sorted(service.pending)
        result["metrics"] = [dict(s.model_dump(),indicator=k) for k,s in service.metrics.items()]
        return {**result,**asdict(service.snapshot)}

    @router.get("/profile/{economy}/{year}")
    def profile(economy: str, year: int, reference: str = "WLD",
                window: Literal["5","10","all"] = "5",
                policy: Literal["fixed","common","latest"] = "fixed",service=Depends(context)):
        from .profile import build_profile
        ordinal(str(year),"A")
        if economy not in service.bis.areas or reference not in service.regions:
            raise HTTPException(404,"未知经济体或参照")
        result = build_profile(service,economy,year,reference,window,policy)
        result["failed_feeds"] = sorted(feed for feed in {m.feed for m in service.profile.values()}
                                        if db.with_suffix(f".{feed}.sync-failed").exists())
        return {**result,**asdict(service.snapshot)}

    @router.get("/indicator-states/{economy}")
    def indicator_states(economy: str, service=Depends(context)):
        from .indicator_states import build_states
        return build_states(service, economy)

    @router.get("/sources/{economy}/{year}")
    def sources(economy:str,year:int,service=Depends(context)):
        ordinal(str(year),"A")
        if economy not in service.bis.areas:
            raise HTTPException(404,"未知经济体")
        failed = sorted(p.name.split(".")[-2] for p in db.parent.glob(db.stem+".*.sync-failed"))
        return dict(**service.research(economy,year),failed=failed,**asdict(service.snapshot))

    @router.get("/trade/{economy}")
    def trade(economy:str,year:int,flow:Literal["X","M"],partner:int|None=None,
              chapter:str|None=None,service=Depends(context)):
        result = sources(economy,year,service)
        rows = [r for r in result["trade"] if r["flow"]==flow and
                (partner is None or r["partner"]==partner) and (chapter is None or r["chapter"]==chapter)]
        return dict(rows=rows,partial=True,**asdict(service.snapshot))

    @router.get("/series")
    @router.get("/series/{indicator}/{economy}")
    def series(indicator: str, economy: str, frequency: str|None=None, start: str|None=None, end: str|None=None,service=Depends(context)):
        return {**service.series(indicator,economy,frequency,start,end),**asdict(service.snapshot)}

    @router.get("/lineage/{indicator}/{economy}/{period}")
    def lineage(indicator: str,economy: str,period: str,batch: str|None=None,service=Depends(context)):
        info = service.series(indicator,economy,start=period,end=period)
        current = info["points"][0] if info["points"] else {}
        batch = batch or current.get("batch")
        if indicator in service.release_areas:
            if not batch or batch != current.get("batch"):
                raise HTTPException(404,"该时点无有效发布")
            return {**current,**asdict(service.snapshot),"raw_value":current["value"],"selected":True}
        if service.snapshot.as_of:
            raise HTTPException(404,"缺少发布版本")
        if not batch or info["synced_at"] is None:
            raise HTTPException(404,"无来源记录")
        path = db if info["frequency"]=="A" or indicator in service.profile else db.with_name("bis.duckdb")
        with duckdb.connect(str(path),read_only=True) as conn:
            result = conn.execute("""select s.* exclude(metadata_json),r.raw_value from standard.observations s
                join raw.observations r using(batch,code,area,period)
                where batch=? and indicator=? and economy=? and period=?""",[batch,indicator,economy,period])
            row = result.fetchone()
            if not row:
                raise HTTPException(404,"该批次无来源记录")
            return {**dict(zip([c[0] for c in result.description],row)),**boundaries(period,info["frequency"]),
                     "selected":current.get("batch")==batch,**asdict(service.snapshot)}

    @router.get("/coverage/{economy}/{year}")
    def coverage(economy: str,year: int,frequency: str="A",service=Depends(context)):
        if frequency not in SIZE:
            raise HTTPException(422,"频率无效")
        ordinal(str(year),"A")
        rows = []
        for ind,s in service.metrics.items():
            if s.frequency != frequency:
                continue
            info = service.series(ind,economy)
            if isinstance(s,(FinanceMetric,ReleaseMetric)) and info["status"] == "not_applicable":
                continue
            present = [p for p in info.pop("points") if p["value"] is not None and p["period"].startswith(str(year))]
            info["present"] = len(present)
            info["selected_source"] = present[-1]["source"] if present else None
            info["fallback"] = any(p["fallback"] for p in present)
            if info["status"] == "available" and not info["present"]:
                info["status"] = "missing"
            rows.append(info)
        path = db if frequency=="A" else db.with_name("bis.duckdb")
        return dict(series=rows,year=year,region=service.regions[economy],synced_at=service.stamps[frequency],
                    sync_failed=path.with_suffix(".sync-failed").exists(),**asdict(service.snapshot))

    @router.get("/group/finance/{economy}")
    def finance(economy: str,service=Depends(context)):
        items = [service.series(i,economy) for i in ("PRIVATE_NFC_CREDIT_GDP","POLICY_RATE")]
        policy = service.finance.policies.get(economy)
        annual = []
        failures = []
        if policy:
            for ind,metric in service.finance.metrics.items():
                if policy.sources(ind,metric):
                    annual.append(service.series(ind,economy))
            failures = [s for s in service.finance.feeds if s in policy.order and
                        db.with_suffix(f".{s}.sync-failed").exists()]
        return dict(series=items,status=items[0]["status"],synced_at=service.stamps["Q"],
                    annual=annual, policy=policy, failed_sources=failures,
                    sync_failed=db.with_name("bis.sync-failed").exists(),**asdict(service.snapshot))

    @router.post("/calculate")
    def calculate(request: Calculation,service=Depends(context)):
        return {**service.calculate(request),**asdict(service.snapshot)}

    @router.get("/analysis/{economy}/{year}/{base}/{reference}")
    def analysis(economy: str,year: int,base: int,reference: str,service=Depends(context)):
        for code in (economy,reference):
            service.metadata("GDP_CURRENT_USD",code)
        for y in (year,base):
            ordinal(str(y),"A")
        return dict(research(service.index,economy,year,base,reference),synced_at=service.stamps["A"],**asdict(service.snapshot))

    @router.get("/cycle/{economy}/{quarter}")
    def cycle_view(economy:str,quarter:str,service=Depends(context)):
        from .cycle import cycle
        ordinal(quarter,"Q")
        return cycle(service,economy,quarter,service.snapshot)

    @router.get("/cycle-history/{economy}")
    def history_view(economy:str,start:str,end:str,service=Depends(context)):
        from .cycle_history import history
        if ordinal(start,"Q")>ordinal(end,"Q"):
            raise HTTPException(422,"区间反向")
        return history(service,economy,start,end)

    @router.get("/cycle-compare")
    def compare_view(economies:str,quarter:str,service=Depends(context)):
        from .cycle import compare
        ordinal(quarter,"Q")
        return compare(service,economies.split(","),quarter)

    app.include_router(router)
