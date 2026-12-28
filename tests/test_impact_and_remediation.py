"""Findings from a teammate's second review: impact on other branches, repairs without evidence, and what a revision changed."""
import json
import re
import shutil
import subprocess

import pytest

from exhibit import gate
from exhibit.cli import main
from exhibit.engine import Engine
from exhibit.evidence import Case
from exhibit.guard import fingerprint
from exhibit.investigate import investigate, what_if
from exhibit.tools import KNOWLEDGE, Toolbox
from exhibit.verify import verify

from conftest import ROOT
from worst import build

EDGES = "from,to\nraw,facts\nfacts,scores\nfacts,ops-board\nscores,api\nfacts,archive\n"


def platform(tmp_path, commit, error, metrics, edges=EDGES, name="case"):
    """The alert is on `api`. `ops-board` hangs off another branch, and nothing measures `archive`."""
    files = {"signal.json": build.sig("api", "age_minutes", 200, "api age_minutes is 200"), "commits.jsonl": build.jl([commit]),
             "logs.jsonl": build.jl(build.info("facts", "done") + build.errs("facts", error, (9, 2), 15)), "metrics.csv": build.csv(metrics)}
    if edges:
        files["edges.csv"] = edges
    build.write(tmp_path, {name: (files, {})})
    return tmp_path / name


SQL = "Syntax error: Expected end of input but got keyword FORM at [3:8]"
TYPO = lambda: build.commit("ab12ab12ab", build.at(8, 55), "facts", "Tidy the facts query", "-SELECT id\n-FROM raw\n+SELECT id\n+FORM raw", "sql/facts/build.sql")
late = lambda c, metric="age_minutes": build.hourly(c, metric, 12, lambda h, v: 60 * h + 72)
flat = lambda c, metric, v: build.hourly(c, metric, v, lambda h, x: x)


def test_an_effect_on_another_branch_is_not_called_unaffected(tmp_path):
    p = investigate(platform(tmp_path, TYPO(), SQL, late("api") + late("ops-board") + flat("scores", "error_rate", 1)), tmp_path / "out")
    d = p["impact"]["detail"]
    assert "ops-board" in p["impact"]["affected"] and "ops-board" not in p["impact"]["at_risk"]
    assert {x["component"]: x["how"] for x in d["affected"]}["ops-board"] == "indirect"
    assert d["checked_normal"] == ["scores"] and d["not_measured"] == ["archive"]


def test_no_package_calls_a_sick_component_fine(results):
    """The general rule behind the report: whatever is listed as normal or at risk must be so in the evidence."""
    for name, (p, _) in results.items():
        tb = Toolbox(Case(ROOT / "cases" / name))
        sick = {m["component"] for m in tb.call("metric_anomalies")}
        assert not sick & set(p["impact"]["at_risk"]), name
        shown = {e["id"] for e in p["evidence"]}
        for x in p["impact"].get("detail", {}).get("affected", ()):
            assert x["evidence"] in shown, name


def test_without_a_map_the_reach_is_unknown(tmp_path):
    p = investigate(platform(tmp_path, TYPO(), SQL, late("api") + late("ops-board"), edges=None), tmp_path / "out")
    assert not p["impact"]["detail"]["dependency_map_supplied"]
    assert "unknown, as no dependency map was supplied" in (tmp_path / "out/case/package.md").read_text("utf-8")


def test_a_query_that_never_ran_needs_no_rebuild(tmp_path):
    p = investigate(platform(tmp_path, TYPO(), SQL, late("api") + late("ops-board")), tmp_path / "out")
    r, d = p["recommendation"], p["diagnosis"]
    assert d["status"] != "not_established" and "ab12ab12ab" in d["root_cause"]["statement"]
    said = json.dumps(r["actions"]).lower()
    assert not re.search(r"duplicate|uniqueness|rebuild|distinct", said)
    assert [x["title"] for x in r["withheld"]] == ["Rebuild affected partitions"]
    assert r["where"]["files"] == ["sql/facts/build.sql"] and "line 3, column 8" in r["where"]["error_points_to"]["text"]
    assert all(x["status"] == "PROPOSED - NOT APPLIED" and x["prerequisite"] for x in r["actions"])


def test_duplicated_output_does_get_a_rebuild(results):
    r = results["INC-2102"][0]["recommendation"]
    rebuild = next(x for x in r["actions"] if x["title"] == "Rebuild affected partitions")
    texts = {e["id"]: e["text"] for e in results["INC-2102"][0]["evidence"]}
    assert rebuild["because"] and all(re.search("rose|fell", texts[i]) for i in rebuild["because"])


