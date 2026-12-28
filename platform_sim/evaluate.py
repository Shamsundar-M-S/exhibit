"""Scores the causal engine on platforms it has never seen.

Three questions, each on generated cases with other names, timings and noise:
  1. Is the answer right?
  2. When the decisive evidence is deleted, does the agent stop being sure?
  3. When it says it is confident, how often is it right?
"""
from __future__ import annotations

import json
import os
import random
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from exhibit.engine import Engine
from exhibit.evidence import Case
from exhibit.tools import Toolbox
from exhibit.verify import verify

from .build import CATALOGUE, build
from .faults import FAULTS
from .world import NAMES

PUBLISHED = {f for _, f, _ in CATALOGUE}


def answer_for(folder: Path) -> tuple[dict, list, Toolbox]:
    tb = Toolbox(Case(folder))
    finding, removed = verify(Engine(tb).investigate(), tb)
    return finding, removed, tb


def grade(f: dict, tb: Toolbox, t: dict) -> dict:
    """Compare a finding with the truth, field by field."""
    if t["verdict"] == "inconclusive":
        ok = f["status"] == "not_established"
        return {"verdict": ok, "class": None, "component": None, "cause": None, "all": ok}
    verdict = f["verdict"] == t["verdict"]
    if t["verdict"] == "false_alarm":
        cited = " ".join(tb.ledger[c["evidence"]]["text"] for r in f["reasons"] for c in r["citations"])
        cause = verdict and any(r in cited for r in t["cause_refs"])
        return {"verdict": verdict, "class": None, "component": None, "cause": cause, "all": verdict and cause}
    named = f["status"] != "not_established"
    cited = " ".join(json.dumps(tb.ledger[c["evidence"]]) + " ".join(str(v) for r in tb.case.records if r.source == tb.ledger[c["evidence"]].get("source") for v in r.fields.values())
                     for c in f["root_cause"]["citations"])
    out = {"verdict": verdict, "class": named and f["failure_class"] == t["failure_class"],
           "component": named and (f["component"] == t["component"] or t["component"] in f["root_cause"]["statement"]),
           "cause": named and any(r in cited for r in t["cause_refs"])}
    return {**out, "all": all(out.values())}


def ablate(src: Path, dst: Path, truth: dict) -> bool:
    """Copy a case without the record that proves the cause. False when there is no such single record."""
    refs = [r for r in truth["cause_refs"] if len(r) == 10]
    if not refs or truth["verdict"] != "real_incident":
        return False
    for f in src.rglob("*"):
        if f.is_file():
            text = f.read_text("utf-8")
            if f.name == "commits.json":
                text = json.dumps([c for c in json.loads(text) if c["sha"] not in refs])
            elif f.name == "audit_log.jsonl":
                text = "".join(l + "\n" for l in text.splitlines() if not any(r in l for r in refs))
            elif f.name == "schema_history.json":
                text = json.dumps([x for x in json.loads(text) if x["version"] < 4])
            out = dst / f.relative_to(src)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, "utf-8")
    return True


def one(job: tuple) -> dict:
    """Build, investigate and grade one case, then again with the decisive record deleted."""
    seed, fault, hard = job
    names = random.Random(f"{seed}{fault}").choice(sorted(NAMES))
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "case"
        truth = build(fault, seed, src, names, hard)
        f, removed, tb = answer_for(src)
        g = grade(f, tb, truth)
        out = {"fault": fault, "grade": g, "sure": (f["confidence"], g["all"]), "blind": None, "miss": []}
        if not g["all"]:
            out["miss"].append((fault, seed, names, truth.get("removed_source", ""), f["confidence"], f["root_cause"]["statement"][:150], [k for k, v in g.items() if v is False]))
        if removed:
            out["miss"].append((fault, seed, names, "verifier removed a claim: " + str(removed[0])[:200]))
        cut = Path(tmp) / "cut"
        if ablate(src, cut, truth):
            h, _, _ = answer_for(cut)
            said = h["root_cause"]["statement"].lower()
            out["blind"] = (fault, seed, f["confidence"], h["confidence"], h["status"] != "established" or "not recorded" in said or "it is not established" in said, said[:150])
    return out


def run(seeds, report: Path | None = None, hard: bool = False) -> int:
    rows, blind, sure, misses = defaultdict(list), [], [], []
    jobs = [(s, f, hard) for s in seeds for f in sorted(FAULTS)]
    with ProcessPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        for r in pool.map(one, jobs, chunksize=4):
            rows[r["fault"]].append(r["grade"])
            sure.append(r["sure"])
            misses += r["miss"]
            if r["blind"]:
                blind.append(r["blind"])
    n = sum(map(len, rows.values()))
    good = sum(g["all"] for v in rows.values() for g in v)
    pct = lambda a, b: f"{a}/{b}" + (f" ({a / b:.0%})" if b else "")
    cell = lambda v, k: (lambda xs: pct(sum(xs), len(xs)) if xs else "n/a")([g[k] for g in v if g[k] is not None])
    lines = ["| Fault | In published cases | Verdict | Class | Component | Cause cited | All correct |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {k} | {'yes' if k in PUBLISHED else 'no'} | {cell(v, 'verdict')} | {cell(v, 'class')} | {cell(v, 'component')} | {cell(v, 'cause')} | {cell(v, 'all')} |"
              for k, v in sorted(rows.items())]
    high = [ok for c, ok in sure if c >= .8]
    mid = [ok for c, ok in sure if .5 <= c < .8]
    low = [ok for c, ok in sure if c < .5]
    lines += ["", f"All parts correct: {pct(good, n)}.", "",
              f"Decisive record deleted: the agent stopped claiming an established cause in {pct(sum(b[4] for b in blind), len(blind))} runs. "
              f"Mean confidence went from {sum(b[2] for b in blind) / len(blind):.2f} to {sum(b[3] for b in blind) / len(blind):.2f}." if blind else "", "",
              "| Stated confidence | Runs | Fully correct |", "|---|---|---|",
              f"| high, 0.80 and above | {len(high)} | {pct(sum(high), len(high))} |", f"| medium, 0.50 to 0.79 | {len(mid)} | {pct(sum(mid), len(mid))} |",
              f"| low, below 0.50 | {len(low)} | {pct(sum(low), len(low))} (correct here means it rightly declined) |"]
    text = "\n".join(lines)
    print(text)
    if misses:
        print("\nMisses:")
        for m in misses[:40]:
            print("  ", *m)
    bad = [b for b in blind if not b[4]]
    if bad:
        print("\nStill sure after losing the decisive record:")
        for b in bad[:20]:
            print("  ", *b)
    if report:
        report.write_text(text + "\n", "utf-8", newline="\n")
    return 0
