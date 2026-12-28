"""The review page: local only, token-checked, and escaping whatever the evidence contains."""
import http.client
import re
import threading
from pathlib import Path
from urllib.parse import urlencode

import pytest

from exhibit import gate
from exhibit.investigate import investigate
from exhibit.web import make_server


@pytest.fixture
def site(case_copy, tmp_path):
    c = case_copy("INC-2103")
    log = c / "telemetry/logs.jsonl"
    log.write_text(log.read_text("utf-8").replace("PERMISSION_DENIED:", "PERMISSION_DENIED: <script>alert(1)</script>"), "utf-8")
    investigate(c, tmp_path / "out")
    server = make_server(tmp_path / "out", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(method, path, body=None, host=None):
        con = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        con.request(method, path, urlencode(body) if body else None, {"Host": host or f"127.0.0.1:{server.server_port}", "Content-Type": "application/x-www-form-urlencoded"})
        r = con.getresponse()
        return r.status, r.read().decode()
    yield ask, tmp_path / "out" / "INC-2103"
    server.shutdown()
    server.server_close()


def test_pages_render_and_escape(site):
    ask, _ = site
    assert "INC-2103" in ask("GET", "/")[1]
    status, body = ask("GET", "/case/INC-2103")
    assert status == 200 and "<script>" not in body and "&lt;script&gt;" in body
    assert ask("GET", "/case/..%2F..%2Fsecret")[0] == 404
    assert ask("GET", "/", host="evil.example")[0] == 403


def test_decision_needs_token_and_typed_id(site):
    ask, folder = site
    form = {"decision": "approve", "reviewer": "Asha", "confirm": "INC-2103", "token": "guess"}
    assert ask("POST", "/case/INC-2103/decide", form)[0] == 403
    form["token"] = re.search(r"name='token' value='([^']+)'", ask("GET", "/case/INC-2103")[1]).group(1)
    status, body = ask("POST", "/case/INC-2103/decide", {**form, "confirm": "no", "note": "Look <b>again</b>"})
    assert status == 400 and "Look &lt;b&gt;again&lt;/b&gt;</textarea>" in body and "value='approve' selected" in body and "value='Asha'" in body
    assert gate.state(folder) == "awaiting_human_decision"
    assert ask("POST", "/case/INC-2103/decide", form)[0] == 200
    assert gate.state(folder) == "approve"


def test_bad_requests_and_edited_packages_get_an_answer(site):
    ask, folder = site
    token = re.search(r"name='token' value='([^']+)'", ask("GET", "/case/INC-2103")[1]).group(1)
    form = {"decision": "approve", "reviewer": "Asha", "confirm": "INC-2103"}
    assert ask("POST", "/case/INC-2103/decide", {**form, "token": "caf\u00e9"})[0] == 403
    f = folder / "package.json"
    f.write_text(f.read_text("utf-8").replace("SEV2", "SEV4"), "utf-8")
    assert ask("POST", "/case/INC-2103/decide", {**form, "token": token})[0] == 409
    assert not (folder / "decisions.jsonl").exists()
    f.write_text("{", "utf-8")
    assert ask("GET", "/case/INC-2103")[0] == 409


def test_downloads_are_named_files_and_only_when_intact(site):
    ask, folder = site
    status, body = ask("GET", "/case/INC-2103/package.json")
    assert status == 200 and '"case_id": "INC-2103"' in body
    assert ask("GET", "/case/INC-2103/package.md")[0] == 200
    for other in ("usage.json", "..%2F..%2Fpackage.json", "x/package.json", "decisions.jsonl"):
        assert ask("GET", f"/case/INC-2103/{other}")[0] == 404
    f = folder / "package.json"
    f.write_text(f.read_text("utf-8").replace("SEV2", "SEV4"), "utf-8")
    assert ask("GET", "/case/INC-2103/package.json")[0] == 409
