"""Inputs stay separate from realized returns. A model never reads a transcript URL."""
import csv
import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from math import isfinite
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from speech import extract, features, summary, tagged, FIELDS, ROLES

ROOT = Path(__file__).resolve().parent
FINANCE = ("sales_growth", "eps_growth", "margin", "gap", "missing")
MARKET = ("m20", "vol")
MANAGEMENT = ("prepared_net", "answer_shift", "answer_uncertainty")
LANGUAGE = MANAGEMENT + ("analyst_negative",)
ALL = FINANCE + LANGUAGE


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(x, name):
    if isinstance(x, bool) or x is None:
        raise ValueError("Expected a finite number for " + name)
    try:
        y = float(x)
    except (TypeError, ValueError):
        raise ValueError("Expected a finite number for " + name) from None
    require(isfinite(y), "Invalid " + name)
    return y


def day(x):
    require(isinstance(x, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x)), "Use YYYY-MM-DD.")
    date.fromisoformat(x)
    return x


def quarter(period):
    m = re.fullmatch(r"FY(\d{4})Q([1-4])", str(period))
    require(m is not None, "Use FYyyyyQn, for example FY2025Q3.")
    return int(m[1])*4+int(m[2])


def check_url(x):
    require(isinstance(x, str) and urlsplit(x).scheme == "https" and urlsplit(x).hostname
            and not any(t.isspace() for t in x), "Supply a verifiable HTTPS source.")
    return x


def key(row):
    return row["ticker"], row["period"]


def make_event(r, stats):
    """Whitelist inputs. Realized outcomes and any extraneous fields are discarded."""
    ticker = r["ticker"]
    require(isinstance(ticker, str) and re.fullmatch(r"[A-Z][A-Z0-9.-]{0,11}", ticker), "Invalid ticker.")
    quarter(r["period"])
    out = dict(ticker=ticker, period=r["period"], day=day(r["day"]), stats=stats)
    for k in ("financial_source", "transcript_source"):
        out[k] = check_url(r[k])
    for k in ("sales_b", "prior_sales_b", "eps", "prior_eps", "gm"):
        out[k] = number(r[k], k)
    for k in ("low", "high"):
        out[k] = None if r[k] in ("", None) else number(r[k], k)
    require(out["prior_sales_b"] > 0 and out["sales_b"] > 0 and out["prior_eps"] > 0,
            "Positive current/prior sales and positive prior-year EPS required for this specification.")
    require(-100 <= out["gm"] <= 100, "Bad gross margin in percent.")
    lo, hi = out["low"], out["high"]
    require((lo is None and hi is None) or
            (lo is not None and hi is not None and -100 <= lo <= hi <= 100),
            "Review the guide. Supply ordered bounds or two nulls.")
    out["x"] = dict(sales_growth=100*(out["sales_b"]/out["prior_sales_b"]-1),
                    eps_growth=100*(out["eps"]/out["prior_eps"]-1), margin=out["gm"],
                    gap=0.0 if lo is None else (lo+hi)/2-out["gm"],
                    missing=int(lo is None), **features(stats))
    if any(r.get(k) not in (None, "") for k in ("asof", *MARKET)):
        out["asof"] = day(r["asof"])
        require(1 <= (date.fromisoformat(out["day"])-date.fromisoformat(out["asof"])).days <= 7,
                "Market features must end on the prior session.")
        out["x"].update({k: number(r[k], k) for k in MARKET})
        require(out["x"]["vol"] >= 0 and out["x"]["m20"] > -100, "Bad benchmark features.")
    require(all(isfinite(v) for v in out["x"].values()), "Check growth denominators.")
    return out