@pytest.mark.parametrize("cls", sorted(KNOWLEDGE))
def test_no_advice_to_revert_what_was_never_changed(cls):
    k = KNOWLEDGE[cls]
    first = k.get("no_change") or k["actions"][0]
    assert not re.search(r"\b(?:revert|undo|before) \{cause\}|what \{cause\} started", first["detail"], re.I)


def test_no_fix_is_offered_for_a_cause_that_fails_its_check():
    tb = Toolbox(Case(ROOT / "cases" / "INC-2107"))
    f = Engine(tb).investigate()
    f["root_cause"]["citations"] = [{"evidence": "E999"}]
    f, removed = verify(f, tb)
    assert removed and [a["title"] for a in f["actions"]] == ["Collect the missing evidence before changing anything"]
    assert not f["where"] and f["proposed_change"] is None


def test_the_proposed_patch_really_undoes_the_change(tmp_path):
    """git itself applies it to the changed files and gets the originals back."""
    if not shutil.which("git"):
        pytest.skip("git is not installed")
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True, text=True).stdout
    repo = tmp_path / "repo"
    repo.mkdir()
    old = {"sql/a.sql": "SELECT id\nFROM raw\nWHERE id > 0\n-- end\n", "conf/b.yaml": "x: 1\ny: 2\nz: 3\n"}
    new = {"sql/a.sql": "SELECT id\nFORM raw\nWHERE id > 0\n-- end\n", "conf/b.yaml": "x: 1\ny: 5\nz: 3\n"}
    put = lambda files: [((repo / n).parent.mkdir(exist_ok=True), (repo / n).write_text(t, "utf-8", newline="\n")) for n, t in files.items()]
    git("init", "-q")
    git("config", "core.autocrlf", "false")
    put(old)
    git("add", ".")
    put(new)
    commit = {**TYPO(), "diff": git("diff", "--no-color")}
    p = investigate(platform(tmp_path / "cases", commit, SQL, late("api")), tmp_path / "out")
    patch = p["recommendation"]["proposed_change"]
    assert patch.startswith("# PROPOSED - NOT APPLIED")
    (tmp_path / "undo.patch").write_text(patch + "\n", "utf-8", newline="\n")
    git("apply", str(tmp_path / "undo.patch"))
    assert {n: (repo / n).read_text("utf-8") for n in old} == old


def test_a_new_revision_says_what_changed(case_copy, tmp_path):
    c, out = case_copy("INC-2107"), tmp_path / "out"
    first = investigate(c, out)
    assert "compared_with_previous" not in first
    sha = re.search(r"Commit (\w+)", first["diagnosis"]["root_cause"]["statement"]).group(1)
    gate.decide(out / "INC-2107", "send_back", "Asha", "Not this commit", "INC-2107", sha)
    second = investigate(c, out)
    d = second["compared_with_previous"]
    assert d["previous_sha256"] == first["package_sha256"] and sha in d["before"]["root_cause"] and d["after"] != d["before"]
    assert not d["case_files_changed"] and gate.load(out / "INC-2107")["revision"] == 2
    assert "What changed since revision 1" in (out / "INC-2107/package.md").read_text("utf-8")


def test_what_if_changes_the_answer_and_nothing_else(case_copy, tmp_path, capsys):
    c, out = case_copy("INC-2107"), tmp_path / "out"
    p = investigate(c, out)
    before = fingerprint(c), fingerprint(out)
    cause = p["diagnosis"]["root_cause"]["citations"][0]["evidence"]
    r = what_if(c, p, [cause])
    assert r["before"]["status"] == "established" and r["after"]["confidence"] < r["before"]["confidence"] and r["after"]["status"] != "established"
    assert main(["--out", str(out), "whatif", str(c), "--without", "change", "log"]) == 0
    assert "unchanged" in capsys.readouterr().out
    assert (fingerprint(c), fingerprint(out)) == before
    for bad in ("E999", "nonsense", "doc"):
        with pytest.raises(ValueError):
            what_if(c, p, [bad])


def test_the_same_case_gives_the_same_package_in_every_process(tmp_path):
    """Python orders sets differently in each process, and none of that may reach a package."""
    import os
    import sys
    made = []
    for seed in ("1", "2", "3"):
        subprocess.run([sys.executable, "-m", "exhibit", "--out", str(tmp_path / seed), "investigate", str(ROOT / "cases/INC-2101"), "--quiet"],
                       cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": seed}, check=True, capture_output=True)
        made.append((tmp_path / seed / "INC-2101/package.json").read_bytes())
    assert made[0] == made[1] == made[2]
