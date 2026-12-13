"""Small-sample logistic regression and strictly chronological scoring. No dependencies."""
from math import exp
from collections import Counter, defaultdict
from statistics import fmean, pstdev
from dataset import FINANCE, MARKET, LANGUAGE, MANAGEMENT, ALL, key, require, quarter

WARMUP = 12
RIDGE = 12.0
MODELS = {
    "financial": FINANCE, "management": FINANCE + MANAGEMENT,
    "combined": ALL, "language": LANGUAGE, "quantified": ALL + ("quantified_pct",),
    "financial_market": FINANCE + MARKET, "combined_market": ALL + MARKET
}


def sigmoid(z):
    a = exp(-abs(z))
    return (1 if z >= 0 else a)/(1+a)


def solve(H, g):
    """Solve a positive-definite Newton system by elimination."""
    n = len(g)
    a = [row + [v] for row, v in zip(H, g)]
    for i in range(n):
        pivot = a[i][i]
        require(pivot > 1e-12, "Singular information matrix.")
        a[i] = [x / pivot for x in a[i]]
        for j in range(n):
            if j != i:
                a[j] = [x-a[j][i]*y for x,y in zip(a[j], a[i])]
    return [row[-1] for row in a]


def scaled(x, mu, sd):
    return max(-3.0, min(3.0, (x-mu)/sd)) if sd > 1e-10 else 0.0


def train(xs, labels, fields):
    norm = {}
    for name in fields:
        vals = [x[name] for x in xs]
        norm[name] = (fmean(vals), pstdev(vals))
    n = len(fields)+1
    X = [[1.0]+[scaled(x[k], *norm[k]) for k in fields] for x in xs]
    X += [[1.0]+[0.0]*(n-1)]*2
    y = list(labels)+[1,0]
    beta = [0.0]*n
    for _ in range(60):
        grad = [-RIDGE*b if j else 0.0 for j,b in enumerate(beta)]
        H = [[RIDGE if j==k and j else 0.0 for k in range(n)] for j in range(n)]
        for row, obs in zip(X, y):
            p = sigmoid(sum(a*b for a,b in zip(row, beta)))
            for j, val in enumerate(row):
                grad[j] += val*(obs-p)
                weight = p*(1-p)*val
                for k,w in enumerate(row):
                    H[j][k] += weight*w
        step = solve(H, grad)
        beta = [v+d for v,d in zip(beta, step)]
        if max(map(abs,step)) < 1e-10:
            return {"intercept":beta[0],"terms":{k:[*norm[k],b] for k,b in zip(fields,beta[1:])}}
    raise ValueError("Fit failed to converge.")


def apply(model, x):
    parts = {k:b*scaled(x[k],m,s) for k,(m,s,b) in model["terms"].items()}
    return sigmoid(model["intercept"] + sum(parts.values())), parts


def history(events, labels, target):
    return sorted([e for e in events if e["ticker"]==target["ticker"] and
                   e["day"] < target["day"] and quarter(e["period"]) < quarter(target["period"]) and
                   key(e) in labels and labels[key(e)]["end"] < target["day"]], key=lambda x:x["day"])


def training(events, labels, target, policy="own"):
    """The target issuer never contributes a label to a transferred score."""
    require(policy in ("own", "fallback", "transfer"), "Unknown training policy.")
    own = history(events, labels, target)
    if policy != "transfer" and len(own) >= WARMUP:
        return "issuer", own, own[-4:]
    require(policy != "own", f"Only {len(own)} settled issuer calls. Need {WARMUP}. "
            "Use --allow-transfer for an experimental cross-company estimate or use tone.")
    groups = defaultdict(list)
    for e in events:
        if (e["ticker"] != target["ticker"] and e["day"] < target["day"] and
                key(e) in labels and labels[key(e)]["end"] < target["day"]):
            groups[e["ticker"]].append(e)
    pools = [sorted(v, key=lambda e:e["day"])[-WARMUP:]
             for _,v in sorted(groups.items()) if len(v)>=WARMUP]
    require(len(pools)>=2, "Transfer needs two other issuers with 12 settled calls each. Use tone.")
    return "transfer", [e for group in pools for e in group], [e for group in pools for e in group[-4:]]


def fit_models(past, labels, x):
    require(len(past)>=WARMUP, f"Only {len(past)} settled same-issuer observations. Need {WARMUP}.")
    xs=[r["x"] for r in past]
    y=[int(labels[key(r)]["delta"]>0) for r in past]
    fitted={}
    for name, fields in MODELS.items():
        if all(set(fields)<=row.keys() for row in xs+[x]):
            fitted[name]=train(xs,y,fields)
    return (sum(y)+1)/(len(y)+2), fitted


def forecast(events, labels, target, policy="own"):
    method, past, reference = training(events, labels, target, policy)
    base, models = fit_models(past, labels, target["x"])
    scores = {"history":base}
    for name, model in models.items():
        scores[name] = apply(model, target["x"])[0]
    spec = models["combined"]
    _, parts = apply(spec, target["x"])
    means = {k:fmean(c["x"][k] for c in reference) for k in LANGUAGE}
    typical = dict(target["x"])
    for k in LANGUAGE[1:]:
        typical[k] = means[k]
    qa_reference = apply(spec, typical)[0]
    return dict(training=method, sources=dict(Counter(e["ticker"] for e in past)),
                qa_reference=qa_reference, ticker=target["ticker"],period=target["period"],day=target["day"],n=len(past),
                last_exit=max(labels[key(e)]["end"] for e in past),scores=scores,
                direction="Outperform" if scores["combined"]>=.5 else "Do not outperform",
                prior_four=means,intercept=spec["intercept"],log_odds_contributions=parts)


def transfer_test(events, labels):
    rows=[]
    for e in sorted(events, key=lambda r:(r["day"], r["ticker"])):
        if key(e) not in labels:
            continue
        try:
            training(events,labels,e,"transfer")
        except ValueError:
            continue
        rows.append({**forecast(events,labels,e,"transfer"), **labels[key(e)]})
    require(rows, "No eligible calls for transfer evaluation.")
    return rows


def backtest(events, labels):
    output=[]
    for event in events:
        if key(event) not in labels or len(history(events,labels,event)) < WARMUP:
            continue
        pred=forecast(events,labels,event)
        output.append({**pred,**labels[key(event)]})
    require(output, "Need at least 13 settled calls to evaluate one forecast.")
    return output
