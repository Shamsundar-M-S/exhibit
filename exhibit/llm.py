"""The model reasoner: a language model drives the same tools as the engine.

The model chooses what to look at and writes the conclusion. It gets no other
power. It can only name tools that read, its conclusion must fit a fixed shape,
and code checks every claim and hands failures back for correction.
"""
from __future__ import annotations

import json
import re
import secrets
import time
from pathlib import Path

from .tools import KNOWLEDGE, Toolbox
from .verify import check_cause, check_claim

PROMPT = (Path(__file__).parent / "prompts" / "investigator.md").read_text("utf-8")
MAX_TURNS, MAX_CALLS, MAX_FIXES, MAX_PER_REPLY = 16, 60, 2, 12
MAX_SECONDS = 1200        # checked between replies; each reply has its own limit in providers.py


class OutOfBudget(RuntimeError):
    """The model used its replies or its time without a usable conclusion."""


_KEEP = ("id", "kind", "time", "component", "source", "text", "count", "earlier_count", "onset", "abnormal", "metric", "recent",
         "instruction_like_text", "samples", "gap")
_LIST, _TEXT = ("reasons", "causal_chain", "hypotheses", "gaps", "actions"), ("title", "detail", "risk", "impact", "validation", "rollback")


def parse_reply(text: str) -> dict:
    """Take the outermost JSON object from a reply."""
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        raise ValueError("the reply held no JSON object")
    out = json.loads(text[a:b + 1])
    if not isinstance(out, dict):
        raise ValueError("the reply must be one JSON object")
    return out


def _slim(result) -> object:
    rows = result if isinstance(result, list) else [result]
    out = []
    for r in rows[:40]:
        r = {k: v for k, v in r.items() if k in _KEEP} if "id" in r else r
        if len(r.get("text", "")) > 1500:
            r["text"] = r["text"][:1500] + " [shortened, use search for more]"
        out.append(r)
    return out + ([{"note": f"{len(rows) - 40} more not shown, narrow the request"}] if len(rows) > 40 else [])


def _shape_problems(c: dict) -> list[str]:
    p = []
    if c.get("verdict") not in ("real_incident", "false_alarm", "inconclusive"):
        p.append("verdict must be real_incident, false_alarm or inconclusive")
    if c.get("status") not in ("established", "probable", "not_established"):
        p.append("status must be established, probable or not_established")
    if isinstance(c.get("confidence"), bool) or not isinstance(c.get("confidence"), (int, float)) or not 0 <= c["confidence"] <= 1:
        p.append("confidence must be a number from 0 to 1")
    if not isinstance(c.get("root_cause"), dict):
        p.append("root_cause must be a claim")
    p += [f"{k} must be a list of objects" for k in _LIST if not isinstance(c.get(k, []), list) or any(not isinstance(x, dict) for x in c.get(k, []))]
    if c.get("failure_class") is not None and not re.fullmatch(r"[a-z][a-z0-9_]{2,40}", str(c["failure_class"])):
        p.append("failure_class must be a short snake_case name or null")
    if not c.get("actions"):
        p.append("actions must hold at least one proposal")
    return p


