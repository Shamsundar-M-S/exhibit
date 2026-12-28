# Approval package INC-2109, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | raw.scan_events rows_added is 3422, below the alert threshold of 5409 |
| Time | 2026-11-15T11:02:00Z |
| Verdict | False alarm |
| Severity | none |
| Confidence | high (0.90) |

## Explanation

Expected effect of an announced event. [E16](#e16) [E8](#e8) [E1](#e1) [E10](#e10)

Why this confidence:

- The signal has a benign explanation supported by evidence.
- No competing sign of failure was found in scope.

## Why this verdict

- An announced event covers raw.scan_events at the time of the signal. [E16](#e16)
- raw.scan_events rows_added fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6). [E8](#e8)
- No new error appears outside the components the notice names. [E16](#e16) [E1](#e1)
- scan-ingest-api request_count fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6). The fall starts at the source, not at a broken step. [E10](#e10)

Severity: No remediation of the platform is needed.

## Recommendation

### 1. Annotate the alert and leave the platform alone

**PROPOSED - NOT APPLIED**

Link the notice to the alert on raw.scan_events. Teach the monitor to read the same calendar, so that it compares like with like.

- Impact: Fewer false pages. No data or service is touched.
- Risk: A muted alert can hide a real fault that starts in the same window. Keep an error-rate alert active.
- Validate: Replay the last two weeks of the metric against the new rule and count the alerts.
- Roll back: Restore the previous alert rule from version control.

## Missing evidence

- Nothing that would change the conclusion.

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-15T00:00:00Z | Announced event | [E16](#e16) |
| 2026-11-15T00:00:00Z | build-eta-features: rows_written leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-15T00:00:00Z | build-shipment-facts: rows_written leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-15T00:00:00Z | core.shipment_facts: rows_added leaves its normal range at some point in the hour that starts here | [E4](#e4) |
| 2026-11-15T00:00:00Z | mart.eta_features: rows_added leaves its normal range at some point in the hour that starts here | [E5](#e5) |
| 2026-11-15T00:00:00Z | mart.hub_throughput: volume_total leaves its normal range at some point in the hour that starts here | [E7](#e7) |
| 2026-11-15T00:00:00Z | raw.scan_events: rows_added leaves its normal range at some point in the hour that starts here | [E8](#e8) |
| 2026-11-15T00:00:00Z | scan-events: published_messages leaves its normal range at some point in the hour that starts here | [E9](#e9) |
| 2026-11-15T00:00:00Z | scan-ingest-api: request_count leaves its normal range at some point in the hour that starts here | [E10](#e10) |
| 2026-11-15T00:00:00Z | scan-stream-loader: rows_written leaves its normal range at some point in the hour that starts here | [E11](#e11) |
| 2026-11-15T11:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 6 person.
- 5 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e16"></a>**E16** calendar, 2026-11-15T00:00:00Z, `context/calendar.json:2`

```text
event_type=public_holiday; name=National holiday, hubs closed; start=2026-11-15; end=2026-11-15; expected_effect=scan-ingest-api and all downstream volume 60 to 75 percent lower than a normal day
```

<a id="e8"></a>**E8** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
raw.scan_events rows_added fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-15T11:02:00Z, `signal.json:1`

```text
raw.scan_events rows_added is 3422, below the alert threshold of 5409
```

<a id="e10"></a>**E10** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
scan-ingest-api request_count fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
build-eta-features rows_written fell to 3,079 in the hour from 2026-11-15T10:00:00Z, when about 9,750 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
build-shipment-facts rows_written fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e4"></a>**E4** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
core.shipment_facts rows_added fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e5"></a>**E5** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
mart.eta_features rows_added fell to 3,079 in the hour from 2026-11-15T10:00:00Z, when about 9,750 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e7"></a>**E7** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
mart.hub_throughput volume_total fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e9"></a>**E9** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
scan-events published_messages fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e11"></a>**E11** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
scan-stream-loader rows_written fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 8. Evidence retrieved: 16, shown above: 11.
- Case fingerprint, same before and after the run: `109f55c6ba1ebb98`
- Package fingerprint: `17df5ef8ed0bdbaf`
