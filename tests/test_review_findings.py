"""Gaps found by outside reviewers, kept closed."""
import json
import re

import pytest

from exhibit import llm
from exhibit.engine import CAP_NO_MAP, Engine
from exhibit.evidence import Case
from exhibit.investigate import investigate
from exhibit.masking import Masker
from exhibit.providers import Scripted
from exhibit.tools import Toolbox
from exhibit.verify import check_cause
from exhibit.web import case as case_page

from test_rules import ROOT, _conclusion, _eid, _script
from worst import build


# -- A real citation is not enough: it must be about the claim --------------------

@pytest.fixture(scope="module")
def parser_case():
    tb = Toolbox(Case(ROOT / "cases/INC-2107"))
    Engine(tb).investigate()
    find = lambda kind, words: next(i for i, e in tb.ledger.items() if e["kind"] == kind and words in e["text"])
    return tb, find("change", "1fe7426e8e"), find("change", "80167fa978"), find("log", "ValueError")


def _ask(tb, statement, cites, component):
    return check_cause({"verdict": "real_incident", "status": "established", "component": component,
                        "root_cause": {"statement": statement, "citations": [{"evidence": c} for c in cites]}}, tb)


def test_true_cause_passes(parser_case):
    tb, guilty, _, error = parser_case
    assert not _ask(tb, "Commit 1fe7426e8e broke the timestamp parser on scan-stream-loader.", [guilty, error], "scan-stream-loader")


@pytest.mark.parametrize("statement, component", [
    ("Commit deadbeefca on scan-stream-loader caused it.", "scan-stream-loader"),              # no such commit
    ("Commit 0123abcdef on scan-stream-loader caused it.", "scan-stream-loader"),
    ("The moon was full.", "hub-ops-dashboard"),                                                # nothing in common with the record
    ("A fault in load-hub-manifest caused the trouble.", "load-hub-manifest")])                 # a component the record has nothing to do with
def test_real_evidence_for_an_unrelated_cause_is_refused(parser_case, statement, component):
    tb, _, innocent, _ = parser_case
    assert _ask(tb, statement, [innocent], component)


def test_a_cause_cannot_come_after_its_effect(parser_case):
    tb, guilty, _, error = parser_case
    early = {**tb.ledger[error], "id": "E900", "time": "2026-11-18T01:00:00Z"}
    real, tb.ledger["E900"] = tb.ledger.get("E900"), early
    try:
        assert any("came after" in p for p in _ask(tb, "Commit 1fe7426e8e broke scan-stream-loader.", [guilty, "E900"], "scan-stream-loader"))
    finally:
        del tb.ledger["E900"]


def test_blaming_another_change_counts_as_disagreement(tmp_path):
    """Same place and same kind of failure, but not the same culprit."""
    p = _script([lambda sent: json.dumps(_conclusion(_eid(sent, "80167fa978"), "80167fa978", failure_class="app_defect"))])
    pkg = investigate(ROOT / "cases/INC-2107", tmp_path, p)
    assert pkg["second_opinion"]["failure_class"] == "app_defect" and pkg["second_opinion"]["component"] == "scan-stream-loader"
    assert not pkg["second_opinion"]["agrees"] and pkg["diagnosis"]["confidence"]["score"] <= 0.5
    assert "Second opinion disagrees, so confidence is held" in case_page(tmp_path / "INC-2107", "t").decode()


# -- Budget -----------------------------------------------------------------------

def test_a_model_that_never_concludes_still_leaves_a_package(tmp_path):
    p = Scripted([{"thought": "again", "actions": [{"tool": "overview", "args": {}}]}] * llm.MAX_TURNS)
    pkg = investigate(ROOT / "cases/INC-2107", tmp_path, p)
    assert pkg["provenance"]["reasoner"]["took_over_from"] == p.name and "second_opinion" not in pkg
    assert any("did not conclude" in b for b in pkg["diagnosis"]["confidence"]["basis"])
    assert json.loads((tmp_path / "INC-2107/usage.json").read_text("utf-8"))["seconds"] >= 0


def test_time_runs_out(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "MAX_SECONDS", -1)
    pkg = investigate(ROOT / "cases/INC-2107", tmp_path, Scripted([]))
    assert "minutes" in pkg["diagnosis"]["confidence"]["basis"][-1]


# -- Provider trouble and missing maps ----------------------------------------------

NOTICE = [{"provider": "Google Cloud", "product": "BigQuery", "status": "SERVICE_DISRUPTION", "start": build.z(build.at(8, 50)), "description": "Elevated errors for BigQuery jobs."}]


