"""Transparent English word counts by speaker role. No third-party word lists."""
import json
import re
from collections import Counter
from pathlib import Path

WORDS = {k: frozenset(v) for k, v in json.loads(
    Path(__file__).with_name("wordlists.json").read_text(encoding="utf-8")).items()}
ROLES = ("prepared", "answer", "analyst")
TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?|[.!?,;:\n]")
NUMBER = re.compile(
    r"(?:\$\s*\d|\b\d+(?:[.,]\d+)*\s*(?:%|percent\b|basis points?\b|bps\b|million\b|billion\b|trillion\b))",
    re.I)
HEADER = re.compile(r"^\[(prepared|answer|analyst|operator)\]\s*([^:]+):\s*(.*)$", re.I)
FIELDS = ("words", "positive", "negative", "uncertain", "negated", "substantive", "quantified")


def tagged(text):
    """Parse a reviewed text export. A new speech turn starts with [role] Name:"""
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = HEADER.match(line.strip())
        if m:
            role, speaker, body = m.groups()
            rows.append(dict(role=role.lower(), speaker=speaker.strip(), text=body.strip()))
        elif not rows or line.lstrip().startswith("["):
            raise ValueError("Label each speaker with [prepared], [analyst], [answer] or [operator].")
        else:
            rows[-1]["text"] += " " + line.strip()
    return rows


def counts(text):
    """Negation suppresses a directional hit. It does not assert the opposite."""
    norm = text.lower().replace("’", "'")
    tokens = TOKEN.findall(norm)
    count = Counter()
    previous = []
    for w in tokens:
        if not w[0].isalpha():
            previous = []
            continue
        count["words"] += 1
        if w in {"but", "however", "although", "yet"}:
            previous = []
        if w in WORDS["uncertain"]:
            count["uncertain"] += 1
        direction = "positive" if w in WORDS["positive"] else "negative" if w in WORDS["negative"] else None
        if direction:
            negated = any(x in WORDS["negators"] for x in previous[-3:])
            count["negated" if negated else direction] += 1
        previous.append(w)
    count["substantive"] = int(count["words"] >= 20)
    count["quantified"] = int(count["substantive"] and bool(NUMBER.search(norm)))
    return {k: count[k] for k in FIELDS}


def extract(turns, minimum=100):
    """Return per-turn counts only. Reject unusable inputs instead of filling them with zeros."""
    if not isinstance(turns, list):
        raise ValueError("Supply a list of speaker turns.")
    rows, stage = [], "prepared"
    for i, t in enumerate(turns, 1):
        if not isinstance(t, dict):
            raise ValueError(f"Invalid turn {i}.")
        role, body = t.get("role"), t.get("text")
        if role == "operator":
            continue
        if role not in ROLES or not isinstance(body, str) or not body.strip():
            raise ValueError(f"Review the role and text at turn {i}.")
        if not isinstance(t.get("speaker"), str) or not t["speaker"].strip():
            raise ValueError(f"Missing speaker at turn {i}.")
        if role == "analyst":
            stage = "qa"
        if (role == "prepared" and stage == "qa") or (role == "answer" and stage == "prepared"):
            raise ValueError("Prepared remarks must precede the Q&A. An analyst opens the Q&A.")
        rows.append({"turn": i, "role": role, **counts(body)})
    summary(rows, minimum)
    return rows


def summary(rows, minimum=100):
    result = {}
    for role in ROLES:
        section = [r for r in rows if r["role"] == role]
        a = {k: sum(int(r[k]) for r in section) for k in FIELDS}
        if a["words"] < minimum:
            raise ValueError(f"Review the full transcript. Need at least {minimum} words in {role}.")
        if role == "answer" and not a["substantive"]:
            raise ValueError("No substantive answers found.")
        a["turns"] = len(section)
        a["net"] = 1000 * (a["positive"] - a["negative"]) / a["words"]
        a["uncertainty"] = 1000 * a["uncertain"] / a["words"]
        a["negative_rate"] = 1000 * a["negative"] / a["words"]
        result[role] = a
    return result


def features(stats):
    p, a, q = (stats[r] for r in ROLES)
    return dict(prepared_net=p["net"], answer_shift=a["net"]-p["net"],
                answer_uncertainty=a["uncertainty"], analyst_negative=q["negative_rate"],
                quantified_pct=100*a["quantified"]/a["substantive"])
