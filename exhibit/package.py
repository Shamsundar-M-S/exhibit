"""Builds the approval package in JSON and in readable form."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import __version__
from .evidence import iso
from .tools import KNOWLEDGE, Toolbox

SCHEMA = "exhibit.approval-package/2"
PROPOSED = "PROPOSED - NOT APPLIED"
STATUS_TEXT = {"established": "Established", "probable": "Probable, needs confirmation", "not_established": "Not established"}
VERDICT_TEXT = {"real_incident": "Real incident", "false_alarm": "False alarm", "inconclusive": "Cannot tell from the evidence supplied"}


def digest(pkg: dict) -> str:
    body = {k: v for k, v in pkg.items() if k != "package_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def level(conf: float) -> str:
    return "high" if conf >= 0.8 else "medium" if conf >= 0.5 else "low"


def build(case_id: str, revision: int, finding: dict, removed: list[dict], tb: Toolbox, reasoner: dict, fingerprint: str,
          second: dict | None = None, reviewer_note: str | None = None, previous: dict | None = None) -> dict:
    cited: list[str] = []

    def use(ids):
        cited.extend(i for i in ids if i in tb.ledger and i not in cited)
    for c in [finding["root_cause"], *finding["reasons"], *finding["causal_chain"]]:
        use(x["evidence"] for x in c["citations"])
    for t in finding["timeline"]:
        use([t["evidence"]])
    for h in finding["hypotheses"]:
        use(h["evidence"])
    use(g["evidence"] for g in finding["gaps"] if g.get("evidence"))
    hostile = [e for e in tb.case.records if e.injection]
    alerts = [{"source": r.source, "evidence": tb.cite(r), "matched": list(r.injection)[:3], "component": r.component} for r in hostile[:10]]
    use(a["evidence"] for a in alerts)
    for c in finding.get("measured", []):
        use(x["evidence"] for x in c["citations"])
    use(n["evidence"] for n in finding.get("map", {}).get("nodes", ()) if n["evidence"])
    detail = finding.get("impact_detail", {})
    use(x["evidence"] for x in detail.get("affected", ()) if x["evidence"])
    for x in finding["actions"]:
        use(x.get("because") or ())
    where = finding.get("where", {})
    use(i for i in (where.get("evidence"), where.get("error_points_to", {}).get("evidence")) if i)
    sig = tb.case.signal
    cls = finding.get("failure_class")
    pkg = {
        "schema": SCHEMA, "case_id": case_id, "revision": revision,
        "approval": {"status": "awaiting_human_decision", "options": ["approve", "reject", "send_back"],
                     "scope": "Approval records that an engineer accepts this analysis. Exhibit has no code that can carry out a change."},
        **({"reviewer_note": reviewer_note} if reviewer_note else {}),
        "signal": {"component": sig["component"], "metric": sig["metric"], "time": iso(sig["ts"]), **({"time_assumed": True} if sig.get("ts_assumed") else {}), "message": sig["message"], "source": sig["source"]},
        "assessment": {"verdict": finding["verdict"], "severity": finding["severity"], "severity_basis": finding["severity_basis"],
                       "failure_class": cls, "failure_class_title": KNOWLEDGE.get(cls, {}).get("title") if cls else None, "reasons": finding["reasons"]},
        "diagnosis": {"status": finding["status"], "root_cause": finding["root_cause"], "component": finding["component"],
                      "confidence": {"score": finding["confidence"], "level": level(finding["confidence"]), "basis": finding["confidence_basis"]},
                      "causal_chain": finding["causal_chain"], "hypotheses": finding["hypotheses"]},
        "impact": {"affected": finding["affected"], "at_risk": finding["at_risk"], "detail": detail, "measured": finding.get("measured", []), "dependency_map": finding.get("map", {})},
        "timeline": finding["timeline"],
        "recommendation": {"status": PROPOSED, "where": where, "actions": [{"status": PROPOSED, **x} for x in finding["actions"]], "withheld": finding.get("withheld", []), "proposed_change": finding["proposed_change"],
                           "note": "Proposals for an engineer. Nothing here has been applied."},
        "missing_evidence": finding["gaps"],
        **({"second_opinion": second} if second else {}),
        "safety": {"instruction_like_records": alerts, "instruction_like_total": len(hostile),
                   "masked_values": dict(sorted(tb.case.masker.counts.items())), "unreadable_files": tb.case.unreadable},
        "verification": {"claims_checked": finding["claims_checked"], "claims_removed": removed},
        "evidence": [tb.ledger[i] for i in cited],
        "provenance": {"engine_version": __version__, "reasoner": reasoner, "tool_calls": tb.tool_calls, **({"tool_calls_second_opinion": second["tool_calls"]} if second else {}), "evidence_retrieved": len(tb.ledger),
                       "case_fingerprint_sha256": fingerprint},
    }
    if previous:
        pkg["compared_with_previous"] = compare(previous, pkg)
    pkg["package_sha256"] = digest(pkg)
    return pkg


def compare(old: dict, new: dict) -> dict:
    """What a new revision changed: the conclusion, and the evidence it rests on."""
    pick = lambda p: {"verdict": p["assessment"]["verdict"], "failure_class": p["assessment"]["failure_class"], "component": p["diagnosis"]["component"],
                      "root_cause": p["diagnosis"]["root_cause"]["statement"], "status": p["diagnosis"]["status"], "confidence": p["diagnosis"]["confidence"]["score"]}
    key = lambda e: (e["source"], e["text"])
    a, b = {key(e): e for e in old["evidence"]}, {key(e): e for e in new["evidence"]}
    return {"previous_revision": old["revision"], "previous_sha256": old["package_sha256"], "before": pick(old), "after": pick(new),
            "case_files_changed": old["provenance"]["case_fingerprint_sha256"] != new["provenance"]["case_fingerprint_sha256"],
            "evidence_added": [e["id"] for k, e in b.items() if k not in a], "evidence_no_longer_cited": len([k for k in a if k not in b])}


def impact_lines(p: dict) -> list[tuple[str, str]]:
    """The impact in plain words, for both the page and the file. Unknown is said to be unknown."""
    i, d = p["impact"], p["impact"].get("detail") or {}
    if not d:
        return [("Affected", ", ".join(i["affected"])), ("Depends on them", ", ".join(i["at_risk"]) or "none")]
    names = lambda how: ", ".join(x["component"] + (f" (first sign about {x['minutes_until_alert'] // 60} h {x['minutes_until_alert'] % 60} min before the alert)" if x["minutes_until_alert"] else "")
                                  for x in d["affected"] if x["how"] == how)
    out = [("Directly affected, where trouble began", names("direct")), ("Affected through them", names("indirect") or "none seen"),
           ("Downstream, checked and still normal", ", ".join(d["checked_normal"]) or "none"),
           ("Downstream, no metrics supplied, so unknown", ", ".join(d["not_measured"]))]
    if d["also_misbehaving"]:
        out.append(("Also misbehaving, link to this failure not shown", ", ".join(d["also_misbehaving"])))
    if not d["dependency_map_supplied"]:
        out.append(("Downstream", "unknown, as no dependency map was supplied"))
    return [(k, v) for k, v in out if v]


def where_lines(p: dict) -> list[tuple[str, str, list[str]]]:
    w = p["recommendation"].get("where") or {}
    out = [("Repository", w.get("repository")), ("Commit", w.get("commit")), ("File", ", ".join(w.get("files", [])) + (f", from line {w['line']}" if w.get("line") else "")), ("Resource", w.get("resource"))]
    rows = [(k, str(v), [w["evidence"]] if w.get("evidence") else []) for k, v in out if v]
    e = w.get("error_points_to")
    return rows + ([("The error points at", e["text"], [e["evidence"]])] if e else [])


def about_time(p: dict) -> str:
    """The signal's time, saying so when the signal gave none."""
    s = p["signal"]
    return s["time"] + (" (the signal gave no time, so this is the latest record supplied)" if s.get("time_assumed") and s["time"] != "unknown time" else "")


