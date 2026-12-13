#!/usr/bin/env python3
"""Command-line interface. All inputs are local. No network calls."""
import argparse
import json
from pathlib import Path
from dataset import ROOT, read, parse_new, key, grade, records, require
from model import backtest, transfer_test
from ingest import prepare, describe
from report import result, markdown
from research import report, export, csv_out


def file_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def output(item):
    print(json.dumps(item, ensure_ascii=False, indent=2, allow_nan=False))


def rebuild(manifest, dest):
    """Create an issuer archive in a new directory from reviewed calls and precomputed labels."""
    inputs=file_json(manifest)
    require(isinstance(inputs,list) and len(inputs)>0,"Supply a JSON array of call records.")
    events, trades, speech = [], [], []
    keys=set()
    for row in inputs:
        event, turns = parse_new(row)
        require(key(event) not in keys,"Duplicate issuer and period.")
        keys.add(key(event))
        base={"ticker":event["ticker"],"period":event["period"]}
        events.append({**{k:event[k] for k in ("ticker","period","day","sales_b","prior_sales_b",
            "eps","prior_eps","gm","low","high","financial_source","transcript_source","available_at")},
            "asof":event.get("asof"),"m20":event["x"].get("m20"),"vol":event["x"].get("vol")})
        speech.extend({**base,"source_line":None,**t} for t in turns)
        obs=row["outcome"]
        trades.append({**base,**{k:obs[k] for k in ("entry","end","delta")}})
    require(not dest.exists(), "Choose a new output folder.")
    from tempfile import TemporaryDirectory
    import shutil
    with TemporaryDirectory() as tmp:
        for name,data in [("events",events),("speech",speech),("outcomes",trades)]:
            csv_out(Path(tmp)/(name+".csv"),data)
        read(Path(tmp))
        shutil.copytree(tmp,dest)
    print(f"Wrote {len(events)} calls to {dest}.")


def frozen_score(event, mode, policy):
    """Apply last fitted coefficients without distributing individual observations."""
    from model import apply
    from dataset import quarter
    library=file_json(ROOT/"models.json")
    t=event["ticker"]
    own=t in library and t!="transfer"
    require(own or policy=="fallback","No company model. Supply --data or explicitly opt in with --allow-transfer.")
    info=library[t if own else "transfer"]
    fit=info["model"]
    require(event["day"]>fit["cutoff"],"Use a date after "+fit["cutoff"]+" or use --data with your own history.")
    if own:
        require(quarter(event["period"])>quarter(info["period"]),"Use a later fiscal quarter.")
    x=event["x"]
    full="sales_b" in event
    primary="combined" if full else "language"
    spec=fit["fits"][primary]
    score,parts=apply(spec,x)
    per_source=fit["n"]//len(fit["sources"])
    scores={"history":fit["base"],primary:score}
    p=dict(ticker=t,period=event["period"],day=event["day"],n=fit["n"],mode=mode,
           scores=scores,evidence=event,prior_four=fit["recent"],last_exit=fit["cutoff"],
           training="issuer" if own else "transfer",sources={k:per_source for k in fit["sources"]},
           direction="Outperform" if score>=.5 else "Do not outperform",
           log_odds_contributions=parts,intercept=spec["intercept"])
    if full:
        for k in ["financial","management","language"]:
            scores[k]=apply(fit["fits"][k],x)[0]
        p["score_change_pp"]=100*(score-scores["financial"])
        ref={**x,**fit["recent"],"prepared_net":x["prepared_net"]}
        p["qa_reference"]=apply(spec,ref)[0]
    p["warning"]=("" if full else "Language-only diagnostic. ")+("" if own else "Experimental transfer. Target excluded. ")+"Frozen research model. The score is uncalibrated and no trading advantage has been established."
    return p


def new_call(raw, text, events, labels, policy, mode="score", language_only=False):
    require(not {"outcome","end","delta","entry","realized","won"}.intersection(raw),
            "Remove outcomes before scoring.")
    target,_=parse_new(raw,text,scenario=mode=="scenario",language_only=language_only)
    if events is None:
        return frozen_score(target,mode,policy)
    if mode=="score":
        from dataset import quarter
        for e in events:
            if e["ticker"]==target["ticker"]:
                require(e["day"]<target["day"] and quarter(e["period"])<quarter(target["period"]),
                        "Use a later quarter for a new score. Use replay or scenario for earlier calls.")
    return result(events,labels,target,mode=mode,policy=policy)


