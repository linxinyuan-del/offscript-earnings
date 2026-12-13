"""Help authors review role-tagged transcripts from varied vendors."""
from speech import counts, FIELDS, ROLES, tagged
from dataset import require


def prepare(text, roster):
    """Convert exact speaker headers. Unknown speakers must be reviewed."""
    require(isinstance(roster,dict) and roster, "Use a JSON mapping from speaker headers to roles.")
    labels = {s.strip().casefold():r for s,r in roster.items()}
    require(all(k and r in {"management","analyst","operator"} for k,r in labels.items()),
            "Use management, analyst or operator for each speaker.")
    qa = False
    lines = []
    for i,raw in enumerate(text.splitlines(),1):
        line = raw.strip()
        if not line:
            continue
        name,colon,body=line.partition(":")
        who=name.strip().casefold()
        if who in labels and (colon or line.casefold() in labels):
            role = labels[who]
            qa |= role=="analyst"
            if role=="management":
                role="answer" if qa else "prepared"
            lines.append(f"[{role}] {name.strip()}: {body.strip()}".rstrip())
        else:
            require(lines and not (colon and len(name.split())<=10),
                    f"Unmapped header or ambiguous text at line {i}. Check the roster and remove front matter.")
            lines.append(line)
    require(lines, "Empty call.")
    return "\n".join(lines)


def describe(text):
    groups={}
    for turn in tagged(text):
        role=turn["role"]
        if role=="operator":
            continue
        d=groups.setdefault(role,dict.fromkeys(FIELDS,0))
        for k,v in counts(turn["text"]).items():
            d[k]+=v
    require(groups and all(d["words"] for d in groups.values()), "No English speech in one or more sections.")
    for d in groups.values():
        d["net_per_1000"]=round(1000*(d["positive"]-d["negative"])/d["words"],3)
        d["uncertain_per_1000"]=round(1000*d["uncertain"]/d["words"],3)
    return {"mode":"Description only. No return forecast. Short passages can be misleading.",
            "sections":groups, "absent":[k for k in ROLES if k not in groups]}
