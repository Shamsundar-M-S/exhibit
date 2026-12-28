"""The causal engine: a deterministic reasoner that needs no model.

It works the way a careful on-call engineer does, using principles rather than
known incidents:

  a cause comes before its effect
  a cause sits upstream of its effect
  a cause pushes in the harmful direction
  a cause has a mechanism, and its traces name the thing that changed
  the first broken link matters most
  an older problem is not a new cause
  a cause must reach everything that broke in the same way

Every recent change, provider notice, new error and odd data profile becomes a
hypothesis. Each is put through the same tests, most of which try to refute it.
An "unknown cause" hypothesis always competes, so weak evidence loses to it.

The weights below are judgement, not learned parameters. docs/evaluation.md
reports how they do on platforms and seeds they were not tuned on.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from .evidence import iso
from .stats import HOUR
from .tools import KNOWLEDGE, Toolbox, classify

WEIGHTS = {
    "timing": {"close": 2.0, "same_day": 1.0, "distant": 0.0, "after_effect": -8.0},
    "position": {"first_broken_link": 2.0, "upstream": 0.5, "where_it_fails": 1.0, "downstream": -6.0, "unconnected": -6.0, "unknown": -0.5},
    "mechanism": {"errors_match": 2.5, "metrics_match": 2.0, "new_error": 1.5, "no_trace": 0.0, "errors_differ": -1.5, "implausible": -3.0},
    "specific_link": {"named": 3.0, "none": 0.0},
    "direction": {"harmful": 2.0, "neutral": 0.0, "safe": -4.0},
    "prior_occurrence": {"new": 0.5, "seen_before": -4.0, "not_applicable": 0.0},
    "contrast": {"inputs_normal": 0.5, "shared_failure": 2.0, "fails_elsewhere": -2.0, "none": 0.0},
    "no_change_explains": {"yes": 1.0, "no": 0.0},
}
UNKNOWN_SCORE = 4.0      # what an unexplained cause scores before any evidence
TEMPERATURE = 1.1
CAP_NO_TRACE = 0.45      # nothing observed ties the cause to the failure
CAP_TRIGGER_UNKNOWN = 0.62   # we know what broke, not what set it off
CAP_KIND_ONLY = 0.65     # the right kind of change at the right time, but nothing singles it out
CEILING = 0.95           # no conclusion from records alone is certain
CAP_ONE_SOURCE = 0.80    # all support comes from one kind of evidence
CAP_NO_MAP = 0.65        # several components misbehave and no map says which feeds which
ESTABLISHED, PROBABLE = 0.70, 0.50
_BACKPRESSURE = re.compile(r"unacked|backlog|queue|pending|lag\b|_lag", re.I)
_WORD = re.compile(r"[A-Za-z_][\w./-]{3,}|(?<![\w.])\d+\.\d+\.\d+(?![\w.])|(?<=[A-Za-z]:)\d{4,5}(?!\d)|(?<![\w.:-])\d{4,6}(?![\w.:-])")
_MONITOR = re.compile(r"threshold|alert.{0,12}polic|monitor", re.I)
OTHER = "unclassified"     # the fallback class: a clear failure whose wording is not in the knowledge file
_SEV_RANK = {"critical": 3, "high": 2, "medium": 1, "low": 0}


def direction(diff: str, cls: str | None) -> tuple[str, str]:
    """Did the change push towards this kind of failure, or away from it?"""
    k = KNOWLEDGE.get(cls or "", {})
    minus = [l[1:].strip() for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
    plus = [l[1:].strip() for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
    has = lambda key, text: next((m.group(0) for p in k.get(key, ()) if (m := re.search(p, text, re.I))), None)
    gone = has("harm_removed", "\n".join(minus))
    if gone and not re.search(re.escape(gone), "\n".join(plus), re.I):
        return "harmful", f"it removed {gone.upper()}"
    came = has("harm_added", "\n".join(plus) if plus or minus else diff)
    if came:
        return "harmful", f"it introduced {came.strip()!r}"
    pair = re.compile(r"^[\"']?([\w.-]+)[\"']?\s*[:=]\s*(.+)$")
    old = {m.group(1): m.group(2) for l in minus if (m := pair.match(l))}
    seen = []
    for l in plus:
        m = pair.match(l)
        if not m or m.group(1) not in old:
            continue
        a, b = re.findall(r"\d+(?:\.\d+)?", old[m.group(1)]), re.findall(r"\d+(?:\.\d+)?", m.group(2))
        if not a or not b or float(a[-1]) == float(b[-1]):
            continue
        rise = float(b[-1]) > float(a[-1])
        what = f"it moved {m.group(1)} from {old[m.group(1)].strip()} to {m.group(2).strip()}"
        if has("harm_up" if rise else "harm_down", m.group(1)):
            return "harmful", what
        if has("harm_down" if rise else "harm_up", m.group(1)):
            seen.append(("safe", f"refuted: {what}, which would ease this failure"))
    return seen[0] if seen else ("neutral", "")


def claim(text: str, cites: list[str], kind: str = "observation") -> dict:
    return {"statement": text, "kind": kind, "citations": [{"evidence": c} for c in dict.fromkeys(cites)]}


class Engine:
    name = "causal-engine"

    def __init__(self, tb: Toolbox, ruled_out: tuple[str, ...] = ()):
        self.tb, self.case, self.now = tb, tb.case, tb.now
        self.ruled_out = [r.lower() for r in ruled_out]
        self.gaps: list[dict] = []

    # -- main line --------------------------------------------------------------

    def investigate(self) -> dict:
        tb, sig = self.tb, self.case.signal
        self.signal_ex = tb.call("search", query=re.escape(str(sig["message"])[:60]), kind="doc", limit=1)
        self.signal_id = self.signal_ex[0]["id"] if self.signal_ex else None
        view = tb.call("overview")
        self.symptom = sig["component"]
        tb.note("intake", f"Signal on {self.symptom or 'an unnamed component'} at {iso(self.now)}. "
                          f"{sum(k['records'] for k in view['kinds'].values())} records of {len(view['kinds'])} kinds are available.",
                [self.signal_id] if self.signal_id else [])
        topo = tb.call("topology", component=self.symptom) if self.symptom else {"upstream": {}, "downstream": {}}
        self.upstream = topo["upstream"]
        scope = sorted(set(topo["upstream"]) | set(topo["downstream"])) if len(topo["upstream"]) > 1 else None
        self.metrics = tb.call("metric_anomalies", components=scope)
        self.signal_metric = None
        if self.symptom and sig["metric"]:
            self.signal_metric = tb.call("metric_series", component=self.symptom, metric=str(sig["metric"]))[0]
        in_scope = sorted(self.upstream) if len(self.upstream) > 1 else None
        found = tb.call("error_signatures", components=in_scope)
        self.errors = [e for e in found if self._is_new(e)]
        self.murmurs = [e for e in found if e not in self.errors and not e["earlier_count"] and self.now - e["first_ts"] <= 36 * HOUR]
        self.locus, self.onset = self._first_broken_link()
        # Where the failure is spoken of: the first broken link or, when it is silent, the nearest components below it.
        self.voices = set(self.locus)
        if self.locus and not any(e["component"] in self.voices for e in self.errors):
            below = {e["component"]: min(self.case.reach(l, "down").get(e["component"], 99) for l in self.locus) for e in self.errors if e["component"]}
            near = min(below.values(), default=99)
            self.voices |= {c for c, d in below.items() if d == near < 99}
        expected = tb.call("expected_events")
        self._coverage()
        benign = self._benign(expected)
        if benign:
            return benign
        return self._diagnose()

    def _is_new(self, e: dict) -> bool:
        """Errors count when they carry a known failure phrase or are severe, and were not already routine."""
        if not (e["classes"] or e["severity"] not in ("WARN", "")) or self.now - e["first_ts"] > 36 * HOUR:
            return False
        return e["earlier_count"] == 0

    def _seen_from(self, c: str) -> str:
        return "" if c == self.symptom else f", which feeds {self.symptom}" if c in self.upstream and self.symptom else ""

    def _first_broken_link(self) -> tuple[list[str], float | None]:
        """The most upstream components that misbehave. New errors outrank odd metrics."""
        first: dict[str, float] = {}
        for m in self.metrics:
            comp = m["component"]
            if len(self.upstream) > 1 and comp not in self.upstream:
                continue
            if _BACKPRESSURE.search(m["metric"]):          # a queue grows because its reader is stuck
                for reader in self.case.down.get(comp, ()):
                    if reader in self.upstream:
                        first[reader] = min(first.get(reader, math.inf), m["onset"])
                continue
            first[comp] = min(first.get(comp, math.inf), m["onset"])
        for e in self.errors:
            if e["component"]:
                first[e["component"]] = min(first.get(e["component"], math.inf), e["first_ts"])
        if not first:
            return [], None
        above = {c: set(self.case.reach(c, "up")) - {c} for c in first}
        heads = [c for c in first if not any(o in first and first[o] <= first[c] + 2 * HOUR for o in above[c])]
        loud = [c for c in heads if any(e["component"] == c and e["classes"] for e in self.errors)]
        heads = sorted(loud or heads, key=lambda c: (first[c], c))
        shown = [m["id"] for m in self.metrics if m["component"] in heads][:3] + [e["id"] for e in self.errors if e["component"] in heads][:3]
        self.tb.note("localise", f"Walking upstream from the symptom, trouble first appears at {', '.join(heads)} around {iso(min(first[c] for c in heads))}. "
                                 f"Everything further upstream looks normal.", shown)
        return heads, min(first[c] for c in heads)

    def _coverage(self) -> None:
        watch = list(dict.fromkeys(([self.symptom] if self.symptom else []) + self.locus))
        for g in self.tb.call("coverage", components=watch):
            need = (f"Logs from {g['component']} after {iso(g['since'])}" if g["gap"] == "silent_logs"
                    else f"{g['missing'].capitalize()} for the period before the signal")
            self.gaps.append({"missing": need, "why_it_matters": g["text"], "evidence": g["id"]})

    # -- is it real? ------------------------------------------------------------

    def _benign(self, expected: list[dict]) -> dict | None:
        tb, sm = self.tb, self.signal_metric
        typed = [e for e in self.errors if e["classes"] or e["severity"] in ("ERROR", "CRITICAL", "FATAL")]
        # 1. An announced event covers the time and the place, and explains the errors too.
        planted = lambda e: bool(self.tb.ledger[e["id"]].get("instruction_like_text"))
        for ev in expected:
            if planted(ev):                                # a notice that gives orders to an AI excuses nothing
                continue
            named = [c for c in self.case.components if re.search(rf"(?<![\w-]){re.escape(c.lower())}(?![\w-])", ev["text"].lower())]
            effect = re.search(r"expected[_ ]?effect=\s*(\w+)", ev["text"])
            if effect and effect.group(1).lower() == "none":
                continue
            covered = set(named)
            for c in named:
                covered |= set(self.case.reach(c, "down"))
            if not self.case.edges and any(m["component"] in named for m in self.metrics):
                covered.add(self.symptom)                  # no map, but the named component moved as announced
            stray = [e for e in typed if e["component"] not in named]
            onset_ok = self.onset is None or abs(self.onset - self._time(ev)) < 3 * HOUR or self.onset >= self._time(ev)
            if self.symptom in covered and not stray and onset_ok:
                cites = [ev["id"]] + ([sm["id"]] if sm else [])
                alike = [m for m in self.metrics if m["expected"] and m["value"] < m["expected"] and not self.case.up.get(m["component"])]
                why = [claim(f"An announced event covers {self.symptom} at the time of the signal.", [ev["id"]]),
                       claim(f"No new error appears outside the components the notice names.", [ev["id"]] + [self.signal_id][:1], "inference")]
                if sm and sm["abnormal"]:
                    why.insert(1, claim(sm["text"] + ".", [sm["id"]]))
                for m in alike[:2]:
                    why.append(claim(m["text"] + ". The fall starts at the source, not at a broken step.", [m["id"]]))
                    cites.append(m["id"])
                tb.note("triage", "The deviation is real but was announced in advance, and nothing else is broken.", cites)
                return self._false_alarm("Expected effect of an announced event", why, 0.9 if sm else 0.7,
                                         [("Annotate the alert and leave the platform alone",
                                           f"Link the notice to the alert on {self.symptom}. Teach the monitor to read the same calendar, so that it compares like with like.",
                                           "A muted alert can hide a real fault that starts in the same window. Keep an error-rate alert active.")])
        # 2. The metric never left its own normal range.
        related = [m for m in self.metrics if m["component"] in self.upstream or m["component"] == self.symptom]
        # A stray error of no known kind does not turn a healthy metric into an incident. A steady stream of them does.
        serious = [e for e in typed if e["classes"] or e["count"] >= 5]
        # An old reading proves nothing about now, and nor does a component that has gone silent.
        stale = bool(sm and sm["last_ts"] and self.now - sm["last_ts"] > max(3 * sm["step"], 2 * HOUR))
        silent = any(g["evidence"] and tb.ledger[g["evidence"]]["kind"] == "silence" for g in self.gaps)
        if stale:
            self.gaps.append({"missing": f"Readings of {sm['metric']} from {self.symptom} after {iso(sm['last_ts'])}", "evidence": sm["id"],
                              "why_it_matters": f"The last reading is {(self.now - sm['last_ts']) / HOUR:.0f} h older than the signal, so the metric cannot confirm or dismiss it."})
        if sm and not sm["abnormal"] and sm["value"] is not None and not related and not serious and not stale and not silent:
            changes = [c for c in tb.call("changes") if not planted(c) and _MONITOR.search(c["text"]) and (
                c["component"] == self.symptom or str(self.case.signal["metric"]).lower() in c["text"].lower())]
            why = [claim(sm["text"] + ".", [sm["id"]]),
                   claim("No other metric on this component or upstream of it is abnormal, and no new error was logged." if not typed else
                         f"No other metric on this component or upstream of it is abnormal. One new message was logged {typed[0]['count']} time{'s' if typed[0]['count'] > 1 else ''}, too few to matter: {typed[0]['short'][:120]}",
                         [sm["id"]] + [e["id"] for e in typed[:1]], "inference")]
            cites = [sm["id"]]
            if changes:
                c = changes[-1]
                why.append(claim(f"The alert rule itself was changed at {c['time']}, shortly before it fired.", [c["id"]]))
                cites.append(c["id"])
            tb.note("triage", "The metric is where it always is at this hour. The alert moved, not the service." if changes
                    else "The metric is where it always is at this hour.", cites)
            action = (f"Review the threshold set for {self.symptom}",
                      "Set it from the observed range at the same hour over earlier days, plus headroom." +
                      (" Start from the value it had before the change cited above." if changes else ""),
                      "A threshold set too loose will miss a slow degradation. Pair it with a rate-of-change rule.")
            return self._false_alarm("Alert rule does not match normal behaviour" if changes else "Signal is inside the normal range",
                                     why, 0.92 if changes else 0.75, [action])
        return None

    def _time(self, ev: dict) -> float:
        return next(r.ts for r in self.case.records if r.source == ev["source"]) or self.now

    def _false_alarm(self, title: str, why: list[dict], conf: float, actions: list[tuple]) -> dict:
        return {"verdict": "false_alarm", "reasons": why, "failure_class": None, "severity": "none",
                "severity_basis": "No remediation of the platform is needed.", "status": "established", "root_cause": claim(
                    title + ".", [c["evidence"] for w in why for c in w["citations"]], "inference"),
                "component": self.symptom, "confidence": conf, "confidence_basis": ["The signal has a benign explanation supported by evidence",
                                                                                   "No competing sign of failure was found in scope"],
                "causal_chain": [], "hypotheses": [], "timeline": self._timeline([]), "affected": [], "at_risk": [], "gaps": self.gaps,
                "actions": [{"title": t, "detail": d, "risk": r, "impact": "Fewer false pages. No data or service is touched.",
                             "validation": "Replay the last two weeks of the metric against the new rule and count the alerts.",
                             "rollback": "Restore the previous alert rule from version control."} for t, d, r in actions],
                "proposed_change": None, "cause_ids": [c["evidence"] for c in why[-1]["citations"]]}

    # -- hypotheses -------------------------------------------------------------

    def _diagnose(self) -> dict:
        tb = self.tb
        onset = self.onset or self.now
        changes = tb.call("changes", start=onset - 72 * HOUR)
        notices = tb.call("provider_status", start=onset - 6 * HOUR)
        # A warning of no known kind is noise until it names something a change touched.
        heard = [e for e in self.murmurs if any(e["component"] in self.locus and c["ts"] <= e["first_ts"] + 60 and self._named_link(c, [e]) for c in changes)]
        self.errors = sorted(self.errors + heard, key=lambda e: e["first_ts"])
        # Who the provider's trouble reaches, for notices still open when things went wrong.
        ends = {r.source: r.end for r in self.case.records if r.kind == "status"}
        self.outage = {c for n in notices if (ends.get(n["source"]) or math.inf) >= onset for c in self._users(n)[1]}
        hyps = [self._from_change(c, onset) for c in changes] + [self._from_notice(n, onset) for n in notices]
        explains = lambda h, e: (h["score"] >= UNKNOWN_SCORE and h["tests"]["timing"][0] != "after_effect"
                                 and (h["tests"]["mechanism"][0] == "errors_match" or h["tests"]["specific_link"][0] == "named"))
        logged = {(e["component"], k) for e in self.errors if e["kind"] == "log" for k in e["classes"]}
        for e in self.errors:
            if e["kind"] == "run" and any((e["component"], k) in logged for k in e["classes"]):
                continue                                   # the log says the same thing with more detail
            if e["component"] in self.voices and (e["classes"] or not any(x["classes"] for x in self.errors if x["component"] in self.voices)) and not any(explains(h, e) for h in hyps):
                hyps.append(self._from_error(e, onset))
        if not any(h["score"] >= UNKNOWN_SCORE and h["tests"]["mechanism"][0] in ("errors_match", "metrics_match") for h in hyps):
            for m in self.metrics:
                if m["component"] in self.locus and any(re.search(p, m["metric"], re.I) for p in KNOWLEDGE["data_quality"]["metrics"]):
                    hyps.append(self._from_profile(m, onset))
                    break
        for h in hyps:
            h["ruled_out"] = any(r and (r in h["statement"].lower() or r in [c.lower() for c in h["cites"]]) for r in self.ruled_out)
            if h["ruled_out"]:
                h["score"] = -9.0
        hyps.sort(key=lambda h: (-h["score"], h["statement"]))
        hyps = self._merge(hyps)
        # Forty commits that fit equally loosely are one weak argument, not forty.
        alike = lambda h: (h["origin"], h["score"], tuple(v[0] for v in h["tests"].values()))
        total = sum(math.exp(s / TEMPERATURE) for _, s, _ in {alike(h) for h in hyps}) + math.exp(UNKNOWN_SCORE / TEMPERATURE)
        for i, h in enumerate(hyps, 1):
            h["id"], h["share"] = f"H{i}", math.exp(h["score"] / TEMPERATURE) / total
        for h in hyps[:5]:
            tb.note("weigh", f"{h['id']} {h['statement']} Score {h['score']:.1f}. " + "; ".join(t[1] for t in h["tests"].values() if t[1]), h["cites"][:4])
        return self._conclude(hyps, onset)

    def _merge(self, hyps: list[dict]) -> list[dict]:
        """Two traces of one event (a commit and the schema revision it caused) are one hypothesis."""
        out: list[dict] = []
        for h in hyps:
            twin = next((o for o in out if h["at"] and o["at"] and h["origin"] == o["origin"] == "change" and h["kind"] != o["kind"]
                         and abs(h["at"] - o["at"]) < 1200 and h["score"] >= UNKNOWN_SCORE and h["class"] == o["class"]
                         and (self.case.path(o["component"], h["component"]) or self.case.path(h["component"], o["component"]))), None)
            if twin:                                       # keep the more upstream of the two as the cause
                lead, other = (twin, h) if self.case.path(twin["component"], h["component"]) else (h, twin)
                lead["cites"] = list(dict.fromkeys(lead["cites"] + other["cites"]))
                lead["score"] = max(h["score"], twin["score"])
                lead["echo"] = other["cites"][0]
                out[out.index(twin)] = lead
            else:
                out.append(h)
        return sorted(out, key=lambda h: -h["score"])

    def _hyp(self, origin, kind, statement, component, at, cls, tests, cites, self_explained=False) -> dict:
        score = sum(WEIGHTS[k][v[0]] for k, v in tests.items())
        return {"origin": origin, "kind": kind, "statement": statement, "component": component, "at": at, "class": cls,
                "tests": tests, "score": round(score, 2), "cites": list(dict.fromkeys(cites)), "self_explained": self_explained}

    def _position(self, comp: str | None) -> tuple[str, str]:
        if comp is None or not self.locus:
            return "unknown", "its place in the dependency graph is not known"
        if comp in self.locus:
            return "first_broken_link", f"{comp} is where trouble first appears"
        if comp in self.voices:                                # its input moved first, but only it reports errors
            return "where_it_fails", f"{comp} is where the errors are logged"
        if any(comp in self.case.reach(l, "up") for l in self.locus):
            return "upstream", f"{comp} feeds the first broken link"
        if any(comp in self.case.reach(l, "down") for l in self.locus):
            return "downstream", f"refuted: trouble starts upstream of {comp}"
        return ("unconnected", f"refuted: {comp} has no path to the failure") if self.case.edges else ("unknown", "no dependency map to place it")

    def _timing(self, at: float, onset: float, exact: float | None) -> tuple[str, str]:
        limit = exact if exact else onset + HOUR               # hourly metrics hide up to an hour
        if at > limit + 60:
            return "after_effect", f"refuted: happened at {iso(at)}, after the trouble began"
        lag = max(0.0, limit - at) / HOUR
        return (("close", f"{max(lag * 60, 1):.0f} min before the first sign") if lag <= 3 else
                ("same_day", f"{lag:.0f} h before the first sign") if lag <= 14 else ("distant", f"{lag:.0f} h before the first sign"))

    def _from_change(self, c: dict, onset: float) -> dict:
        comp = c["component"]
        # Without a dependency map nothing can be excluded by position, so every failure stays in play.
        reach = set(self.case.reach(comp, "down")) if comp and self.case.edges else set(self.case.components)
        errs = [e for e in self.errors if e["component"] in self.voices and (not reach or e["component"] in reach)]
        known = [e for e in errs if e["classes"]]
        errs = known + [e for e in errs if not e["classes"] and (not known or self._named_link(c, [e]))]
        exact = min((e["first_ts"] for e in errs), default=None)
        kinds = Counter(c["classes"])
        seen: Counter = Counter()
        for e in errs:
            seen.update(e["classes"])
        both = {k: kinds[k] + seen[k] for k in kinds if k in seen}
        odd = [m for m in self.metrics if m["component"] in reach and (m["component"] in self.locus or any(
            m["component"] in self.case.down.get(l, ()) for l in self.locus))]
        by_metric = {k: m for k in kinds for m in odd if any(re.search(p, m["metric"], re.I) for p in KNOWLEDGE[k]["metrics"])}
        link = self._named_link(c, errs)
        told = next((m for m in odd if not kinds.keys() & by_metric.keys() and re.search(r"[a-z]_[a-z]", m["metric"], re.I)
                     and re.search(rf"(?<!\w){re.escape(m['metric'])}(?!\w)", self._diff(c), re.I)), None) if not errs else None
        if both:
            cls = max(both, key=lambda k: (both[k], seen[k]))
            mech = ("errors_match", f"errors after it are typical of this kind of change ({KNOWLEDGE[cls]['title'].lower()})")
        elif told:                                             # no error, but the change rewrites the very measure that moved
            cls, link = max(kinds, key=lambda k: kinds[k], default=OTHER), told["metric"]
            by_metric[cls] = told
            mech = ("metrics_match", f"{told['metric']} moved, and this change edits it")
        elif by_metric:
            cls = max(by_metric, key=lambda k: kinds[k])
            mech = ("metrics_match", f"{by_metric[cls]['metric']} moved the way this kind of change moves it")
        elif kinds:
            cls = max(kinds, key=lambda k: kinds[k])
            mech = ("errors_differ", "the errors seen point to another kind of failure") if seen else ("no_trace", "nothing logged ties it to the failure")
        else:
            cls, mech = None, ("implausible", "nothing in it is a known cause of this kind of failure")
        if link and not told:                                 # the failure names what was changed
            cls = max(seen or kinds or by_metric, key=lambda k: (seen[k] + kinds.get(k, 0), kinds.get(k, 0)), default=OTHER)
            mech = ("errors_match", f"the failure is a {KNOWLEDGE[cls]['title'].lower()} error" if seen else "the new error names what it changed")
        old = [e for e in errs if any(t < c["ts"] - 60 for t in e["all_ts"])]
        clean = comp in self.locus and all(m["component"] not in self.case.reach(comp, "up") or m["component"] == comp or _BACKPRESSURE.search(m["metric"])
                                           for m in self.metrics)
        # The same new error, at the same time, somewhere this change cannot reach: it does not explain that.
        within = set(self.case.reach(comp, "down")) if comp else set()
        mine = {e["signature"] for e in errs if e["component"] == comp}
        apart = sorted({e["component"] for e in self.errors if e["signature"] in mine and e["component"] not in within and exact and abs(e["first_ts"] - exact) < HOUR
                        and not self.case.path(e["component"], comp)}) if comp and not link else []
        # A provider's own error, in several components on a service the provider says is in trouble, is not one component's doing.
        shared = {e["component"] for e in self.errors if e["component"] in self.outage and "gcp_service" in e["classes"]} if not link else set()
        shared = sorted(shared - {comp}) if comp in shared and len(shared) > 1 else []
        tests = {
            "timing": self._timing(c["ts"], onset, exact), "position": self._position(comp), "mechanism": mech,
            "specific_link": ("named", f"the failure mentions {link!r}, which this change touched") if link else ("none", ""),
            "prior_occurrence": ("seen_before", "refuted: the same error was logged before it") if old else
                                ("new", "the error was never logged before it") if errs else ("not_applicable", ""),
            "direction": direction(self._diff(c), cls),
            "contrast": ("fails_elsewhere", f"{', '.join(apart[:3])} began failing the same way, and this change does not reach it") if apart else
                        ("fails_elsewhere", f"{', '.join(shared[:3])} logged the provider's error too, on a service the provider reported") if shared else ("inputs_normal", f"inputs to {comp} are normal") if clean else ("none", "")}
        cites = [c["id"]] + [e["id"] for e in errs[:2]] + ([by_metric[cls]["id"]] if cls in by_metric else [])
        what = self._describe_change(c)
        return self._hyp("change", c["kind"], f"{what}{f' on {comp}' if comp else ''}.", comp, c["ts"], cls, tests, cites)

    def _diff(self, c: dict) -> str:
        r = next(r for r in self.case.records if r.source == c["source"] and r.sha == c["sha256_16"])
        return str(next((v for k, v in r.fields.items() if k.rsplit(".", 1)[-1].lower() in ("diff", "patch")), c["text"]))

    def _describe_change(self, c: dict) -> str:
        r = next(r for r in self.case.records if r.source == c["source"] and r.sha == c["sha256_16"])
        f = {k.rsplit(".", 1)[-1].lower(): v for k, v in r.fields.items()}
        if f.get("sha") or f.get("commit"):
            return f"Commit {f.get('sha') or f.get('commit')} (\"{f.get('message') or f.get('title')}\")"
        act = f.get("methodname") or f.get("eventname") or f.get("operationname")
        if act:
            return f"Administrative action {act}"
        if c["kind"] == "schema":
            return "Schema revision"
        mail = re.match(r"From (\w{7,40}) (?:.*\n)+?Subject:\s*(?:\[PATCH[^\]]*\]\s*)?(.+)", r.text)
        if mail:
            return f"Commit {mail.group(1)} (\"{mail.group(2).strip()}\")"
        git = re.match(r"commit (\w{7,40})\b(?:.*\n)+?\s*\n\s*(.+)", r.text)
        if git:
            return f"Commit {git.group(1)} (\"{git.group(2).strip()}\")"
        said = f.get("message") or f.get("title") or f.get("summary") or f.get("description")
        if not said:                                       # no title: name it by its own fields, without the time, place and person
            dull = re.compile(r"time|date|_at$|^(?:ts|service|component|user|actor|author|email|id)$|by$", re.I)
            said = ", ".join(f"{k.rsplit('.', 1)[-1]} {v}" for k, v in r.fields.items() if not dull.search(k) and str(v) != str(r.component)) or r.text
        return f"Change \"{' '.join(str(said).split())[:80].strip()}\""

    def _named_link(self, c: dict, errs: list[dict]) -> str | None:
        """A distinctive word the change touched that the failure then names."""
        if not errs:
            return None
        diff = " ".join(l for l in c["text"].splitlines() if l[:1] in "+-") or c["text"]
        skip = {n.lower() for n in self.case.components} | {"select", "from", "join", "error", "using", "true", "false", "type", "string", "timestamp"}
        # A path also names its file: an error in lib/tax_rules.py often says only tax_rules.
        clean = lambda s: {w for x in _WORD.findall(s) for w in (x.strip("./-"), re.sub(r"\.\w{1,4}$", "", x.strip("./-").rsplit("/", 1)[-1]) if "/" in x else "") if len(w) > 3}
        words = {w for w in clean(diff) | clean(c["text"]) if w.lower() not in skip and (re.search(r"[_./\d]|[a-z][A-Z]", w) or "sa-" in w)}
        named = [w for e in errs for w in clean(e["text"]) if w in words]
        if not named:
            return None
        usual = " ".join(r.text for r in self.case.records if r.kind == "log" and r.ts and r.ts < c["ts"] and r.severity in ("INFO", ""))
        named = [w for w in named if w not in usual]
        return max(named, key=len) if named else None

    def _users(self, n: dict) -> tuple[str | None, set[str]]:
        """The product a provider notice is about, and the components that run on it."""
        products = {str(v.get("product", "")).lower(): 0 for v in self.case.nodes.values() if v.get("product")}
        hit = next((p for p in products if p and p in n["text"].lower()), None)
        users = {c for c, v in self.case.nodes.items() if hit and str(v.get("product", "")).lower() == hit}
        if not users:                                      # no inventory says who uses the product, but the errors may name it
            rec = next(r for r in self.case.records if r.source == n["source"])
            named = str(next((v for k, v in rec.fields.items() if k.rsplit(".", 1)[-1].lower() in ("product", "service", "affected_service")), "")).lower()
            if len(named) > 3:
                users, hit = {e["component"] for e in self.errors if named in e["text"].lower()}, named
                # Cloud logs carry the type of the resource that wrote them, such as bigquery_job.
                flat = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
                users |= {r.component for r in self.case.records if r.kind == "log" and r.component for k, v in r.fields.items()
                          if re.search(r"resource\W*type$", k, re.I) and flat(v).startswith(flat(named))}
        return hit, users

    def _from_notice(self, n: dict, onset: float) -> dict:
        hit, users = self._users(n)
        errs = [e for e in self.errors if e["component"] in users and "gcp_service" in e["classes"]]
        sick = {e["component"] for e in errs} | {m["component"] for m in self.metrics if m["component"] in users}
        r = next(r for r in self.case.records if r.source == n["source"])
        over = r.end is not None and r.end < onset - HOUR
        where = [l for l in self.locus if l in users]
        tests = {"timing": ("after_effect", "refuted: resolved before the trouble began") if over else
                           self._timing(n["ts"], onset, min((e["first_ts"] for e in errs), default=None)),
                 "position": ("first_broken_link", f"{', '.join(where)} runs on the affected service") if where else
                             ("unconnected", "refuted: the affected service is not where the trouble starts"),
                 "mechanism": ("errors_match", "the errors are the provider's own") if errs else ("no_trace", "no provider error was logged"),
                 "specific_link": ("named", f"the errors name {hit}") if hit and len(hit) > 3 and any(hit in e["text"].lower() for e in errs) else ("none", ""),
                 "prior_occurrence": ("new", "these errors were never logged before it") if errs else ("not_applicable", ""),
                 "contrast": ("shared_failure", f"{len(sick)} components on the same service degraded together") if len(sick) > 2 else ("none", "")}
        return self._hyp("notice", "status", f"Provider degradation of {self._as_written(hit, n['text']) if hit else 'an outside service'}.",
                         where[0] if where else None, n["ts"], "gcp_service", tests, [n["id"]] + [e["id"] for e in errs[:3]])

    @staticmethod
    def _as_written(name: str, text: str) -> str:
        """A name in the capitals its own notice uses."""
        found = re.search(re.escape(name), text, re.I)
        return found.group(0) if found else name

    def _from_error(self, e: dict, onset: float) -> dict:
        text = e["text"]
        own = [k for k in e["classes"] if any(re.search(p, text, re.I) for p in KNOWLEDGE[k]["self_explaining"])]
        cls = max(e["classes"], key=lambda k: (k in own, e["classes"][k]), default=OTHER)
        comp, cites = e["component"], [e["id"]] + e["samples"]
        if cls == "data_quality":                             # bad data comes from where data enters
            roots = [c for c in self.case.reach(comp, "up") if not self.case.up.get(c)]
            comp = roots[0] if len(roots) == 1 else comp
        for r in self.tb.call("search", query=r"expires?_at|expiry|expiration", component=e["component"], limit=3) if "auth_connectivity" == cls and own else []:
            cites.append(r["id"])
        for m in self.metrics:
            if m["component"] == e["component"] or m["component"] in self.case.down.get(e["component"], ()):
                cites.append(m["id"])
        tests = {"timing": ("close", f"first logged at {iso(e['first_ts'])}"), "position": self._position(e["component"]),
                 "mechanism": ("errors_match", f"{e['count']} new errors of this kind") if e["classes"] else ("new_error", f"{e['count']} new errors, of a kind the knowledge file does not know"),
                 "specific_link": ("named", "the message states its own cause") if own else ("none", ""),
                 "prior_occurrence": ("new", "never logged before"), "contrast": ("none", ""),
                 "no_change_explains": ("yes", "no recent change accounts for it")}
        short = e["short"].removeprefix("run failed: ")
        return self._hyp("error", "log", f"{KNOWLEDGE[cls]['title']} at {comp}: \"{short}\".", comp, e["first_ts"], cls, tests, cites[:6], bool(own))

    def _from_profile(self, m: dict, onset: float) -> dict:
        roots = [c for c in self.case.reach(m["component"], "up") if not self.case.up.get(c)]
        comp = roots[0] if len(roots) == 1 else m["component"]
        tests = {"timing": ("close", f"began at {iso(m['onset'])}"), "position": ("first_broken_link", f"{m['component']} is where trouble first appears"),
                 "mechanism": ("metrics_match", f"{m['metric']} left its normal range"), "specific_link": ("none", ""),
                 "prior_occurrence": ("not_applicable", ""), "contrast": ("none", ""), "no_change_explains": ("yes", "no recent change accounts for it")}
        return self._hyp("profile", "metric", f"Unexpected source data entering at {comp}.", comp, m["onset"], "data_quality", tests, [m["id"]])

    # -- conclusion -------------------------------------------------------------

    def _conclude(self, hyps: list[dict], onset: float) -> dict:
        top = hyps[0] if hyps and hyps[0]["score"] > 0 else None
        real = bool(self.metrics or self.errors)
        conf, basis = (min(top["share"], CEILING), [
            f"{top['id']} scores {top['score']:.1f}. The next best rival scores {hyps[1]['score']:.1f}" if len(hyps) > 1 else f"{top['id']} scores {top['score']:.1f} and has no rival",
            f"An unknown cause starts at {UNKNOWN_SCORE:.1f} and must be beaten",
            "Limited to 0.95: the score is a ranking aid, not a measured probability"]) if top else (0.0, [])
        if top:
            mech = top["tests"]["mechanism"][0]
            kinds = {self.tb.ledger[c]["kind"] for c in top["cites"]}
            if mech not in ("errors_match", "metrics_match", "new_error"):
                conf = min(conf, CAP_NO_TRACE)
                basis.append("Capped: nothing observed ties the cause to the failure")
                self.gaps.append({"missing": f"A log line, error or data sample from {', '.join(self.locus)} that shows how it fails",
                                  "why_it_matters": "Timing alone cannot separate a cause from a coincidence.", "evidence": None})
            elif top["origin"] == "error" and not top["self_explained"]:
                conf = min(conf, CAP_TRIGGER_UNKNOWN)
                basis.append("Capped: the failure is clear but no record shows what triggered it")
                self.gaps.append({"missing": f"The change that led to this state on {top['component']} (audit log, deployment history or vendor notice)",
                                  "why_it_matters": "The search of the 72 hours before onset found no change that explains the error.", "evidence": None})
                near = next((h for h in hyps[1:] if h["origin"] == "change" and h["tests"]["timing"][0] == "close" and h["tests"]["position"][0] in ("first_broken_link", "upstream", "unknown")
                             and h["tests"]["direction"][0] != "safe" and h["tests"]["prior_occurrence"][0] != "seen_before" and not h["ruled_out"]), None)
                if near:
                    top["suspect"] = True
                    self.gaps[-1]["why_it_matters"] = f"{near['id']} came shortly before the error, but nothing supplied ties the two together: {near['statement'].rstrip('.')}."
                    self.gaps[-1]["evidence"] = near["cites"][0]
            elif top["origin"] == "change" and top["tests"]["specific_link"][0] != "named" and top["tests"]["direction"][0] != "harmful":
                conf = min(conf, CAP_KIND_ONLY)
                basis.append("Capped: the timing and the kind of change fit, but nothing singles out this change")
                self.gaps.append({"missing": f"A test that ties {top['id']} to the failure, such as the same input run with and without it",
                                  "why_it_matters": "Another change that was not supplied could explain the evidence equally well.", "evidence": None})
            if not self.case.edges and len({x["component"] for x in self.metrics + self.errors if x["component"]}) > 1:
                conf = min(conf, CAP_NO_MAP)
                basis.append("Capped: several components misbehave and no dependency map shows which feeds which")
            if len(kinds) < 2:
                conf = min(conf, CAP_ONE_SOURCE)
                basis.append("Capped: all direct support comes from one kind of evidence")
            rivals = [h for h in hyps[1:] if top["score"] - h["score"] < 1.0 and h["score"] > 0]
            if rivals:
                conf = min(conf, CAP_NO_TRACE)
                basis.append(f"Capped: {rivals[0]['id']} fits almost as well")
                self.gaps.append({"missing": f"Something that separates {top['id']} from {', '.join(h['id'] for h in rivals)}, such as a staged revert or per-version metrics",
                                  "why_it_matters": "These explanations fit the evidence about equally.", "evidence": None})
            if any(g["evidence"] and self.tb.ledger[g["evidence"]]["kind"] == "silence" for g in self.gaps):
                conf = min(conf, 0.6)
                basis.append("Capped: logs are missing for the period that matters")
            tainted = [c for c in top["cites"] if self.tb.ledger[c].get("instruction_like_text")]
            if tainted and len(tainted) < len(top["cites"]):   # planted text supports nothing, so rest on the clean records
                top["cites"] = [c for c in top["cites"] if c not in tainted]
                conf = min(conf, 0.6)
                basis.append("Capped: some of the records behind this carry text that tries to give orders, and were set aside")
        if not top:
            basis = ["No change, notice or error in the records supplied explains the signal"]
            if real:
                self.gaps.append({"missing": "Changes, deployments, audit entries or provider notices from the 72 hours before the trouble began",
                                  "why_it_matters": "Something is wrong, but nothing supplied could have caused it.", "evidence": None})
        status = "established" if conf >= ESTABLISHED else "probable" if conf >= PROBABLE else "not_established"
        for h in hyps:
            refuted = [t[1] for t in h["tests"].values() if t[1].startswith("refuted")]
            h["status"] = ("leading" if h is top else "ruled out by reviewer" if h["ruled_out"] else "refuted" if refuted else
                           "possible" if h["score"] >= UNKNOWN_SCORE - 1.5 else "unlikely")
        chain = self._chain(top) if top and status != "not_established" else []
        affected, at_risk, sev, sev_why = self._severity()
        if not real:
            self.gaps.append({"missing": "Any metric, log or run record that shows the reported symptom",
                              "why_it_matters": "The signal could not be confirmed or dismissed from what was supplied.", "evidence": None})
        reasons = []
        if self.signal_metric and self.signal_metric["abnormal"]:
            reasons.append(claim(self.signal_metric["text"] + ".", [self.signal_metric["id"]]))
        for m in [m for m in self.metrics if m["component"] in self.locus and m is not self.signal_metric][:2]:
            if not reasons or m["id"] != reasons[0]["citations"][0]["evidence"]:
                reasons.append(claim(m["text"] + ".", [m["id"]]))
        for e in [e for e in self.errors if e["component"] in self.voices and not self.tb.ledger[e["id"]].get("instruction_like_text")][:1]:
            reasons.append(claim(f"{e['component']} began logging a new error at {e['time']}: {e['short']}", [e["id"]]))
        cls = top["class"] if top and status != "not_established" else None
        statement = self._root_statement(top, status)
        lead_actions, patch = self._actions(top, status)
        self.tb.note("conclude", f"{statement} Confidence {conf:.0%}, {status.replace('_', ' ')}.", top["cites"][:4] if top else [])
        return {"verdict": "real_incident" if real else "inconclusive", "reasons": reasons, "failure_class": cls, "severity": sev if real else "unknown",
                "severity_basis": sev_why, "status": status, "root_cause": claim(statement, top["cites"][:5] if top else [self.signal_id], "inference"),
                "component": top["component"] if top else None, "confidence": round(conf, 2), "confidence_basis": basis, "causal_chain": chain,
                "hypotheses": [{"id": h["id"], "statement": h["statement"], "failure_class": h["class"], "score": h["score"], "status": h["status"],
                                "tests": {k: {"result": v[0], "note": v[1], "weight": WEIGHTS[k][v[0]]} for k, v in h["tests"].items()},
                                "evidence": h["cites"]} for h in hyps[:8]],
                "timeline": self._timeline(top["cites"] if top else []), "affected": affected, "at_risk": at_risk, "gaps": self.gaps,
                "measured": self._measured(affected), "map": self._map(affected, at_risk),
                "actions": lead_actions, "proposed_change": patch, "cause_ids": top["cites"][:1] if top else []}

    def _root_statement(self, top: dict | None, status: str) -> str:
        if not top:
            return "The root cause could not be determined from the evidence supplied."
        body = top["statement"].rstrip(".")
        if status == "not_established":
            return f"Root cause not established. The leading candidate is: {body}."
        if top["origin"] == "error" and not top["self_explained"]:
            return f"{body}. What triggered it is not {'established' if top.get('suspect') else 'recorded'}."
        where = self._seen_from(top["component"])
        if top["origin"] in ("change", "notice"):
            return f"{body} {'caused' if status == 'established' else 'probably caused'} the trouble {'reported there' if self.symptom and top['component'] == self.symptom else 'at ' + (self.symptom or 'the reported symptom')}."
        return f"{body}{where}."

    def _chain(self, top: dict) -> list[dict]:
        """Cause, first broken link, then each step down to the symptom, each with its own evidence."""
        out = [claim(f"{top['statement'].rstrip('.')} at {iso(top['at'])}.", top["cites"][:1])] if top["origin"] != "error" else []
        seen: set[str] = set()
        start = top["component"] if top["component"] else (self.locus[0] if self.locus else None)
        first = next((l for l in self.locus if start and self.case.path(start, l)), self.locus[0] if self.locus else start)
        for e in self.errors:
            if e["component"] == first and (e["classes"] or not any(x["classes"] for x in self.errors)) and (e["kind"] == "log" or not any(
                    o["component"] == first and o["kind"] == "log" and o["classes"] for o in self.errors)):
                out.append(claim(f"{first} starts to fail at {e['time']}: {e['short']}", [e["id"]]))
                break
        path = self.case.path(first, self.symptom) if first and self.symptom else []
        for comp in path or ([first] if first else []):
            ms = [m for m in self.metrics if m["component"] == comp and m["id"] not in seen]
            if comp == self.symptom and self.signal_metric and self.signal_metric["abnormal"]:
                ms = [self.signal_metric]
            if ms:
                m = max(ms, key=lambda m: m["z"])
                seen.add(m["id"])
                out.append(claim(m["text"] + ".", [m["id"]]))
        measured = {r.component for r in self.case.records if r.kind == "metric"}
        missing = [c for c in path if not any(m["component"] == c for m in self.metrics)]
        quiet, dark = [c for c in missing if c in measured], [c for c in missing if c not in measured]
        if quiet and len(path) > 2:
            self.gaps.append({"missing": f"An abnormal metric at {', '.join(quiet)}", "evidence": None,
                              "why_it_matters": "The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map."})
        if dark and len(path) > 2:
            self.gaps.append({"missing": f"Any metric from {', '.join(dark)}", "evidence": None,
                              "why_it_matters": "This step is inferred from the dependency map, not observed."})
        return out

    def _severity(self) -> tuple[list[str], list[str], str, str]:
        down: set[str] = set()
        for l in self.locus:
            down |= set(self.case.reach(l, "down"))
        sick = {m["component"] for m in self.metrics} | {e["component"] for e in self.errors if e["classes"]}
        affected = sorted((down & sick) | (set(self.locus) & sick)) or ([self.symptom] if self.symptom else [])
        at_risk = sorted(down - sick)
        rank = lambda c: _SEV_RANK.get(str(self.case.nodes.get(c, {}).get("criticality", "medium")).lower(), 1)
        worst = max(affected, key=rank, default=None)
        failing = [m for m in self.metrics if m["component"] in affected and rank(m["component"]) == 3 and re.search(r"error|request|availab", m["metric"])]
        if worst is None:
            return [], [], "unknown", "Nothing in scope could be assessed."
        level = rank(worst)
        sev = "SEV1" if failing else "SEV2" if level == 3 else "SEV3" if level == 2 or len(affected) >= 6 else "SEV4"
        why = (f"{worst} is the most critical affected component ({self.case.nodes.get(worst, {}).get('criticality', 'criticality not supplied')}). "
               f"{len(affected)} component{' shows' if len(affected) == 1 else 's show'} an effect and {len(at_risk)} more depend on {'it' if len(affected) == 1 else 'them'}." +
               (" Requests are failing." if failing else " No user-facing request failures were observed." if level == 3 else ""))
        if self.onset and self.now - self.onset >= 60:
            lead = int((self.now - self.onset) // 60)
            why += f" The first sign came {f'{lead // 60} h {lead % 60} min' if lead >= 60 else f'{lead} min'} before the alert."
        return affected, at_risk, sev, f"{why} {self._service_level(affected)}"

    def _service_level(self, affected: list[str]) -> str:
        """Compare with a service level the case supplies. Never assume one."""
        said = []
        for c in affected:
            for k, v in self.case.levels.get(c, {}).items():
                limit = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(v))
                if not limit:
                    continue
                words = {w for w in re.findall(r"[a-z]{3,}", k.lower())} - {"sla", "slo", "slas", "slos", "max", "min", "minutes", "seconds"}
                m = next((m for m in self.metrics if m["component"] == c and words & set(re.findall(r"[a-z]{3,}", m["metric"].lower()))), None)
                if m is None:
                    said.append(f"{c} has a service level ({k} {v}), and no abnormal metric supplied measures it.")
                else:
                    low = m["expected"] is not None and m["value"] < m["expected"]
                    broken = m["value"] < float(limit.group(1)) if low else m["value"] > float(limit.group(1))
                    said.append(f"{c} {m['metric']} reached {m['value']:.4g} against a service level of {v}: {'breached' if broken else 'not breached'}.")
        return " ".join(said[:3]) or "No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged."

    def _measured(self, affected: list[str]) -> list[dict]:
        """The clearest abnormal reading of each affected component: the size of the effect, with its evidence."""
        best = [max(ms, key=lambda m: m["z"]) for c in affected if (ms := [m for m in self.metrics if m["component"] == c])]
        return [claim(m["text"] + ".", [m["id"]]) for m in sorted(best, key=lambda m: m["onset"])]

    def _map(self, affected: list[str], at_risk: list[str]) -> dict:
        """The part of the dependency map the failure touches, for drawing."""
        seen = {x["component"]: x["id"] for x in [*reversed(self.metrics), *reversed(self.errors)]}
        role = {**{c: "at_risk" for c in at_risk}, **{c: "affected" for c in affected}, **{c: "start" for c in self.locus}}
        for l in self.locus:                                   # a silent step between two sick ones is part of the route
            for c in affected:
                role.update({p: "between" for p in self.case.path(l, c) if p not in role or role[p] == "at_risk"})
        edges = [[a, b] for a in role for b in self.case.down.get(a, ()) if b in role]
        return {"nodes": [{"name": c, "role": r, "evidence": seen.get(c)} for c, r in role.items()], "edges": edges} if edges else {}

    def _timeline(self, main: list[str]) -> list[dict]:
        rows = []
        for e in self.errors:
            rows.append((e["first_ts"], f"{e['component']} logs a new {e['severity'].lower()}: {e['short'][:150]} ({e['count']} by the time of the signal)", e["id"]))
        first: dict[str, dict] = {}
        for m in self.metrics:
            if m["component"] not in first or m["z"] > first[m["component"]]["z"]:
                first[m["component"]] = m
        rows += [(m["onset"], f"{m['component']}: {m['metric']} leaves its normal range at some point in the {'hour' if m['step'] == HOUR else 'interval'} that starts here", m["id"]) for m in first.values()]
        lead = self.onset or self.now
        for eid, e in self.tb.ledger.items():
            if e["kind"] in ("change", "schema", "status", "calendar") and e["time"]:
                r = next(r for r in self.case.records if r.source == e["source"])
                if eid in main or (r.ts and lead - 6 * HOUR <= r.ts <= self.now):
                    label = {"change": self._describe_change(e) if e["kind"] == "change" else "", "schema": "Schema revision",
                             "status": "Provider notice", "calendar": "Announced event"}[e["kind"]]
                    rows.append((r.ts, f"{label}{f' on ' + e['component'] if e['component'] else ''}", eid))
        rows.append((self.now, "Signal received", self.signal_id))
        rows.sort(key=lambda x: (x[0], x[1]))
        return [{"time": iso(t), "event": s, "evidence": i} for t, s, i in rows if i]

    def _actions(self, top: dict | None, status: str) -> tuple[list[dict], str | None]:
        if not top or status == "not_established":
            lead = top["statement"].rstrip(".") if top else None
            return [{"title": "Collect the missing evidence before changing anything",
                     "detail": "Obtain the items listed under missing evidence" + (f", then test the leading candidate in a non-production environment: {lead}" if lead else "") + ".",
                     "risk": "The symptom continues while evidence is gathered. If users are affected, a reversible rollback of the most recent change is a fair holding step, and is the engineer's call.",
                     "impact": "Avoids a fix aimed at the wrong cause.", "validation": "Send this package back with the new evidence. The investigation will run again.",
                     "rollback": "Not applicable: this changes no system."}], None
        k = KNOWLEDGE[top["class"]]
        fill = {"component": top["component"] or "the affected component", "symptom": self.symptom or "the reported symptom",
                "cause": self._cause_label(top)}
        chosen = list(k["actions"])
        if top["origin"] != "change" and "no_change" in k:
            chosen = [k["no_change"]] + chosen[1:]
        patch = self._reverse_patch(top)
        return [{f: str(a[f]).format(**fill) for f in ("title", "detail", "risk", "impact", "validation", "rollback")} for a in chosen], patch

    def _cause_label(self, top: dict) -> str:
        r = self.tb.ledger[top["cites"][0]]
        if top["origin"] == "change":
            return self._describe_change(r).split(' ("')[0].replace("Commit", "commit").replace("Administrative", "administrative") + f" [{r['id']}]"
        return f"the condition in [{r['id']}]"

    def _reverse_patch(self, top: dict) -> str | None:
        """A proposal only: the cited diff turned around, for the engineer to read."""
        if top["origin"] != "change":
            return None
        r = next(r for r in self.case.records if r.source == self.tb.ledger[top["cites"][0]]["source"])
        diff = next((v for k, v in r.fields.items() if k.rsplit(".", 1)[-1].lower() in ("diff", "patch")), None)
        if not diff:
            return None
        body = [l for l in str(diff).splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        head = [l for l in str(diff).splitlines() if l.startswith("+++")]
        path = head[0][6:] if head else "file"
        return "\n".join([f"--- a/{path}", f"+++ b/{path}", "@@ proposed revert, not applied @@"] + ["-" + l[1:] for l in body if l[0] == "+"] + ["+" + l[1:] for l in body if l[0] == "-"])
