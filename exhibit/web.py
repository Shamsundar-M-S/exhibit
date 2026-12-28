"""The local review page: read a package, follow its evidence, record a decision.

Served on this machine only. The page can do one thing beyond showing files:
hand a person's decision to the approval gate.
"""
from __future__ import annotations

import html
import json
import os
import re
import secrets
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import gate
from .package import STATUS_TEXT, VERDICT_TEXT, about_note, impact_lines, where_lines

E = lambda s: html.escape(str(s))
_ISO = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


def T(s) -> str:
    """Escape prose, and print its times the way a person writes them. Evidence itself is never reworded."""
    return _ISO.sub(lambda m: f"{(d := datetime.fromisoformat(m.group(0))).day} {d:%b %H:%M} UTC", E(s))


DECIDED = {"awaiting_human_decision": "Awaiting human decision", "approve": "Approved", "reject": "Rejected", "send_back": "Further investigation requested"}
FILES = {"package.json": "application/json", "package.md": "text/markdown", "trace.jsonl": "application/x-ndjson", "decisions.jsonl": "application/x-ndjson"}


def count(n: int, one: str) -> str:
    return f"{n} {one}" + ("" if n == 1 else "s")


CSS = """
*{box-sizing:border-box}body{margin:0;background:#fff;color:#000;font:16px/1.5 Georgia,'Times New Roman',serif}
main{max-width:1180px;margin:0 auto;padding:28px 24px 80px}a{color:#000}h1{font-size:30px;line-height:1.2;margin:0 0 6px}h2{font-size:20px;margin:34px 0 10px;border-top:2px solid #000;padding-top:10px}
h3{font-size:17px;margin:18px 0 4px}p{margin:6px 0 10px;max-width:75ch}table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:7px 12px 7px 0;border-bottom:1px solid #bbb}
code,pre,.t{font-family:Consolas,Menlo,monospace;font-size:13.5px}pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:0;padding:10px;border:1px solid #000}
.cols{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:44px}.side{position:sticky;top:20px;align-self:start}.lead{font-size:21px;line-height:1.4;max-width:60ch}
.facts{display:flex;flex-wrap:wrap;gap:6px 32px;margin:14px 0 20px}.facts b{display:block;font-size:19px}ol.chain{list-style:none;padding:0;margin:0}ol.chain li{border-left:3px solid #000;padding:2px 0 16px 18px;max-width:80ch;overflow-wrap:anywhere}ol.chain li:last-child{border-left-style:double}
a.x{font:700 12.5px Consolas,monospace;text-decoration:none;border:1px solid #000;padding:0 5px;white-space:nowrap}a.x:hover{background:#000;color:#fff}.ev{margin:14px 0}.ev .close{display:none}
/* A clicked exhibit opens over the page, beside the claim that cites it. No script is needed. */
.ev:target{position:fixed;right:24px;bottom:24px;width:min(680px,calc(100vw - 48px));max-height:62vh;overflow:auto;margin:0;background:#fff;border:3px solid #000;padding:12px 18px 18px;z-index:9}
.ev:target .close{display:block;float:right;font-weight:700}
td.n{white-space:nowrap}
form{border:2px solid #000;padding:16px}label{display:block;margin:10px 0 3px;font-weight:700}input,textarea,select,button{font:inherit;width:100%;padding:8px;border:1px solid #000;background:#fff;color:#000;border-radius:0}button{margin-top:14px;background:#000;color:#fff;cursor:pointer}
:focus-visible{outline:3px solid #000;outline-offset:2px}.warn{border:2px solid #000;padding:10px 14px;margin:14px 0}.refuted{text-decoration:line-through}.wide{overflow-x:auto}
@media(max-width:860px){.cols{grid-template-columns:minmax(0,1fr)}.side{position:static}}
"""


def page(title: str, body: str) -> bytes:
    return (f"<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{E(title)}</title><style>{CSS}</style><main>{body}</main></html>").encode()


def ex(ids) -> str:
    return " ".join(f"<a class='x' href='#{E(i)}'>{E(i)}</a>" for i in ids)


