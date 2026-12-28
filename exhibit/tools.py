"""The investigation tools and the evidence ledger.

Both reasoners, the causal engine and the language model, see the platform only
through this class. Every tool reads; none can write. Whatever a tool returns
is entered in the ledger with an exhibit number, and only ledger entries can be
cited later. That is what makes "evidence actually retrieved" checkable.
"""
from __future__ import annotations

import json
import re
import time
import tomllib
from collections import Counter
from pathlib import Path

from .evidence import Case, Record, iso, parse_ts, split_stamp
from .stats import HOUR, Shift, shift

KNOWLEDGE = tomllib.loads((Path(__file__).parent / "knowledge" / "failure_classes.toml").read_text("utf-8"))
_ERR = {k: [re.compile(p, re.I) for p in v["errors"]] for k, v in KNOWLEDGE.items()}
_CHG = {k: [re.compile(p, re.I | re.M) for p in v["changes"]] for k, v in KNOWLEDGE.items()}


def classify(text: str, which: str = "errors") -> dict[str, int]:
    """Count how many distinct phrases of each failure class appear in `text`."""
    table = _ERR if which == "errors" else _CHG
    return {k: n for k, rx in table.items() if (n := sum(bool(r.search(text)) for r in rx))}


def template(text: str) -> str:
    """Collapse the variable parts of a message so repeats group together."""
    t = re.sub(r"<[A-Z_]+#\d+>|'[^']*'|\"[^\"]*\"|\b[0-9a-f]{8,}\b|\b[A-Z]{2,}[-_]?\d[\w-]*|\d+", "#", text.split(" | ")[0])
    return re.sub(r"\s+", " ", t)[:140]


def num(v: float) -> str:
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:.4g}"