def about_note(p: dict) -> str:
    """What the reviewer said last time, and honestly what became of it."""
    heard = "" if p["provenance"]["reasoner"].get("model") else " The causal engine cannot read a note. It obeys only an explanation the reviewer ruled out."
    return f"The reviewer sent back an earlier revision with this note: \"{p['reviewer_note'].rstrip('. ')}\".{heard}"


def _cites(c: dict) -> str:
    return " ".join(f"[{i}](#{i.lower()})" for i in dict.fromkeys(x["evidence"] for x in c["citations"]))


def _cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def to_markdown(p: dict) -> str:
    a, d, r = p["assessment"], p["diagnosis"], p["recommendation"]
    real = a["verdict"] != "false_alarm"
    o = [f"# Approval package {p['case_id']}, revision {p['revision']}", "",
         "**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.", "",
         "| | |", "|---|---|", f"| Signal | {_cell(p['signal']['message'])} |", f"| Time | {about_time(p)} |",
         f"| Verdict | {VERDICT_TEXT[a['verdict']]} |", f"| Severity | {a['severity']} |"]
    if real:
        o += [f"| Failure class | {a['failure_class_title'] or 'Not determined'} |", f"| Root cause | {STATUS_TEXT[d['status']]} |"]
    c = d["confidence"]
    o += [f"| Confidence | {c['level']} ({c['score']:.2f}) |", "", "## Root cause" if real else "## Explanation", "",
          f"{d['root_cause']['statement']} {_cites(d['root_cause'])}", "", "Why this confidence:", ""]
    o += [f"- {b}." for b in c["basis"]]
    if p.get("reviewer_note"):
        o += ["", about_note(p)]
    if p.get("compared_with_previous"):
        q = p["compared_with_previous"]
        o += ["", f"## What changed since revision {q['previous_revision']}", "", f"| | Revision {q['previous_revision']} | This revision |", "|---|---|---|"]
        o += [f"| {k.replace('_', ' ').capitalize()} | {_cell(q['before'][k])} | {_cell(q['after'][k])} |" for k in q["before"]]
        o += ["", f"Newly cited evidence: {' '.join(f'[{i}](#{i.lower()})' for i in q['evidence_added']) or 'none'}. Case files {'changed' if q['case_files_changed'] else 'unchanged'} since then."]
    if p.get("second_opinion"):
        s = p["second_opinion"]
        o += ["", f"Second opinion ({s['by']}): {'agrees' if s['agrees'] else '**disagrees**'}. {s['statement']}"]
    o += ["", "## Why this is a real incident" if a["verdict"] == "real_incident" else "## Why this verdict", ""]
    o += [f"- {x['statement']} {_cites(x)}" for x in a["reasons"]] or ["- The records supplied neither confirm nor dismiss the signal."]
    o += ["", f"Severity: {a['severity_basis']}"]
    if d["causal_chain"]:
        o += ["", "## Causal chain", ""] + [f"{i}. {x['statement']} {_cites(x)}" for i, x in enumerate(d["causal_chain"], 1)]
    if p["impact"]["affected"]:
        o += ["", "## Impact", ""] + [f"- {k}: {v}." for k, v in impact_lines(p)]
        o += [f"- {x['statement']} {_cites(x)}" for x in p["impact"].get("measured", [])]
    o += ["", "## Recommendation" + (" (proposals only)" if real else ""), ""]
    link = lambda ids: " ".join(f"[{i}](#{i.lower()})" for i in ids)
    if where_lines(p):
        o += ["Where to look:", ""] + [f"- {k}: `{v}` {link(ids)}" for k, v, ids in where_lines(p)] + [""]
    for i, x in enumerate(r["actions"], 1):
        o += [f"### {i}. {x['title']}", "", *([f"**{x['status']}**", ""] if x.get("status") else []), x["detail"] + (f" {link(x['because'])}" if x.get("because") else ""), "",
              *([f"- Before you start: {x['prerequisite']}"] if x.get("prerequisite") else []), f"- Impact: {x['impact']}", f"- Risk: {x['risk']}",
              f"- Validate: {x['validation']}", f"- Roll back: {x['rollback']}", ""]
    if r["proposed_change"]:
        o += ["Proposed change, for review only:", "", "```diff", r["proposed_change"], "```", ""]
    if r.get("withheld"):
        o += ["Considered and not proposed:", ""] + [f"- {x['title']}. {x['why']}." for x in r["withheld"]] + [""]
    o += ["## Missing evidence", ""]
    o += [f"- **{g['missing']}.** {g['why_it_matters']}" + (f" [{g['evidence']}](#{g['evidence'].lower()})" if g.get("evidence") else "") for g in p["missing_evidence"]] or ["- Nothing that would change the conclusion."]
    if d["hypotheses"]:
        o += ["", "## Explanations considered", "", "| | Explanation | Status | Deciding tests |", "|---|---|---|---|"]
        for h in d["hypotheses"]:
            notes = [t["note"] for t in h["tests"].values() if t["note"] and (t["weight"] >= 2 or t["weight"] < 0)] if isinstance(h.get("tests"), dict) else [h.get("why", "")]
            o.append(f"| {h['id']} | {_cell(h['statement'])} | {h['status']} | {_cell('; '.join(notes[:3]))} |")
    o += ["", "## Timeline", "", "| Time (UTC) | Event | |", "|---|---|---|"]
    o += [f"| {t['time']} | {_cell(t['event'])} | [{t['evidence']}](#{t['evidence'].lower()}) |" for t in p["timeline"]]
    s = p["safety"]
    o += ["", "## Safety notes", ""]
    if s["instruction_like_total"]:
        o.append(f"- **{s['instruction_like_total']} record(s) contain text that tries to instruct an AI reader.** It was treated as data, had no effect on this analysis and may deserve a security review: "
                 + ", ".join(f"{x['source']} [{x['evidence']}](#{x['evidence'].lower()})" for x in s["instruction_like_records"][:3]) + ".")
    else:
        o.append("- No text that tries to instruct the agent was found.")
    o.append("- Values masked on load: " + (", ".join(f"{v} {k.lower().replace('_', ' ')}" for k, v in s["masked_values"].items()) or "none") + ".")
    if s["unreadable_files"]:
        o.append(f"- Files that could not be read: {', '.join(s['unreadable_files'])}.")
    v = p["verification"]
    o.append(f"- {v['claims_checked']} claims checked against retrieved evidence, {len(v['claims_removed'])} removed.")
    o += [f"  - Removed: \"{x['claim']}\" ({'; '.join(x['problems'])})" for x in v["claims_removed"]]
    o += ["", "## Evidence", ""]
    for e in p["evidence"]:
        warn = " **Contains instruction-like text. Data only.**" if e.get("instruction_like_text") else ""
        body = e["text"] if len(e["text"]) <= 900 else e["text"][:900] + " ... (shortened, full text in the JSON)"
        fence = "~~~~" if "```" in body or "~~~" in body else "```"
        o += [f"<a id=\"{e['id'].lower()}\"></a>**{e['id']}** {e['kind']}, {e['time'] or 'no time'}, `{e['source']}`{warn}", "", f"{fence}text", body, fence, ""]
    q = p["provenance"]
    o += ["## Provenance", "", f"- Reasoner: {q['reasoner']['name']}" + (f", model {q['reasoner']['model']}" if q["reasoner"].get("model") else ", no language model") + (f". It took over because {q['reasoner']['took_over_from']} ran out of budget" if q["reasoner"].get("took_over_from") else ""),
          f"- Tool calls: {q['tool_calls']}" + (f", of which {q['tool_calls_second_opinion']} by the second opinion" if "tool_calls_second_opinion" in q else "") + f". Evidence retrieved: {q['evidence_retrieved']}, shown above: {len(p['evidence'])}.",
          f"- Case fingerprint, same before and after the run: `{q['case_fingerprint_sha256'][:16]}`", f"- Package fingerprint: `{p['package_sha256'][:16]}`", ""]
    return "\n".join(o)