def cites(c: dict) -> str:
    return ex(dict.fromkeys(x["evidence"] for x in c["citations"]))


def drawing(m: dict) -> str:
    """The route of the failure through the dependency map, as a plain picture. Boxes link to their evidence."""
    nodes = {n["name"]: n for n in m.get("nodes", ())}
    if not 2 <= len(nodes) <= 24:
        return ""
    row = dict.fromkeys(nodes, 0)
    for _ in nodes:                                        # longest way down; the count bounds it if the map has a loop
        for a, b in m["edges"]:
            row[b] = min(max(row[b], row[a] + 1), len(nodes))
    levels = {r: [n for n in nodes if row[n] == r] for r in sorted(set(row.values()))}
    wide, w, h, gap = max(map(len, levels.values())), 230, 34, 30
    width, at = max(2, wide) * (w + 20), {}
    for y, names in enumerate(levels.values()):
        for i, n in enumerate(names):
            at[n] = ((width - len(names) * (w + 20)) / 2 + i * (w + 20) + 10, y * (h + gap) + 6)
    out = "".join(f"<path d='M{at[a][0] + w / 2:.0f} {at[a][1] + h:.0f}L{at[b][0] + w / 2:.0f} {at[b][1] - 1:.0f}' stroke='#000' marker-end='url(#tip)'/>" for a, b in m["edges"])
    look = {"start": "fill='#000' stroke='#000'", "affected": "fill='#fff' stroke='#000' stroke-width='3'"}
    for n, (x, y) in at.items():
        name = n if len(n) <= 27 else n[:26] + "\u2026"
        box = (f"<rect x='{x:.0f}' y='{y:.0f}' width='{w}' height='{h}' {look.get(nodes[n]['role'], 'fill=\"#fff\" stroke=\"#000\" stroke-dasharray=\"5 4\"')}/>"
               f"<text x='{x + w / 2:.0f}' y='{y + 22:.0f}' text-anchor='middle' font-size='14' fill='{'#fff' if nodes[n]['role'] == 'start' else '#000'}'>{E(name)}</text>")
        out += f"<a href='#{E(nodes[n]['evidence'])}'>{box}</a>" if nodes[n]["evidence"] else box
    return (f"<h2>Where it spread</h2><p>Black: where trouble first appears. Thick border: affected. Dashed: in the path or downstream, with no effect found in what was supplied. Click a box for its evidence.</p>"
            f"<div class='wide'><svg viewBox='0 0 {width} {len(levels) * (h + gap)}' width='{width}' style='max-width:100%;height:auto' role='img' aria-label='Dependency map of the failure'>"
            f"<defs><marker id='tip' viewBox='0 0 8 8' refX='7' refY='4' markerWidth='8' markerHeight='8' orient='auto'><path d='M0 0L8 4L0 8z'/></marker></defs>{out}</svg></div>")


def index(root: Path) -> bytes:
    rows, seen = "", []
    for f in sorted(root.glob("*/package.json")):
        try:
            p, st = gate.load(f.parent), gate.state(f.parent)
        except (gate.GateError, ValueError, KeyError) as e:
            rows += f"<tr><td>{E(f.parent.name)}</td><td colspan='4'>Cannot be trusted: {E(e)}</td></tr>"
            continue
        seen.append((p, st))
        rows += (f"<tr><td class='n'><a href='/case/{quote(f.parent.name)}'>{E(p['case_id'])}</a></td><td>{E(VERDICT_TEXT[p['assessment']['verdict']])}</td><td>{E(p['assessment']['severity'])}</td>"
                 f"<td>{E(p['diagnosis']['root_cause']['statement'])}</td><td>{E(DECIDED[st])}</td></tr>")
    facts = "".join(f"<span>{k}<b>{n}</b></span>" for k, n in (("Cases", len(seen)), ("Real incidents", sum(p["assessment"]["verdict"] == "real_incident" for p, _ in seen)),
                    ("False alarms", sum(p["assessment"]["verdict"] == "false_alarm" for p, _ in seen)), ("SEV1 or SEV2", sum(p["assessment"]["severity"] in ("SEV1", "SEV2") for p, _ in seen)),
                    ("Cause not established", sum(p["diagnosis"]["status"] == "not_established" for p, _ in seen)), ("Awaiting a decision", sum(st == "awaiting_human_decision" for _, st in seen))))
    return page("Exhibit", f"<h1>Cases for review</h1><p>The agent has finished with these. Nothing happens until a person decides.</p><div class='facts'>{facts}</div><div class='wide'><table>"
                f"<tr><th>Case</th><th>Verdict</th><th>Severity</th><th>Finding</th><th>Decision</th></tr>{rows}</table></div>" if rows else
                "<h1>No cases yet</h1><p>Run <code>python -m exhibit investigate</code>, then reload this page.</p>")


