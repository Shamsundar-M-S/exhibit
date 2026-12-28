"""Awkward files, tampered packages and wrong arguments: a clear answer every time, never a traceback."""
import json

import pytest

from exhibit import cli, gate
from exhibit.evidence import Case, iso
from exhibit.investigate import investigate
from exhibit.masking import Masker
from platform_sim.__main__ import _seeds

WHEN = "2026-12-01T10:00:00Z"
SIGNAL = json.dumps({"component": "orders-loader", "metric": "rows", "value": 5, "timestamp": WHEN, "message": "rows low"})
LOG = "2026-12-01 09:30:00 ERROR orders-loader connection refused\n2026-12-01 09:40:00 ERROR orders-loader connection refused\n"


@pytest.fixture
def make(tmp_path):
    def build(files):
        d = tmp_path / "case"
        d.mkdir()
        for name, body in files.items():
            (d / name).write_bytes(body if isinstance(body, bytes) else body.encode())
        return d
    return build


@pytest.mark.parametrize("name,log", [
    ("a.log", LOG.encode("utf-16")), ("a.log", LOG.encode() + "2026-12-01 09:45:00 ERROR orders-loader caf\u00e9\n".encode("latin-1")),
    ("a.log", LOG.replace("\n", "\r\n").encode()),
    ("a.csv", b"timestamp;service;severity;message\n2026-12-01T09:30:00Z;orders-loader;ERROR;connection refused\n"),
    ("a.yaml", b"- timestamp: 2026-12-01T09:30:00Z\n  service: orders-loader\n  severity: ERROR\n  message: connection refused\n")])
def test_logs_are_read_in_any_common_encoding_or_layout(make, tmp_path, name, log):
    p = investigate(make({"signal.json": SIGNAL, name: log}), tmp_path / "out")
    assert p["assessment"]["failure_class"] == "auth_connectivity" and p["diagnosis"]["component"] == "orders-loader"
    assert not p["safety"]["unreadable_files"] and "\r" not in json.dumps(p["evidence"])


@pytest.mark.parametrize("signal", [
    {"status": "firing", "alerts": [{"labels": {"service": "orders-loader"}, "annotations": {"summary": "rows low"}, "startsAt": WHEN}]},
    [{"component": "orders-loader", "timestamp": WHEN, "message": "rows low"}],
    {"AlarmName": "orders-loader-errors", "StateChangeTime": "2026-12-01T10:00:00.000+0000"},
    {"incident": {"resource_name": "orders-loader", "started_at": 1796119200, "summary": "rows low"}},
    "orders-loader has been slow since 2026-12-01 10:00:00",
    "From: alerts@example.com\nDate: Tue, 01 Dec 2026 10:00:00 +0000\nSubject: orders-loader is failing\n"])
def test_an_alert_keeps_its_component_and_time_however_it_is_wrapped(make, signal):
    text = isinstance(signal, str)
    c = Case(make({"signal.txt" if text else "signal.json": signal if text else json.dumps(signal), "a.log": LOG}))
    assert c.signal["component"] == "orders-loader" and iso(c.signal["ts"]) == WHEN


def test_a_missing_alert_time_is_disclosed(make, tmp_path):
    investigate(make({"signal.txt": "orders-loader is slow", "a.log": LOG}), tmp_path / "out")
    assert "the signal gave no time" in (tmp_path / "out/case/package.md").read_text("utf-8")


@pytest.mark.parametrize("when", ["0001-01-01T00:00:00Z", "9999-12-31T23:00:00Z"])
def test_an_impossible_date_does_not_stop_the_run(make, tmp_path, when):
    assert investigate(make({"signal.json": SIGNAL.replace(WHEN, when), "a.log": LOG}), tmp_path / "out")["revision"] == 1


