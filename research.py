"""Descriptive evaluation. Keep overlapping subsets separate."""
import csv
from math import sqrt
from random import Random
from statistics import fmean
from pathlib import Path


def compare(rows):
    y=[r["delta"]>0 for r in rows]
    n,w=len(rows),sum(y)
    names=["always"]+[k for k in rows[0]["scores"] if all(k in r["scores"] for r in rows)]
    results={}
    for name in names:
        p=[1 if name=="always" else r["scores"][name] for r in rows]
        wins=sum(v>=.5 and b for v,b in zip(p,y))
        losses=sum(v<.5 and not b for v,b in zip(p,y))
        results[name]=dict(n=n,correct=wins+losses,accuracy=(wins+losses)/n,
            wins=w,win_hits=wins,losses=n-w,loss_hits=losses,
            balanced=(wins/w+losses/(n-w))/2 if 0<w<n else None,
            brier=fmean((v-b)**2 for v,b in zip(p,y)) if name!="always" else None)
    return results


def paired(rows,block=4,draws=4000):
    rng=Random(3407)
    diff=[]
    for r in rows:
        f,c=r["scores"]["financial"],r["scores"]["combined"]
        y=int(r["delta"]>0)
        diff.append((c-y)**2-(f-y)**2)
    n=len(rows)
    samples=[]
    if n>=2*block:
        for _ in range(draws):
            sub=[]
            while len(sub)<n:
                j=rng.randrange(n-block+1)
                sub.extend(diff[j:j+block])
            samples.append(fmean(sub[:n]))
        samples.sort()
    return {"change":fmean(diff),"interval":[samples[int(draws*p)] for p in (.025,.975)] if samples else None}


def csv_out(path,table):
    with Path(path).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,list(table[0]),lineterminator="\n")
        w.writeheader()
        for row in table:
            w.writerow({k:round(v,9) if type(v) is float else v for k,v in row.items()})


def groups(rows):
    yield "all",rows
    for name,lo,hi in [("FY2012-2020",2012,2020),("FY2021-2026",2021,2026)]:
        sub=[r for r in rows if lo<=int(r["period"][2:6])<=hi]
        if sub and len(sub)<len(rows):
            yield name,sub


def export(events, rows, dest):
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=True)
    csv_out(dest/"metrics.csv",[dict(sample=g,model=k,**m) for g,block in groups(rows) for k,m in compare(block).items()])
    keys=("ticker","period","day","last_exit","n","entry","end","delta","direction")
    csv_out(dest/"forecasts.csv",[{**{k:r[k] for k in keys},**{m:r["scores"].get(m) for m in sorted(set().union(*(t["scores"] for t in rows)))}} for r in rows])
    fields=sorted(set().union(*(e["x"] for e in events)))
    csv_out(dest/"features.csv",[dict(ticker=e["ticker"],period=e["period"],day=e["day"],
                                      **{k:e["x"].get(k) for k in fields}) for e in events])


def report(rows,interval=True):
    lines=["Model                 Correct    Brier    Balanced    Non-wins found"]
    for name,m in compare(rows).items():
        b="    --" if m["brier"] is None else f'{m["brier"]:.4f}'
        bal="    --" if m["balanced"] is None else f'{m["balanced"]:.1%}'
        lines.append(f'{name:20} {m["correct"]:>3}/{m["n"]:<4}  {b}   {bal:>7}       {m["loss_hits"]}/{m["losses"]}')
    paired_result=paired(rows)
    lines.append(f'Combined minus financial Brier = {paired_result["change"]:+.5f}. Lower is better.')
    if interval and paired_result["interval"]:
        lo,hi=paired_result["interval"]
        lines.append(f'Descriptive 95% paired block interval [{lo:+.5f}, {hi:+.5f}].')
    lines.append("Historical exploration only. No prospective test or trading recommendation.")
    return "\n".join(lines)
