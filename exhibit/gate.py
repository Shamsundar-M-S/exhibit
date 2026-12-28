"""The human approval gate.

The agent can create a package and nothing else. Only this module records a
decision, it is reached only from an interactive prompt or the local review
page, and it writes one line to a log. There is no code anywhere in Exhibit
that applies a change, so an approval has nothing to trigger.

Each entry is tied to the exact package that was read and to the entry before
it, so editing a package or an old decision afterwards is visible.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .package import digest

DECISIONS = ("approve", "reject", "send_back")


class GateError(RuntimeError):
    pass


def load(folder: Path) -> dict:
    try:
        pkg = json.loads((folder / "package.json").read_text("utf-8"))
        written = pkg["package_sha256"]
    except (ValueError, KeyError, TypeError) as e:
        raise GateError(f"{folder.name}: package.json is damaged") from e
    if digest(pkg) != written:
        raise GateError(f"{folder.name}: the package was edited after it was written")
    return pkg


def history(folder: Path) -> list[dict]:
    path = folder / "decisions.jsonl"
    if not path.exists():
        return []
    rows, prev = [], "0" * 64
    for line in path.read_text("utf-8").splitlines():
        try:
            e = json.loads(line)
            body = json.dumps({k: v for k, v in e.items() if k != "entry_sha256"}, sort_keys=True)
            intact = e["previous"] == prev and hashlib.sha256(body.encode()).hexdigest() == e["entry_sha256"]
        except (ValueError, KeyError, TypeError, AttributeError):
            intact = False
        if not intact:
            raise GateError(f"{folder.name}: the decision log was edited")
        rows.append(e)
        prev = e["entry_sha256"]
    return rows


def state(folder: Path) -> str:
    pkg = load(folder)
    last = next((e for e in reversed(history(folder)) if e["package_sha256"] == pkg["package_sha256"]), None)
    return last["decision"] if last else "awaiting_human_decision"


def decide(folder: Path, decision: str, reviewer: str, note: str, typed_case_id: str, rule_out: str = "") -> dict:
    """Record a person's decision. The case id must be typed, so it cannot be a stray keypress."""
    pkg = load(folder)
    if decision not in DECISIONS:
        raise GateError(f"decision must be one of {', '.join(DECISIONS)}")
    if not reviewer.strip():
        raise GateError("a reviewer name is required")
    if typed_case_id.strip() != pkg["case_id"]:
        raise GateError("the typed case id does not match")
    if decision != "approve" and not note.strip():
        raise GateError("say why, so the next revision can answer it")
    if state(folder) != "awaiting_human_decision":
        raise GateError(f"revision {pkg['revision']} already has a decision: {state(folder)}")
    log = history(folder)
    entry = {"case_id": pkg["case_id"], "revision": pkg["revision"], "package_sha256": pkg["package_sha256"], "decision": decision,
             "reviewer": reviewer.strip(), "note": note.strip(), "rule_out": rule_out.strip(),
             "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "previous": log[-1]["entry_sha256"] if log else "0" * 64}
    entry["entry_sha256"] = hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
    with (folder / "decisions.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