def parse_new(r, text=None, scenario=False, language_only=False):
    require(r.get("complete") is True, "Confirm a complete, reviewed English call.")
    require(r.get("language") == "en", "Only English calls are supported.")
    if not language_only:
        require(r.get("accounting_checked") is True, "Verify GAAP sales, EPS and comparable prior periods.")
        require(r.get("guide_checked") is True, "Check whether numeric next-quarter gross margin was issued.")
    if not scenario:
        require(not r.get("illustrative"), "Synthetic input. Use the scenario command only.")
        clock = datetime.fromisoformat(r["available_at"].replace("Z","+00:00"))
        require(clock.utcoffset() is not None, "Use a timezone-aware availability timestamp.")
        local = clock.astimezone(ZoneInfo("America/New_York"))
        require(local.date().isoformat() == day(r["day"]), "Delayed transcript. Re-anchor the entry and retrain.")
    if text is not None:
        require("turns" not in r, "Choose either a text file or JSON turns.")
    turns = tagged(text) if text is not None else r.get("turns")
    rows = extract(turns)
    if language_only:
        ticker=r["ticker"]
        require(isinstance(ticker,str) and re.fullmatch(r"[A-Z][A-Z0-9.-]{0,11}",ticker), "Invalid ticker.")
        quarter(r["period"])
        stats=summary(rows)
        out=dict(ticker=ticker,period=r["period"],day=day(r["day"]),stats=stats,x=features(stats),
                 transcript_source=check_url(r["transcript_source"]))
    else:
        out = make_event(r, summary(rows))
    if not scenario:
        out["available_at"] = r["available_at"]
    return out, rows


def records(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read(folder=ROOT/"data"):
    folder = Path(folder)
    texts, labels, events = defaultdict(list), {}, []
    for row in records(folder/"speech.csv"):
        require(row["role"] in ROLES, "Unknown speaker group.")
        vals = {k: int(row[k]) for k in FIELDS}
        require(min(vals.values()) >= 0 and vals["quantified"] <= vals["substantive"] <= 1
                and vals["positive"]+vals["negative"] <= vals["words"]
                and vals["uncertain"] <= vals["words"], "Invalid word counts.")
        bucket = texts[key(row)]
        require(not bucket or int(row["turn"]) > int(bucket[-1]["turn"]), "Duplicate or reversed turn.")
        bucket.append(row)
    for r in records(folder/"events.csv"):
        events.append(make_event(r, summary(texts[key(r)])))
    index = {key(e): e for e in events}
    require(len(events) == len(index) and set(texts) == set(index), "Duplicate or unmatched call.")
    for r in records(folder/"outcomes.csv"):
        k = key(r)
        require(k in index and k not in labels, "Unknown or duplicate outcome.")
        require(index[k]["day"] < day(r["entry"]) < day(r["end"]), "Check entry and exit dates.")
        labels[k] = dict(entry=r["entry"], end=r["end"], delta=number(r["delta"], "delta"))
    events.sort(key=lambda e: (e["ticker"], e["day"]))
    for a, b in zip(events, events[1:]):
        if a["ticker"] == b["ticker"]:
            require(a["day"] < b["day"] and quarter(a["period"]) < quarter(b["period"]), "Bad call order.")
    return events, labels


def grade(call_day, stock_rows, index_rows):
    """Check matched tails against a user-supplied complete exchange-session index."""
    day(call_day)
    def window(series):
        past = ""
        prices = []
        for row in series:
            d, p = day(row["date"]), number(row["close"], "close")
            require(p > 0 and d > past and date.fromisoformat(d).weekday() < 5,
                    "Supply sorted, unique weekday price rows with positive closes.")
            past = d
            if d > call_day:
                prices.append((d, p))
            if len(prices) == 21:
                break
        require(len(prices) == 21, "Outcome pending. Need 21 post-call closes.")
        return prices
    a, b = window(stock_rows), window(index_rows)
    require([d for d,p in a] == [d for d,p in b], "Unmatched stock and index sessions.")
    dates = [date.fromisoformat(x) for x in [call_day]+[d for d,p in a]]
    require(max(y-x for x,y in zip(dates, dates[1:])) <= timedelta(days=7), "Suspicious session gap.")
    gap = 100*(a[-1][1]/a[0][1]-b[-1][1]/b[0][1])
    return dict(entry=a[0][0], end=a[-1][0], delta=gap, won=gap>0)