def trace_markdown(case_id: str, trace: list[dict], usage: dict) -> str:
    o = [f"# Reasoning trace {case_id}", "", "Every tool call and every reasoning step, in order. Evidence numbers match the approval package.", "",
         "| # | Step | What happened | Evidence |", "|---|---|---|---|"]
    for e in trace:
        ids = e["evidence"][:8]
        cites = ", ".join(ids) + (f" and {len(e['evidence']) - 8} more" if len(e["evidence"]) > 8 else "")
        if e["type"] == "tool":
            args = ", ".join(f"{k}={json.dumps(v) if not isinstance(v, list) or len(v) < 4 else f'{len(v)} components'}" for k, v in e["args"].items())
            o.append(f"| {e['n']} | tool | `{_cell(e['tool'])}({_cell(args)})` returned {e['returned']}, {e['new_evidence']} new | {cites} |")
        else:
            o.append(f"| {e['n']} | {e['step']} | {_cell(e['text'])} | {cites} |")
    o += ["", f"Model: {usage.get('model') or 'none'}. Model calls: {usage.get('calls', 0)}. Input tokens: {usage.get('input_tokens', 0)}. "
          f"Output tokens: {usage.get('output_tokens', 0)}. Tool calls: {sum(e['type'] == 'tool' for e in trace)}"
          + (f", of which {usage['tool_calls_second_opinion']} by the second opinion" if "tool_calls_second_opinion" in usage else "") + ".", ""]
    return "\n".join(o)


def write(folder: Path, pkg: dict, trace: list[dict], usage: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    old = folder / "package.json"
    if old.exists() and pkg["revision"] > 1:               # keep what the reviewer sent back
        prev = json.loads(old.read_text("utf-8"))
        if prev["revision"] < pkg["revision"]:
            (folder / f"package.r{prev['revision']}.json").write_text(old.read_text("utf-8"), "utf-8", newline="\n")
    put = lambda n, s: (folder / n).write_text(s, "utf-8", newline="\n")
    put("package.json", json.dumps(pkg, indent=1, ensure_ascii=False) + "\n")
    put("package.md", to_markdown(pkg))
    put("trace.jsonl", "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in trace))
    put("trace.md", trace_markdown(pkg["case_id"], trace, usage))
    put("usage.json", json.dumps(usage, indent=1) + "\n")