def main():
    parser=argparse.ArgumentParser(description="OffScript · 20-session relative price forecasts")
    parser.add_argument("--data",default=None,type=Path,help="Research archive directory")
    sub=parser.add_subparsers(dest="mode",required=True)
    for name in ["replay","score","scenario"]:
        cmd=sub.add_parser(name)
        cmd.add_argument("--json",action="store_true",help="Machine-readable output")
        if name=="replay":
            cmd.add_argument("period")
            cmd.add_argument("--ticker",default="AAPL")
            cmd.add_argument("--reveal",action="store_true")
        else:
            cmd.add_argument("input",type=Path)
            cmd.add_argument("--text",type=Path,help="Optional role-tagged UTF-8 text")
            cmd.add_argument("--language-only",action="store_true",help="Use only wording on a complete English earnings call")
            cmd.add_argument("--allow-transfer",action="store_true",help="If own history is short, use two or more other firms")
    cmd=sub.add_parser("prepare",help="Map speaker headers using a reviewed roster")
    cmd.add_argument("raw",type=Path)
    cmd.add_argument("roster",type=Path)
    cmd=sub.add_parser("tone",help="Describe tagged English text without fitting a model")
    cmd.add_argument("text",type=Path)
    cmd=sub.add_parser("batch",help="Score a JSON array of calls with embedded turns")
    cmd.add_argument("input",type=Path)
    cmd.add_argument("--allow-transfer",action="store_true")
    cmd=sub.add_parser("transfer-test",help="Leave each target company out of training")
    cmd.add_argument("--out",type=Path)
    cmd=sub.add_parser("backtest")
    cmd.add_argument("--ticker",default="AAPL")
    cmd.add_argument("--out",type=Path,help="Write the three result CSV files")
    cmd=sub.add_parser("grade")
    cmd.add_argument("day")
    cmd.add_argument("stock")
    cmd.add_argument("index")
    cmd=sub.add_parser("build")
    cmd.add_argument("manifest",type=Path)
    cmd.add_argument("directory",type=Path)
    a=parser.parse_args()
    if a.mode=="prepare":
        return print(prepare(a.raw.read_text(encoding="utf-8-sig"), file_json(a.roster)))
    if a.mode=="tone":
        return output(describe(a.text.read_text(encoding="utf-8-sig")))
    if a.mode=="build":
        return rebuild(a.manifest,a.directory)
    if a.mode=="grade":
        return output(grade(a.day,records(a.stock),records(a.index)))
    if a.mode in {"backtest","transfer-test","replay"}:
        require(a.data is not None,"Supply --data DIRECTORY before the command. The public edition omits study rows.")
    events,labels=read(a.data) if a.data is not None else (None,None)
    policy="fallback" if getattr(a,"allow_transfer",False) else "own"
    if a.mode=="batch":
        records_in=file_json(a.input)
        require(isinstance(records_in,list) and records_in,"Supply a non-empty JSON array.")
        items=[]
        for i,record in enumerate(records_in,1):
            try:
                one=new_call(record,None,events,labels,policy)
                items.append(dict(index=i,result=one))
            except (ValueError,TypeError,KeyError,AttributeError) as err:
                items.append(dict(index=i,error=str(err)))
        return output(items)
    if a.mode=="transfer-test":
        rows=transfer_test(events,labels)
        if a.out:
            export(events,rows,a.out)
        for t in sorted(set(e["ticker"] for e in rows)):
            print("Held out",t)
            print(report([r for r in rows if r["ticker"]==t]))
        print("Pooled descriptive results · calendar windows can overlap")
        return print(report(rows,interval=False))
    if a.mode=="backtest":
        chosen=[e for e in events if e["ticker"]==a.ticker.upper()]
        rows=backtest(chosen,labels)
        if a.out:
            export(chosen,rows,a.out)
        return print(report(rows))
    if a.mode=="replay":
        found=[c for c in events if key(c)==(a.ticker.upper(),a.period.upper())]
        require(len(found)==1, "Call not found in this archive.")
        item=result(events,labels,found[0],a.reveal)
    else:
        text=a.text.read_text(encoding="utf-8-sig") if a.text else None
        item=new_call(file_json(a.input),text,events,labels,policy,a.mode,a.language_only)
    output(item) if a.json else print(markdown(item))


if __name__=="__main__":
    try:
        main()
    except (KeyError,ValueError,TypeError,OSError,AttributeError) as error:
        raise SystemExit(f"Cannot complete request · {error}") from None
