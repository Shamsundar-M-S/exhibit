"""Checks every claim against the ledger before an engineer sees it.

The checks are mechanical and the same for both reasoners. A claim that fails
is removed and listed in the package, never repaired in silence. If the root
cause itself fails, the package says that no root cause was established.
"""
from __future__ import annotations

import hashlib
import re

from .evidence import parse_ts
from .tools import Toolbox

_NUMBER = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?Z?|(?<!\d)\d\d?:\d\d(?!\d)(?::\d\d)?|\d[\d,]*\.?\d*")
_COMMIT = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b|(?<=[Cc]ommit )[0-9a-f]{7,40}\b")
_squash = lambda s: re.sub(r"\s+", " ", s).strip().lower()


def _numbers(text: str) -> set[str]:
    """Figures specific enough to be worth checking: times, decimals, and anything of three digits or more."""
    out = set()
    for n in _NUMBER.findall(text):
        n = n.replace(",", "").rstrip(".")
        if "T" in n or ":" in n or "." in n or len(n) >= 3:
            out.add(n.removesuffix("Z"))
    return out


def check_exhibit(eid: str, tb: Toolbox) -> str | None:
    """Return a problem with the exhibit itself, or None."""
    e = tb.ledger.get(eid)
    if e is None:
        return f"{eid} was never retrieved in this investigation"
    if e["type"] == "record":
        r = next((r for r in tb.case.records if r.source == e["source"] and r.text == e["text"]), None)
        if r is None or hashlib.sha256(e["text"].encode()).hexdigest()[:16] != e["sha256_16"]:
            return f"{eid} no longer matches its source record"
    elif tb.recompute(e["recipe"]) != e["text"]:
        return f"{eid} cannot be recomputed from the source rows"
    return None


def check_claim(c: dict, tb: Toolbox) -> list[str]:
    if not isinstance(c, dict) or not str(c.get("statement", "")).strip():
        return ["the claim has no statement"]
    cites = [x for x in c.get("citations") or [] if isinstance(x, dict)]
    if not cites:
        return ["no evidence is cited"]
    problems, seen = [], ""
    for x in cites:
        bad = check_exhibit(str(x.get("evidence")), tb)
        if bad:
            problems.append(bad)
            continue
        e = tb.ledger[x["evidence"]]
        if e.get("instruction_like_text"):
            problems.append(f"{e['id']} contains text that tries to instruct the reader, so it cannot support a claim")
        if x.get("quote") and _squash(str(x["quote"])) not in _squash(e["text"]):
            problems.append(f"the quote attributed to {e['id']} is not in it")
        seen += f" {e['text']} {e['time'] or ''}"
    if not problems:
        have = seen.replace(",", "")
        # A whole figure must match: 715 is not supported by 7150, though 7150 is by 7150.3.
        loose = sorted(n for n in _numbers(c["statement"]) if not re.search(rf"(?<!\d){re.escape(n)}(?!\d)", have))
        if loose:
            problems.append(f"figures not found in the cited evidence: {', '.join(loose)}")
        ghosts = sorted(g for g in set(_COMMIT.findall(c["statement"])) if g not in have)   # a shortened hash is fine
        if ghosts:
            problems.append(f"identifiers not found in the cited evidence: {', '.join(ghosts)}")
        near = _mentioned(have, tb) | {tb.ledger[x["evidence"]]["component"] for x in cites}
        near |= {n for c0 in list(near) if c0 for way in ("up", "down") for n in tb.case.reach(c0, way)}
        far = sorted(_mentioned(c["statement"], tb) - near - {tb.case.signal["component"]})
        if far:
            problems.append(f"the cited evidence has nothing to do with {', '.join(far)}")
    return problems


def _mentioned(text: str, tb: Toolbox) -> set[str]:
    """Components named in a text. A name that is an ordinary word proves nothing, so it is skipped."""
    low = text.lower()
    return {c for c in tb.case.components if re.search(r"[-_.\d]", c) and re.search(rf"(?<![\w-]){re.escape(c.lower())}(?![\w-])", low)}


def check_cause(finding: dict, tb: Toolbox) -> list[str]:
    """A root cause must do more than cite real records: they must be about its component, and come before the trouble."""
    c = finding.get("root_cause")
    problems = check_claim(c, tb)
    if problems or finding.get("verdict") != "real_incident" or finding.get("status") == "not_established":
        return problems
    cited = [tb.ledger[x["evidence"]] for x in c["citations"] if isinstance(x, dict)]
    text = " ".join(f"{e['text']} {e['component'] or ''}" for e in cited).lower()
    where = str(finding.get("component") or "").lower()
    about = lambda s: set(re.findall(r"[a-z]{5,}", s.lower())) - {"cause", "caused", "trouble", "failed", "failure", "incident", "error", "errors", "commit", "change"}
    if where not in text or not where:
        if not (_mentioned(c["statement"], tb) & _mentioned(text, tb)) and len(about(c["statement"]) & about(text)) < 2:
            problems.append("the cited evidence shares nothing with the cause it is said to support")
    times = lambda kinds: [t for e in cited if e["kind"] in kinds and e["type"] == "record" and (t := parse_ts(e["time"]))]
    made, seen = times(("change", "schema")), times(("log", "run"))
    if made and min(made) > tb.now + 60:
        problems.append("the change cited as the cause was made after the alert")
    elif made and seen and min(made) > min(seen) + 60:
        problems.append("the change cited as the cause came after the failure cited with it")
    return problems


def _fill_quotes(c: dict, tb: Toolbox) -> None:
    for x in c["citations"]:
        x.setdefault("quote", " ".join(tb.ledger[x["evidence"]]["text"].split())[:180])


def verify(finding: dict, tb: Toolbox) -> tuple[dict, list[dict]]:
    """Return the finding with unsupported claims removed, and the list of removals."""
    removed, checked = [], 0
    for part in ("reasons", "causal_chain"):
        keep = []
        for c in finding.get(part) or []:
            checked += 1
            bad = check_claim(c, tb)
            if bad:
                removed.append({"where": part, "claim": c.get("statement") if isinstance(c, dict) else str(c), "problems": bad})
            else:
                _fill_quotes(c, tb)
                keep.append(c)
        finding[part] = keep
    checked += 1
    bad = check_cause(finding, tb)
    if bad:
        removed.append({"where": "root_cause", "claim": (finding.get("root_cause") or {}).get("statement"), "problems": bad})
        finding.update(status="not_established", confidence=min(finding.get("confidence") or 0, 0.3), root_cause={
            "statement": "No root cause is stated, because the proposed one failed the evidence check.", "kind": "inference", "citations": []},
            proposed_change=None, where={}, withheld=[])
        if finding.get("verdict") == "real_incident":      # no cause, so nothing to correct yet
            finding["actions"] = [{"title": "Collect the missing evidence before changing anything",
                                   "detail": "The proposed cause failed the evidence check, so every fix built on it is withheld.",
                                   "risk": "The symptom continues while evidence is gathered.", "impact": "Avoids a fix aimed at the wrong cause.",
                                   "validation": "Investigate again with the new evidence.", "rollback": "Not applicable: this changes no system."}]
        if finding.get("verdict") == "false_alarm":        # nothing left to excuse the alert, so it is not excused
            finding.update(verdict="inconclusive", severity="unknown", severity_basis="The case for a false alarm failed the evidence check.")
    else:
        _fill_quotes(finding["root_cause"], tb)
    for h in finding.get("hypotheses") or []:
        h["evidence"] = [e for e in h.get("evidence") or [] if e in tb.ledger]
    finding["claims_checked"] = checked
    return finding, removed