@pytest.mark.parametrize("body", [b"", b"  \n", b"\x00\x01\x02"])
def test_an_unusable_signal_is_one_clear_line(make, tmp_path, capsys, body):
    assert cli.main(["--out", str(tmp_path / "out"), "investigate", str(make({"signal.json": body}))]) == 1
    err = capsys.readouterr().err
    assert "case: stopped. signal.json is" in err and "Traceback" not in err


@pytest.mark.parametrize("key,value", [
    ("card_number", 4111111111111111), ("phone", 9876543210), ("password", 123456), ("partnerApiKey", "abcd1234"), ("approved_by", "Asha Rao"),
    ("m", "aws_secret_access_key=wJalrXUtnFEMIK7MDENG"), ("m", "Authorization: Token abcdef1234567890"), ("m", "password=abc12"),
    ("m", "https://hooks.slack.com/" + "/".join(["services", "T" + "0" * 8, "B" + "0" * 8, "X" * 24])), ("m", "secret: s3cr3tvalue"), ("m", "call 9876543210")])
def test_more_shapes_of_secret_are_masked(key, value):
    out = str(Masker().value(key, value))
    assert "<" in out and str(value).split("=")[-1].split(": ")[-1].split("/")[-1].split()[-1] not in out


@pytest.mark.parametrize("text", ["secret: projects/x/secrets/y", "secret version 3 disabled", "password expired for user", "rows=9876543210", "tokens: 5000 used"])
def test_diagnostic_text_survives_masking(text):
    assert Masker().text(text) == text


def test_personal_data_in_a_file_name_is_masked(make, tmp_path):
    p = investigate(make({"signal.json": SIGNAL, "asha.rao@example.com.log": LOG}), tmp_path / "out")
    assert "asha.rao@" not in json.dumps(p)


def test_tampering_is_reported_and_does_not_hide_other_packages(results, tmp_path, capsys):
    import shutil
    for name in ("INC-2103", "INC-2104", "INC-2110"):
        shutil.copytree(results[name][1], tmp_path / name)
    f = tmp_path / "INC-2103/package.json"
    f.write_text(f.read_text("utf-8").replace("SEV2", "SEV4"), "utf-8")
    (tmp_path / "INC-2104/package.json").write_text("{", "utf-8")
    assert cli.main(["--out", str(tmp_path), "list"]) == 1
    out = capsys.readouterr().out
    assert out.count("CANNOT BE TRUSTED") == 2 and "INC-2110" in out
    (tmp_path / "INC-2110/decisions.jsonl").write_text("garbage\n", "utf-8")
    with pytest.raises(gate.GateError):
        gate.state(tmp_path / "INC-2110")


def test_the_trace_lists_every_exhibit_the_package_shows(results):
    for pkg, folder in results.values():
        trace = [json.loads(line) for line in (folder / "trace.jsonl").read_text("utf-8").splitlines()]
        assert {e["id"] for e in pkg["evidence"]} <= {i for e in trace for i in e["evidence"]}, folder.name


def test_a_note_the_engine_cannot_read_is_not_called_answered(case_copy, tmp_path):
    c, out = case_copy("INC-2103"), tmp_path / "out"
    investigate(c, out)
    gate.decide(out / "INC-2103", "send_back", "Asha", "Check the owner first", "INC-2103")
    investigate(c, out)
    text = (out / "INC-2103/package.md").read_text("utf-8")
    assert "Check the owner first" in text and "cannot read a note" in text and "answers" not in text


@pytest.mark.parametrize("args", [["serve", "--port", "99999"], ["serve", "--port", "x"]])
def test_bad_ports_are_refused(args):
    with pytest.raises(SystemExit):
        cli.main(args)


def test_seed_ranges():
    import argparse
    assert list(_seeds("9000-9002")) == [9000, 9001, 9002] and list(_seeds("7")) == [7]
    for bad in ("abc", "9-3", "-", "1-2-3", ""):
        with pytest.raises(argparse.ArgumentTypeError):
            _seeds(bad)