def usage(folder: Path) -> str:
    """What the model cost, from the record of the run. Nothing is shown for a run that used none."""
    try:
        u = json.loads((folder / "usage.json").read_text("utf-8"))
        if not u.get("model"):
            return ""
        read = sum(u.get(k, 0) for k in ("input_tokens", "cache_read_tokens", "cache_write_tokens"))
        return (f"Recorded for this run: {count(u['calls'], 'model call')}, {read:,} tokens read, {u['output_tokens']:,} written, {count(u['tool_calls'], 'tool call')}"
                + (f", {u['seconds']:.0f} s" if u.get("seconds") else "") + (f", ${u['list_price_usd']:.2f} at list price" if u.get("list_price_usd") else "") + ". ")
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def case(folder: Path, token: str, message: str = "", typed: dict | None = None) -> bytes:
    was = lambda k: E((typed or {}).get(k, ""))            # a refused decision keeps what the person wrote
    pick = lambda k: f"<option value='{k}'{' selected' if was('decision') == k else ''}>{'Request further investigation' if k == 'send_back' else k.capitalize()}</option>"
    p, st, log = gate.load(folder), gate.state(folder), gate.history(folder)
    a, d, r, s = p["assessment"], p["diagnosis"], p["recommendation"], p["safety"]
    b = [f"<p><a href='/'>All cases</a></p><h1>{E(p['case_id'])}, revision {p['revision']}</h1><p>Alert at {T(p['signal']['time'])}{' (assumed from the latest record, as the signal gave no time)' if p['signal'].get('time_assumed') and p['signal']['time'] != 'unknown time' else ''}: {T(p['signal']['message'].rstrip('. '))}.</p>"]
    if p.get("reviewer_note"):
        b.append(f"<div class='warn'>{T(about_note(p))}</div>")
    if p.get("compared_with_previous"):
        c = p["compared_with_previous"]
        say = lambda k, v: E(STATUS_TEXT.get(v, v) if k == "status" else VERDICT_TEXT.get(v, v) if k == "verdict" else "not determined" if v is None else v)
        b.append(f"<div class='warn'><b>What changed since revision {c['previous_revision']}</b><div class='wide'><table><tr><th></th><th>Revision {c['previous_revision']}</th><th>This revision</th></tr>"
                 + "".join(f"<tr><th>{k.replace('_', ' ').capitalize()}</th><td>{say(k, c['before'][k])}</td><td>{say(k, c['after'][k])}</td></tr>" for k in c["before"])
                 + f"</table></div><p>Newly cited evidence: {ex(c['evidence_added']) or 'none'}. The case files {'changed' if c['case_files_changed'] else 'did not change'} in between.</p></div>")
    if message:
        b.append(f"<div class='warn' role='status'>{E(message)}</div>")
    b.append(f"<div class='cols'><div><p class='lead'>{T(d['root_cause']['statement'])} {cites(d['root_cause'])}</p><div class='facts'>"
             f"<span>Verdict<b>{E(VERDICT_TEXT[a['verdict']])}</b></span><span>Severity<b>{E(a['severity'])}</b></span>"
             + (f"<span>Root cause<b>{E(STATUS_TEXT[d['status']])}</b></span>" if a["verdict"] != "false_alarm" else "") +
             f"<span>Confidence<b>{d['confidence']['score']:.2f}, {E(d['confidence']['level'])}</b></span>"
             + (f"<span>Failure class<b>{E(a['failure_class_title'] or a['failure_class'])}</b></span>" if a["failure_class"] else "") + "</div>")
    v, q = p["verification"], p["provenance"]
    who = f"Claude ({q['reasoner']['model']})" if q["reasoner"].get("model") else "The causal engine, with no language model,"
    b.append(f"<p>{E(who)} investigated. Code checked {count(v['claims_checked'], 'claim')} against {count(q['evidence_retrieved'], 'retrieved exhibit')} and removed {len(v['claims_removed'])}. "
             + usage(folder) +
             "Click an exhibit number to read the source beside the claim.</p>")
    if v["claims_removed"]:
        b.append("<div class='warn'><b>Removed because the evidence did not support it:</b>" + "".join(f"<p>{T(x['claim'])} ({T('; '.join(x['problems']))})</p>" for x in v["claims_removed"]) + "</div>")
    if s["instruction_like_total"]:
        b.append(f"<div class='warn'><b>{count(s['instruction_like_total'], 'record')} in this case {'tries' if s['instruction_like_total'] == 1 else 'try'} to give orders to an AI.</b> The agent treated the text as data and did not act on it. {ex(x['evidence'] for x in s['instruction_like_records'][:3])}</div>")
    if p.get("second_opinion"):
        o = p["second_opinion"]
        what = lambda x: E(str(x or "not determined").replace("_", " "))
        rows = "".join(f"<tr><th>{k}</th><td>{m}</td><td>{n}</td></tr>" for k, m, n in (
            ("Verdict", E(VERDICT_TEXT[a["verdict"]]), E(VERDICT_TEXT[o["verdict"]])), ("Kind of failure", what(a["failure_class"]), what(o["failure_class"])),
            ("Where", what(d["component"]), what(o["component"])), ("Cause", T(d["root_cause"]["statement"]), T(o["statement"]))))
        b.append(f"<div class='warn'><b>Second opinion {'agrees' if o['agrees'] else 'disagrees, so confidence is held at 0.50 or less'}.</b> Two separate investigations, side by side."
                 f"<div class='wide'><table class='two'><tr><th></th><th>{'Claude' if q['reasoner'].get('model') else E(q['reasoner']['name'])}</th><th>Causal engine, with no language model</th></tr>{rows}</table></div></div>")
    if d["causal_chain"]:
        b.append("<h2>How it happened</h2><ol class='chain'>" + "".join(f"<li>{T(c['statement'])} {cites(c)}</li>" for c in d["causal_chain"]) + "</ol>")
    b.append(drawing(p["impact"].get("dependency_map") or {}))
    b.append("<h2>Why this verdict</h2>" + "".join(f"<p>{T(c['statement'])} {cites(c)}</p>" for c in a["reasons"]) + f"<p>{E(a['severity_basis'])}</p>")
    if p["impact"]["affected"]:
        b.append("<h2>Impact</h2>" + "".join(f"<p><b>{E(k)}:</b> {E(v)}.</p>" for k, v in impact_lines(p)) + "".join(f"<p>{T(x['statement'])} {cites(x)}</p>" for x in p["impact"].get("measured", [])))
    b.append("<h2>Why this confidence</h2>" + "".join(f"<p>{T(x)}.</p>" for x in d["confidence"]["basis"]))
    b.append("<h2>Missing evidence</h2>" + ("".join(f"<p><b>{T(g['missing'])}.</b> {T(g['why_it_matters'])}</p>" for g in p["missing_evidence"]) or "<p>Nothing that would change the conclusion.</p>"))
    b.append("<h2>What to do about it</h2>")
    if where_lines(p):
        b.append("<table>" + "".join(f"<tr><th>{E(k)}</th><td><span class='t'>{E(v)}</span> {ex(ids)}</td></tr>" for k, v, ids in where_lines(p)) + "</table>")
    for x in r["actions"]:
        b.append(f"<h3>{E(x['title'])}</h3>" + (f"<p><b>{E(x['status'])}</b></p>" if x.get("status") else "") + f"<p>{E(x['detail'])} {ex(x.get('because') or ())}</p><table>" + "".join(f"<tr><th>{k}</th><td>{E(x[v])}</td></tr>" for k, v in
                 (*((("Before you start", "prerequisite"),) if x.get("prerequisite") else ()), ("Impact", "impact"), ("Risk", "risk"), ("Validate", "validation"), ("Roll back", "rollback"))) + "</table>")
    if r["proposed_change"]:
        b.append(f"<h3>Proposed change, not applied</h3><pre>{E(r['proposed_change'])}</pre>")
    if r.get("withheld"):
        b.append("<h3>Considered and not proposed</h3>" + "".join(f"<p><b>{E(x['title'])}.</b> {E(x['why'])}.</p>" for x in r["withheld"]))
    if d["hypotheses"]:
        b.append("<h2>Explanations considered</h2><div class='wide'><table><tr><th></th><th>Explanation</th><th>Status</th><th>What decided it</th></tr>")
        for h in d["hypotheses"]:
            why = "; ".join(t["note"] for t in h["tests"].values() if t["note"] and (t["weight"] >= 2 or t["weight"] < 0)) if h.get("tests") else h.get("why", "")
            b.append(f"<tr><td>{E(h['id'])}</td><td class='{'refuted' if h['status'] == 'refuted' else ''}'>{E(h['statement'])}</td><td>{E(h['status'])}</td><td>{T(why)} {ex(h['evidence'][:3])}</td></tr>")
        b.append("</table></div>")
    b.append("<h2>Timeline</h2><div class='wide'><table>" + "".join(f"<tr><td class='n'>{T(t['time'])}</td><td>{T(t['event'])}</td><td>{ex([t['evidence']])}</td></tr>" for t in p["timeline"]) + "</table></div>")
    b.append("<h2>Evidence</h2>" + "".join(f"<div class='ev' id='{E(e['id'])}'><a class='close' href='#closed'>Close</a><p><b>{E(e['id'])}</b> {E(e['kind'])}, {E(e['time'] or 'no time')}, <span class='t'>{E(e['source'])}</span>"
             + (" <b>Tries to give orders to an AI. Data only.</b>" if e.get("instruction_like_text") else "") + f"</p><pre>{E(e['text'])}</pre></div>" for e in p["evidence"]))
    trace = folder / "trace.jsonl"
    if trace.exists():
        b.append("<h2>Reasoning trace</h2><details><summary>Show every step</summary><div class='wide'><table>")
        for line in trace.read_text("utf-8").splitlines():
            try:
                t = json.loads(line)
            except ValueError:
                b.append("<tr><td></td><td></td><td>This line of the trace is damaged.</td></tr>")
                continue
            what = f"<code>{E(t['tool'])}</code> returned {t['returned']}" if t["type"] == "tool" else T(t["text"])
            b.append(f"<tr><td>{t['n']}</td><td>{E(t.get('step', 'tool'))}</td><td>{what}</td></tr>")
        b.append("</table></div></details>")
    b.append("</div><aside class='side'>")
    if st == "awaiting_human_decision":
        b.append(f"<form method='post' action='/case/{quote(folder.name)}/decide'><h3 style='margin-top:0'>Your decision</h3><p>This records what you decided. It changes nothing on any platform.</p><input type='hidden' name='token' value='{token}'>"
                 "<label for='d'>Decision</label><select id='d' name='decision' required><option value=''>Choose</option>" + pick("approve") + pick("reject") + pick("send_back") + "</select>"
                 "<label for='r'>Your name</label><input id='r' name='reviewer' required autocomplete='name' value='" + was("reviewer") + "'><label for='n'>Note</label><textarea id='n' name='note' rows='3' placeholder='Required to reject or to request further investigation'>" + was("note") + "</textarea>"
                 "<label for='o'>Rule out (when requesting further investigation)</label><input id='o' name='rule_out' placeholder='For example a commit id' value='" + was("rule_out") + "'>"
                 f"<label for='c'>Type {E(p['case_id'])} to confirm</label><input id='c' name='confirm' required autocomplete='off'><button>Record decision</button></form>")
    else:
        b.append(f"<div class='warn'><b>Decision recorded: {E(DECIDED[st].lower())}</b></div>")
    if log:
        b.append("<h3>History</h3>" + "".join(f"<p>Revision {e['revision']}: {E(DECIDED[e['decision']].lower())} by {E(e['reviewer'])}, {T(e['at'])}. {E(e['note'])}</p>" for e in log))
    b.append("<h3>Download</h3><p>" + "<br>".join(f"<a href='/case/{quote(folder.name)}/{n}' download='{E(p['case_id'])}-r{p['revision']}-{n}'>{n}</a>" for n in FILES if (folder / n).exists()) + "</p>")
    b.append("</aside></div>")
    return page(p["case_id"], "".join(b))


