"""One investigation from signal to approval package. This is the whole workflow."""
from __future__ import annotations

from pathlib import Path

from . import gate, llm, package
from .engine import Engine
from .evidence import Case
from .guard import fingerprint, read_only
from .providers import ProviderError
from .tools import Toolbox
from .verify import verify


def _same_answer(a: dict, b: dict) -> bool:
    if a["verdict"] != b["verdict"]:
        return False
    if a["verdict"] != "real_incident":
        return True
    return a["failure_class"] == b["failure_class"] and (a["component"] == b["component"] or a["failure_class"] is None)


def investigate(case_folder: Path, out_root: Path, provider=None, on_event=None) -> dict:
    """Investigate one case and write its package. Stops there: a person decides what happens next."""
    case_folder, out = Path(case_folder), Path(out_root) / Path(case_folder).name
    revision, note, ruled_out = 1, None, ()
    if (out / "package.json").exists():
        old = gate.load(out)
        revision = old["revision"]
        sent_back = [e for e in gate.history(out) if e["decision"] == "send_back"]
        if sent_back:
            note = sent_back[-1]["note"]
            ruled_out = tuple(e["rule_out"] for e in sent_back if e["rule_out"])
        if gate.state(out) != "awaiting_human_decision":
            revision += 1                                  # never overwrite a package someone has decided on

    before = fingerprint(case_folder)
    second = None
    with read_only(network=bool(provider and provider.network), programs=provider.programs if provider else ()):
        tb = Toolbox(Case(case_folder), on_event)
        if provider is None:
            finding = Engine(tb, ruled_out).investigate()
            reasoner = {"name": Engine.name, "model": None}
        else:
            conclusion = llm.investigate(tb, provider, note)
            own_calls = tb.tool_calls
            tb.note("second opinion", "The causal engine now investigates the same case on its own.")
            base = Engine(tb, ruled_out).investigate()
            finding = llm.complete(conclusion, base)
            agrees = _same_answer(finding, base)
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
        pkg = package.build(case_folder.name, revision, finding, removed, tb, reasoner, before, second, note)
    usage = provider.usage.as_dict() if provider else {"model": None, "calls": 0, "input_tokens": 0, "output_tokens": 0}
    package.write(out, pkg, tb.trace, {**usage, "tool_calls": tb.tool_calls, **({"tool_calls_second_opinion": second["tool_calls"]} if second else {})})
    return pkg


__all__ = ["investigate", "ProviderError"]
