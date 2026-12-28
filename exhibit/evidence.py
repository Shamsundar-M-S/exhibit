"""Loads a case folder into uniform, masked, read-only records.

A case is a folder with one signal file and any number of evidence files, in
any layout. The loader recognises what a row is from its shape (a row with a
metric name and a value is a metric, a row with a principal and a method is an
audit entry), not from a file name, so exports from another platform can be
dropped in without writing an adapter.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from .masking import Masker
from .safety import injection_reasons

# Field aliases, compared after lower-casing and stripping "_" and "-".
_ALIASES = {
    "ts": ("deployedat", "timestamp", "ts", "time", "eventtime", "starttime", "startedat", "start", "createdat", "committedat",
           "openedat", "date", "at", "receivetimestamp", "datetime", "startsat", "occurredat", "triggeredat", "statechangetime", "lasttimestamp",
           "eventtimestamp", "creationtime", "createtime", "insertedat", "updatedat", "updatetime", "modifiedat", "mergedat", "firedat", "asctime"),
    "end": ("end", "endtime", "endedat", "finishedat", "resolvedat"),
    "component": ("component", "service", "resourcename", "job", "jobname", "jobid", "pipeline", "pipelinename", "dagid", "dag", "table",
                  "tableid", "dataset", "servicename", "app", "resource", "target", "subscription", "topic", "affectedcomponent", "logger"),
    "severity": ("severity", "level", "loglevel", "levelname", "lvl"),
    "message": ("message", "textpayload", "msg", "log", "description", "summary", "title", "text", "body"),
    "metric": ("metric", "metricname", "metrictype"),
    "value": ("value", "metricvalue", "observed", "observedvalue", "currentvalue"),
    "state": ("state", "status", "result"),
}
# "ERROR billing-export: ..." or "INFO [billing-export] ...": the word after the level names the speaker.
_SPEAKER = re.compile(r"\b(?:DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|CRITICAL|FATAL|ALERT)\b[\]:|\s]+\[?([A-Za-z][\w.]*[-_.][\w.-]*\w|[a-z][a-z0-9]{3,}(?=[\]:|]))")
_CHANGED = re.compile(r"deploy|release|config|rotat|migrat|rollout|roll.?back|(?:\b|_)change|(?:\b|_)update|commit|\bflag\b|upgrade|scal(?:e|ing)", re.I)
KINDS = ("log", "metric", "run", "change", "schema", "config", "lineage", "status", "calendar", "past_incident",
         "ticket", "doc")
_TS_LINE = re.compile(r"^\W?(\d{4}-\d\d-\d\d(?:[T ]|, )\d\d:\d\d(?::\d\d(?:[.,]\d+)?)?(?: ?(?:Z|UTC|[+-]\d\d:?\d\d))?)\W?\s*(.*)$", re.S)
# Other ways a log line starts with its time: syslog, klog (E1209 10:00:00), web servers, slashed dates.
_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
_SYSLOG = re.compile(r"^(?:<\d+>)?(" + "|".join(_MONTHS) + r") +(\d{1,2}) (\d\d:\d\d:\d\d)\s+(.*)$", re.S)
_KLOG = re.compile(r"^([IWEF])(\d\d)(\d\d) (\d\d:\d\d:\d\d)(?:\.\d+)?\s+(.*)$", re.S)
_SLASHED = re.compile(r"^\W?(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d)\W?\s*(.*)$", re.S)
_ACCESS = re.compile(r"^(\S+ \S+ \S+ )\[(\d\d/\w{3}/\d{4}:\d\d:\d\d:\d\d [+-]\d{4})\] (.*)$", re.S)
_PAIR = re.compile(r"(?:^|(?<=\s))([A-Za-z_][\w.-]*)=(\"(?:[^\"\\]|\\.)*\"|\S*)")

# Dates as git, mail headers and web servers write them.
_DATE_FORMS = ("%a %b %d %H:%M:%S %Y %z", "%a, %d %b %Y %H:%M:%S %z", "%d/%b/%Y:%H:%M:%S %z", "%a %b %d %H:%M:%S %Y",
               "%a, %d %b %Y %H:%M:%S GMT", "%Y/%m/%d %H:%M:%S")
_COMMIT = re.compile(r"^(?=commit [0-9a-f]{7,40}\b|From [0-9a-f]{7,40} \w{3} \w{3} )", re.M)
_NAME = re.compile(r"(?<![\w./-])[A-Za-z]\w*(?:[-_.]\w+)+")   # orders_daily, ledger-export, mart.sales
_READS = re.compile(r"(?:^|[./:])(?:get|list|read|query|search|test|watch|describe|head|lookup|jobcompleted|getqueryresults)\w*$", re.I)
_STAMP = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:[.,]\d+)?)?(?:Z|[+-]\d\d:?\d\d)?")
_YAML_KEY = re.compile(r"^( *)([\w./-]+|\"[^\"]+\"):(?:\s+(.*))?$")
_LEVEL = re.compile(r"\b(DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|CRITICAL|FATAL|ALERT|EMERGENCY)\b")
_LOW_LEVEL = re.compile(r"(?:^|[\[(\s])(debug|info|notice|warn(?:ing)?|error|critical|fatal)[\]):]")   # [error], error:
# Fields of a structured log line that hold the failure itself, often beside a bland message.
_WHY = ("error", "err", "exception", "errormessage", "errormsg", "exceptionmessage", "excinfo", "stacktrace", "stack", "traceback", "reason", "cause", "statusmessage")
_PLUMBING = {"insertid", "trace", "traceid", "spanid", "logname", "receivetimestamp", "type", "projectid", "location", "zone"}


@lru_cache(maxsize=65536)
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def split_stamp(line: str, near: float | None = None) -> tuple[float | None, str, str] | None:
    """(time, level letter, rest) when a line starts with a time in any common log format. Formats that
    leave out the year take the year that puts them closest to `near`, the time of the signal."""
    if m := _TS_LINE.match(line):
        return parse_ts(m.group(1).replace(", ", " ").replace(" UTC", "Z").replace("UTC", "Z")), "", m.group(2)
    if m := _SLASHED.match(line):
        return parse_ts(m.group(1)), "", m.group(2)
    if m := _ACCESS.match(line):
        return parse_ts(m.group(2)), "", m.group(1) + m.group(3)
    if m := _SYSLOG.match(line):
        month, day, clock, letter, rest = _MONTHS.index(m.group(1)) + 1, int(m.group(2)), m.group(3), "", m.group(4)
    elif m := _KLOG.match(line):
        month, day, clock, letter, rest = int(m.group(2)), int(m.group(3)), m.group(4), m.group(1), m.group(5)
    else:
        return None
    if near is None:
        return None, letter, rest
    year = datetime.fromtimestamp(near, timezone.utc).year
    options = [t for y in (year - 1, year, year + 1) if (t := parse_ts(f"{y}-{month:02d}-{day:02d}T{clock}Z"))]
    return (min(options, key=lambda t: abs(t - near)) if options else None), letter, rest


def _logfmt(line: str) -> dict | None:
    """`time=... level=error msg="..."` as fields, or None when the line is something else."""
    f = {k: (v[1:-1].replace('\\"', '"') if v[:1] == '"' and len(v) > 1 else v) for k, v in _PAIR.findall(line)}
    keys = {norm(k) for k in f}
    return f if len(f) > 1 and keys & {"msg", "message", "level", "severity", "lvl"} and keys & {"time", "ts", "timestamp", "at", "level"} else None


def _wide(obj: dict) -> list[dict] | None:
    """A table with one column per metric (time, memory_pct, rows, ...) as one reading per cell."""
    if not all(isinstance(v, (str, int, float)) or v is None for v in obj.values()):
        return None
    when = next((k for k in obj if norm(k) in _ALIASES["ts"] and parse_ts(obj[k]) is not None), None)
    if when is None:
        return None
    who = {k: v for k, v in obj.items() if norm(k) in _ALIASES["component"]}
    cells = {}
    for k, v in obj.items():
        if k == when or k in who or v in (None, "") or norm(k) in _ALIASES["ts"] + _ALIASES["end"]:
            continue
        try:
            cells[k] = float(v)
        except ValueError:
            return None                                    # it holds text, so it is some other kind of row
    if not cells or any(norm(k) in ("metric", "value", "line") for k in cells):
        return None
    return [{"timestamp": obj[when], **who, "metric": k, "value": v} for k, v in cells.items()]


def _series(obj: dict) -> list[dict] | None:
    """One time series with its points inside it, as Prometheus and Cloud Monitoring export them."""
    label = obj.get("metric")
    points = obj.get("values") if isinstance(obj.get("values"), list) else obj.get("points")
    if not isinstance(label, dict) or not isinstance(points, list):
        return None
    tags = {k: v for part in (label, label.get("labels"), (obj.get("resource") or {}).get("labels") if isinstance(obj.get("resource"), dict) else None)
            if isinstance(part, dict) for k, v in part.items() if isinstance(v, str)}
    name = tags.get("__name__") or str(tags.get("type", "value")).rsplit("/", 1)[-1]
    who = next((tags[k] for a in _ALIASES["component"] for k in tags if norm(k) == a), None)
    out = []
    for p in points:
        if isinstance(p, list) and len(p) == 2:
            t, v = p
        elif isinstance(p, dict):
            f = flatten(p)
            t = next((x for k, x in f.items() if norm(k.rsplit(".", 1)[-1]) in ("endtime", "timestamp", "ts", "time")), None)
            v = next((x for k, x in f.items() if k.lower().startswith("value")), None)
        else:
            continue
        out.append({"timestamp": t, "metric": name, "value": v, **({"component": who} if who else {})})
    return out or None


def parse_ts(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        v = float(v) / (1000 if v > 1e11 else 1)
        return v if 1e8 < v < 1e10 else None               # 1973 to 2286; anything else is not a time
    written = str(v).strip()
    s = written.replace(",", ".")
    if re.fullmatch(r"\d{10}(\.\d+)?|\d{13}", s):
        return parse_ts(float(s))
    s = re.sub(r"(\.\d{6})\d+", r"\1", s)
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        for form in _DATE_FORMS if 15 < len(written) < 40 else ():
            try:
                d = datetime.strptime(written, form)
                break
            except ValueError:
                continue
        else:
            return None
    if not 1973 < d.year < 2286:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def iso(ts: float | None) -> str:
    return "unknown time" if not ts or ts <= 0 else datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class Record:
    rid: str
    kind: str
    ts: float | None
    end: float | None
    component: str | None
    severity: str
    text: str
    fields: dict = field(hash=False)
    source: str = ""
    sha: str = ""
    injection: tuple[str, ...] = ()


def flatten(obj, prefix="") -> dict:
    out: dict = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(obj, list):
        if all(not isinstance(x, (dict, list)) for x in obj):
            out[prefix] = ", ".join(map(str, obj))
        else:
            for i, v in enumerate(obj):
                out.update(flatten(v, f"{prefix}.{i}"))
    elif obj is not None:
        out[prefix] = obj
    return out


def flatten_lists(obj: dict, prefix: str = "") -> list[tuple[str, list]]:
    """Lists of time series held inside nested objects, with their path."""
    out = []
    for k, v in obj.items():
        name = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out += flatten_lists(v, name)
        elif isinstance(v, list) and v and all(isinstance(x, dict) and _series(x) for x in v):
            out.append((name, v))
    return out


def read_text(path: Path) -> str | None:
    """The text of a file in the encodings exports really use, or None when it is not text."""
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", "replace")             # what PowerShell's > writes
    elif b"\0" in raw[:4096] or raw.startswith(b"%PDF"):
        return None
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _yaml_items(text: str) -> list[dict]:
    """The items of a YAML list of mappings, flattened. Empty when the text is anything else."""
    lines = [l.rstrip() for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#") and l.strip() != "---"]
    start = next((i for i, l in enumerate(lines) if re.match(r" *- +\S", l)), None)
    if start is None or start > 3 or any(not re.fullmatch(r"[\w-]+:(?: \S.*)?", l) for l in lines[:start]):
        return []
    depth = len(lines[start]) - len(lines[start].lstrip())
    items: list[dict] = []
    path: list[tuple[int, str]] = []
    for l in lines[start:]:
        indent = len(l) - len(l.lstrip())
        if indent < depth:                                 # the list has ended
            break
        if indent == depth and l.lstrip().startswith("- "):
            items.append({})
            path = []
            l = " " * indent + "  " + l.lstrip()[2:]
        m = _YAML_KEY.match(l)
        if not m or not items:
            if items and path:                             # a wrapped or block value, or a plain list
                key = ".".join(k for _, k in path)
                items[-1][key] = f"{items[-1].get(key, '')} {l.strip().removeprefix('- ')}".strip()
            continue
        path = [(i, k) for i, k in path if i < len(m.group(1))] + [(len(m.group(1)), m.group(2).strip('"'))]
        value = (m.group(3) or "").strip()
        if value and value not in ("|", ">", "|-", ">-"):
            items[-1][".".join(k for _, k in path)] = value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"" else value
    return items if items and all(len(i) > 1 for i in items) else []


def pick(fields: dict, role: str):
    """First non-empty value whose last path segment matches an alias of `role`."""
    by_leaf: dict[str, object] = {}
    for k, v in sorted(fields.items(), key=lambda kv: kv[0].count(".")):
        by_leaf.setdefault(norm(k.rsplit(".", 1)[-1]), v)
    for a in _ALIASES[role]:
        if by_leaf.get(a) not in (None, ""):
            return by_leaf[a]
    return None


def _classify(f: dict, hint: str) -> str:
    leaf = {norm(k.rsplit(".", 1)[-1]) for k in f}
    has = lambda *names: any(n in leaf for n in names)
    if has("metric", "metricname", "metrictype") and has("value", "metricvalue"):
        return "metric"
    if (has("from", "source", "upstream", "parent") and has("to", "target", "downstream", "child")) or (
            has("name", "id") and ("lineage" in hint or (has("product", "criticality", "tier", "owner", "team") and not leaf & (set(_ALIASES["ts"]) | {"status", "state"})))):
        return "lineage"
    if has("sha", "commit", "commitid", "diff", "patch", "revertof") or (has("author") and has("message", "title")):
        return "change"
    # A setting's old and new value, a new version beside the old one, or an entry that calls itself a change.
    said = " ".join(str(v) for k, v in f.items() if norm(k.rsplit(".", 1)[-1]) in ("kind", "type", "category", "event", "changekind"))
    if (has("fromvalue", "oldvalue", "previousvalue", "before") and has("tovalue", "newvalue", "after")) or has("previousversion", "deployedby", "deploymentid") or (
            _CHANGED.search(said) and not has("severity", "level", "loglevel")):
        return "change"
    acted, actor = has("eventname", "operationname", "operation", "action", "verb"), has(
        "useridentity", "username", "useremail", "user", "actor", "caller", "principal", "principalid", "initiatedby", "eventsource")
    if has("methodname", "principalemail", "changetype", "changeid", "changedby") or (acted and actor and not has("severity", "level", "message", "msg")):
        # An audited call that failed changed nothing, and nor did one that only read. Both are log lines.
        last = {norm(".".join(k.split(".")[-2:])): v for k, v in f.items()}
        failed = (str(last.get("statuscode") or "0") != "0" or str(f.get("severity", "")).upper() in ("ERROR", "CRITICAL")
                  or bool(last.get("errorcode")) or str(last.get("status", "")).lower() in ("failed", "failure", "denied"))
        method = next((str(v) for want in ("methodname", "eventname", "operationname", "operation", "action", "verb")
                       for k, v in f.items() if norm(k.rsplit(".", 1)[-1]) == want), "")
        return "log" if failed or _READS.search(method) else "change"
    if has("rootcause", "resolution", "postmortem"):
        return "past_incident"
    if has("columns", "schema") or any(".columns" in k or ".schema" in k for k in f):
        return "schema"
    if has("runid", "executiondate") or (has("state", "status") and has("rowsout", "rowswritten", "durations", "attempt")) or (
            has("state", "status", "conclusion") and has("jobid", "taskid", "dagid", "jobname", "workflow", "pipelinename", "runnumber") and not has("level", "severity")):
        return "run"
    if has("holiday", "maintenance", "windowstart", "expectedeffect", "eventtype") or "calendar" in hint:
        return "calendar"
    if has("region", "provider", "product") and has("status", "state", "impact") or "status_page" in hint:
        return "status"
    if has("ticket", "ticketid", "reporter", "assignee") or "ticket" in hint:
        return "ticket"
    if has("severity", "level", "textpayload", "insertid", "loglevel") or "log" in hint.split("/")[-1]:
        return "log"
    if has("message", "msg") and leaf & set(_ALIASES["ts"]):
        return "log"
    if "incident" in hint:
        return "past_incident"
    return "config" if re.search(r"config|setting|env|deploy|terraform|iam", hint) else "doc"


def _rows(path: Path, text: str):
    """Yield (line number, object). Strings are free text, dicts are structured."""
    for line, obj in _raw_rows(path, text):
        many = isinstance(obj, dict) and (_series(obj) or _wide(obj))
        for o in many or [obj]:
            yield line, o


def _raw_rows(path: Path, text: str):
    suffix = path.suffix.lower()
    if suffix in (".jsonl", ".ndjson") or suffix == ".json" or text.lstrip()[:1] in "{[":
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                lists = {k: v for k, v in data.items() if isinstance(v, list) and v and isinstance(v[0], dict)}
                if lists:                                  # {"entries": [...], ...}: one record per item
                    for k, items in lists.items():
                        for i, it in enumerate(items, 1):
                            yield f"{k}[{i}]", it
                    rest = {k: v for k, v in data.items() if k not in lists}
                    if rest:
                        yield 1, rest
                    return
                inner = [(k, i, it) for k, v in flatten_lists(data) for i, it in enumerate(v, 1)]
                if inner:                                  # {"data": {"result": [...]}}: the list sits deeper
                    for k, i, it in inner:
                        yield f"{k}[{i}]", it
                    return
                yield 1, data
                return
            for i, it in enumerate(data if isinstance(data, list) else [data], 1):
                yield i, it
            return
        except (json.JSONDecodeError, RecursionError):
            rows, parsed = [], False
            for i, line in enumerate(text.splitlines(), 1):
                if line.strip():
                    try:
                        rows.append((i, json.loads(line)))
                        parsed = parsed or isinstance(rows[-1][1], (dict, list))
                    except (json.JSONDecodeError, RecursionError):
                        rows.append((i, line))
            if parsed or suffix in (".json", ".jsonl", ".ndjson"):
                yield from rows
                return                                     # otherwise it only looked like JSON: "[2026-12-01 10:00] ERROR ..."
    if suffix in (".csv", ".tsv"):
        head = text.split("\n", 1)[0]                        # spreadsheets in many countries write ; between columns
        for i, row in enumerate(csv.DictReader(io.StringIO(text), delimiter="\t" if suffix == ".tsv" else max(",;\t|", key=head.count)), 2):
            yield i, {k: v for k, v in row.items() if k}
        return
    if suffix in (".yaml", ".yml") and (items := _yaml_items(text)):
        for i, it in enumerate(items, 1):
            yield f"item {i}", it
        return
    commits = [c for c in _COMMIT.split(text) if c.strip()]
    if len(commits) > 1 and _COMMIT.match(commits[-1]):      # `git log -p` or a patch series: one record per commit
        line = 1
        for c in commits:
            yield line, c.rstrip()
            line += c.count("\n")
        return
    lines = text.splitlines()
    fmt = [_logfmt(l) for l in lines if l.strip()]
    if fmt and sum(f is not None for f in fmt) >= len(fmt) / 2:
        for i, line in enumerate(lines, 1):
            if line.strip():
                yield i, _logfmt(line) or line
        return
    stamped = sum(1 for l in lines if split_stamp(l))
    if stamped >= 2 or (stamped and stamped >= len([l for l in lines if l.strip()]) / 2):
        start, buf = 1, []
        for i, line in enumerate(lines, 1):               # continuation lines stay with their entry
            if split_stamp(line) and buf:
                yield start, "\n".join(buf)
                start, buf = i, []
            buf.append(line)
        if any(b.strip() for b in buf):
            yield start, "\n".join(buf)
        return
    if text.strip():
        yield 1, text


def _signal(path: Path, text: str):
    """The signal is one thing, however the alerting tool wrapped it: never split it into records."""
    try:
        data = json.loads(text)
        if isinstance(data, (dict, list)) and data:
            return data if isinstance(data, dict) else {"alerts": data}
    except (json.JSONDecodeError, RecursionError):
        pass
    if path.suffix.lower() in (".csv", ".tsv", ".jsonl", ".ndjson", ".yaml", ".yml"):
        first = next((obj for _, obj in _rows(path, text)), None)
        if isinstance(first, dict):
            return first
    return text


class Case:
    """Everything known about one signal. Immutable once loaded."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        if not self.folder.is_dir():
            raise FileNotFoundError(f"no case folder at {folder}")
        self.masker = Masker()
        self._fields: dict[str, str] = {}
        self.records: list[Record] = []
        self.unreadable: list[str] = []
        self.signal: dict = {}
        files = sorted(p for p in self.folder.rglob("*") if p.is_file() and not p.name.startswith("."))
        sig = next((p for p in files if p.stem.lower() in ("signal", "alert")), None) or self._likely_signal(files)
        if sig is None:
            raise FileNotFoundError(f"{folder} needs a signal file (signal.json, or signal.txt with free text)")
        raw: list[tuple] = []
        for p in files:
            rel = self.masker.text(p.relative_to(self.folder).as_posix())
            try:
                text = read_text(p)
            except OSError:
                text = None
            if text is None:
                self.unreadable.append(rel)
                continue
            if p == sig:
                if not text.strip():
                    raise ValueError(f"{p.name} is empty. It should say what was noticed and when")
                raw.append((rel, 1, _signal(p, text), True))
                continue
            for line, obj in _rows(p, text):
                raw.append((rel, line, obj, False))
        if not any(r[3] for r in raw):
            raise ValueError(f"{sig.name} is not a text file")
        said = next(obj for *_, obj, is_signal in raw if is_signal)
        flat = flatten(said) if isinstance(said, dict) else {}
        found = _STAMP.search(str(said))
        self._near = parse_ts(pick(flat, "ts")) or (parse_ts(found.group(0)) if found else None)
        for n, (rel, line, obj, is_signal) in enumerate(raw, 1):
            self._add(n, rel, line, obj, is_signal)
        self._link_components()

    @staticmethod
    def _likely_signal(files: list[Path]) -> Path | None:
        """No file is called signal or alert: take the one whose name says it describes the problem."""
        for words in (r"signal|alert|alarm|page", r"incident|problem|issue|symptom|anomaly", r"ticket|scenario|description|readme"):
            fit = [p for p in files if re.search(rf"(?:^|[^a-z])(?:{words})(?:$|[^a-z])", p.stem.lower())
                   and not re.search(r"past|previous|history|resolved|log|rule|polic", p.stem.lower())]
            if fit:
                return min(fit, key=lambda p: (len(p.parts), p.stat().st_size))
        return None

    def _field(self, name: str) -> str:
        """A field name, masked. Names repeat on every row, so each is worked out once."""
        if name not in self._fields:
            self._fields[name] = self.masker.text(name)
        return self._fields[name]

    def _add(self, n: int, rel: str, line, obj, is_signal: bool) -> None:
        hint = rel.lower()
        if isinstance(obj, dict):
            f = {self._field(k): self.masker.value(k, v) for k, v in flatten(obj).items()}
            kind = _classify(f, hint)
            leaves = {k: norm(k.rsplit(".", 1)[-1]) for k in f}
            ts, end = parse_ts(pick(f, "ts")), parse_ts(pick(f, "end"))
            sev = str(pick(f, "severity") or "").upper()
            if not sev and str(f.get("type", "")).lower() in ("warning", "error", "normal"):      # Kubernetes events
                sev = str(f["type"]).upper().replace("NORMAL", "INFO")
            msg = pick(f, "message")
            text = str(msg) if kind == "log" and msg else "; ".join(f"{k}={v}" for k, v in f.items())
            if kind == "log" and msg:                      # keep structured context next to the message
                extra = [f"{k.rsplit('.', 1)[-1]}={v}" for k, v in f.items()
                         if k.startswith("jsonPayload.") and v is not msg]
                for k, v in f.items():                     # {"message": "Task failed", "error": "Permission denied"}
                    if leaves[k] in _WHY and not isinstance(v, bool) and str(v).lower() not in ("", "none", "null", "true", "false") and str(v) not in text:
                        text += f": {v}"
                known = {a for role in _ALIASES.values() for a in role} | _PLUMBING | set(_WHY)
                extra += [] if is_signal else [f"{k.rsplit('.', 1)[-1]}={v}" for k, v in f.items() if not k.startswith("jsonPayload.") and "." not in k and leaves[k] not in known]
                text += (" | " + "; ".join(extra)) if extra else ""
        else:
            s = self.masker.text(str(obj))
            m = split_stamp(s, self._near)
            f, end = {"text": s}, None
            ts = m[0] if m else None
            top = s.split("\n", 1)[0]
            lv = _LEVEL.search(top) or _LOW_LEVEL.search(top[:120]) or _LEVEL.search(s)
            sev = ({"I": "INFO", "W": "WARN", "E": "ERROR", "F": "FATAL"}.get(m[1]) if m else None) or (lv.group(1).upper().replace("WARNING", "WARN") if lv else "")
            code = Path(rel).suffix.lower() in (".diff", ".patch") or s.startswith("diff --git") or bool(_COMMIT.match(s))
            kind = "change" if code else "log" if m else (
                "config" if Path(rel).suffix.lower() in (".yaml", ".yml", ".toml", ".ini", ".tf", ".env", ".conf") else "doc")
            text = s
            if code and ts is None:
                d = re.search(r"^Date:\s*(.+?)\s*$", s, re.M)
                ts = parse_ts(d.group(1)) if d else None
        if sev == "WARNING":
            sev = "WARN"
        if is_signal:
            if ts is None:                                 # "slow since 2026-12-01 10:00", or a mail's Date line
                sent = re.search(r"^Date:\s*(.+?)\s*$", text, re.M)
                # "down since 09:00, reported 12:05": the later time is the signal, the earlier one is part of the story.
                ts = (parse_ts(sent.group(1)) if sent else None) or max((t for m in _STAMP.findall(text) if (t := parse_ts(m))), default=None)
            self.signal = {"text": text, "ts": ts, "fields": f, "source": f"{rel}:{line}", "metric": pick(f, "metric"),
                           "component": pick(f, "component"), "value": pick(f, "value"),
                           "message": str(pick(f, "message") or text)}
            kind = "doc"
        comp = pick(f, "component")
        if comp is None and kind == "log":
            who = _SPEAKER.search(text[:160])
            comp = who.group(1) if who else None
        self.records.append(Record(
            rid=f"R{n:05d}", kind=kind, ts=ts, end=end, component=str(comp) if comp not in (None, "") else None,
            severity=sev, text=text, fields=f, source=f"{rel}:{line}",
            sha=hashlib.sha256(text.encode()).hexdigest()[:16], injection=tuple(injection_reasons(text))))

    # -- topology ---------------------------------------------------------------

    def _link_components(self) -> None:
        self.nodes: dict[str, dict] = {}
        self.levels: dict[str, dict] = {}                  # service levels a component's entry states, under their own names
        self.edges: set[tuple[str, str]] = set()
        for r in self.records:
            if r.kind != "lineage":
                continue
            leaf = {norm(k.rsplit(".", 1)[-1]): v for k, v in r.fields.items()}
            a = next((leaf[k] for k in ("from", "source", "upstream", "parent") if k in leaf), None)
            b = next((leaf[k] for k in ("to", "target", "downstream", "child") if k in leaf), None)
            if a and b:
                self.edges.add((str(a), str(b)))
                self.nodes.setdefault(str(a), {}), self.nodes.setdefault(str(b), {})
            elif leaf.get("name") or leaf.get("id"):
                self.nodes[str(leaf.get("name") or leaf["id"])] = leaf
                own = {re.sub(r"(?<=[a-z])(?=[A-Z])|[-\s]", "_", k.rsplit(".", 1)[-1]).lower(): v for k, v in r.fields.items()}
                self.levels[str(leaf.get("name") or leaf["id"])] = {k: v for k, v in own.items() if re.search(r"(?:^|_)sl[ao]s?(?:_|$)", k)}
        names = dict.fromkeys(self.nodes)
        mapped = bool(names)
        if not mapped:                                     # no lineage supplied: learn names from the signal and telemetry
            if not self.signal["component"]:
                rest = [norm(f"{r.component or ''} {r.text}") for r in self.records if r.source != self.signal["source"]]
                said = dict.fromkeys(m for m in _NAME.findall(self.signal["message"]) if len(m) > 4 and parse_ts(m) is None)
                names.update(dict.fromkeys(m for m in said if any(norm(m) in t for t in rest)))
            known = [norm(n) for n in names]
            for r in self.records:
                if r.component and r.kind in ("log", "metric", "run", "change", "schema") and not any(k in norm(r.component) for k in known):
                    names.setdefault(r.component.rstrip("/").rsplit("/", 1)[-1])
        if self.signal["component"]:
            names.setdefault(str(self.signal["component"]))
        self._names = sorted(names, key=len, reverse=True)
        self._norm = {norm(n): n for n in self._names}
        self.records = [self._resolve(r) for r in self.records]
        self.by_rid = {r.rid: r for r in self.records}
        c = self.signal["component"]
        self.signal["component"] = self.resolve(str(c)) if c else self.resolve(self.signal["text"])
        if not mapped:                                     # a small export often never says who is speaking
            only = self.signal["component"] or (self._names[0] if len(self._names) == 1 else "unnamed-component")
            self.records = [Record(**{**r.__dict__, "component": only}) if r.component is None and r.kind in ("log", "run") else r for r in self.records]
            self.by_rid = {r.rid: r for r in self.records}
        if self.signal["ts"] is None:
            seen = [r.ts for r in self.records if r.ts and r.kind in ("log", "metric", "run")]
            self.signal["ts"], self.signal["ts_assumed"] = (max(seen) if seen else None), True
        self.up: dict[str, set] = {}
        self.down: dict[str, set] = {}
        for a, b in self.edges:
            a, b = self.resolve(a) or a, self.resolve(b) or b
            self.up.setdefault(b, set()).add(a)
            self.down.setdefault(a, set()).add(b)
        self.components = sorted(set(self._names) | {r.component for r in self.records if r.component})

    def resolve(self, s: str) -> str | None:
        """Map a resource path or a sentence onto a known component name."""
        if s in self._norm.values():
            return s
        if norm(s) in self._norm:
            return self._norm[norm(s)]
        low = s.lower()
        for n in self._names:                              # longest name first
            if len(n) > 3 and re.search(rf"(?<![\w-]){re.escape(n.lower())}(?![\w-])", low):
                return n
        ns = norm(s)
        return next((n for n in self._names if len(norm(n)) > 7 and norm(n) in ns), None)

    def _resolve(self, r: Record) -> Record:
        comp = self.resolve(r.component) if r.component else None
        if comp is None and r.kind not in ("lineage", "doc", "calendar", "past_incident"):
            comp = self.resolve(r.text) or r.component
        if comp == r.component:
            return r
        return Record(**{**r.__dict__, "component": comp})

    def reach(self, start: str | None, direction: str) -> dict[str, int]:
        """Components reachable from `start` with their hop count."""
        graph = self.up if direction == "up" else self.down
        seen, queue = {start: 0} if start else {}, [start] if start else []
        while queue:
            x = queue.pop(0)
            for y in sorted(graph.get(x, ())):
                if y not in seen:
                    seen[y] = seen[x] + 1
                    queue.append(y)
        return seen

    def path(self, a: str, b: str) -> list[str]:
        """Shortest dependency path from `a` down to `b`, empty when none exists."""
        prev, queue = {a: None}, [a]
        while queue:
            x = queue.pop(0)
            if x == b:
                out = [x]
                while prev[x] is not None:
                    x = prev[x]
                    out.append(x)
                return out[::-1]
            for y in sorted(self.down.get(x, ())):
                if y not in prev:
                    prev[y] = x
                    queue.append(y)
        return []