class Toolbox:
    TOOLS = ("overview", "topology", "metric_anomalies", "metric_series", "error_signatures", "changes",
             "failed_runs", "expected_events", "provider_status", "past_incidents", "coverage", "search")

    def __init__(self, case: Case, on_event=None):
        self.case = case
        self.now: float = case.signal["ts"] or 0.0
        self.ledger: dict[str, dict] = {}
        self._by_key: dict[str, str] = {}
        self.trace: list[dict] = []
        self.on_event = on_event
        self._series: dict[tuple[str, str], list[tuple[float, float]]] = {}
        self._metric_rows: dict[tuple[str, str], list[Record]] = {}
        for r in case.records:
            if r.kind == "metric" and r.ts is not None:
                f = {k.rsplit(".", 1)[-1].lower(): v for k, v in r.fields.items()}
                try:
                    v = float(f.get("value", f.get("metric_value", f.get("metricvalue"))))
                except (TypeError, ValueError):
                    continue
                key = (r.component or "unknown", str(f.get("metric") or f.get("metric_name") or f.get("metrictype") or "value"))
                self._series.setdefault(key, []).append((r.ts, v))
                self._metric_rows.setdefault(key, []).append(r)

    # -- ledger and trace -------------------------------------------------------

    def cite(self, r: Record) -> str:
        """Enter a source record in the ledger and return its exhibit number."""
        if r.rid not in self._by_key:
            eid = f"E{len(self.ledger) + 1}"
            self._by_key[r.rid] = eid
            self.ledger[eid] = {"id": eid, "type": "record", "kind": r.kind, "time": iso(r.ts) if r.ts else None,
                                "component": r.component, "source": r.source, "text": r.text, "sha256_16": r.sha,
                                **({"instruction_like_text": list(r.injection)} if r.injection else {})}
        return self._by_key[r.rid]

    def compute(self, text: str, recipe: dict, component: str | None, ts: float | None, source: str) -> str:
        """Enter a computed observation. `recipe` lets the verifier recompute it."""
        key = json.dumps(recipe, sort_keys=True)
        if key not in self._by_key:
            eid = f"E{len(self.ledger) + 1}"
            self._by_key[key] = eid
            self.ledger[eid] = {"id": eid, "type": "computed", "kind": recipe["tool"], "time": iso(ts) if ts else None,
                                "component": component, "source": source, "text": text, "recipe": recipe}
        return self._by_key[key]

    def note(self, step: str, text: str, cites: list[str] | None = None) -> None:
        self._event({"type": "reasoning", "step": step, "text": text, "evidence": cites or []})

    def _event(self, e: dict) -> None:
        e = {"n": len(self.trace) + 1, **e}
        self.trace.append(e)
        if self.on_event:
            self.on_event(e)

    def call(self, tool: str, **args) -> list[dict] | dict:
        """Run a tool by name. The only way in, so nothing escapes the trace."""
        if tool not in self.TOOLS:
            raise ValueError(f"unknown tool {tool!r}; available: {', '.join(self.TOOLS)}")
        args = {k: v for k, v in args.items() if v is not None}
        before, t0 = len(self.ledger), time.perf_counter()
        out = getattr(self, "_" + tool)(**args)
        rows = out if isinstance(out, list) else [out]
        found = [r for r in rows if isinstance(r, dict) and "id" in r]
        ids = list(dict.fromkeys([r["id"] for r in found] + [i for r in found for i in (*r.get("samples", ()), *r.get("flagged", ()))]))
        shown = {k: iso(v) if k in ("start", "end") and isinstance(v, (int, float)) else v for k, v in args.items()}
        self._event({"type": "tool", "tool": tool, "args": shown, "returned": len(rows), "evidence": ids,
                     "new_evidence": len(self.ledger) - before, "ms": round((time.perf_counter() - t0) * 1000, 1)})
        return out

    @property
    def tool_calls(self) -> int:
        return sum(e["type"] == "tool" for e in self.trace)

    # -- helpers ----------------------------------------------------------------

    def _t(self, v, default: float) -> float:
        return default if v is None else (float(v) if isinstance(v, (int, float)) else (parse_ts(v) or default))

    def _in(self, r: Record, start: float, end: float) -> bool:
        return r.ts is not None and start <= r.ts <= end

    def shift_of(self, component: str, metric: str) -> Shift:
        return shift(self._series.get((component, metric), []), self.now)

    def describe_shift(self, component: str, metric: str) -> str:
        s = self.shift_of(component, metric)
        if not s.abnormal:
            if not s.at_signal:
                return f"{component} {metric}: only {s.history} earlier points, too few to judge"
            return (f"{component} {metric} is {num(s.at_signal.value)} at {iso(s.at_signal.ts)}, inside its normal range "
                    f"(expected about {num(s.at_signal.expected)}, deviation score {s.at_signal.z:.1f})")
        span = "hour" if s.step == HOUR else "interval"        # a reading covers the time that follows its stamp
        return (f"{component} {metric} {'rose' if s.peak.value > s.peak.expected else 'fell'} to {num(s.peak.value)} in the {span} from {iso(s.peak.ts)}, "
                f"when about {num(s.peak.expected)} was expected. It first left its normal range in the {span} from {iso(s.onset)} "
                f"(deviation score {min(s.peak.z, 99):.0f}{'+' if s.peak.z > 99 else ''}, normal is below 6)")

    def _metric_exhibit(self, component: str, metric: str) -> dict:
        s = self.shift_of(component, metric)
        rows = self._metric_rows.get((component, metric), [])
        src = f"{rows[0].source.rsplit(':', 1)[0]} ({len(rows)} points)" if rows else "none"
        eid = self.compute(self.describe_shift(component, metric), {"tool": "shift", "component": component, "metric": metric},
                           component, s.onset or (s.at_signal.ts if s.at_signal else None), src)
        return {**self.ledger[eid], "metric": metric, "abnormal": s.abnormal, "last_ts": s.at_signal.ts if s.at_signal else None, "onset": s.onset, "step": s.step,
                "z": s.peak.z if s.peak else (s.at_signal.z if s.at_signal else 0.0),
                "value": s.peak.value if s.peak else (s.at_signal.value if s.at_signal else None),
                "expected": s.peak.expected if s.peak else (s.at_signal.expected if s.at_signal else None)}

    # -- tools ------------------------------------------------------------------

    def _overview(self) -> dict:
        """What evidence exists, by kind, with its time range."""
        out = {}
        for r in self.case.records:
            k = out.setdefault(r.kind, {"records": 0, "first": None, "last": None})
            k["records"] += 1
            if r.ts:
                k["first"] = min(k["first"] or r.ts, r.ts)
                k["last"] = max(k["last"] or r.ts, r.ts)
        for k in out.values():
            k["first"], k["last"] = iso(k["first"]), iso(k["last"])
        return {"signal": self.case.signal["text"], "signal_time": iso(self.now), "signal_component": self.case.signal["component"],
                "kinds": out, "components": self.case.components, "unreadable_files": self.case.unreadable}

    def _topology(self, component: str) -> dict:
        """Upstream and downstream components with hop counts."""
        c = self.case.resolve(component) or component
        return {"component": c, "upstream": self.case.reach(c, "up"), "downstream": self.case.reach(c, "down"),
                "attributes": self.case.nodes.get(c, {})}

    def _metric_anomalies(self, components: list[str] | None = None) -> list[dict]:
        """Every metric series that left its same-hour baseline before the signal."""
        keep = set(components) if components else None
        out = [self._metric_exhibit(c, m) for (c, m) in sorted(self._series)
               if (keep is None or c in keep) and self.shift_of(c, m).abnormal]
        return sorted(out, key=lambda x: (x["onset"], -x["z"]))

    def _metric_series(self, component: str, metric: str, points: int = 12) -> list[dict]:
        """One series: its verdict and its last points."""
        c = self.case.resolve(component) or component
        ex = self._metric_exhibit(c, metric)
        ex["recent"] = [f"{iso(t)} {num(v)}" for t, v in sorted(self._series.get((c, metric), []))
                        if t <= self.now][-int(points):]
        return [ex]

    def _error_signatures(self, components: list[str] | None = None, start=None, end=None) -> list[dict]:
        """Warnings and errors grouped by message shape, with first-seen time."""
        a, b = self._t(start, self.now - 48 * HOUR), self._t(end, self.now)
        keep = set(components) if components else None
        groups: dict[tuple, list[Record]] = {}
        for r in self.case.records:
            if r.kind not in ("log", "run") or r.ts is None or r.ts > b or (keep is not None and r.component not in keep):
                continue
            bad = r.severity in ("ERROR", "CRITICAL", "FATAL", "ALERT", "EMERGENCY", "WARN") or (
                not r.severity and r.kind == "log" and classify(r.text))
            if r.kind == "run":
                state = str(next((v for k, v in r.fields.items() if k.rsplit(".", 1)[-1].lower() in ("state", "status")), "")).lower()
                bad = state in ("failed", "error", "errored", "upstream_failed", "timeout", "timed_out", "failure", "cancelled", "canceled", "aborted", "killed", "crashed") or any(
                    v not in (None, "") and re.search(r"error.?result\.(?:reason|message)$", k, re.I) for k, v in r.fields.items())
            if bad:
                groups.setdefault((r.component, r.kind, template(r.text) if r.kind == "log" else "run failed"), []).append(r)
        out = []
        for (comp, kind, tpl), rs in groups.items():
            rs.sort(key=lambda r: r.ts)
            inside = [r for r in rs if r.ts >= a]
            if not inside:
                continue
            clean = [r for r in inside if not r.injection] or inside
            first = clean[0]
            out.append({**self.ledger[self.cite(first)], "count": len(inside), "earlier_count": len(rs) - len(inside),
                        "first_ts": first.ts, "all_ts": [r.ts for r in rs], "signature": tpl,
                        "short": self._short(first), "severity": first.severity or "ERROR", "classes": classify(" ".join(r.text for r in clean[:5])),
                        "samples": [self.cite(r) for r in clean[1:3]],
                        "flagged": [self.cite(r) for r in inside if r.injection][:3]})
        return sorted(out, key=lambda x: x["first_ts"])

    @staticmethod
    def _short(r: Record) -> str:
        """The one line a person would quote from this record."""
        if r.kind == "run":
            why = next((v for k, v in r.fields.items() if k.rsplit(".", 1)[-1].lower() in ("error", "error_message", "reason", "message")), None)
            return f"run failed: {why}" if why else "run failed"
        line = split_stamp(r.text, r.ts)                   # its time is already shown beside it
        said = re.sub(r"^\{[\w./-]+:\d+\}\s*", "", (line[2] if line else r.text).split(" | ")[0].strip())   # Airflow's {file.py:12}
        if "Traceback" in said and "\n" in said:            # the last line of a traceback names the error
            first, last = said.split("\n", 1)[0], said.rsplit("\n", 1)[-1].strip()
            said = f"{first} ... {last}"
        return " ".join(said.split())[:220]

    def _changes(self, start=None, end=None, components: list[str] | None = None) -> list[dict]:
        """Commits, deployments, audit entries and config or schema revisions in a window."""
        once: set[tuple] = set()
        a, b = self._t(start, self.now - 72 * HOUR), self._t(end, self.now)
        keep = set(components) if components else None
        out = []
        for r in self.case.records:
            if r.kind in ("change", "schema", "config") and self._in(r, a, b) and (keep is None or r.component in keep):
                if r.kind != "change" and not self._differs(r):
                    continue
                if (r.ts, r.component, r.sha) in once:         # exports often deliver a record twice
                    continue
                once.add((r.ts, r.component, r.sha))
                out.append({**self.ledger[self.cite(r)], "ts": r.ts, "classes": classify(self._substance(r), "changes"), "rid": r.rid})
        return sorted(out, key=lambda x: x["ts"])

    @staticmethod
    def _substance(r: Record) -> str:
        """The part of a change that can break something. Prose in a manual cannot, nor can text that tries to give orders."""
        diff = str(next((v for k, v in r.fields.items() if k.rsplit(".", 1)[-1].lower() in ("diff", "patch")), "")) or (r.text if "\n+++ " in r.text else "")
        paths = re.findall(r"^\+\+\+ (?:b/)?(\S+)", diff, re.M)
        if paths and all(re.search(r"\.(?:md|rst|adoc)$|(?:^|/)(?:LICENSE|CHANGELOG|AUTHORS)$", p) for p in paths):
            return ""
        return diff if r.injection else r.text

    def _differs(self, r: Record) -> bool:
        """A config or schema snapshot counts as a change only if it differs from the one before it."""
        drop = lambda f: {k: v for k, v in f.items() if parse_ts(v) is None and not re.search(r"version|revision|etag", k, re.I)}
        same = [x for x in self.case.records if x.kind == r.kind and x.component == r.component and x.ts and x.ts < r.ts]
        return bool(same) and drop(max(same, key=lambda x: x.ts).fields) != drop(r.fields)

    def _failed_runs(self, components: list[str] | None = None, start=None) -> list[dict]:
        """Pipeline runs that did not succeed."""
        return [e for e in self._error_signatures(components, start) if e["kind"] == "run"]

    def _expected_events(self) -> list[dict]:
        """Calendar entries and maintenance windows that cover the signal time."""
        out = []
        for r in self.case.records:
            if r.kind == "calendar" and r.ts is not None:
                whole_day = any(re.fullmatch(r"\d{4}-\d\d-\d\d", str(v)) for v in r.fields.values())
                end = (r.end or r.ts) + (24 * HOUR if whole_day else 0)
                if r.ts - HOUR <= self.now <= end + HOUR:
                    out.append(self.ledger[self.cite(r)])
        return out

    def _provider_status(self, start=None) -> list[dict]:
        """Provider status notices that overlap the window before the signal."""
        a = self._t(start, self.now - 24 * HOUR)
        once: dict[tuple, Record] = {}
        for r in self.case.records:
            if r.kind == "status":
                once.setdefault((r.ts, r.sha), r)
        return [{**self.ledger[self.cite(r)], "ts": r.ts} for r in once.values()
                if r.kind == "status" and r.ts is not None and r.ts <= self.now and (r.end or self.now) >= a]

    def _past_incidents(self, query: str = "") -> list[dict]:
        """Earlier incidents ranked by shared words. Background, never proof."""
        words = set(re.findall(r"[a-z]{4,}", query.lower()))
        scored = [(len(words & set(re.findall(r"[a-z]{4,}", r.text.lower()))), r) for r in self.case.records
                  if r.kind == "past_incident"]
        return [{**self.ledger[self.cite(r)], "shared_words": n} for n, r in sorted(scored, key=lambda x: -x[0])[:3] if n >= 3]

    def _coverage(self, components: list[str]) -> list[dict]:
        """Where evidence should exist but does not: silent logs, absent sources."""
        out = []
        for c in components:
            logs = sorted(r.ts for r in self.case.records if r.kind == "log" and r.component == c and r.ts and r.ts <= self.now)
            if len(logs) >= 12:
                gaps = sorted(b - a for a, b in zip(logs, logs[1:]))
                quiet, usual = self.now - logs[-1], max(gaps[int(len(gaps) * .95)], HOUR)
                if quiet > 3 * usual:
                    text = f"{c} last logged at {iso(logs[-1])}, {quiet / HOUR:.0f} h before the signal; it normally logs at least every {usual / HOUR:.1f} h"
                    eid = self.compute(text, {"tool": "silence", "component": c}, c, logs[-1], "logs")
                    out.append({**self.ledger[eid], "gap": "silent_logs", "since": logs[-1]})
        have = Counter(r.kind for r in self.case.records)
        for kind, label in (("log", "application logs"), ("metric", "metrics"), ("change", "change history"),
                            ("lineage", "dependency map"), ("run", "pipeline run history")):
            if not have[kind]:
                eid = self.compute(f"no {label} supplied for this case", {"tool": "absent", "kind": kind}, None, None, "case folder")
                out.append({**self.ledger[eid], "gap": "absent_source", "missing": label})
        return out

    def _search(self, query: str, kind: str | None = None, component: str | None = None, start=None, end=None,
                limit: int = 8) -> list[dict]:
        """Case-insensitive search over all records. `query` may be a regular expression."""
        try:
            rx = re.compile(query, re.I)
        except re.error:
            rx = re.compile(re.escape(query), re.I)
        a, b = self._t(start, 0.0), self._t(end, float("inf"))
        hits = [r for r in self.case.records if (kind is None or r.kind == kind) and (component is None or r.component == component)
                and (r.ts is None or a <= r.ts <= b) and rx.search(r.text)]
        hits.sort(key=lambda r: abs((r.ts or self.now) - self.now))
        return [self.ledger[self.cite(r)] for r in hits[:max(1, min(int(limit), 25))]]

    # -- used by the verifier ---------------------------------------------------

    def recompute(self, recipe: dict) -> str | None:
        """Rebuild a computed exhibit from the source rows."""
        if recipe["tool"] == "shift":
            return self.describe_shift(recipe["component"], recipe["metric"])
        if recipe["tool"] == "silence":
            return next((g["text"] for g in Toolbox(self.case)._coverage([recipe["component"]]) if g["gap"] == "silent_logs"), None)
        if recipe["tool"] == "absent":
            return next((e["text"] for e in self.ledger.values() if e.get("recipe") == recipe), None) if not any(
                r.kind == recipe["kind"] for r in self.case.records) else None
        return None
