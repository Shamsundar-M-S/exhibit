# Approval package INC-2106, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | mart.hub_throughput volume_total is 2341, below the alert threshold of 3776 |
| Time | 2026-11-11T07:02:00Z |
| Verdict | Real incident |
| Severity | SEV3 |
| Failure class | Infrastructure or configuration change |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Commit 13827e3499 ("Cost saving: right-size streaming workers") on scan-stream-loader caused the trouble at mart.hub_throughput. [E22](#e22) [E14](#e14)

Why this confidence:

- H1 scores 9.5. The next best rival scores -2.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- mart.hub_throughput volume_total fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E5](#e5)
- scan-stream-loader rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E8](#e8)
- scan-stream-loader began logging a new error at 2026-11-11T05:12:20Z: Worker harness 365 killed: java.lang.OutOfMemoryError: Java heap space. Container exit code 137 [E14](#e14)

Severity: build-eta-features is the most critical affected component (high). 7 components show an effect and 3 more depend on them. The first sign came 3 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Commit 13827e3499 ("Cost saving: right-size streaming workers") on scan-stream-loader at 2026-11-11T04:19:00Z. [E22](#e22)
2. scan-stream-loader starts to fail at 2026-11-11T05:12:20Z: Worker harness 365 killed: java.lang.OutOfMemoryError: Java heap space. Container exit code 137 [E14](#e14)
3. scan-stream-loader rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E8](#e8)
4. raw.scan_events rows_added fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E6](#e6)
5. build-shipment-facts rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E2](#e2)
6. core.shipment_facts rows_added fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E3](#e3)
7. mart.hub_throughput volume_total fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E5](#e5)

## Impact

- Directly affected, where trouble began: scan-stream-loader (first sign about 3 h 2 min before the alert).
- Affected through them: build-eta-features (first sign about 3 h 2 min before the alert), build-shipment-facts (first sign about 3 h 2 min before the alert), core.shipment_facts (first sign about 3 h 2 min before the alert), mart.eta_features (first sign about 3 h 2 min before the alert), mart.hub_throughput (first sign about 3 h 2 min before the alert), raw.scan_events (first sign about 3 h 2 min before the alert).
- Downstream, checked and still normal: build-hub-throughput, eta-serving-api, hub-ops-dashboard.
- Also misbehaving, link to this failure not shown: scan-events.
- build-eta-features rows_written fell to 2,107 in the hour from 2026-11-11T06:00:00Z, when about 5,661 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E23](#e23)
- build-shipment-facts rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E2](#e2)
- core.shipment_facts rows_added fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E3](#e3)
- mart.eta_features rows_added fell to 2,107 in the hour from 2026-11-11T06:00:00Z, when about 5,661 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E24](#e24)
- mart.hub_throughput volume_total fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E5](#e5)
- raw.scan_events rows_added fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E6](#e6)
- scan-stream-loader rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6). [E8](#e8)

## Recommendation (proposals only)

Where to look:

- Commit: `13827e3499` [E22](#e22)
- File: `terraform/dataflow.tf` [E22](#e22)

### 1. Restore the previous capacity setting

**PROPOSED - NOT APPLIED**

Revert commit 13827e3499 [E22] for scan-stream-loader. If the aim was cost, size it from observed peak use plus headroom. [E22](#e22) [E14](#e14)

- Before you start: The owner of scan-stream-loader agrees. No later change to it is on record.
- Impact: scan-stream-loader stops failing and drains its backlog. Expect a short surge downstream.
- Risk: Restarting a streaming worker pauses processing briefly and can replay in-flight records.
- Validate: Plan the change and confirm that only the intended fields move. Load test at the last seven-day peak.
- Roll back: Re-apply the current setting from version control.

### 2. Confirm the backlog drains cleanly

**PROPOSED - NOT APPLIED**

Watch the oldest waiting record and the duplicate rate on scan-stream-loader until both return to baseline. [E7](#e7)

- Before you start: The first action is done and its validation passed.
- Impact: Confirms that mart.hub_throughput has recovered, not only the worker.
- Risk: Input older than the retention period is lost, so check the backlog age before anything else.
- Validate: Backlog age falls steadily and hourly output matches input.
- Roll back: Not applicable: observation only.

Proposed change, for review only:

```diff
# PROPOSED - NOT APPLIED. The cited change turned around, for review.
--- a/terraform/dataflow.tf
+++ b/terraform/dataflow.tf
@@
-  machine_type = "n2-standard-2"
-  max_workers  = 4
+  machine_type = "n2-highmem-8"
+  max_workers  = 12
```

## Missing evidence

- **An abnormal metric at build-hub-throughput.** The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Commit 13827e3499 ("Cost saving: right-size streaming workers") on scan-stream-loader. | leading | 53 min before the first sign; scan-stream-loader is where trouble first appears; errors after it are typical of this kind of change (infrastructure or configuration change) |
| H2 | Commit f460d93c29 ("Fix typo in dashboard tile") on scan-ingest-api. | unlikely | nothing in it is a known cause of this kind of failure |
| H3 | Commit 4ef7a3f99c ("Fix typo in dashboard tile") on load-hub-manifest. | refuted | 91 min before the first sign; refuted: load-hub-manifest has no path to the failure; nothing in it is a known cause of this kind of failure |
| H4 | Commit 0eb704057e ("Raise log retention to 45 days") on customs-status-sync. | refuted | refuted: customs-status-sync has no path to the failure; nothing in it is a known cause of this kind of failure |
| H5 | Commit 8615915e53 ("Raise log retention to 45 days") on eta-serving-api. | refuted | refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H6 | Commit c0c54b0e7c ("Fix typo in dashboard tile") on build-shipment-facts. | refuted | refuted: trouble starts upstream of build-shipment-facts; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-11T03:29:00Z | Commit 4ef7a3f99c ("Fix typo in dashboard tile") on load-hub-manifest | [E21](#e21) |
| 2026-11-11T04:00:00Z | build-eta-features: rows_written leaves its normal range at some point in the hour that starts here | [E23](#e23) |
| 2026-11-11T04:00:00Z | build-shipment-facts: rows_written leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-11T04:00:00Z | core.shipment_facts: rows_added leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-11T04:00:00Z | mart.eta_features: rows_added leaves its normal range at some point in the hour that starts here | [E24](#e24) |
| 2026-11-11T04:00:00Z | mart.hub_throughput: volume_total leaves its normal range at some point in the hour that starts here | [E5](#e5) |
| 2026-11-11T04:00:00Z | raw.scan_events: rows_added leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-11-11T04:00:00Z | scan-events: oldest_unacked_seconds leaves its normal range at some point in the hour that starts here | [E7](#e7) |
| 2026-11-11T04:00:00Z | scan-stream-loader: rows_written leaves its normal range at some point in the hour that starts here | [E8](#e8) |
| 2026-11-11T04:19:00Z | Commit 13827e3499 ("Cost saving: right-size streaming workers") on scan-stream-loader | [E22](#e22) |
| 2026-11-11T05:12:20Z | scan-stream-loader logs a new error: Worker harness 365 killed: java.lang.OutOfMemoryError: Java heap space. Container exit code 137 (10 by the time of the signal) | [E14](#e14) |
| 2026-11-11T07:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 6 person.
- 11 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e22"></a>**E22** change, 2026-11-11T04:19:00Z, `changes/commits.json:6`

```text
sha=13827e3499; deployed_at=2026-11-11T04:19:00Z; service=scan-stream-loader; author.name=<PERSON#5>; author.email=<EMAIL#5>; message=Cost saving: right-size streaming workers; files=terraform/dataflow.tf; diff=--- a/terraform/dataflow.tf
+++ b/terraform/dataflow.tf
@@
-  machine_type = "n2-highmem-8"
-  max_workers  = 12
+  machine_type = "n2-standard-2"
+  max_workers  = 4
```

<a id="e14"></a>**E14** log, 2026-11-11T05:12:20Z, `telemetry/logs.jsonl:485`

```text
Worker harness 365 killed: java.lang.OutOfMemoryError: Java heap space. Container exit code 137
```

<a id="e5"></a>**E5** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
mart.hub_throughput volume_total fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e8"></a>**E8** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
scan-stream-loader rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e6"></a>**E6** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
raw.scan_events rows_added fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
build-shipment-facts rows_written fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
core.shipment_facts rows_added fell to 2,341 in the hour from 2026-11-11T06:00:00Z, when about 6,289 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e21"></a>**E21** change, 2026-11-11T03:29:00Z, `changes/commits.json:5`

```text
sha=4ef7a3f99c; deployed_at=2026-11-11T03:29:00Z; service=load-hub-manifest; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Fix typo in dashboard tile; files=load-hub-manifest/dashboards/tile.json; diff=--- a/load-hub-manifest/dashboards/tile.json
+++ b/load-hub-manifest/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e23"></a>**E23** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
build-eta-features rows_written fell to 2,107 in the hour from 2026-11-11T06:00:00Z, when about 5,661 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e24"></a>**E24** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
mart.eta_features rows_added fell to 2,107 in the hour from 2026-11-11T06:00:00Z, when about 5,661 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 16, normal is below 6)
```

<a id="e7"></a>**E7** shift, 2026-11-11T04:00:00Z, `telemetry/metrics.csv (175 points)`

```text
scan-events oldest_unacked_seconds rose to 4,879 in the hour from 2026-11-11T06:00:00Z, when about 14.03 was expected. It first left its normal range in the hour from 2026-11-11T04:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-11T07:02:00Z, `signal.json:1`

```text
mart.hub_throughput volume_total is 2341, below the alert threshold of 3776
```

<a id="e19"></a>**E19** change, 2026-11-10T10:21:00Z, `changes/commits.json:3`

```text
sha=f460d93c29; deployed_at=2026-11-10T10:21:00Z; service=scan-ingest-api; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Fix typo in dashboard tile; files=scan-ingest-api/dashboards/tile.json; diff=--- a/scan-ingest-api/dashboards/tile.json
+++ b/scan-ingest-api/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e18"></a>**E18** change, 2026-11-09T22:18:00Z, `changes/commits.json:2`

```text
sha=0eb704057e; deployed_at=2026-11-09T22:18:00Z; service=customs-status-sync; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Raise log retention to 45 days; files=customs-status-sync/deploy/logging.yaml; diff=--- a/customs-status-sync/deploy/logging.yaml
+++ b/customs-status-sync/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e17"></a>**E17** change, 2026-11-09T18:43:00Z, `changes/commits.json:1`

```text
sha=8615915e53; deployed_at=2026-11-09T18:43:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Raise log retention to 45 days; files=eta-serving-api/deploy/logging.yaml; diff=--- a/eta-serving-api/deploy/logging.yaml
+++ b/eta-serving-api/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e20"></a>**E20** change, 2026-11-10T11:20:00Z, `changes/commits.json:4`

```text
sha=c0c54b0e7c; deployed_at=2026-11-10T11:20:00Z; service=build-shipment-facts; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Fix typo in dashboard tile; files=build-shipment-facts/dashboards/tile.json; diff=--- a/build-shipment-facts/dashboards/tile.json
+++ b/build-shipment-facts/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 25, shown above: 16.
- Case fingerprint, same before and after the run: `24dbc05d2f39ad24`
- Package fingerprint: `ab19e7778ba63350`
