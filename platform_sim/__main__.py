"""Simulator commands.

  python -m platform_sim rebuild                   write the published cases again
  python -m platform_sim break --seed 7            break the platform in a secret way
  python -m platform_sim reveal mystery-7          show what was really broken
  python -m platform_sim evaluate                  score the agent on unseen platforms
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from pathlib import Path

from .build import ANSWERS, CATALOGUE, build, build_catalogue
from .evaluate import run as evaluate
from .faults import FAULTS
from .world import NAMES

LIVE = Path("live")


def _seeds(s: str) -> range:
    lo, _, hi = s.partition("-")
    if not lo.isdecimal() or (hi and not hi.isdecimal()) or int(hi or lo) < int(lo):
        raise argparse.ArgumentTypeError("must be one number or a rising range, for example 9000-9009")
    return range(int(lo), int(hi or lo) + 1)


def main() -> int:
    ap = argparse.ArgumentParser(prog="platform_sim", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("rebuild")
    b = sub.add_parser("break")
    b.add_argument("--seed", type=int, required=True, help="any number; it picks the fault, the platform and the timing")
    b.add_argument("--fault", choices=sorted(FAULTS), help="choose the fault instead of leaving it to the seed")
    r = sub.add_parser("reveal")
    r.add_argument("case")
    e = sub.add_parser("evaluate")
    e.add_argument("--seeds", type=_seeds, default="9000-9009", help="range of seeds, for example 9000-9009")
    e.add_argument("--report", type=Path, help="also write a Markdown report here")
    e.add_argument("--hard", action="store_true", help="add innocent suspects and remove one evidence source")
    a = ap.parse_args()
    if a.cmd == "rebuild":
        for cid, _, _ in CATALOGUE:
            shutil.rmtree(Path("cases") / cid, ignore_errors=True)
        build_catalogue(Path("cases"))
        print(f"{len(CATALOGUE)} cases written to cases/")
    elif a.cmd == "break":
        pick = random.Random(a.seed)
        fault, names = a.fault or pick.choice(sorted(FAULTS)), pick.choice(sorted(NAMES))
        cid = f"mystery-{a.seed}"
        shutil.rmtree(LIVE / "cases" / cid, ignore_errors=True)
        truth = build(fault, a.seed, LIVE / "cases" / cid, names)
        (LIVE / "answers").mkdir(parents=True, exist_ok=True)
        (LIVE / "answers" / f"{cid}.json").write_text(json.dumps(truth, indent=1), "utf-8")
        print(f"Something is broken. The case is in {LIVE / 'cases' / cid}. The answer is sealed until you run: python -m platform_sim reveal {cid}")
    elif a.cmd == "reveal":
        name = Path(a.case).name
        f = next((p for p in (LIVE / "answers" / f"{name}.json", ANSWERS / f"{name}.json") if p.exists()), None)
        if not f:
            raise SystemExit(f"no answer recorded for {name}")
        t = json.loads(f.read_text("utf-8"))
        print(f"What was broken: {t['explanation']}\nExpected: {t['verdict']}, class {t['failure_class']}, component {t['component']}")
    else:
        return evaluate(a.seeds, a.report, a.hard)
    return 0


if __name__ == "__main__":
    sys.exit(main())