def investigate(tb: Toolbox, provider, note: str | None = None) -> dict:
    """Run the loop and return the model's conclusion, shape-checked but not yet verified."""
    fence = secrets.token_hex(6)                           # evidence cannot forge a closing tag it cannot guess
    wrap = lambda o: f"<evidence id=\"{fence}\">\n{json.dumps(o, ensure_ascii=False, default=str)}\n</evidence id=\"{fence}\">"
    provider.start(PROMPT)
    signal = tb.call("search", query=re.escape(str(tb.case.signal["message"])[:60]), kind="doc", limit=1)
    text = ("Investigate this signal.\n\nFailure classes: " + "; ".join(f"{k} ({v['title']})" for k, v in KNOWLEDGE.items()) + "\n\n" +
            wrap({"signal": _slim(signal), "overview": tb.call("overview")}))
    if note:
        text += f"\n\nAn engineer sent the last revision back with this note. Address it: {json.dumps(note)}"
    calls = fixes = strays = 0
    began = time.monotonic()
    for turn in range(1, MAX_TURNS + 1):
        if time.monotonic() - began > MAX_SECONDS:
            raise OutOfBudget(f"the model did not conclude within {MAX_SECONDS // 60} minutes")
        try:
            reply = parse_reply(provider.send(text))
        except ValueError as e:
            strays += 1
            if strays > 3:
                raise RuntimeError("the model did not follow the reply format") from e
            text = f"That reply could not be read: {e}. Send one JSON object as described."
            continue
        tb.note("model", str(reply.get("thought") or "(no comment)")[:700])
        if isinstance(reply.get("conclude"), dict):
            c = reply["conclude"]
            problems = _shape_problems(c)
            if not problems:
                problems += [f"root_cause: {b}" for b in check_cause(c, tb)]
                for part, items in (("reasons", c.get("reasons", [])), ("causal_chain", c.get("causal_chain", []))):
                    problems += [f"{part}[{i}]: {b}" for i, x in enumerate(items) for b in check_claim(x, tb)]
            if not problems or fixes >= MAX_FIXES:
                if _shape_problems(c):
                    raise RuntimeError("the model's conclusion never fitted the required shape")
                return c
            fixes += 1
            tb.note("verifier", f"Conclusion sent back with {len(problems)} problem(s): " + "; ".join(problems)[:600])
            text = "The evidence check found problems. Fix or drop these claims and conclude again:\n- " + "\n- ".join(problems[:20])
            continue
        actions = reply.get("actions") if isinstance(reply.get("actions"), list) else []
        results = []
        for a in actions[:MAX_PER_REPLY]:
            name = a.get("tool") if isinstance(a, dict) else None
            calls += 1
            try:
                if calls > MAX_CALLS:
                    raise ValueError("the tool budget is used up, conclude now")
                results.append({"tool": name, "result": _slim(tb.call(str(name), **(a.get("args") or {})))})
            except (ValueError, TypeError, AttributeError) as e:
                results.append({"tool": name, "error": str(e)[:200]})
        if len(actions) > MAX_PER_REPLY:                   # say so, or the model takes the silence for missing evidence
            results.append({"error": f"only the first {MAX_PER_REPLY} requests of a reply are run. Not run, ask again if needed: "
                                     + ", ".join(str(a.get("tool") if isinstance(a, dict) else a)[:40] for a in actions[MAX_PER_REPLY:])})
        left = MAX_TURNS - turn
        text = (wrap(results) if results else "No action was given.") + (f"\n\n{left} replies left. Conclude soon." if left <= 4 else "")
    raise OutOfBudget(f"the model did not conclude within {MAX_TURNS} replies")


def complete(c: dict, base: dict) -> dict:
    """Join the model's judgement with the parts that code derives from evidence alone."""
    s = lambda v: str(v or "")
    return {**base, "verdict": c["verdict"], "failure_class": c.get("failure_class"), "component": c.get("component"), "status": c["status"],
            "confidence": round(min(float(c["confidence"]), 0.95), 2), "confidence_basis": [s(x).rstrip(".") for x in c.get("confidence_basis") or []] or ["Stated by the model"],
            "reasons": c.get("reasons", []), "root_cause": c["root_cause"], "causal_chain": c.get("causal_chain", []),
            "hypotheses": [{"id": f"H{i}", "statement": s(h.get("statement")), "failure_class": h.get("failure_class"), "status": s(h.get("status")),
                            "why": s(h.get("why")), "evidence": [s(e) for e in h.get("evidence") or []]} for i, h in enumerate(c.get("hypotheses", []), 1)],
            "gaps": [{"missing": s(g.get("missing")).rstrip("."), "why_it_matters": s(g.get("why_it_matters")), "evidence": None} for g in c.get("gaps", [])],
            "actions": [{**{k: s(a.get(k)) or "Not stated." for k in _TEXT}, **({"prerequisite": s(a["prerequisite"])} if a.get("prerequisite") else {})} for a in c["actions"]],
            "withheld": [],                                # the engine's reasons belong to the engine's proposals
            "where": base.get("where", {}) if base.get("where", {}).get("evidence") in [x.get("evidence") for x in c["root_cause"].get("citations") or [] if isinstance(x, dict)] else {},
            "proposed_change": s(c["proposed_change"]) if c.get("proposed_change") else None,
            "severity": "none" if c["verdict"] == "false_alarm" else base["severity"] if base["severity"] != "none" else "unknown"}
