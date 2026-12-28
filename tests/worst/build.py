"""Helpers that write a worst-case incident to disk: seven days of metrics, routine logs, errors and changes."""
import json, random, shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
D0 = datetime(2026, 12, 9, tzinfo=timezone.utc)
def at(h, m=0, s=0, day=0): return D0 + timedelta(days=day, hours=h, minutes=m, seconds=s)
def z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def jl(rows): return "".join(json.dumps(r) + "\n" for r in rows)
def hourly(comp, metric, normal, bad=None, start=(9, 0), days=7, end=(12, 0), seed=1, noise=.03):
    """Hourly rows; `bad` is a function of hours since start, or None for a healthy series."""
    r, t, out = random.Random(f"{comp}{metric}{seed}"), at(0, day=-days), []
    while t <= at(*end):
        v = normal * (1 + .25 * (8 <= t.hour <= 20)) * r.uniform(1 - noise, 1 + noise)
        if bad and t >= at(*start): v = bad((t - at(*start)).total_seconds() / 3600, v)
        out.append({"timestamp": z(t), "component": comp, "metric": metric, "value": round(v, 3)}); t += timedelta(hours=1)
    return out
def csv(rows, sep=","):
    k = list(rows[0]); return "\n".join([sep.join(k)] + [sep.join(str(r[x]) for x in k) for r in rows]) + "\n"
def commit(sha, t, comp, msg, diff, file, who="Dev One"):
    return {"sha": sha, "timestamp": z(t), "service": comp, "author": {"name": who, "email": "dev@example.com"}, "message": msg, "files": [file], "diff": f"--- a/{file}\n+++ b/{file}\n@@\n{diff}"}
def deps(*pairs): return "from,to\n" + "".join(f"{a},{b}\n" for a, b in pairs)
def info(comp, text, every=20, days=2, end=(12, 0), **kw):
    t, out = at(0, day=-days), []
    while t <= at(*end): out.append({"timestamp": z(t), "severity": "INFO", "service": comp, "message": text, **kw}); t += timedelta(minutes=every)
    return out
def errs(comp, text, start, n, gap=4, sev="ERROR"): return [{"timestamp": z(at(*start) + timedelta(minutes=i * gap)), "severity": sev, "service": comp, "message": text.replace("%i", str(1000 + 37 * i))} for i in range(n)]
def sig(comp, metric, value, msg, t=(12, 5)): return json.dumps({"component": comp, "metric": metric, "value": value, "timestamp": z(at(*t)), "message": msg})
def write(root, cases):
    shutil.rmtree(root, ignore_errors=True)
    for n, (files, _) in cases.items():
        for f, b in files.items():
            p = Path(root) / n / f; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b if isinstance(b, bytes) else (b if isinstance(b, str) else json.dumps(b, indent=1)).encode())
