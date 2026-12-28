"""One investigation from signal to approval package. This is the whole workflow."""
from __future__ import annotations

import time
from pathlib import Path

from . import gate, llm, package
from .engine import Engine
from .evidence import Case
from .guard import fingerprint, read_only
from .providers import ProviderError
from .tools import Toolbox
from .verify import verify


def _changes_cited(f: dict, tb: Toolbox) -> set[str]:
    ids = [x.get("evidence") for x in f["root_cause"].get("citations") or [] if isinstance(x, dict)]
    return {i for i in ids if tb.ledger.get(i, {}).get("kind") in ("change", "schema")}


def _same_answer(a: dict, b: dict, tb: Toolbox) -> bool:
    if a["verdict"] != b["verdict"]:
        return False
    if a["verdict"] != "real_incident":
        return True
    ours, theirs = _changes_cited(a, tb), _changes_cited(b, tb)
    if ours and theirs and not ours & theirs and b["status"] != "not_established":
        return False                                       # the same place and kind of failure, but another change is blamed
    return a["failure_class"] == b["failure_class"] and (a["component"] == b["component"] or a["failure_class"] is None)


def investigate(case_folder: Path, out_root: Path, provider=None, on_event=None) -> dict:
    """Investigate one case and write its package. Stops there: a person decides what happens next."""
    case_folder, out = Path(case_folder), Path(out_root) / Path(case_folder).name
    revision, note, ruled_out, previous = 1, None, (), None
    if (out / "package.json").exists():
        old = gate.load(out)
        revision = old["revision"]
        sent_back = [e for e in gate.history(out) if e["decision"] == "send_back"]
        if sent_back:
            note = sent_back[-1]["note"]
            ruled_out = tuple(e["rule_out"] for e in sent_back if e["rule_out"])
        if gate.state(out) != "awaiting_human_decision":
            previous = old
            revision += 1                                  # never overwrite a package someone has decided on

    before = fingerprint(case_folder)
    second = None
    with read_only(network=bool(provider and provider.network), programs=provider.programs if provider else ()):
        tb = Toolbox(Case(case_folder), on_event)
        if provider is None:
            finding = Engine(tb, ruled_out).investigate()
            reasoner = {"name": Engine.name, "model": None}
        else:
            gave_up, began = None, time.monotonic()
            try:
                conclusion = llm.investigate(tb, provider, note)
            except llm.OutOfBudget as e:                    # the engineer still gets a package, and is told whose it is
                gave_up = str(e)
            seconds, own_calls = round(time.monotonic() - began, 1), tb.tool_calls
        if provider is not None and gave_up:
            tb.note("budget", f"Stopped waiting: {gave_up}. The causal engine finishes the case.")
            finding = Engine(tb, ruled_out).investigate()
            finding["confidence_basis"].append(f"No second view: {gave_up}, so this is the causal engine's answer alone")
            reasoner = {"name": Engine.name, "model": None, "took_over_from": provider.name}
        elif provider is not None:
            tb.note("second opinion", "The causal engine now investigates the same case on its own.")
            base = Engine(tb, ruled_out).investigate()
            finding = llm.complete(conclusion, base)
            agrees = _same_answer(finding, base, tb)
            second = {"by": Engine.name, "agrees": agrees, "verdict": base["verdict"], "failure_class": base["failure_class"],
                      "component": base["component"], "statement": base["root_cause"]["statement"], "tool_calls": tb.tool_calls - own_calls}
            if not agrees and finding["confidence"] > 0.5:
                finding["confidence"] = 0.5
                finding["confidence_basis"].append("Capped: the second opinion disagrees")
                finding["status"] = "probable" if finding["status"] == "established" else finding["status"]
            reasoner = {"name": provider.name, "model": provider.usage.model, "settings": provider.usage.settings}
        finding, removed = verify(finding, tb)
        tb.note("verify", f"{finding['claims_checked']} claims checked, {len(removed)} removed.")
        hostile = [r for r in tb.case.records if r.injection]
        if hostile:
            tb.note("safety", f"{len(hostile)} record{'s try' if len(hostile) > 1 else ' tries'} to instruct an AI reader. Treated as data, barred from supporting a claim and reported.",
                    [tb.cite(r) for r in hostile[:10]])
        tb.note("stop", "Package ready. The agent stops here and waits for an engineer.")
        after = fingerprint(case_folder)
        if before != after:
            raise RuntimeError("the case folder changed during the investigation")
        pkg = package.build(case_folder.name, revision, finding, removed, tb, reasoner, before, second, note, previous)
    usage = provider.usage.as_dict() if provider else {"model": None, "calls": 0, "input_tokens": 0, "output_tokens": 0}
    package.write(out, pkg, tb.trace, {**usage, "tool_calls": tb.tool_calls, **({"seconds": seconds} if provider else {}), **({"tool_calls_second_opinion": second["tool_calls"]} if second else {})})
    return pkg


def what_if(case_folder: Path, pkg: dict, without: list[str]) -> dict:
    """Investigate again as if some evidence did not exist. Works in memory: no file, package or record is touched."""
    ledger = {e["id"].lower(): e for e in pkg["evidence"]}
    with read_only():
        case, gone = Case(Path(case_folder)), []
        held = {r.kind for r in case.records} - {"doc"}
        for w in without:
            e = ledger.get(w.lower())
            if e and e["type"] == "computed" and e["recipe"]["tool"] != "shift":
                raise ValueError(f"{w} records an absence, so there is nothing to leave out")
            if e and e["type"] == "computed":              # a computed exhibit stands for its whole series
                name = e["recipe"]["metric"]
                hit = [r for r in case.records if r.kind == "metric" and (r.component or "unknown") == e["recipe"]["component"] and name in map(str, r.fields.values())]
            elif e:
                hit = [r for r in case.records if r.sha == e["sha256_16"] and r.kind == e["kind"]]
            elif w.lower() in held:
                hit = [r for r in case.records if r.kind == w.lower()]
            else:
                raise ValueError(f"{w!r} is neither an exhibit in this package nor a kind of evidence. Kinds here: {', '.join(sorted(held))}")
            if any(r.kind == "doc" for r in hit):
                raise ValueError(f"{w} is the signal itself, which cannot be left out")
            gone += hit
        ids = {id(r) for r in gone}
        case.records = [r for r in case.records if id(r) not in ids]
        tb = Toolbox(case)
        finding, _ = verify(Engine(tb).investigate(), tb)
        base = Toolbox(Case(Path(case_folder)))
        first, _ = verify(Engine(base).investigate(), base)
    pick = lambda f: {"verdict": f["verdict"], "status": f["status"], "failure_class": f["failure_class"], "component": f["component"],
                      "confidence": f["confidence"], "root_cause": f["root_cause"]["statement"]}
    return {"removed_records": len(ids), "before": pick(first), "after": pick(finding), "missing": [g["missing"] for g in finding["gaps"]]}


__all__ = ["investigate", "what_if", "ProviderError"]
