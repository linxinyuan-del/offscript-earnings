"""Investor-facing results. The historical outcome stays in a separate, optional object."""
from dataset import LANGUAGE, key
from model import forecast, training, fit_models, apply
from collections import Counter
from statistics import fmean

LABEL = dict(prepared_net="Prepared net tone",answer_shift="Answer tone minus prepared",
             answer_uncertainty="Uncertainty in answers",analyst_negative="Negative terms in questions")


def words_result(events,labels,event,mode,policy):
    method,past,ref=training(events,labels,event,policy)
    rate,fits=fit_models(past,labels,event["x"])
    prob,parts=apply(fits["language"],event["x"])
    return dict(ticker=event["ticker"],period=event["period"],day=event["day"],
                training=method,sources=dict(Counter(e["ticker"] for e in past)),mode=mode,
                last_exit=max(labels[key(e)]["end"] for e in past),n=len(past),
                evidence=event,prior_four={k:fmean(r["x"][k] for r in ref) for k in LANGUAGE},
                scores=dict(history=rate,language=prob),log_odds_contributions=parts,
                direction="Outperform" if prob>=.5 else "Do not outperform",
                warning="Language-only diagnostic. No accounting data enter this score. "
                        "The training sample covers only companies with comparable financial data. "
                        "No reliable trading advantage has been demonstrated.")


def result(events, labels, event, reveal=False, mode="replay", policy="own"):
    if "sales_b" not in event:
        return words_result(events,labels,event,mode,policy)
    p=forecast(events,labels,event,policy)
    q=p["scores"]
    p["mode"]=mode
    p["evidence"]=event
    p["score_change_pp"]=100*(q["combined"]-q["financial"])
    p["warning"]="Exploratory score. No reliable trading advantage has been demonstrated."
    if p["training"]=="transfer":
        p["warning"]="Experimental cross-company estimate. The target issuer was excluded from training. " + p["warning"]
    if reveal:
        if key(event) not in labels:
            raise ValueError("No realized outcome on file.")
        y=labels[key(event)]
        p["realized"]={**y, "correct": (y["delta"]>0)==(q["combined"]>=.5)}
    return p


def markdown(p):
    c,q=p["evidence"],p["scores"]
    x=c["x"]
    title={"scenario":"Synthetic input · illustration only", "replay":"Historical replay",
           "score":"User-supplied call"}[p["mode"]]
    if "combined" not in q:
        sources=", ".join(f"{k} ({v})" for k,v in sorted(p["sources"].items()))
        method="Experimental transfer · target excluded" if p["training"]=="transfer" else "Issuer model"
        return "\n".join([f'# {p["ticker"]} · {p["period"]} · {title}',"",
            f'**Language only · {p["direction"]} · {q["language"]:.2%} model score**',"",
            f'{method} · {sources} · last exit {p["last_exit"]}. History score {q["history"]:.2%}.',"",
            'The target is to beat the S&P 500 price index over 20 intervals from the first close after the call.',
            "","| Per 1,000 words | Call | Last four per training issuer |","|---|---:|---:|",
            *[f'| {LABEL[k]} | {x[k]:+.2f} | {p["prior_four"][k]:+.2f} |' for k in LANGUAGE],
            "",p["warning"],"",f'Transcript · {c["transcript_source"]}'])
    guide="No numerical range" if c["low"] is None else (
        f'{c["low"]:g}% to {c["high"]:g}% · gap {x["gap"]:+.2f} pp')
    section=c["stats"]
    transfer=p["training"]=="transfer"
    route="Experimental transfer · target excluded" if transfer else "Issuer model"
    detail=", ".join(f"{k} ({n})" for k,n in sorted(p["sources"].items()))
    reference="last four calls per training company" if transfer else "previous four calls"
    rows=[
      f'# {p["ticker"]} · {p["period"]} · {title}',"",
      f'**{route}** · {detail}',"",
      f'**{p["direction"]} · {q["combined"]:.2%} model score**',"",
      "The target is to beat the S&P 500 price index from the first close after the call to the close 20 sessions later.","",
      f'Call date {c["day"]} · {p["n"]} settled calls · last training exit {p["last_exit"]}.',"",
      f'The financial model scored {q["financial"]:.2%}. Including the language features changed the score '
      f'by {p["score_change_pp"]:+.2f} percentage points. The smoothed historical rate was {q["history"]:.2%}.',"",
      "## Accounting evidence","",
      "| Metric | Current | Prior year | YoY |","|---|---:|---:|---:|",
      f'| Sales (USD bn) | {c["sales_b"]:g} | {c["prior_sales_b"]:g} | {x["sales_growth"]:+.1f}% |',
      f'| Diluted EPS (USD) | {c["eps"]:.2f} | {c["prior_eps"]:.2f} | {x["eps_growth"]:+.1f}% |',"",
      f'Reported gross margin was {c["gm"]:g}%. Next-quarter guide · {guide}.',"",
      "## Language evidence","",
      f"| Measure per 1,000 words | Call | Mean of {reference} |","|---|---:|---:|"]
    for k in LANGUAGE:
        rows.append(f'| {LABEL[k]} | {x[k]:+.2f} | {p["prior_four"][k]:+.2f} |')
    rows += ["",f'Management answer net tone was {section["answer"]["net"]:+.2f} per 1,000 words. '
             f'{section["answer"]["quantified"]} of {section["answer"]["substantive"]} substantive answers contained a quantified figure. '
             "This count is descriptive. Words cannot identify private emotions.",
             "",f'Using the {reference} as the Q&A reference, the same model scores {p["qa_reference"]:.2%}. '
             'This holds the financial data and prepared remarks fixed. '
             "This is a sensitivity check only.",
             "", "## Interpretation","",p["warning"],
             "The cutoff is 50%. The score has no independent calibration. The underlying price returns exclude dividends. "
             "A positive stock return may still trail the index.",""]
    if "available_at" in c:
        rows += ["Input availability recorded at "+c["available_at"]+".",""]
    if p["mode"]!="scenario":
        rows += [f'[Financial release]({c["financial_source"]}) · [Call transcript]({c["transcript_source"]})',""]
    if "realized" in p:
        y=p["realized"]
        rows += ["## Revealed result","",
                 f'{y["entry"]} to {y["end"]} · stock minus index {y["delta"]:+.4f} pp · '
                 +("correct" if y["correct"] else "incorrect")+" direction.",""]
    return "\n".join(rows)