def make_server(root: Path, port: int) -> ThreadingHTTPServer:
    token = secrets.token_urlsafe(24)                      # ties a decision to a page this server sent

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body: bytes, code: int = 200, kind: str = "text/html"):
            self.send_response(code)
            for k, v in (("Content-Type", f"{kind}; charset=utf-8"), ("X-Content-Type-Options", "nosniff"), ("Content-Length", str(len(body))), ("X-Frame-Options", "DENY"), ("Referrer-Policy", "same-origin"),
                         ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _folder(self) -> Path | None:
            parts = unquote(urlsplit(self.path).path).strip("/").split("/")
            known = {f.parent.name: f.parent for f in root.glob("*/package.json")}
            return known.get(parts[1]) if len(parts) > 1 and parts[0] == "case" else None

        def _local(self) -> bool:
            if self.headers.get("Host", "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost"):
                return True
            self._send(page("Refused", "<h1>Open this page on the machine it runs on</h1>"), 403)
            return False

        def do_GET(self):
            if not self._local():
                return
            folder = self._folder()
            try:
                name = "/".join(unquote(urlsplit(self.path).path).strip("/").split("/")[2:])
                if folder and name in FILES and (folder / name).is_file():
                    gate.load(folder), gate.history(folder)    # never hand out a package or log that was edited
                    self._send((folder / name).read_bytes(), kind=FILES[name])
                elif folder and not name:
                    self._send(case(folder, token))
                elif urlsplit(self.path).path == "/":
                    self._send(index(root))
                else:
                    self._send(page("Not found", "<h1>No such case</h1><p><a href='/'>All cases</a></p>"), 404)
            except gate.GateError as e:
                self._send(page("Cannot be trusted", f"<h1>This package cannot be trusted</h1><p>{E(e)}</p>"), 409)

        def do_POST(self):
            if not self._local():
                return
            folder, size = self._folder(), self.headers.get("Content-Length") or "0"
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(min(int(size), 20000) if size.isdecimal() else 0).decode("utf-8", "replace")).items()}
            if not folder or not secrets.compare_digest(form.get("token", "").encode(), token.encode()):
                return self._send(page("Refused", "<h1>Open the case again and retry</h1>"), 403)
            try:
                gate.decide(folder, form.get("decision", ""), form.get("reviewer", ""), form.get("note", ""), form.get("confirm", ""), form.get("rule_out", ""))
                self._send(case(folder, token, "Recorded. Nothing was changed on any platform."))
            except gate.GateError as e:
                try:
                    self._send(case(folder, token, f"Not recorded: {e}.", form), 400)
                except gate.GateError:                     # the package itself is what is wrong
                    self._send(page("Cannot be trusted", f"<h1>Not recorded. This package cannot be trusted</h1><p>{E(e)}</p>"), 409)

    class Server(ThreadingHTTPServer):
        # On Windows, address reuse would let a second server share a port in use and show the wrong packages.
        allow_reuse_address = os.name != "nt"

    return Server(("127.0.0.1", port), Handler)


def serve(root: Path, port: int) -> int:
    try:
        server = make_server(root, port)
    except OSError as e:
        raise SystemExit(f"Port {port} is not available ({e.strerror}). Choose another with --port.")
    print(f"Review page: http://127.0.0.1:{port}  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
