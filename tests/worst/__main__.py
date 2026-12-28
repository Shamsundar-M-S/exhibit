"""Run the worst-case incidents and grade them: python -m tests.worst [a b c d e f]

right     the true cause or the failing step was named, or declining was the right answer
declined  no cause was given although one could be found
wrong     an innocent change, the wrong verdict, or a missed cause that was in the records
"""
import importlib
import sys
import tempfile
from collections import Counter
from pathlib import Path

from exhibit.investigate import investigate

from . import build


def grade(p: dict, want: dict) -> str:
    d, verdict = p["diagnosis"], p["assessment"]["verdict"]
    cause, named = d["root_cause"], d["status"] != "not_established"
    text = {e["id"]: e["text"] for e in p["evidence"]}
    said = (cause["statement"] + " " + " ".join(text[c["evidence"]] for c in cause["citations"][:1])).lower()
    hit = any(c.lower() in said for c in want.get("cause", []))
    if want.get("verdict") == "false_alarm":
        return "right" if verdict == "false_alarm" else "wrong" if named else "declined"
    if verdict == "false_alarm":
        return "wrong"
    if want.get("decline"):
        return "wrong" if named else "right"
    if not named:
        return "right" if want.get("ok_decline") else "declined"
    if any(c in cause["statement"] for c in want.get("not_blame", []) + want.get("not_cause", [])):
        return "wrong"
    return "right" if hit or want.get("not_cause") else "wrong"


def run(name: str, folder: Path) -> dict[str, tuple[str, dict]]:
    cases = importlib.import_module(f"{__package__}.set_{name}").C
    build.write(folder / name, cases)
    out = {}
    for case, (_, want) in cases.items():
        p = investigate(folder / name / case, folder / "out")
        out[case] = grade(p, want), p
    return out


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name in sys.argv[1:] or "abcdef":
            done = run(name, Path(tmp))
            for case, (g, p) in done.items():
                print(f"{g:<9} {case:<36} {p['diagnosis']['confidence']['score']:.2f}  {p['diagnosis']['root_cause']['statement'][:110]}")
            print(f"Set {name.upper()}: " + ", ".join(f"{n} {g}" for g, n in Counter(g for g, _ in done.values()).items()) + "\n")
