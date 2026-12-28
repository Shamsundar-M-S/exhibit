# Approval package INC-2113, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | hub-ops-dashboard data_age_minutes is 202, above the alert threshold of 91.64 |
| Time | 2026-11-19T12:02:00Z |
| Verdict | Real incident |
| Severity | SEV2 |
| Failure class | Data pipeline failure |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Administrative action composer.dagRuns.trigger on build-shipment-facts caused the trouble at hub-ops-dashboard. [E21](#e21) [E18](#e18) [E15](#e15)

Why this confidence:

- H1 scores 12.5. The next best rival scores -2.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- hub-ops-dashboard data_age_minutes rose to 202 in the hour from 2026-11-19T11:00:00Z, when about 17.79 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E5](#e5)
- build-shipment-facts rows_written fell to 0 in the hour from 2026-11-19T10:00:00Z, when about 10,858 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
- build-shipment-facts began logging a new error at 2026-11-19T09:19:41Z: run failed: no open slots in pool warehouse_pool; task timed out [E18](#e18)

Severity: eta-serving-api is the most critical affected component (critical). 7 components show an effect and 1 more depend on them. No user-facing request failures were observed. The first sign came 3 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Administrative action composer.dagRuns.trigger on build-shipment-facts at 2026-11-19T08:31:00Z. [E21](#e21)
2. build-shipment-facts starts to fail at 2026-11-19T09:23:58Z: Task build-shipment-facts queued for 51 min: no open slots in pool warehouse_pool (40 of 40 used) [E15](#e15)
3. build-shipment-facts rows_written fell to 0 in the hour from 2026-11-19T10:00:00Z, when about 10,858 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
4. core.shipment_facts freshness_minutes rose to 193 in the hour from 2026-11-19T11:00:00Z, when about 12.24 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
5. mart.hub_throughput freshness_minutes rose to 196 in the hour from 2026-11-19T11:00:00Z, when about 11.76 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E6](#e6)
6. hub-ops-dashboard data_age_minutes rose to 202 in the hour from 2026-11-19T11:00:00Z, when about 17.79 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E5](#e5)

## Impact

- Directly affected, where trouble began: build-shipment-facts (first sign about 3 h 2 min before the alert).
- Affected through them: build-eta-features (first sign about 3 h 2 min before the alert), core.shipment_facts (first sign about 3 h 2 min before the alert), eta-serving-api (first sign about 3 h 2 min before the alert), hub-ops-dashboard (first sign about 3 h 2 min before the alert), mart.eta_features (first sign about 3 h 2 min before the alert), mart.hub_throughput (first sign about 3 h 2 min before the alert).
- Downstream, checked and still normal: build-hub-throughput.
- build-eta-features rows_written fell to 0 in the hour from 2026-11-19T09:00:00Z, when about 8,752 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 25, normal is below 6). [E27](#e27)
- build-shipment-facts rows_written fell to 0 in the hour from 2026-11-19T10:00:00Z, when about 10,858 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
- core.shipment_facts freshness_minutes rose to 193 in the hour from 2026-11-19T11:00:00Z, when about 12.24 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- eta-serving-api feature_age_minutes rose to 199 in the hour from 2026-11-19T11:00:00Z, when about 16.71 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E28](#e28)
- hub-ops-dashboard data_age_minutes rose to 202 in the hour from 2026-11-19T11:00:00Z, when about 17.79 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E5](#e5)
- mart.eta_features freshness_minutes rose to 194 in the hour from 2026-11-19T11:00:00Z, when about 12.61 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E29](#e29)
- mart.hub_throughput freshness_minutes rose to 196 in the hour from 2026-11-19T11:00:00Z, when about 11.76 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6). [E6](#e6)

## Recommendation (proposals only)

Where to look:

- Resource: `projects/parcelgrid-data-prod/dags/build-shipment-facts` [E21](#e21)

### 1. Free the blocked schedule

**PROPOSED - NOT APPLIED**

Pause or throttle what administrative action composer.dagRuns.trigger [E21] started so that scheduled runs of build-shipment-facts get their slots back. [E21](#e21) [E18](#e18)

- Before you start: The owner of build-shipment-facts agrees. No later change to it is on record.
- Impact: Scheduled runs resume and hub-ops-dashboard catches up within a few cycles.
- Risk: A stopped backfill leaves a partly filled range. Record where it stopped.
- Validate: Queue time returns to baseline and the next two scheduled runs finish on time.
- Roll back: Resume the paused work from the recorded point.

### 2. Separate bulk work from scheduled work

**PROPOSED - NOT APPLIED**

Give backfills their own pool with a small limit and a lower priority. [E21](#e21) [E18](#e18)

- Before you start: The first action is done and its validation passed.
- Impact: Stops the same contention from returning.
- Risk: Backfills take longer.
- Validate: Start a small test backfill and confirm that scheduled queue time does not move.
- Roll back: Remove the extra pool.

## Missing evidence

- **An abnormal metric at build-hub-throughput.** The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Administrative action composer.dagRuns.trigger on build-shipment-facts. | leading | 49 min before the first sign; build-shipment-facts is where trouble first appears; the failure is a data pipeline failure error |
| H2 | Commit 2e6d2f24dc ("Fix typo in dashboard tile") on customs-status-sync. | unlikely | nothing in it is a known cause of this kind of failure |
| H3 | Commit 3b357ef671 ("Raise log retention to 45 days") on scan-ingest-api. | unlikely | nothing in it is a known cause of this kind of failure |
| H4 | Commit b48219136b ("Fix typo in dashboard tile") on customs-status-sync. | unlikely | nothing in it is a known cause of this kind of failure |
| H5 | Commit c65fa05e90 ("Add owner to on-call rota file") on build-eta-features. | refuted | refuted: trouble starts upstream of build-eta-features; nothing in it is a known cause of this kind of failure |
| H6 | Commit d20f8d2425 ("Fix typo in dashboard tile") on load-hub-manifest. | refuted | refuted: load-hub-manifest has no path to the failure; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-19T08:31:00Z | Administrative action composer.dagRuns.trigger on build-shipment-facts | [E21](#e21) |
| 2026-11-19T09:00:00Z | build-eta-features: rows_written leaves its normal range at some point in the hour that starts here | [E27](#e27) |
| 2026-11-19T09:00:00Z | build-shipment-facts: rows_written leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-19T09:00:00Z | core.shipment_facts: freshness_minutes leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-19T09:00:00Z | eta-serving-api: feature_age_minutes leaves its normal range at some point in the hour that starts here | [E28](#e28) |
| 2026-11-19T09:00:00Z | hub-ops-dashboard: data_age_minutes leaves its normal range at some point in the hour that starts here | [E5](#e5) |
| 2026-11-19T09:00:00Z | mart.eta_features: freshness_minutes leaves its normal range at some point in the hour that starts here | [E29](#e29) |
| 2026-11-19T09:00:00Z | mart.hub_throughput: freshness_minutes leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-11-19T09:19:41Z | build-shipment-facts logs a new error: run failed: no open slots in pool warehouse_pool; task timed out (3 by the time of the signal) | [E18](#e18) |
| 2026-11-19T09:23:58Z | build-shipment-facts logs a new error: Task build-shipment-facts queued for 51 min: no open slots in pool warehouse_pool (40 of 40 used) (9 by the time of the signal) | [E15](#e15) |
| 2026-11-19T12:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 5 person.
- 10 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e21"></a>**E21** change, 2026-11-19T08:31:00Z, `changes/audit_log.jsonl:1`

```text
insertId=4e84d410b8; timestamp=2026-11-19T08:31:00Z; protoPayload.methodName=composer.dagRuns.trigger; protoPayload.resourceName=projects/parcelgrid-data-prod/dags/build-shipment-facts; protoPayload.authenticationInfo.principalEmail=<EMAIL#1>; protoPayload.request.run_type=backfill; protoPayload.request.range=2026-07-01/2026-10-31; protoPayload.request.parallel_runs=40; protoPayload.request.pool=warehouse_pool
```

<a id="e18"></a>**E18** run, 2026-11-19T09:19:41Z, `telemetry/runs.jsonl:288`

```text
run_id=run-28d71adc; pipeline=build-shipment-facts; start=2026-11-19T09:19:41Z; end=2026-11-19T09:20:55Z; state=failed; rows_written=0; attempt=3; error=no open slots in pool warehouse_pool; task timed out
```

<a id="e15"></a>**E15** log, 2026-11-19T09:23:58Z, `telemetry/logs.jsonl:526`

```text
Task build-shipment-facts queued for 51 min: no open slots in pool warehouse_pool (40 of 40 used)
```

<a id="e5"></a>**E5** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
hub-ops-dashboard data_age_minutes rose to 202 in the hour from 2026-11-19T11:00:00Z, when about 17.79 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
build-shipment-facts rows_written fell to 0 in the hour from 2026-11-19T10:00:00Z, when about 10,858 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 25, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
core.shipment_facts freshness_minutes rose to 193 in the hour from 2026-11-19T11:00:00Z, when about 12.24 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e6"></a>**E6** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
mart.hub_throughput freshness_minutes rose to 196 in the hour from 2026-11-19T11:00:00Z, when about 11.76 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e27"></a>**E27** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
build-eta-features rows_written fell to 0 in the hour from 2026-11-19T09:00:00Z, when about 8,752 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 25, normal is below 6)
```

<a id="e28"></a>**E28** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
eta-serving-api feature_age_minutes rose to 199 in the hour from 2026-11-19T11:00:00Z, when about 16.71 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e29"></a>**E29** shift, 2026-11-19T09:00:00Z, `telemetry/metrics.csv (180 points)`

```text
mart.eta_features freshness_minutes rose to 194 in the hour from 2026-11-19T11:00:00Z, when about 12.61 was expected. It first left its normal range in the hour from 2026-11-19T09:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-19T12:02:00Z, `signal.json:1`

```text
hub-ops-dashboard data_age_minutes is 202, above the alert threshold of 91.64
```

<a id="e24"></a>**E24** change, 2026-11-18T09:09:00Z, `changes/commits.json:3`

```text
sha=2e6d2f24dc; deployed_at=2026-11-18T09:09:00Z; service=customs-status-sync; author.name=<PERSON#3>; author.email=<EMAIL#4>; message=Fix typo in dashboard tile; files=customs-status-sync/dashboards/tile.json; diff=--- a/customs-status-sync/dashboards/tile.json
+++ b/customs-status-sync/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e23"></a>**E23** change, 2026-11-18T05:27:00Z, `changes/commits.json:2`

```text
sha=3b357ef671; deployed_at=2026-11-18T05:27:00Z; service=scan-ingest-api; author.name=<PERSON#2>; author.email=<EMAIL#3>; message=Raise log retention to 45 days; files=scan-ingest-api/deploy/logging.yaml; diff=--- a/scan-ingest-api/deploy/logging.yaml
+++ b/scan-ingest-api/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e25"></a>**E25** change, 2026-11-18T12:57:00Z, `changes/commits.json:4`

```text
sha=b48219136b; deployed_at=2026-11-18T12:57:00Z; service=customs-status-sync; author.name=<PERSON#4>; author.email=<EMAIL#1>; message=Fix typo in dashboard tile; files=customs-status-sync/dashboards/tile.json; diff=--- a/customs-status-sync/dashboards/tile.json
+++ b/customs-status-sync/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e26"></a>**E26** change, 2026-11-18T23:46:00Z, `changes/commits.json:5`

```text
sha=c65fa05e90; deployed_at=2026-11-18T23:46:00Z; service=build-eta-features; author.name=<PERSON#5>; author.email=<EMAIL#5>; message=Add owner to on-call rota file; files=build-eta-features/OWNERS; diff=--- a/build-eta-features/OWNERS
+++ b/build-eta-features/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e22"></a>**E22** change, 2026-11-17T12:14:00Z, `changes/commits.json:1`

```text
sha=d20f8d2425; deployed_at=2026-11-17T12:14:00Z; service=load-hub-manifest; author.name=<PERSON#1>; author.email=<EMAIL#2>; message=Fix typo in dashboard tile; files=load-hub-manifest/dashboards/tile.json; diff=--- a/load-hub-manifest/dashboards/tile.json
+++ b/load-hub-manifest/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 32, shown above: 16.
- Case fingerprint, same before and after the run: `6a2ad2e5807cdd1d`
- Package fingerprint: `3c5e7fd880bbb481`
