"""Command line. Run `exhibit --help`, or `python -m exhibit --help` without installing."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import gate
from .evidence import Case
from .investigate import investigate, what_if
from .package import STATUS_TEXT, VERDICT_TEXT, to_markdown
from .providers import PROVIDERS, ProviderError


def _cases(paths: list[str]) -> list[Path]:
    out = []
    for p in map(Path, paths or ["cases"]):
        if not p.exists() and (Path("cases") / p).is_dir():
            p = Path("cases") / p
        if p.name in ("", ".."):                           # "." has no name to give the package
            p = p.resolve()
        has = lambda d: any(f.stem.lower() in ("signal", "alert") for f in d.iterdir() if f.is_file())
        if not p.is_dir():
            raise SystemExit(f"No such case folder: {p}" + ("" if paths else ". Run this from the repository folder."))
        found = [p] if has(p) else sorted(d for d in p.iterdir() if d.is_dir() and has(d))
        if not found:
            raise SystemExit(f"{p} holds no case. A case folder needs signal.json or signal.txt.")
        out += found
    twice = next((d.name for i, d in enumerate(out) if any(d.name == o.name and d.resolve() != o.resolve() for o in out[:i])), None)
    if twice:
        raise SystemExit(f"Two case folders are named {twice}, so one package would replace the other. Rename one.")
    return out


def _print_event(e: dict) -> None:
    if e["type"] == "tool":
        args = ", ".join(f"{k}={v if not isinstance(v, list) else f'{len(v)} components'}" for k, v in e["args"].items())
        print(f"  [{e['n']:>2}] {e['tool']}({args[:80]}) -> {e['returned']} result(s)", flush=True)
    else:
        print(f"  [{e['n']:>2}] {e['step'].upper()}: {e['text'][:420]}" + (f"  {' '.join(e['evidence'][:4])}" if e["evidence"] else ""), flush=True)


def _investigate(a) -> int:
    failed = 0
    for folder in _cases(a.case):
        provider = None
        try:
            if a.reasoner != "engine":
                provider = PROVIDERS[a.reasoner](model=a.model, effort=a.effort)
            if not a.quiet:
                print(f"\n{folder.name}")
            p = investigate(folder, Path(a.out), provider, None if a.quiet else _print_event)
        except (ProviderError, RuntimeError, OSError, ValueError) as e:
            print(f"{folder.name}: stopped. {e}", file=sys.stderr)
            failed = 1
            continue
        except Exception as e:                             # one odd case must not stop the rest
            print(f"{folder.name}: stopped by an unexpected {type(e).__name__}: {e}. Please report this case.", file=sys.stderr)
            failed = 1
            continue
        d = p["diagnosis"]
        print(f"{'' if a.quiet else chr(10)}{folder.name}  {VERDICT_TEXT[p['assessment']['verdict']]}, severity {p['assessment']['severity']}. "
              f"{d['root_cause']['statement']}\n          Confidence {d['confidence']['score']:.2f}"
              + (f", root cause {STATUS_TEXT[d['status']].lower()}" if p["assessment"]["verdict"] != "false_alarm" else "")
              + f". Waiting for a person: {Path(a.out) / folder.name / 'package.md'}")
    return failed


def _review(a) -> int:
    folder = Path(a.out) / Path(a.case).name
    if not (folder / "package.json").exists():
        raise SystemExit(f"No package for {a.case}. Run: exhibit investigate {a.case}")
    if not sys.stdin.isatty():
        raise SystemExit("A decision needs a person at a terminal. Input was piped, so nothing was recorded.")
    try:
        shown = to_markdown(gate.load(folder))             # from the package the decision is tied to, not from the loose .md file
        if gate.state(folder) != "awaiting_human_decision":
            raise SystemExit(f"{folder.name} already has a decision: {gate.state(folder).replace('_', ' ')}.")
    except gate.GateError as e:
        raise SystemExit(f"This package cannot be trusted. {e}")
    print(shown.split("\n## Explanations considered")[0].split("\n## Timeline")[0])
    choice = {"a": "approve", "r": "reject", "s": "send_back"}.get(input("\n[a]pprove, [r]eject, [s]end back, or Enter to leave it: ").strip().lower()[:1])
    if not choice:
        print("Left undecided.")
        return 0
    who = input("Your name: ")
    note = input("Note" + (" (optional): " if choice == "approve" else ", what is wrong or missing: "))
    rule = input("Explanation to rule out, for example a commit id (optional): ") if choice == "send_back" else ""
    try:
        gate.decide(folder, choice, who, note, input(f"Type {folder.name} to confirm: "), rule)
    except gate.GateError as e:
        raise SystemExit(f"Not recorded: {e}")
    print("Recorded. Nothing was changed on any platform." + (f" Run `exhibit investigate {a.case}` for the next revision." if choice == "send_back" else ""))
    return 0


def _list(a) -> int:
    found = sorted(Path(a.out).glob("*/package.json"))
    if not found:
        print(f"No packages in {a.out}. Run: exhibit investigate")
    wide, bad = max((len(f.parent.name) for f in found), default=0), 0
    for f in found:
        try:
            p, st = gate.load(f.parent), gate.state(f.parent)
        except gate.GateError as e:
            print(f"{f.parent.name:<{wide}}  CANNOT BE TRUSTED: {str(e).split(': ', 1)[-1]}")
            bad = 1
            continue
        print(f"{p['case_id']:<{wide}}  r{p['revision']}  {p['assessment']['severity']:<8} {st.replace('_', ' '):<24} {p['diagnosis']['root_cause']['statement'][:110]}")
    return bad


def _inspect(a) -> int:
    from collections import Counter
    for folder in _cases(a.case):
        try:
            c = Case(folder)
        except (OSError, ValueError) as e:
            raise SystemExit(f"{folder.name}: {e}")
        print(f"{folder.name}: signal on {c.signal['component']}, metric {c.signal['metric']}")
        for k, n in Counter(r.kind for r in c.records).most_common():
            r = next(r for r in c.records if r.kind == k)
            print(f"  {n:>6} {k:<14} for example {r.source}: {' '.join(r.text.split())[:90]}")
        print(f"  {len(c.components)} components, {len(c.edges)} dependencies" + (f", unreadable: {c.unreadable}" if c.unreadable else ""))
    return 0


def _whatif(a) -> int:
    folder = _cases([a.case])[0]
    try:
        pkg = gate.load(Path(a.out) / folder.name)
        r = what_if(folder, pkg, a.without)
    except FileNotFoundError:
        raise SystemExit(f"No package for {folder.name} yet. Run: exhibit investigate {a.case}")
    except (gate.GateError, ValueError) as e:
        raise SystemExit(str(e))
    print(f"{folder.name} without {', '.join(a.without)} ({r['removed_records']} record{'' if r['removed_records'] == 1 else 's'} left out in memory only)\n")
    for k in r["before"]:
        same = r["before"][k] == r["after"][k]
        print(f"  {k.replace('_', ' '):<14} {r['before'][k]}" + ("  (unchanged)" if same else f"\n  {'':<11}-> {r['after'][k]}"))
    if r["missing"]:
        print("\n  It now asks for:\n" + "\n".join(f"  - {m}" for m in r["missing"]))
    print("\nBoth answers come from the causal engine. The case and its package are unchanged.")
    return 0


def _port(s: str) -> int:
    if not s.isdecimal() or not 0 < int(s) < 65536:
        raise argparse.ArgumentTypeError("must be a number from 1 to 65535")
    return int(s)


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="exhibit", description="Investigate a data-platform signal. Read-only. A person decides.")
    ap.add_argument("--out", default="packages", help="where packages are written (default: packages)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("investigate", help="investigate one or more case folders and write approval packages")
    p.add_argument("case", nargs="*", help="case folders, or a folder of cases (default: cases)")
    p.add_argument("--reasoner", choices=("engine", *PROVIDERS), default="engine", help="engine needs no model or key (default)")
    p.add_argument("--model", default="claude-opus-5-6")
    p.add_argument("--effort", default="medium", choices=("low", "medium", "high", "xhigh", "max"))
    p.add_argument("--quiet", action="store_true", help="print only the result")
    p.set_defaults(fn=_investigate)
    p = sub.add_parser("review", help="read a package and approve, reject or send it back")
    p.add_argument("case")
    p.set_defaults(fn=_review)
    p = sub.add_parser("list", help="list packages and their decisions")
    p.set_defaults(fn=_list)
    p = sub.add_parser("inspect", help="show how a case folder was understood, before investigating it")
    p.add_argument("case", nargs="*")
    p.set_defaults(fn=_inspect)
    p = sub.add_parser("whatif", help="investigate again as if some evidence did not exist, and compare")
    p.add_argument("case")
    p.add_argument("--without", nargs="+", required=True, metavar="EVIDENCE", help="exhibit numbers such as E28, or kinds such as change, log or schema")
    p.set_defaults(fn=_whatif)
    p = sub.add_parser("serve", help="serve the local review page")
    p.add_argument("--port", type=_port, default=8321)
    p.set_defaults(fn=lambda a: __import__("exhibit.web", fromlist=["serve"]).serve(Path(a.out), a.port))
    a = ap.parse_args(argv)
    return a.fn(a) or 0
