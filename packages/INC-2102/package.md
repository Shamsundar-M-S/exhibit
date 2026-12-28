# Approval package INC-2102, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | mart.hub_throughput volume_total is 1.595e+04, above the alert threshold of 1.295e+04 |
| Time | 2026-12-03T09:02:00Z |
| Verdict | Real incident |
| Severity | SEV3 |
| Failure class | SQL or transformation error |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Commit 128e6e9623 ("Simplify core query, remove redundant window step") on build-shipment-facts caused the trouble at mart.hub_throughput. [E16](#e16) [E4](#e4)

Why this confidence:

- H1 scores 8.5. The next best rival scores -1.5.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- mart.hub_throughput volume_total rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E6](#e6)
- build-shipment-facts rows_written rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E2](#e2)

Severity: build-eta-features is the most critical affected component (high). 5 components show an effect and 3 more depend on them. The first sign came 2 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Commit 128e6e9623 ("Simplify core query, remove redundant window step") on build-shipment-facts at 2026-12-03T07:00:00Z. [E16](#e16)
2. build-shipment-facts rows_written rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E2](#e2)
3. core.shipment_facts duplicate_key_rate rose to 0.46 in the hour from 2026-12-03T08:00:00Z, when about 0.0004267 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
4. mart.hub_throughput volume_total rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E6](#e6)

## Impact

- Directly affected, where trouble began: build-shipment-facts (first sign about 2 h 2 min before the alert).
- Affected through them: build-eta-features (first sign about 2 h 2 min before the alert), core.shipment_facts (first sign about 2 h 2 min before the alert), mart.eta_features (first sign about 2 h 2 min before the alert), mart.hub_throughput (first sign about 2 h 2 min before the alert).
- Downstream, checked and still normal: build-hub-throughput, eta-serving-api, hub-ops-dashboard.
- build-eta-features rows_written rose to 12,871 in the hour from 2026-12-03T07:00:00Z, when about 6,784 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E17](#e17)
- build-shipment-facts rows_written rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E2](#e2)
- core.shipment_facts duplicate_key_rate rose to 0.46 in the hour from 2026-12-03T08:00:00Z, when about 0.0004267 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- mart.eta_features rows_added rose to 12,871 in the hour from 2026-12-03T07:00:00Z, when about 6,784 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E18](#e18)
- mart.hub_throughput volume_total rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6). [E6](#e6)

## Recommendation (proposals only)

Where to look:

- Commit: `128e6e9623` [E16](#e16)
- File: `sql/core/build.sql` [E16](#e16)

### 1. Revert the transformation change

**PROPOSED - NOT APPLIED**

Revert commit 128e6e9623 [E16] on build-shipment-facts. Re-introduce the intended improvement later with a uniqueness and row-count test beside it. [E16](#e16) [E4](#e4)

- Before you start: The owner of build-shipment-facts agrees. No later change to it is on record.
- Impact: The next run of build-shipment-facts produces correct output. Affected partitions still need rebuilding.
- Risk: Anything already built on the new output will see values move back.
- Validate: Run old and new SQL on the same input partition and compare row count, distinct keys and totals with the last good day.
- Roll back: Re-apply the commit. The query is versioned.

### 2. Rebuild affected partitions

**PROPOSED - NOT APPLIED**

Rebuild build-shipment-facts from the first abnormal hour, then its downstream tables in dependency order. [E3](#e3) [E2](#e2) [E4](#e4)

- Before you start: The first action is done and its validation passed.
- Impact: Corrects the figures already published through mart.hub_throughput.
- Risk: Consumers may read a half-rebuilt table. Rebuild into a staging table and swap.
- Validate: Distinct keys equal total rows, and totals reconcile with the source table.
- Roll back: Swap back to the previous table version.

Proposed change, for review only:

```diff
# PROPOSED - NOT APPLIED. The cited change turned around, for review.
--- a/sql/core/build.sql
+++ b/sql/core/build.sql
@@
-LEFT JOIN raw.customs_status b USING (tracking_id)
+JOIN raw.customs_status b USING (tracking_id)
+QUALIFY ROW_NUMBER() OVER (PARTITION BY tracking_id ORDER BY scan_ts DESC) = 1
```

## Missing evidence

- **An abnormal metric at build-hub-throughput.** The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Commit 128e6e9623 ("Simplify core query, remove redundant window step") on build-shipment-facts. | leading | 60 min before the first sign; build-shipment-facts is where trouble first appears; rows_added moved the way this kind of change moves it |
| H2 | Commit 7071e2b0cf ("Fix typo in dashboard tile") on scan-ingest-api. | unlikely | nothing in it is a known cause of this kind of failure |
| H3 | Commit f5fe555a63 ("Raise log retention to 45 days") on scan-stream-loader. | unlikely | nothing in it is a known cause of this kind of failure |
| H4 | Commit f7a43c5e11 ("Update runbook link in header comment") on scan-stream-loader. | unlikely | nothing in it is a known cause of this kind of failure |
| H5 | Commit db161b56bb ("Fix typo in dashboard tile") on eta-serving-api. | refuted | 161 min before the first sign; refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H6 | Commit 88a3b99e68 ("Update runbook link in header comment") on eta-serving-api. | refuted | refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H7 | Commit b468e07e03 ("Raise log retention to 45 days") on eta-serving-api. | refuted | refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-12-03T04:00:00Z | Commit 88a3b99e68 ("Update runbook link in header comment") on eta-serving-api | [E14](#e14) |
| 2026-12-03T05:19:00Z | Commit db161b56bb ("Fix typo in dashboard tile") on eta-serving-api | [E15](#e15) |
| 2026-12-03T07:00:00Z | Commit 128e6e9623 ("Simplify core query, remove redundant window step") on build-shipment-facts | [E16](#e16) |
| 2026-12-03T07:00:00Z | build-eta-features: rows_written leaves its normal range at some point in the hour that starts here | [E17](#e17) |
| 2026-12-03T07:00:00Z | build-shipment-facts: rows_written leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-12-03T07:00:00Z | core.shipment_facts: duplicate_key_rate leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-12-03T07:00:00Z | mart.eta_features: rows_added leaves its normal range at some point in the hour that starts here | [E18](#e18) |
| 2026-12-03T07:00:00Z | mart.hub_throughput: volume_total leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-12-03T09:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 8 email, 7 person.
- 7 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e16"></a>**E16** change, 2026-12-03T07:00:00Z, `changes/commits.json:7`

```text
sha=128e6e9623; deployed_at=2026-12-03T07:00:00Z; service=build-shipment-facts; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Simplify core query, remove redundant window step; files=sql/core/build.sql; diff=--- a/sql/core/build.sql
+++ b/sql/core/build.sql
@@
-JOIN raw.customs_status b USING (tracking_id)
-QUALIFY ROW_NUMBER() OVER (PARTITION BY tracking_id ORDER BY scan_ts DESC) = 1
+LEFT JOIN raw.customs_status b USING (tracking_id)
```

<a id="e4"></a>**E4** shift, 2026-12-03T07:00:00Z, `telemetry/metrics.csv (177 points)`

```text
core.shipment_facts rows_added rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6)
```

<a id="e6"></a>**E6** shift, 2026-12-03T07:00:00Z, `telemetry/metrics.csv (177 points)`

```text
mart.hub_throughput volume_total rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-12-03T07:00:00Z, `telemetry/metrics.csv (177 points)`

```text
build-shipment-facts rows_written rose to 14,301 in the hour from 2026-12-03T07:00:00Z, when about 7,537 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-12-03T07:00:00Z, `telemetry/metrics.csv (177 points)`

```text
core.shipment_facts duplicate_key_rate rose to 0.46 in the hour from 2026-12-03T08:00:00Z, when about 0.0004267 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e14"></a>**E14** change, 2026-12-03T04:00:00Z, `changes/commits.json:5`

```text
sha=88a3b99e68; deployed_at=2026-12-03T04:00:00Z; service=eta-serving-api; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Update runbook link in header comment; files=eta-serving-api/README.md; diff=--- a/eta-serving-api/README.md
+++ b/eta-serving-api/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e15"></a>**E15** change, 2026-12-03T05:19:00Z, `changes/commits.json:6`

```text
sha=db161b56bb; deployed_at=2026-12-03T05:19:00Z; service=eta-serving-api; author.name=<PERSON#5>; author.email=<EMAIL#5>; message=Fix typo in dashboard tile; files=eta-serving-api/dashboards/tile.json; diff=--- a/eta-serving-api/dashboards/tile.json
+++ b/eta-serving-api/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e17"></a>**E17** shift, 2026-12-03T07:00:00Z, `telemetry/metrics.csv (177 points)`

```text
build-eta-features rows_written rose to 12,871 in the hour from 2026-12-03T07:00:00Z, when about 6,784 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6)
```

<a id="e18"></a>**E18** shift, 2026-12-03T07:00:00Z, `telemetry/metrics.csv (177 points)`

```text
mart.eta_features rows_added rose to 12,871 in the hour from 2026-12-03T07:00:00Z, when about 6,784 was expected. It first left its normal range in the hour from 2026-12-03T07:00:00Z (deviation score 22, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-12-03T09:02:00Z, `signal.json:1`

```text
mart.hub_throughput volume_total is 1.595e+04, above the alert threshold of 1.295e+04
```

<a id="e13"></a>**E13** change, 2026-12-02T19:34:00Z, `changes/commits.json:4`

```text
sha=7071e2b0cf; deployed_at=2026-12-02T19:34:00Z; service=scan-ingest-api; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Fix typo in dashboard tile; files=scan-ingest-api/dashboards/tile.json; diff=--- a/scan-ingest-api/dashboards/tile.json
+++ b/scan-ingest-api/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e10"></a>**E10** change, 2026-11-30T23:04:00Z, `changes/commits.json:1`

```text
sha=f5fe555a63; deployed_at=2026-11-30T23:04:00Z; service=scan-stream-loader; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Raise log retention to 45 days; files=scan-stream-loader/deploy/logging.yaml; diff=--- a/scan-stream-loader/deploy/logging.yaml
+++ b/scan-stream-loader/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e11"></a>**E11** change, 2026-12-01T06:23:00Z, `changes/commits.json:2`

```text
sha=f7a43c5e11; deployed_at=2026-12-01T06:23:00Z; service=scan-stream-loader; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Update runbook link in header comment; files=scan-stream-loader/README.md; diff=--- a/scan-stream-loader/README.md
+++ b/scan-stream-loader/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e12"></a>**E12** change, 2026-12-02T04:46:00Z, `changes/commits.json:3`

```text
sha=b468e07e03; deployed_at=2026-12-02T04:46:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Raise log retention to 45 days; files=eta-serving-api/deploy/logging.yaml; diff=--- a/eta-serving-api/deploy/logging.yaml
+++ b/eta-serving-api/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 18, shown above: 14.
- Case fingerprint, same before and after the run: `859f4e633485e8d1`
- Package fingerprint: `e15092e50e6d33ca`