def _cloud_logs(names):
    rows = []
    for n in names:
        for h in range(9):
            rows.append({"timestamp": build.z(build.at(h)), "severity": "INFO", "textPayload": "done", "resource": {"type": "bigquery_job", "labels": {"resource_name": n}}})
        for k in range(6):
            rows.append({"timestamp": build.z(build.at(9, 2 + k)), "severity": "ERROR", "textPayload": "backendError: 503 Service Unavailable. Retrying may solve the problem.",
                         "resource": {"type": "bigquery_job", "labels": {"resource_name": n}}})
    return build.jl(rows)


def test_an_outage_is_not_pinned_on_a_coincidental_commit(tmp_path):
    files = {"signal.json": build.sig("daily-ledger", "errors", 90, "daily-ledger errors are high"), "status_page.json": NOTICE,
             "logs.jsonl": _cloud_logs(["daily-ledger", "stock-rollup", "fraud-features"]),
             "commits.jsonl": build.jl([build.commit("ab12ab12ab", build.at(8, 45), "daily-ledger", "Shorten polling interval", "-poll_interval_s: 60\n+poll_interval_s: 30", "poll.yaml")])}
    build.write(tmp_path, {"case": (files, {})})
    d = investigate(tmp_path / "case", tmp_path / "out")["diagnosis"]
    assert "Provider degradation of BigQuery" in d["root_cause"]["statement"], d["root_cause"]["statement"]
    assert d["confidence"]["score"] <= CAP_NO_MAP and any("no dependency map" in b for b in d["confidence"]["basis"])


# -- Service levels are compared when given and never assumed ------------------------

def test_service_level(case_copy, tmp_path):
    assert "No service level (SLA or SLO) was supplied" in investigate(ROOT / "cases/INC-2101", tmp_path)["assessment"]["severity_basis"]
    c = case_copy("INC-2101")
    f = c / "catalog/lineage.json"
    d = json.loads(f.read_text("utf-8"))
    for n in d["nodes"]:
        if n["name"] == "eta-serving-api":
            n["feature_age_slo_minutes"] = 90
    f.write_text(json.dumps(d), "utf-8")
    why = investigate(c, tmp_path / "slo")["assessment"]["severity_basis"]
    assert re.search(r"eta-serving-api feature_age_minutes reached [\d.]+ against a service level of 90: breached", why), why


def test_the_picture_links_to_evidence_and_escapes_names(tmp_path):
    investigate(ROOT / "cases/INC-2107", tmp_path)
    page = case_page(tmp_path / "INC-2107", "t").decode()
    svg = page[page.index("<svg"):page.index("</svg>")]
    assert "scan-stream-loader" in svg and set(re.findall(r"href='#(E\d+)'", svg)) <= set(re.findall(r"<div class='ev' id='(E\d+)'", page))
    from exhibit.web import drawing
    assert "<b>" not in drawing({"nodes": [{"name": "<b>", "role": "start", "evidence": None}, {"name": "y", "role": "affected", "evidence": None}], "edges": [["<b>", "y"], ["y", "<b>"]]})


# -- Unfamiliar secrets ------------------------------------------------------------

@pytest.mark.parametrize("line, secret", [
    ("npm publish with " + "npm_" + "a1B2" * 9, "a1B2a1B2"), ("remote: " + "glpat-" + "Zx9_" * 5, "Zx9_Zx9_"), ("mail via " + "SG." + "aB3d" * 5 + "." + "eF6h" * 8, "eF6heF6h"),
    ("hub " + "hf_" + "aBcD" * 8, "aBcDaBcD"), ("password hunter2222 rejected for app", "hunter2222"), ("pwd is hunter22", "hunter22"),
    ("using key 9f8Kq2LmX7vR4tYp1ZsW6bNc to sign", "9f8Kq2"), ("header x9: " + "aZ3" * 14, "aZ3aZ3"),
    ("refund to IBAN DE89 3704 0044 0532 0130 00 failed", "0532"), ("paid by asha.k@okhdfcbank today", "asha.k")])
def test_unfamiliar_secrets_are_masked(line, secret):
    assert secret not in Masker().text(line)


@pytest.mark.parametrize("line", [
    "commit 64a1488eff66138d7f94aad43b5a94013b947337", "sha256:9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08", "job_AbC123 finished in 45 s",
    "password attempts exceeded for app", "password reset 3 times", "primary key order_id2024 violated", "KeyError: 'crust_type'", "image gcr.io/acme/api:v1.2.3 pulled",
    "token expired at 2026-12-09T09:00:00Z", "trace 4bf92f3577b34da6a3ce929d0e0e4736", "read bigquery.googleapis.com/projects/acme-data-prod"])
def test_ordinary_text_is_left_alone(line):
    assert Masker().text(line) == line
