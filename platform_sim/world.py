"""The healthy platform: components, dependencies and an hour-by-hour model.

Volume enters at the edges and moves through the dependency graph. A fault
changes how one component behaves; what happens downstream is computed, not
scripted. Freshness grows because a job wrote nothing, not because a scenario
said so.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

HOURS = 24 * 8
LOG_HOURS = 72
JOBS = ("stream", "sync", "load", "core_job", "feat_job", "dash_job")

# role: (type, GCP product, criticality)
ROLES = {
    "edge_api": ("cloud_run_service", "Cloud Run", "high"), "topic": ("pubsub_topic", "Pub/Sub", "high"),
    "stream": ("dataflow_job", "Dataflow", "high"), "raw_a": ("bigquery_table", "BigQuery", "medium"),
    "partner": ("external_api", "External", "medium"), "sync": ("composer_task", "Composer", "medium"),
    "raw_b": ("bigquery_table", "BigQuery", "medium"), "drop": ("gcs_bucket", "Cloud Storage", "medium"),
    "load": ("composer_task", "Composer", "medium"), "raw_c": ("bigquery_table", "BigQuery", "medium"),
    "core_job": ("bigquery_job", "BigQuery", "high"), "core": ("bigquery_table", "BigQuery", "high"),
    "feat_job": ("bigquery_job", "BigQuery", "high"), "feat": ("bigquery_table", "BigQuery", "high"),
    "serve": ("cloud_run_service", "Cloud Run", "critical"), "dash_job": ("bigquery_job", "BigQuery", "medium"),
    "dash": ("bigquery_table", "BigQuery", "medium"), "board": ("dashboard", "Looker", "medium"),
}
EDGES = [("edge_api", "topic"), ("topic", "stream"), ("stream", "raw_a"), ("partner", "sync"), ("sync", "raw_b"),
         ("drop", "load"), ("load", "raw_c"), ("raw_a", "core_job"), ("raw_b", "core_job"), ("core_job", "core"),
         ("core", "feat_job"), ("feat_job", "feat"), ("feat", "serve"), ("core", "dash_job"), ("raw_c", "dash_job"),
         ("dash_job", "dash"), ("dash", "board")]

NAMES = {
    "parcel": dict(edge_api="scan-ingest-api", topic="scan-events", stream="scan-stream-loader", raw_a="raw.scan_events",
                   partner="customs-partner-api", sync="customs-status-sync", raw_b="raw.customs_status",
                   drop="hub-manifest-drop", load="load-hub-manifest", raw_c="raw.hub_manifest",
                   core_job="build-shipment-facts", core="core.shipment_facts", feat_job="build-eta-features",
                   feat="mart.eta_features", serve="eta-serving-api", dash_job="build-hub-throughput",
                   dash="mart.hub_throughput", board="hub-ops-dashboard",
                   org="parcelgrid", ts_col="scan_ts", new_col="scanned_at", key="tracking_id", code="hub_code", place="hub"),
    "retail": dict(edge_api="basket-events-gateway", topic="basket-clicks", stream="clickstream-writer", raw_a="landing.basket_clicks",
                   partner="loyalty-vendor-api", sync="loyalty-points-pull", raw_b="landing.loyalty_points",
                   drop="store-stock-uploads", load="import-store-stock", raw_c="landing.store_stock",
                   core_job="assemble-order-lines", core="warehouse.order_lines", feat_job="compute-demand-signals",
                   feat="serving.demand_signals", serve="price-suggest-service", dash_job="rollup-store-sales",
                   dash="serving.store_sales", board="merchandising-board",
                   org="cartwheel", ts_col="clicked_on", new_col="click_time", key="order_ref", code="store_no", place="store"),
    "energy": dict(edge_api="meter-reading-intake", topic="meter-pulses", stream="pulse-archiver", raw_a="ingest.meter_pulses",
                   partner="weather-feed-provider", sync="fetch-weather-grid", raw_b="ingest.weather_grid",
                   drop="substation-exports", load="unpack-substation-files", raw_c="ingest.substation_state",
                   core_job="settle-consumption", core="ledger.consumption", feat_job="derive-load-curves",
                   feat="model.load_curves", serve="grid-forecast-endpoint", dash_job="summarise-districts",
                   dash="model.district_summary", board="control-room-wallboard",
                   org="voltstream", ts_col="pulse_time", new_col="recorded_at", key="meter_serial", code="substation_id", place="substation"),
}
PEOPLE = ["Priya Raman", "Daniel Okoro", "Mei Tanaka", "Arjun Nair", "Sofia Almeida", "Tom Becker", "Lakshmi Iyer", "Omar Haddad"]


def iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class World:
    """One simulated platform with a clock, a name set and a fault slot."""

    def __init__(self, seed: int, names: str = "parcel"):
        self.rng = random.Random(seed)
        self.n = NAMES[names]
        self.start = datetime(2026, 11, 2, tzinfo=timezone.utc) + timedelta(days=self.rng.randrange(0, 28))
        self.project = f"{self.n['org']}-data-prod"
        # Fault starts on the last day, at a random hour and minute.
        self.t0 = self.start + timedelta(days=7, hours=self.rng.randrange(3, 15), minutes=self.rng.randrange(4, 50))
        self.effects: dict[str, dict] = {}
        self.metrics: list[tuple[datetime, str, str, float]] = []
        self.logs: list[dict] = []
        self.runs: list[dict] = []

    def name(self, role: str) -> str:
        return self.n[role]

    def sha(self) -> str:
        return "".join(self.rng.choice("0123456789abcdef") for _ in range(10))

    def person(self) -> dict:
        p = self.rng.choice(PEOPLE)
        return {"name": p, "email": p.lower().replace(" ", ".") + f"@{self.n['org']}.example"}

    def fx(self, role: str, hour: datetime) -> dict:
        """The fault's effect on `role` for this hour, scaled in the hour it begins."""
        e = self.effects.get(role)
        begin = self.t0 + timedelta(hours=(e or {}).get("delay", 0))
        if not e or hour + timedelta(hours=1) <= begin:
            return {}
        part = min(1.0, (hour + timedelta(hours=1) - begin).total_seconds() / 3600)
        out = dict(e)
        for k in ("ok", "vol", "slow", "lat"):
            if k in out:
                out[k] = 1 + (out[k] - 1) * part
        out["part"] = part
        return out

    def log(self, t: datetime, role: str, severity: str, text: str, **payload) -> None:
        kind, _, _ = ROLES[role]
        entry = {"insertId": self.sha(), "timestamp": iso(t), "severity": severity,
                 "resource": {"type": kind, "labels": {"project_id": self.project, "location": "asia-south1", "resource_name": self.name(role)}},
                 "logName": f"projects/{self.project}/logs/app"}
        entry["jsonPayload" if payload else "textPayload"] = {"message": text, **payload} if payload else text
        self.logs.append(entry)

    def simulate(self) -> None:
        r, m = self.rng, self.metrics
        fresh = {k: 12.0 for k in ("raw_a", "raw_b", "raw_c", "core", "feat", "dash")}
        backlog = 0.0
        noise = lambda s=0.03: 1 + r.gauss(0, s)
        for i in range(HOURS):
            h = self.start + timedelta(hours=i)
            day = 0.62 + 0.38 * math.sin((h.hour - 7) / 24 * 2 * math.pi)
            f = {role: self.fx(role, h) for role in ROLES}
            put = lambda role, metric, v: m.append((h, role, metric, max(0.0, v)))
            pull = lambda role: 0.0 if f[role].get("fail") and f[role]["part"] >= .5 else f[role].get("ok", 1.0)

            # Streaming path
            req = 12000 * day * noise() * f["edge_api"].get("vol", 1)
            put("edge_api", "request_count", req)
            put("edge_api", "p95_latency_ms", 85 * noise(.05) * f["edge_api"].get("lat", 1))
            put("edge_api", "error_rate", max(0, .002 * noise(.2)) + f["edge_api"].get("err", 0))
            put("topic", "published_messages", req)
            ok = pull("stream")
            lost = f["stream"].get("reject", 0) * f["stream"].get("part", 1)
            backlog = max(0.0, backlog + req * (1 - ok) - (0 if ok < 1 else req * .3))
            put("topic", "oldest_unacked_seconds", 14 * noise(.2) + backlog / max(req, 1) * 3600)
            a = req * ok * (1 - lost)
            put("stream", "rows_written", a)
            put("stream", "rejected_records", req * (lost + max(0, .0008 * noise(.3))))
            put("raw_a", "rows_added", a)
            put("raw_a", "null_rate", max(0, .004 * noise(.2)) + f["raw_a"].get("null", 0) * f["raw_a"].get("part", 1))

            # Partner API path
            b_ok = pull("sync")
            put("sync", "api_error_rate", max(0, .006 * noise(.4)) + (1 - b_ok) * .97)
            put("sync", "rows_written", 2400 * day * noise() * b_ok * f["partner"].get("vol", 1) * f["edge_api"].get("vol", 1))
            put("sync", "run_seconds", 95 * noise(.06) * f["sync"].get("slow", 1))
            put("raw_b", "rows_added", m[-2][3])

            # File path
            c_ok = pull("load")
            c = 800 * day * noise() * c_ok * f["drop"].get("vol", 1) * f["edge_api"].get("vol", 1)
            bad = f["drop"].get("null", 0) * f["drop"].get("part", 1)
            put("drop", "files_received", round(24 * f["drop"].get("vol", 1) + r.choice((-1, 0, 0, 0, 1))))
            put("load", "rows_written", c)
            put("load", "rejected_rows", c * max(0, .003 * noise(.3)))
            put("raw_c", "rows_added", c)
            put("raw_c", "null_rate", max(0, .005 * noise(.2)) + bad)

            # Warehouse: a job that reads nothing writes nothing
            core = a * pull("core_job") * f["core_job"].get("dup", 1)
            put("core_job", "rows_written", core)
            put("core_job", "run_seconds", 140 * noise(.05) * f["core_job"].get("slow", 1))
            put("core", "rows_added", core)
            put("core", "duplicate_key_rate", max(0, .0004 * noise(.3)) + (1 - 1 / f["core_job"].get("dup", 1)) * f["core_job"].get("part", 1))
            put("core", "null_rate", max(0, .006 * noise(.15)) + .22 * (1 - b_ok))
            feat = core * pull("feat_job") * .9
            put("feat_job", "rows_written", feat)
            put("feat_job", "run_seconds", 60 * noise(.05) * f["feat_job"].get("slow", 1))
            put("feat", "rows_added", feat)
            dash = (core * .05 + c * .1) * pull("dash_job")
            put("dash_job", "run_seconds", 45 * noise(.05) * f["dash_job"].get("slow", 1))
            put("dash", "rows_added", dash)
            put("dash", "volume_total", core * (1 - .6 * bad))
            put("dash", "unassigned_share", max(0, .005 * noise(.2)) + bad)
            wrote = {"raw_a": a, "raw_b": b_ok, "raw_c": c, "core": core, "feat": feat, "dash": core * pull("dash_job")}
            for k, w in wrote.items():
                slow = f[{"core": "core_job", "feat": "feat_job", "dash": "dash_job"}.get(k, k)].get("slow", 1)
                fresh[k] = 12 * noise(.12) + (slow - 1) * 9 if w > 0 else fresh[k] + 60
                put(k, "freshness_minutes", fresh[k])
            put("serve", "request_count", 5200 * day * noise())
            put("serve", "p95_latency_ms", 120 * noise(.05) * f["serve"].get("lat", 1))
            put("serve", "error_rate", max(0, .0015 * noise(.3)) + f["serve"].get("err", 0))
            put("serve", "feature_age_minutes", fresh["feat"] + 4 * noise(.2))
            put("board", "data_age_minutes", fresh["dash"] + 6 * noise(.2))

            if i >= HOURS - LOG_HOURS:
                self._routine_logs(h, f, {"stream": a, "sync": m and b_ok * 2400 * day, "load": c, "core_job": core,
                                          "feat_job": feat, "dash_job": dash})

    def _routine_logs(self, h: datetime, f: dict, wrote: dict) -> None:
        r = self.rng
        for k, role in enumerate(JOBS):
            t = h + timedelta(minutes=4 + 5 * k + r.randrange(0, 3), seconds=r.randrange(60))
            e = f[role]
            hit = bool(e) and t >= self.t0 + timedelta(hours=e.get("delay", 0))
            failed = hit and (e.get("fail") or e.get("ok", 1) < .2)
            secs = int(r.uniform(40, 150) * (e.get("slow", 1) if hit else 1))
            run = {"run_id": f"run-{self.sha()[:8]}", "pipeline": self.name(role), "start": iso(t), "end": iso(t + timedelta(seconds=secs)),
                   "state": "failed" if failed else "success", "rows_written": 0 if failed else int(wrote[role]), "attempt": 3 if failed else 1}
            if failed:
                run["error"] = (e.get("message") or "see logs")[:160]
            if role != "stream":
                self.runs.append(run)
            if not (failed or e.get("silent") and hit):
                self.log(t + timedelta(seconds=secs), role, "INFO", f"Completed: {run['rows_written']} rows written in {secs} s")
            for text, sev, per_hour in (e.get("errors", ()) if hit else ()):
                for _ in range(per_hour):
                    late = t + timedelta(seconds=r.randrange(1, 1500))
                    msg = text(r) if callable(text) else text
                    self.log(late, role, sev, msg)
        for role in ("edge_api", "serve", "drop"):
            e = f[role]
            t = h + timedelta(minutes=r.randrange(1, 58), seconds=r.randrange(60))
            hit = bool(e) and t >= self.t0 + timedelta(hours=e.get("delay", 0))
            if not (hit and e.get("silent")):
                self.log(t, role, "INFO", "Hourly summary: healthy, all probes passing" if role != "drop" else "Object finalize notifications delivered")
            for text, sev, per_hour in (e.get("errors", ()) if hit else ()):
                for _ in range(per_hour):
                    self.log(h + timedelta(minutes=r.randrange(1, 59), seconds=r.randrange(60)), role, sev, text(r) if callable(text) else text)
        # Everyday noise that is not an incident
        if r.random() < .12:
            role = r.choice(("sync", "stream", "serve", "edge_api"))
            self.log(h + timedelta(minutes=r.randrange(59)), role, "WARNING",
                     r.choice(("Slow response from peer, retry 1 of 5 succeeded", "Cold start took longer than 2 s",
                               "Cache miss ratio above 20 percent for one minute")))
