from datetime import date

from .cycle import prepare, study
from .cycle_backtest import backtest
from .cycle_transforms import shift
from .vintages import publication
from .sources.surveys import score


def turns(momentum):
    result = []
    for i,row in enumerate(momentum[1:],1):
        previous = momentum[i-1]
        current = row["momentum"]
        if (not current or not previous["momentum"] or previous["momentum"]*current>=0
                or shift(previous["quarter"],1)!=row["quarter"]):
            continue
        following = momentum[i+1] if i+1<len(momentum) else None
        confirmed = following and following["momentum"] and following["momentum"]*current>0 and (
            shift(row["quarter"],1)==following["quarter"])
        result.append(dict(quarter=row["quarter"],direction="转强" if current>0 else "转弱",
                           delay_quarters=1 if confirmed else None,
                           confirmed_period=following["quarter"] if confirmed else None,
                           confirmed_at=following.get("visible_at") if confirmed else None))
    return result


def history(service,economy,start,end):
    prepared = prepare(service,economy)
    cutoff = service.snapshot.as_of
    quarters = []
    q = start
    while q<=end:
        quarters.append(q)
        q = shift(q,1)
    # Rebuild at each dated publication. A hash-only download is never an event.
    events = set()
    for row in service.releases:
        if row["economy"]==economy and row["indicator"] in ("GDP_REAL_Q","CPI_YOY_M","ARCH_GDPC1","CN_GDP_YOY","CN_CPI_YOY"):
            stamp = publication(row.get("published_at"),row.get("timezone"))
            if stamp and (not cutoff or stamp<=cutoff):
                events.add(stamp)
    first = {}
    for stamp in sorted(events):
        q = shift(f"{stamp.year}-Q{(stamp.month-1)//3+1}",-1)
        if q not in quarters or q in first:
            continue
        vintage = service.at("as_of",stamp,economy=economy)
        inputs = prepare(vintage,economy)
        obs = study(inputs,q,stamp)
        if not obs["gaps"]:
            first[q] = dict(quarter=q,visible_at=stamp,momentum=obs["clock"]["momentum"],
                            lei=obs["indices"]["LEI"]["value"],snapshot_id=vintage.snapshot.snapshot_id,
                            phase=obs["clock"]["phase"])
    rows,samples = [],[]
    for q in quarters:
        obs = study(prepared,q,cutoff or date.today())
        sample = first.get(q,dict(quarter=q,momentum=None,lei=None,visible_at=None,phase="暂无法判断"))
        samples.append(sample)
        rows.append(dict(quarter=q,**obs["clock"],first_phase=sample["phase"],sampled_at=sample["visible_at"],
                         revised=sample["visible_at"] is not None and sample["phase"]!=obs["clock"]["phase"]))
    survey = None
    if economy=="JPN":
        survey = score([row for (ind,area,t),row in service.index.items()
                        if area==economy and start<=t<=end and ind in ("TANKAN","TANKAN_NEXT")
                        and row.get("published_at") and row["value"] is not None])
    return dict(rows=rows,turns=turns(rows),sampled_turns=turns(samples),survey=survey,
                backtest=backtest(samples,{"version":"0.9","rule":"LEI 变化方向","window":20}),
                snapshot_id=service.snapshot.snapshot_id,mode=service.snapshot.mode,as_of=cutoff)
