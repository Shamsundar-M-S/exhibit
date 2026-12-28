"""Small, explainable statistics: a seasonal baseline and an onset finder.

Data platforms breathe with the day. A value is compared with the same hour on
earlier days, using the median and the median absolute deviation so that one
odd day does not distort the baseline.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

HOUR = 3600.0
Z_ODD = 6.0          # a point this far out is abnormal
MIN_CHANGE = 0.20    # and it must also differ by at least this share of the expected value
Z_EXTREME = 8.0          # a single point this far out is enough on its own


@dataclass(frozen=True)
class Reading:
    ts: float
    value: float
    expected: float
    z: float


@dataclass(frozen=True)
class Shift:
    """One series that left its normal band, or did not."""
    abnormal: bool
    onset: float | None
    peak: Reading | None
    at_signal: Reading | None
    history: int
    step: float


def score(series: list[tuple[float, float]], since: float) -> tuple[list[Reading], float]:
    """Score every point at or after `since` against what came before `since`."""
    series = sorted(series)
    past = [p for p in series if p[0] < since]
    now = [p for p in series if p[0] >= since]
    gaps = [b[0] - a[0] for a, b in zip(series, series[1:]) if b[0] > a[0]]
    step = median(gaps) if gaps else HOUR
    if len(past) < 6 or not now:
        return [], step
    values = [v for _, v in past]
    by_hour: dict[float, list[float]] = {}
    slot = lambda t: round((t % (24 * HOUR)) / step)
    for t, v in past:
        by_hour.setdefault(slot(t), []).append(v)
    seasonal = median(len(x) for x in by_hour.values()) >= 4
    by_week: dict[tuple, list[float]] = {}                 # with three weeks of history, Sunday is compared with Sundays
    week = lambda t: (int(t // (24 * HOUR)) % 7, slot(t))
    for t, v in past:
        by_week.setdefault(week(t), []).append(v)
    expect = lambda t: (median(by_week[week(t)]) if len(by_week.get(week(t), ())) >= 3 else
                        median(by_hour[slot(t)]) if seasonal and slot(t) in by_hour else median(values))
    # Seven same-hour samples say little about spread, so pool the misses over the whole history.
    pooled = 1.4826 * median(abs(v - expect(t)) for t, v in past)
    out = []
    for ts, v in now:
        mid = expect(ts)
        scale = max(pooled, 0.04 * abs(mid), 1e-9)
        if pooled == 0 and mid == 0:                       # was always exactly zero
            scale = max(abs(v) / (Z_EXTREME * 2), 1e-9)
        out.append(Reading(ts, v, mid, abs(v - mid) / scale))
    return out, step


def shift(series: list[tuple[float, float]], signal_ts: float, lookback: float = 48 * HOUR) -> Shift:
    """Find the abnormal stretch that is still running near the signal."""
    upto = [p for p in series if p[0] <= signal_ts]
    readings, step = score(upto, signal_ts - lookback)
    if not readings:
        return Shift(False, None, None, None, len(upto), step)
    last = readings[-1]
    is_odd = lambda r: r.z >= Z_ODD and abs(r.value - r.expected) >= MIN_CHANGE * abs(r.expected)
    odd = [is_odd(r) for r in readings]
    end = next((i for i in range(len(odd) - 1, max(-1, len(odd) - 7), -1) if odd[i]), None)
    if end is None:
        return Shift(False, None, None, last, len(upto), step)
    start = end
    while start > 0 and (odd[start - 1] or (start > 1 and odd[start - 2])):
        start -= 1
    run = readings[start:end + 1]
    peak = max(run, key=lambda r: r.z)
    hits = sum(is_odd(r) for r in run)
    ok = hits >= 2 or peak.z >= Z_EXTREME
    return Shift(ok, run[0].ts if ok else None, peak if ok else None, last, len(upto), step)
