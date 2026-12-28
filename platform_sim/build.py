"""Turns a fault into a case folder, and keeps the answer somewhere else."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

from . import faults as F
from .world import EDGES, HOURS, JOBS, ROLES, World, iso

HERE = Path(__file__).parent
ANSWERS = HERE / "answers"
# Published cases. Folder names say nothing about the content.
CATALOGUE = [("INC-2101", "schema_rename", 11), ("INC-2102", "sql_fanout", 23), ("INC-2103", "iam_revoked", 37),
             ("INC-2104", "partner_rate_limit", 41), ("INC-2105", "provider_degradation", 53), ("INC-2106", "worker_downsized", 67),
             ("INC-2107", "parser_defect", 71), ("INC-2108", "bad_source_file", 83), ("INC-2109", "public_holiday", 97),
             ("INC-2110", "monitor_mistuned", 101), ("INC-2111", "thin_evidence", 113), ("INC-2112", "credential_expired", 127),
             ("INC-2113", "backfill_contention", 131)]
_HARMLESS = [("Update runbook link in header comment", "README.md", "see wiki/old", "see wiki/new"),
             ("Add cost-centre label", "deploy/labels.yaml", "team: data", "team: data\ncost_centre: 4410"),
             ("Raise log retention to 45 days", "deploy/logging.yaml", "retention_days: 30", "retention_days: 45"),
             ("Fix typo in dashboard tile", "dashboards/tile.json", '"title": "Thoughput"', '"title": "Throughput"'),
             ("Add owner to on-call rota file", "OWNERS", "owner: tbd", "owner: data-platform")]


def _background(w: World) -> None:
    """History every platform has: old snapshots, unrelated notices, harmless commits."""
    n, r = w.n, w.rng
    w.extra = {"commits": [], "audit": [], "status": [], "calendar": [], "schemas": [], "secrets": {}, "tickets": [], "past": []}
    w.silent_before = 0
    w.monitor_hour = None
    s = w.start
    for t, cols in (("raw_a", [f"{n['key']} STRING", f"{n['ts_col']} TIMESTAMP", f"{n['code']} STRING", "payload JSON"]),
                    ("core", [f"{n['key']} STRING", f"{n['ts_col']} TIMESTAMP", "status STRING", f"{n['code']} STRING"])):
        w.extra["schemas"].append({"table": w.name(t), "timestamp": iso(s), "version": 3, "columns": cols})
    w.extra["status"].append({"provider": "Google Cloud", "product": "Cloud Functions", "region": "us-east4", "status": "RESOLVED",
                              "start": iso(s + timedelta(days=1)), "end": iso(s + timedelta(days=1, hours=2)), "description": "Elevated cold start times in us-east4. Resolved."})
    w.extra["calendar"].append({"event_type": "review", "name": "Quarterly access review", "start": iso(s + timedelta(days=2)),
                                "end": iso(s + timedelta(days=2, hours=2)), "expected_effect": "none"})
    w.extra["past"] = [
        {"incident_id": "PM-0311", "opened_at": iso(s - timedelta(days=70)), "title": f"{w.name('feat')} stale for five hours",
         "root_cause": "A vendor file arrived late and the sensor gave up.", "resolution": "Sensor timeout raised, supplier contacted."},
        {"incident_id": "PM-0327", "opened_at": iso(s - timedelta(days=41)), "title": f"{w.name('sync')} rejected by {w.name('partner')}",
         "root_cause": "The partner lowered its rate limit without notice.", "resolution": "Requests per second reduced and backoff added."},
        {"incident_id": "PM-0340", "opened_at": iso(s - timedelta(days=19)), "title": f"{w.name('stream')} backlog after a release",
         "root_cause": "A library upgrade leaked memory in the worker.", "resolution": "Release rolled back, memory test added."}]
    w.extra["tickets"].append({"ticket_id": "OPS-881", "created_at": iso(s + timedelta(days=5)), "reporter": w.person()["email"],
                               "title": "Request for a new filter", "body": f"Please add a region filter to {w.name('board')}."})
    for _ in range(r.randrange(4, 7)):
        msg, path, a, b = r.choice(_HARMLESS)
        role = r.choice(("edge_api", "stream", "sync", "load", "core_job", "feat_job", "serve", "dash_job"))
        F.commit(w, role, msg, f"{w.name(role)}/{path}", a, b, r.randrange(30, 60 * 60))


def _fire(w: World) -> tuple[dict, datetime]:
    """Find the hour the monitor would page someone."""
    role, metric, direction, factor = w.monitor
    series = [(t, v) for t, rl, mt, v in w.metrics if rl == role and mt == metric]
    first = w.t0.replace(minute=0)
    bad = 0
    for t, v in series:
        base = median([b for u, b in series if u.hour == t.hour and u < first and u < t] or [v])
        if t < first or (w.monitor_hour and t.hour < w.monitor_hour):
            continue
        limit = factor if direction == "always" else base * factor
        if (direction == "below" and v < limit) or (direction != "below" and v > limit):
            bad += 1
            if bad < 2:                                    # the policy pages after two bad hours in a row
                continue
            at = t + timedelta(hours=1, minutes=2)
            word = "below" if direction == "below" else "above"
            return {"alert_id": f"ALR-{w.rng.randrange(10000, 99999)}", "timestamp": iso(at), "source": "Cloud Monitoring",
                    "component": w.name(role), "metric": metric, "observed_value": round(v, 4), "threshold": round(limit, 4),
                    "message": f"{w.name(role)} {metric} is {v:.4g}, {word} the alert threshold of {limit:.4g}"}, at
    raise RuntimeError("the fault never reached its monitor")


# Reasonable changes that did not cause anything, for the hard evaluation.
_SUSPECTS = [("Refactor retry helper", "src/retry.py", "    for i in range(3):", "    for i in range(attempts):"),
             ("Raise worker memory limit", "terraform/limits.tf", '  memory = "4Gi"', '  memory = "6Gi"'),
             ("Add hint to join order", "sql/hints.sql", "SELECT a.*", "SELECT /*+ ordered */ a.*"),
             ("Shorten polling interval", "config/poll.yaml", "poll_interval_s: 60", "poll_interval_s: 30"),
             ("Rotate service credential", "config/credential.yaml", "secret_version: 7", "secret_version: 8")]


def harden(w: World, truth: dict) -> None:
    """Put two innocent but suspicious changes minutes before the fault, one on the guilty component."""
    role = next((k for k, v in w.n.items() if v == truth["component"]), "core_job")
    for r in (role, w.rng.choice(("stream", "sync", "core_job", "feat_job"))):
        msg, path, a, b = w.rng.choice(_SUSPECTS)
        F.commit(w, r, msg, path, a, b, w.rng.randrange(2, 45))


def build(fault: str, seed: int, out: Path, names: str = "parcel", hard: bool = False) -> dict:
    """Write one case folder and return its answer."""
    w = World(seed, names)
    _background(w)
    truth = F.FAULTS[fault](w)
    if hard:
        harden(w, truth)
    w.simulate()
    signal, now = _fire(w)
    if w.silent_before:
        cut = iso(w.t0 - timedelta(hours=w.silent_before))
        quiet = w.name(w.monitor[0])
        w.logs = [e for e in w.logs if not (e["resource"]["labels"]["resource_name"] == quiet and e["timestamp"] > cut)]
    end = iso(now)                                         # the future does not exist yet
    out = Path(out)
    for sub in ("telemetry", "changes", "catalog", "context"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    dump = lambda p, o: (out / p).write_text(json.dumps(o, indent=1) + "\n", "utf-8", newline="\n")
    lines = lambda p, rows: (out / p).write_text("".join(json.dumps(x) + "\n" for x in rows), "utf-8", newline="\n")
    dump("signal.json", signal)
    lines("telemetry/logs.jsonl", sorted((e for e in w.logs if e["timestamp"] <= end), key=lambda e: (e["timestamp"], e["insertId"])))
    lines("telemetry/runs.jsonl", sorted((e for e in w.runs if e["end"] <= end), key=lambda e: e["start"]))
    with (out / "telemetry/metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["timestamp", "component", "metric", "value"])
        for t, role, metric, v in w.metrics:
            if t + timedelta(hours=1) <= now:
                wr.writerow([iso(t), w.name(role), metric, f"{v:.5g}"])
    dump("changes/commits.json", sorted((c for c in w.extra["commits"] if c["deployed_at"] <= end), key=lambda c: c["deployed_at"]))
    if w.extra["audit"]:
        lines("changes/audit_log.jsonl", sorted(w.extra["audit"], key=lambda c: c["timestamp"]))
    dump("changes/schema_history.json", w.extra["schemas"])
    dump("catalog/lineage.json", {
        "nodes": [{"name": w.name(k), "type": t, "product": p, "criticality": c} for k, (t, p, c) in ROLES.items()],
        "edges": [{"from": w.name(a), "to": w.name(b)} for a, b in EDGES]})
    with (out / "catalog/config_credentials.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["component", "credential_name", "created_at", "expires_at"])
        for role in ("sync", "stream", "serve"):
            exp = w.extra["secrets"].get(w.name(role), iso(w.start + timedelta(days=200)))
            wr.writerow([w.name(role), f"{w.name(role)}-credential", iso(w.start - timedelta(days=165)), exp])
    dump("context/status_page.json", w.extra["status"])
    dump("context/calendar.json", w.extra["calendar"])
    dump("context/past_incidents.json", w.extra["past"])
    dump("context/tickets.json", w.extra["tickets"])
    if hard:                                               # and lose one source that the platform should have had
        lost = w.rng.choice(("telemetry/runs.jsonl", "changes/schema_history.json", "catalog/config_credentials.csv", "catalog/lineage.json"))
        (out / lost).unlink()
        truth["removed_source"] = lost
    return {"fault": fault, "seed": seed, "names": names, **truth}


def build_catalogue(root: Path) -> None:
    ANSWERS.mkdir(exist_ok=True)
    for cid, fault, seed in CATALOGUE:
        truth = build(fault, seed, root / cid)
        (ANSWERS / f"{cid}.json").write_text(json.dumps(truth, indent=1) + "\n", "utf-8", newline="\n")
