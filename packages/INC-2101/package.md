# Approval package INC-2101, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | eta-serving-api feature_age_minutes is 195.4, above the alert threshold of 76.59 |
| Time | 2026-11-23T15:02:00Z |
| Verdict | Real incident |
| Severity | SEV2 |
| Failure class | Schema or data-contract change |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Commit d6089065c3 ("Align event naming: rename field scan_ts to scanned_at") on scan-ingest-api caused the trouble at eta-serving-api. [E28](#e28) [E19](#e19) [E16](#e16) [E29](#e29)

Why this confidence:

- H1 scores 8.5. The next best rival scores -1.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- eta-serving-api feature_age_minutes rose to 195 in the hour from 2026-11-23T14:00:00Z, when about 14.76 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E6](#e6)
- build-shipment-facts rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 11,937 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6). [E3](#e3)
- build-shipment-facts began logging a new error at 2026-11-23T12:20:27Z: run failed: Query error: Unrecognized name: scan_ts; Did you mean scanned_at? at [14:9] [E19](#e19)

Severity: eta-serving-api is the most critical affected component (critical). 7 components show an effect and 1 more depend on them. No user-facing request failures were observed. The first sign came 3 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Commit d6089065c3 ("Align event naming: rename field scan_ts to scanned_at") on scan-ingest-api at 2026-11-23T11:30:00Z. [E28](#e28)
2. build-shipment-facts starts to fail at 2026-11-23T12:21:50Z: Query error: Unrecognized name: scan_ts; Did you mean scanned_at? at [14:9] [E16](#e16)
3. build-shipment-facts rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 11,937 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6). [E3](#e3)
4. core.shipment_facts freshness_minutes rose to 193 in the hour from 2026-11-23T14:00:00Z, when about 11.21 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E4](#e4)
5. build-eta-features rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 10,744 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
6. mart.eta_features freshness_minutes rose to 192 in the hour from 2026-11-23T14:00:00Z, when about 10.46 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E7](#e7)
7. eta-serving-api feature_age_minutes rose to 195 in the hour from 2026-11-23T14:00:00Z, when about 14.76 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E6](#e6)

## Impact

- Directly affected, where trouble began: build-shipment-facts (first sign about 3 h 2 min before the alert).
- Affected through them: build-eta-features (first sign about 3 h 2 min before the alert), core.shipment_facts (first sign about 3 h 2 min before the alert), eta-serving-api (first sign about 3 h 2 min before the alert), hub-ops-dashboard (first sign about 3 h 2 min before the alert), mart.eta_features (first sign about 3 h 2 min before the alert), mart.hub_throughput (first sign about 3 h 2 min before the alert).
- Downstream, checked and still normal: build-hub-throughput.
- build-eta-features rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 10,744 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
- build-shipment-facts rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 11,937 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6). [E3](#e3)
- core.shipment_facts freshness_minutes rose to 193 in the hour from 2026-11-23T14:00:00Z, when about 11.21 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E4](#e4)
- eta-serving-api feature_age_minutes rose to 195 in the hour from 2026-11-23T14:00:00Z, when about 14.76 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E6](#e6)
- hub-ops-dashboard data_age_minutes rose to 199 in the hour from 2026-11-23T14:00:00Z, when about 17.35 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E30](#e30)
- mart.eta_features freshness_minutes rose to 192 in the hour from 2026-11-23T14:00:00Z, when about 10.46 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E7](#e7)
- mart.hub_throughput freshness_minutes rose to 195 in the hour from 2026-11-23T14:00:00Z, when about 11.9 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6). [E31](#e31)

## Recommendation (proposals only)

Where to look:

- Commit: `d6089065c3` [E28](#e28)
- File: `schemas/event_v3.json` [E28](#e28)
- The error points at: `line 14, column 9 of the query run by build-shipment-facts` [E19](#e19)

### 1. Restore the agreed contract at the producer

**PROPOSED - NOT APPLIED**

Revert commit d6089065c3 [E28] on scan-ingest-api, or publish the old and new field side by side until every reader has moved. [E28](#e28) [E19](#e19)

- Before you start: The owner of scan-ingest-api agrees. No later change to it is on record.
- Impact: Readers of scan-ingest-api recover on their next run. No reader has to change.
- Risk: Records written since the change carry the new shape. A plain revert leaves a mixed period in the raw table.
- Validate: In a non-production project, replay one hour of input and run the failing reader against it. Confirm the column resolves and its null rate is back to baseline.
- Roll back: Re-apply the change. It is a single versioned commit or schema revision.

### 2. Backfill the affected window

**PROPOSED - NOT APPLIED**

After the contract is restored, reprocess everything that reads from scan-ingest-api, from the first abnormal hour. [E2](#e2) [E3](#e3) [E5](#e5)

- Before you start: The first action is done and its validation passed.
- Impact: Closes the gap that eta-serving-api is showing.
- Risk: A backfill competes with live runs for capacity and can create duplicates if a load is not idempotent.
- Validate: Row counts per hour match the source for the whole window, with no duplicate keys.
- Roll back: Restore the affected partitions from a snapshot or time travel.

Proposed change, for review only:

```diff
# PROPOSED - NOT APPLIED. The cited change turned around, for review.
--- a/schemas/event_v3.json
+++ b/schemas/event_v3.json
@@
-    "scanned_at": {"type": "timestamp"},
+    "scan_ts": {"type": "timestamp"},
```

## Missing evidence

- Nothing that would change the conclusion.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Commit d6089065c3 ("Align event naming: rename field scan_ts to scanned_at") on scan-ingest-api. | leading | 50 min before the first sign; the failure is a schema or data-contract change error; the failure mentions 'scanned_at', which this change touched |
| H2 | Commit ef56e64dc3 ("Update runbook link in header comment") on scan-ingest-api. | unlikely | nothing in it is a known cause of this kind of failure |
| H3 | Commit 211670eae6 ("Add owner to on-call rota file") on scan-ingest-api. | unlikely | nothing in it is a known cause of this kind of failure |
| H4 | Commit 39c200661f ("Add owner to on-call rota file") on scan-stream-loader. | unlikely | nothing in it is a known cause of this kind of failure |
| H5 | Commit 2e8d28a790 ("Raise log retention to 45 days") on build-hub-throughput. | refuted | 135 min before the first sign; refuted: trouble starts upstream of build-hub-throughput; nothing in it is a known cause of this kind of failure |
| H6 | Commit 68a29a0d34 ("Fix typo in dashboard tile") on eta-serving-api. | refuted | refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H7 | Commit f53e9421ce ("Add owner to on-call rota file") on load-hub-manifest. | refuted | refuted: load-hub-manifest has no path to the failure; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-23T06:04:00Z | Commit 68a29a0d34 ("Fix typo in dashboard tile") on eta-serving-api | [E25](#e25) |
| 2026-11-23T06:58:00Z | Commit ef56e64dc3 ("Update runbook link in header comment") on scan-ingest-api | [E26](#e26) |
| 2026-11-23T10:45:00Z | Commit 2e8d28a790 ("Raise log retention to 45 days") on build-hub-throughput | [E27](#e27) |
| 2026-11-23T11:30:00Z | Commit d6089065c3 ("Align event naming: rename field scan_ts to scanned_at") on scan-ingest-api | [E28](#e28) |
| 2026-11-23T11:33:00Z | Schema revision on raw.scan_events | [E29](#e29) |
| 2026-11-23T12:00:00Z | build-eta-features: rows_written leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-23T12:00:00Z | build-shipment-facts: rows_written leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-23T12:00:00Z | core.shipment_facts: freshness_minutes leaves its normal range at some point in the hour that starts here | [E4](#e4) |
| 2026-11-23T12:00:00Z | eta-serving-api: feature_age_minutes leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-11-23T12:00:00Z | hub-ops-dashboard: data_age_minutes leaves its normal range at some point in the hour that starts here | [E30](#e30) |
| 2026-11-23T12:00:00Z | mart.eta_features: freshness_minutes leaves its normal range at some point in the hour that starts here | [E7](#e7) |
| 2026-11-23T12:00:00Z | mart.hub_throughput: freshness_minutes leaves its normal range at some point in the hour that starts here | [E31](#e31) |
| 2026-11-23T12:20:27Z | build-shipment-facts logs a new error: run failed: Query error: Unrecognized name: scan_ts; Did you mean scanned_at? at [14:9] (3 by the time of the signal) | [E19](#e19) |
| 2026-11-23T12:21:50Z | build-shipment-facts logs a new error: Query error: Unrecognized name: scan_ts; Did you mean scanned_at? at [14:9] (9 by the time of the signal) | [E16](#e16) |
| 2026-11-23T15:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 8 email, 7 person.
- 11 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e28"></a>**E28** change, 2026-11-23T11:30:00Z, `changes/commits.json:7`

```text
sha=d6089065c3; deployed_at=2026-11-23T11:30:00Z; service=scan-ingest-api; author.name=<PERSON#5>; author.email=<EMAIL#5>; message=Align event naming: rename field scan_ts to scanned_at; files=schemas/event_v3.json; diff=--- a/schemas/event_v3.json
+++ b/schemas/event_v3.json
@@
-    "scan_ts": {"type": "timestamp"},
+    "scanned_at": {"type": "timestamp"},
```

<a id="e19"></a>**E19** run, 2026-11-23T12:20:27Z, `telemetry/runs.jsonl:303`

```text
run_id=run-0cd9e2f6; pipeline=build-shipment-facts; start=2026-11-23T12:20:27Z; end=2026-11-23T12:22:41Z; state=failed; rows_written=0; attempt=3; error=Query error: Unrecognized name: scan_ts; Did you mean scanned_at? at [14:9]
```

<a id="e16"></a>**E16** log, 2026-11-23T12:21:50Z, `telemetry/logs.jsonl:553`

```text
Query error: Unrecognized name: scan_ts; Did you mean scanned_at? at [14:9]
```

<a id="e29"></a>**E29** schema, 2026-11-23T11:33:00Z, `changes/schema_history.json:3`

```text
table=raw.scan_events; timestamp=2026-11-23T11:33:00Z; version=4; columns=tracking_id STRING, scanned_at TIMESTAMP, hub_code STRING, payload JSON
```

<a id="e6"></a>**E6** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
eta-serving-api feature_age_minutes rose to 195 in the hour from 2026-11-23T14:00:00Z, when about 14.76 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
build-shipment-facts rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 11,937 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6)
```

<a id="e4"></a>**E4** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
core.shipment_facts freshness_minutes rose to 193 in the hour from 2026-11-23T14:00:00Z, when about 11.21 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
build-eta-features rows_written fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 10,744 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6)
```

<a id="e7"></a>**E7** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
mart.eta_features freshness_minutes rose to 192 in the hour from 2026-11-23T14:00:00Z, when about 10.46 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e25"></a>**E25** change, 2026-11-23T06:04:00Z, `changes/commits.json:4`

```text
sha=68a29a0d34; deployed_at=2026-11-23T06:04:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Fix typo in dashboard tile; files=eta-serving-api/dashboards/tile.json; diff=--- a/eta-serving-api/dashboards/tile.json
+++ b/eta-serving-api/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e26"></a>**E26** change, 2026-11-23T06:58:00Z, `changes/commits.json:5`

```text
sha=ef56e64dc3; deployed_at=2026-11-23T06:58:00Z; service=scan-ingest-api; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Update runbook link in header comment; files=scan-ingest-api/README.md; diff=--- a/scan-ingest-api/README.md
+++ b/scan-ingest-api/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e27"></a>**E27** change, 2026-11-23T10:45:00Z, `changes/commits.json:6`

```text
sha=2e8d28a790; deployed_at=2026-11-23T10:45:00Z; service=build-hub-throughput; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Raise log retention to 45 days; files=build-hub-throughput/deploy/logging.yaml; diff=--- a/build-hub-throughput/deploy/logging.yaml
+++ b/build-hub-throughput/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e30"></a>**E30** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
hub-ops-dashboard data_age_minutes rose to 199 in the hour from 2026-11-23T14:00:00Z, when about 17.35 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e31"></a>**E31** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
mart.hub_throughput freshness_minutes rose to 195 in the hour from 2026-11-23T14:00:00Z, when about 11.9 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-23T15:02:00Z, `signal.json:1`

```text
eta-serving-api feature_age_minutes is 195.4, above the alert threshold of 76.59
```

<a id="e22"></a>**E22** change, 2026-11-21T02:17:00Z, `changes/commits.json:1`

```text
sha=211670eae6; deployed_at=2026-11-21T02:17:00Z; service=scan-ingest-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Add owner to on-call rota file; files=scan-ingest-api/OWNERS; diff=--- a/scan-ingest-api/OWNERS
+++ b/scan-ingest-api/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e23"></a>**E23** change, 2026-11-22T07:43:00Z, `changes/commits.json:2`

```text
sha=39c200661f; deployed_at=2026-11-22T07:43:00Z; service=scan-stream-loader; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Add owner to on-call rota file; files=scan-stream-loader/OWNERS; diff=--- a/scan-stream-loader/OWNERS
+++ b/scan-stream-loader/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e24"></a>**E24** change, 2026-11-22T22:27:00Z, `changes/commits.json:3`

```text
sha=f53e9421ce; deployed_at=2026-11-22T22:27:00Z; service=load-hub-manifest; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Add owner to on-call rota file; files=load-hub-manifest/OWNERS; diff=--- a/load-hub-manifest/OWNERS
+++ b/load-hub-manifest/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e5"></a>**E5** shift, 2026-11-23T12:00:00Z, `telemetry/metrics.csv (183 points)`

```text
core.shipment_facts rows_added fell to 0 in the hour from 2026-11-23T12:00:00Z, when about 11,937 was expected. It first left its normal range in the hour from 2026-11-23T12:00:00Z (deviation score 25, normal is below 6)
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 33, shown above: 19.
- Case fingerprint, same before and after the run: `f4546ac8b4837cda`
- Package fingerprint: `4f19667fa8546398`
