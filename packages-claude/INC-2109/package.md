# Approval package INC-2109, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | raw.scan_events rows_added is 3422, below the alert threshold of 5409 |
| Time | 2026-11-15T11:02:00Z |
| Verdict | False alarm |
| Severity | none |
| Confidence | high (0.93) |

## Explanation

The low row count is the expected effect of the national holiday on 2026-11-15, when hubs are closed. It is not a platform fault. [E2](#e2)

Why this confidence:

- The calendar entry names scan-ingest-api and all downstream volume, and the measured drop falls inside its predicted range.
- The onset matches the first hour of the holiday.
- Request count, published messages and loaded rows are equal in the latest hour, so there is no sign of loss between the API and the table.
- Limit: the alert rule definition was not found, so its history and holiday handling are unchecked.
- Limit: no direct confirmation from the hubs that they are closed.

Second opinion (causal-engine): agrees. Expected effect of an announced event.

## Why this verdict

- A public holiday with hubs closed was announced for 2026-11-15, with volume expected to be 60 to 75 percent lower. [E2](#e2)
- raw.scan_events received 3,422 rows when about 10,834 was expected, which is inside the announced holiday range. [E13](#e13) [E2](#e2)
- The manifest and customs feeds, which are not upstream of raw.scan_events, also fell from 2026-11-15T00:00:00Z. That fits a business-wide drop better than a scan pipeline fault. [E12](#e12) [E11](#e11)

Severity: No remediation of the platform is needed.

## Causal chain

1. Hubs are closed for a national holiday on 2026-11-15. [E2](#e2)
2. scan-ingest-api received fewer requests: 3,422 when about 10,834 was expected. [E15](#e15)
3. scan-events published the same reduced number of messages, 3,422. [E14](#e14)
4. scan-stream-loader wrote the same number of rows, 3,422, so no loss is visible in the pipeline. [E16](#e16)
5. The table's row count of 3422 fell below the alert threshold of 5409 and the alert fired. [E1](#e1)

## Recommendation

### 1. Propose closing the alert as expected holiday volume

Link the calendar entry in the alert record. No pipeline fix, rerun or backfill is suggested.

- Impact: Avoids unnecessary work on a healthy pipeline.
- Risk: Low. A small fault hidden by the holiday could be missed.
- Validate: Check that raw.scan_events rows_added returns to its usual same-hour range on 2026-11-16.
- Roll back: Reopen the alert if volume stays low after the holiday.

### 2. Consider making the volume alert holiday-aware

On calendar holidays, compare volume with a baseline reduced by the announced effect. Keep a lower floor instead of muting the alert.

- Impact: Fewer false alarms on announced holidays.
- Risk: A floor set too low could hide a real outage on a holiday.
- Validate: Replay the rule on 2026-11-15 data and confirm it stays quiet, then on a simulated near-zero feed and confirm it fires.
- Roll back: Restore the previous alert rule.

## Missing evidence

- **The alert rule definition and its change history; a config search for the threshold returned nothing.** It would show whether the rule changed recently and whether it can take the holiday calendar into account.
- **Volume after the holiday ends.** A return to normal on 2026-11-16 would confirm the explanation. Continued low volume would point to a separate fault.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Expected low volume because hubs are closed for a national holiday | leading | The announced date, affected components and size of drop all match the measurements. |
| H2 | scan-stream-loader is dropping or delaying rows | refuted | In the latest hour the loader wrote as many rows as the API received and the topic published. The shortfall already exists upstream of it. |
| H3 | A recent deployment to the scan path caused the drop | refuted | The scan-ingest-api commit only edits a README and was deployed after the drop began. The scan-stream-loader commit only changes log retention. |
| H4 | A fault in front of scan-ingest-api is blocking scans and is hidden by the holiday | unlikely | The drop needs no extra cause because it is within the holiday range, and the separate manifest and customs feeds fell at the same hour. Client-side evidence was not available to exclude it fully. |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-15T00:00:00Z | Announced event | [E2](#e2) |
| 2026-11-15T00:00:00Z | build-eta-features: rows_written leaves its normal range during this hour | [E3](#e3) |
| 2026-11-15T00:00:00Z | build-shipment-facts: rows_written leaves its normal range during this hour | [E4](#e4) |
| 2026-11-15T00:00:00Z | core.shipment_facts: rows_added leaves its normal range during this hour | [E5](#e5) |
| 2026-11-15T00:00:00Z | mart.eta_features: rows_added leaves its normal range during this hour | [E8](#e8) |
| 2026-11-15T00:00:00Z | mart.hub_throughput: volume_total leaves its normal range during this hour | [E10](#e10) |
| 2026-11-15T00:00:00Z | raw.scan_events: rows_added leaves its normal range during this hour | [E13](#e13) |
| 2026-11-15T00:00:00Z | scan-events: published_messages leaves its normal range during this hour | [E14](#e14) |
| 2026-11-15T00:00:00Z | scan-ingest-api: request_count leaves its normal range during this hour | [E15](#e15) |
| 2026-11-15T00:00:00Z | scan-stream-loader: rows_written leaves its normal range during this hour | [E16](#e16) |
| 2026-11-15T03:43:00Z | Commit 75046b2704 ("Update runbook link in header comment") on build-hub-throughput | [E26](#e26) |
| 2026-11-15T07:50:00Z | Commit 8b02ef3a79 ("Update runbook link in header comment") on scan-ingest-api | [E27](#e27) |
| 2026-11-15T08:20:00Z | Commit f01ed31017 ("Add cost-centre label") on build-hub-throughput | [E28](#e28) |
| 2026-11-15T11:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 6 person.
- 9 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e2"></a>**E2** calendar, 2026-11-15T00:00:00Z, `context/calendar.json:2`

```text
event_type=public_holiday; name=National holiday, hubs closed; start=2026-11-15; end=2026-11-15; expected_effect=scan-ingest-api and all downstream volume 60 to 75 percent lower than a normal day
```

<a id="e13"></a>**E13** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
raw.scan_events rows_added fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e12"></a>**E12** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
raw.hub_manifest rows_added fell to 162 in the hour from 2026-11-15T07:00:00Z, when about 509 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e11"></a>**E11** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
raw.customs_status rows_added fell to 327 in the hour from 2026-11-15T05:00:00Z, when about 1,025 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e15"></a>**E15** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
scan-ingest-api request_count fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e14"></a>**E14** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
scan-events published_messages fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e16"></a>**E16** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
scan-stream-loader rows_written fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-15T11:02:00Z, `signal.json:1`

```text
raw.scan_events rows_added is 3422, below the alert threshold of 5409
```

<a id="e3"></a>**E3** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
build-eta-features rows_written fell to 3,079 in the hour from 2026-11-15T10:00:00Z, when about 9,750 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e4"></a>**E4** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
build-shipment-facts rows_written fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e5"></a>**E5** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
core.shipment_facts rows_added fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e8"></a>**E8** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
mart.eta_features rows_added fell to 3,079 in the hour from 2026-11-15T10:00:00Z, when about 9,750 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e10"></a>**E10** shift, 2026-11-15T00:00:00Z, `telemetry/metrics.csv (179 points)`

```text
mart.hub_throughput volume_total fell to 3,422 in the hour from 2026-11-15T10:00:00Z, when about 10,834 was expected. It first left its normal range in the hour from 2026-11-15T00:00:00Z (deviation score 17, normal is below 6)
```

<a id="e26"></a>**E26** change, 2026-11-15T03:43:00Z, `changes/commits.json:4`

```text
sha=75046b2704; deployed_at=2026-11-15T03:43:00Z; service=build-hub-throughput; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Update runbook link in header comment; files=build-hub-throughput/README.md; diff=--- a/build-hub-throughput/README.md
+++ b/build-hub-throughput/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e27"></a>**E27** change, 2026-11-15T07:50:00Z, `changes/commits.json:5`

```text
sha=8b02ef3a79; deployed_at=2026-11-15T07:50:00Z; service=scan-ingest-api; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Update runbook link in header comment; files=scan-ingest-api/README.md; diff=--- a/scan-ingest-api/README.md
+++ b/scan-ingest-api/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e28"></a>**E28** change, 2026-11-15T08:20:00Z, `changes/commits.json:6`

```text
sha=f01ed31017; deployed_at=2026-11-15T08:20:00Z; service=build-hub-throughput; author.name=<PERSON#5>; author.email=<EMAIL#5>; message=Add cost-centre label; files=build-hub-throughput/deploy/labels.yaml; diff=--- a/build-hub-throughput/deploy/labels.yaml
+++ b/build-hub-throughput/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e25"></a>**E25** change, 2026-11-13T22:35:00Z, `changes/commits.json:3`

```text
sha=36f20e0e91; deployed_at=2026-11-13T22:35:00Z; service=scan-stream-loader; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Raise log retention to 45 days; files=scan-stream-loader/deploy/logging.yaml; diff=--- a/scan-stream-loader/deploy/logging.yaml
+++ b/scan-stream-loader/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

## Provenance

- Reasoner: claude-code, model claude-opus-5-6
- Tool calls: 22, of which 8 by the second opinion. Evidence retrieved: 29, shown above: 17.
- Case fingerprint, same before and after the run: `109f55c6ba1ebb98`
- Package fingerprint: `89b1d06af5cb271e`
