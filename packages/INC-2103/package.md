# Approval package INC-2103, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | mart.eta_features freshness_minutes is 131.8, above the alert threshold of 60.15 |
| Time | 2026-11-30T14:02:00Z |
| Verdict | Real incident |
| Severity | SEV2 |
| Failure class | Authentication, permissions or connectivity |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Administrative action google.iam.admin.v1.SetIamPolicy on scan-stream-loader caused the trouble at mart.eta_features. [E18](#e18) [E15](#e15)

Why this confidence:

- H1 scores 12.5. The next best rival scores 0.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- mart.eta_features freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 11.89 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 92, normal is below 6). [E7](#e7)
- scan-stream-loader rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E12](#e12)
- scan-stream-loader began logging a new error at 2026-11-30T13:08:27Z: PERMISSION_DENIED: Permission bigquery.tables.updateData denied on table raw.scan_events for sa-scan-stream-loader@parcelgrid-data-prod.iam.gserviceaccount.com [E15](#e15)

Severity: eta-serving-api is the most critical affected component (critical). 9 components show an effect and 1 more depend on them. No user-facing request failures were observed. The first sign came 2 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Administrative action google.iam.admin.v1.SetIamPolicy on scan-stream-loader at 2026-11-30T12:07:00Z. [E18](#e18)
2. scan-stream-loader starts to fail at 2026-11-30T13:08:27Z: PERMISSION_DENIED: Permission bigquery.tables.updateData denied on table raw.scan_events for sa-scan-stream-loader@parcelgrid-data-prod.iam.gserviceaccount.com [E15](#e15)
3. scan-stream-loader rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E12](#e12)
4. raw.scan_events freshness_minutes rose to 134 in the hour from 2026-11-30T13:00:00Z, when about 13.74 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99+, normal is below 6). [E9](#e9)
5. build-shipment-facts rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E3](#e3)
6. core.shipment_facts freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 12.08 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99, normal is below 6). [E4](#e4)
7. build-eta-features rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 10,700 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
8. mart.eta_features freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 11.89 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 92, normal is below 6). [E7](#e7)

## Impact

- Directly affected, where trouble began: scan-stream-loader (first sign about 2 h 2 min before the alert).
- Affected through them: build-eta-features (first sign about 2 h 2 min before the alert), build-shipment-facts (first sign about 2 h 2 min before the alert), core.shipment_facts (first sign about 2 h 2 min before the alert), eta-serving-api (first sign about 2 h 2 min before the alert), hub-ops-dashboard (first sign about 2 h 2 min before the alert), mart.eta_features (first sign about 2 h 2 min before the alert), mart.hub_throughput (first sign about 2 h 2 min before the alert), raw.scan_events (first sign about 2 h 2 min before the alert).
- Downstream, checked and still normal: build-hub-throughput.
- Also misbehaving, link to this failure not shown: scan-events.
- build-eta-features rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 10,700 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E2](#e2)
- build-shipment-facts rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E3](#e3)
- core.shipment_facts freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 12.08 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99, normal is below 6). [E4](#e4)
- eta-serving-api feature_age_minutes rose to 137 in the hour from 2026-11-30T13:00:00Z, when about 15.37 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 86, normal is below 6). [E6](#e6)
- hub-ops-dashboard data_age_minutes rose to 136 in the hour from 2026-11-30T13:00:00Z, when about 18.56 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 80, normal is below 6). [E26](#e26)
- mart.eta_features freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 11.89 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 92, normal is below 6). [E7](#e7)
- mart.hub_throughput freshness_minutes rose to 131 in the hour from 2026-11-30T13:00:00Z, when about 12.91 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 84, normal is below 6). [E27](#e27)
- raw.scan_events freshness_minutes rose to 134 in the hour from 2026-11-30T13:00:00Z, when about 13.74 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99+, normal is below 6). [E9](#e9)
- scan-stream-loader rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6). [E12](#e12)

## Recommendation (proposals only)

Where to look:

- Resource: `projects/parcelgrid-data-prod` [E18](#e18)

### 1. Restore the access that scan-stream-loader needs

**PROPOSED - NOT APPLIED**

Undo administrative action google.iam.admin.v1.SetIamPolicy [E18]. Grant only the specific role or network path that the failing call names, through the normal access-change process. [E18](#e18) [E15](#e15)

- Before you start: The owner of scan-stream-loader agrees. No later change to it is on record.
- Impact: scan-stream-loader resumes on its next attempt. Queued input is processed then.
- Risk: Restoring a broad role can undo a deliberate security tightening. Ask the owner of the change why it was made first.
- Validate: Use the policy troubleshooter or a connectivity test for the exact principal, permission and resource before touching production.
- Roll back: Remove the binding or rule again. Both are recorded in the audit log.

### 2. Replay the missed window

**PROPOSED - NOT APPLIED**

Once access works, re-run scan-stream-loader for the hours it failed and let its readers catch up. [E2](#e2) [E3](#e3) [E5](#e5)

- Before you start: The first action is done and its validation passed.
- Impact: Clears the staleness seen at mart.eta_features.
- Risk: A large catch-up can hit quota. Replay in bounded batches.
- Validate: Freshness returns to its normal range and hourly row counts match the source.
- Roll back: Stop the replay. Loads are per partition, so completed hours are safe.

## Missing evidence

- Nothing that would change the conclusion.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Administrative action google.iam.admin.v1.SetIamPolicy on scan-stream-loader. | leading | 61 min before the first sign; scan-stream-loader is where trouble first appears; the failure is a authentication, permissions or connectivity error |
| H2 | Commit 5d0b82175c ("Add cost-centre label") on scan-stream-loader. | unlikely | scan-stream-loader is where trouble first appears; nothing in it is a known cause of this kind of failure |
| H3 | Commit 81690808e7 ("Reformat core query, no logic change") on build-shipment-facts. | refuted | 76 min before the first sign; refuted: trouble starts upstream of build-shipment-facts |
| H4 | Commit 342579f059 ("Raise log retention to 45 days") on build-eta-features. | refuted | refuted: trouble starts upstream of build-eta-features; nothing in it is a known cause of this kind of failure |
| H5 | Commit 3e9cde412d ("Raise log retention to 45 days") on build-hub-throughput. | refuted | refuted: trouble starts upstream of build-hub-throughput; nothing in it is a known cause of this kind of failure |
| H6 | Commit 5006979198 ("Update runbook link in header comment") on build-eta-features. | refuted | refuted: trouble starts upstream of build-eta-features; nothing in it is a known cause of this kind of failure |
| H7 | Commit 81ee30872e ("Fix typo in dashboard tile") on customs-status-sync. | refuted | refuted: customs-status-sync has no path to the failure; nothing in it is a known cause of this kind of failure |
| H8 | Commit db16d200b2 ("Add owner to on-call rota file") on build-shipment-facts. | refuted | refuted: trouble starts upstream of build-shipment-facts; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-30T09:39:00Z | Commit 342579f059 ("Raise log retention to 45 days") on build-eta-features | [E24](#e24) |
| 2026-11-30T11:44:00Z | Commit 81690808e7 ("Reformat core query, no logic change") on build-shipment-facts | [E25](#e25) |
| 2026-11-30T12:00:00Z | build-eta-features: rows_written leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-30T12:00:00Z | build-shipment-facts: rows_written leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-30T12:00:00Z | core.shipment_facts: freshness_minutes leaves its normal range at some point in the hour that starts here | [E4](#e4) |
| 2026-11-30T12:00:00Z | eta-serving-api: feature_age_minutes leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-11-30T12:00:00Z | hub-ops-dashboard: data_age_minutes leaves its normal range at some point in the hour that starts here | [E26](#e26) |
| 2026-11-30T12:00:00Z | mart.eta_features: freshness_minutes leaves its normal range at some point in the hour that starts here | [E7](#e7) |
| 2026-11-30T12:00:00Z | mart.hub_throughput: freshness_minutes leaves its normal range at some point in the hour that starts here | [E27](#e27) |
| 2026-11-30T12:00:00Z | raw.scan_events: freshness_minutes leaves its normal range at some point in the hour that starts here | [E9](#e9) |
| 2026-11-30T12:00:00Z | scan-events: oldest_unacked_seconds leaves its normal range at some point in the hour that starts here | [E11](#e11) |
| 2026-11-30T12:00:00Z | scan-stream-loader: rows_written leaves its normal range at some point in the hour that starts here | [E12](#e12) |
| 2026-11-30T12:07:00Z | Administrative action google.iam.admin.v1.SetIamPolicy on scan-stream-loader | [E18](#e18) |
| 2026-11-30T13:08:27Z | scan-stream-loader logs a new error: PERMISSION_DENIED: Permission bigquery.tables.updateData denied on table raw.scan_events for sa-scan-stream-loader@parcelgrid-data-prod.iam.gserviceac (6 by the time of the signal) | [E15](#e15) |
| 2026-11-30T14:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 9 email, 7 person.
- 12 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e18"></a>**E18** change, 2026-11-30T12:07:00Z, `changes/audit_log.jsonl:1`

```text
insertId=a2629167ef; timestamp=2026-11-30T12:07:00Z; protoPayload.methodName=google.iam.admin.v1.SetIamPolicy; protoPayload.resourceName=projects/parcelgrid-data-prod; protoPayload.authenticationInfo.principalEmail=<EMAIL#1>; protoPayload.request.policyDelta.bindingDeltas.0.action=REMOVE; protoPayload.request.policyDelta.bindingDeltas.0.role=roles/bigquery.dataEditor; protoPayload.request.policyDelta.bindingDeltas.0.member=serviceAccount:sa-scan-stream-loader@parcelgrid-data-prod.iam.gserviceaccount.com
```

<a id="e15"></a>**E15** log, 2026-11-30T13:08:27Z, `telemetry/logs.jsonl:555`

```text
PERMISSION_DENIED: Permission bigquery.tables.updateData denied on table raw.scan_events for sa-scan-stream-loader@parcelgrid-data-prod.iam.gserviceaccount.com
```

<a id="e7"></a>**E7** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
mart.eta_features freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 11.89 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 92, normal is below 6)
```

<a id="e12"></a>**E12** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
scan-stream-loader rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6)
```

<a id="e9"></a>**E9** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
raw.scan_events freshness_minutes rose to 134 in the hour from 2026-11-30T13:00:00Z, when about 13.74 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
build-shipment-facts rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6)
```

<a id="e4"></a>**E4** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
core.shipment_facts freshness_minutes rose to 132 in the hour from 2026-11-30T13:00:00Z, when about 12.08 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
build-eta-features rows_written fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 10,700 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6)
```

<a id="e24"></a>**E24** change, 2026-11-30T09:39:00Z, `changes/commits.json:6`

```text
sha=342579f059; deployed_at=2026-11-30T09:39:00Z; service=build-eta-features; author.name=<PERSON#4>; author.email=<EMAIL#5>; message=Raise log retention to 45 days; files=build-eta-features/deploy/logging.yaml; diff=--- a/build-eta-features/deploy/logging.yaml
+++ b/build-eta-features/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e25"></a>**E25** change, 2026-11-30T11:44:00Z, `changes/commits.json:7`

```text
sha=81690808e7; deployed_at=2026-11-30T11:44:00Z; service=build-shipment-facts; author.name=<PERSON#5>; author.email=<EMAIL#1>; message=Reformat core query, no logic change; files=sql/core/build.sql; diff=--- a/sql/core/build.sql
+++ b/sql/core/build.sql
@@
-select a.*, b.status
+SELECT a.*, b.status
```

<a id="e6"></a>**E6** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
eta-serving-api feature_age_minutes rose to 137 in the hour from 2026-11-30T13:00:00Z, when about 15.37 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 86, normal is below 6)
```

<a id="e26"></a>**E26** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
hub-ops-dashboard data_age_minutes rose to 136 in the hour from 2026-11-30T13:00:00Z, when about 18.56 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 80, normal is below 6)
```

<a id="e27"></a>**E27** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
mart.hub_throughput freshness_minutes rose to 131 in the hour from 2026-11-30T13:00:00Z, when about 12.91 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 84, normal is below 6)
```

<a id="e11"></a>**E11** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
scan-events oldest_unacked_seconds rose to 7,135 in the hour from 2026-11-30T13:00:00Z, when about 14.93 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-30T14:02:00Z, `signal.json:1`

```text
mart.eta_features freshness_minutes is 131.8, above the alert threshold of 60.15
```

<a id="e19"></a>**E19** change, 2026-11-28T12:15:00Z, `changes/commits.json:1`

```text
sha=5d0b82175c; deployed_at=2026-11-28T12:15:00Z; service=scan-stream-loader; author.name=<PERSON#1>; author.email=<EMAIL#2>; message=Add cost-centre label; files=scan-stream-loader/deploy/labels.yaml; diff=--- a/scan-stream-loader/deploy/labels.yaml
+++ b/scan-stream-loader/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e20"></a>**E20** change, 2026-11-28T23:37:00Z, `changes/commits.json:2`

```text
sha=3e9cde412d; deployed_at=2026-11-28T23:37:00Z; service=build-hub-throughput; author.name=<PERSON#2>; author.email=<EMAIL#3>; message=Raise log retention to 45 days; files=build-hub-throughput/deploy/logging.yaml; diff=--- a/build-hub-throughput/deploy/logging.yaml
+++ b/build-hub-throughput/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e22"></a>**E22** change, 2026-11-29T11:38:00Z, `changes/commits.json:4`

```text
sha=5006979198; deployed_at=2026-11-29T11:38:00Z; service=build-eta-features; author.name=<PERSON#3>; author.email=<EMAIL#4>; message=Update runbook link in header comment; files=build-eta-features/README.md; diff=--- a/build-eta-features/README.md
+++ b/build-eta-features/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e23"></a>**E23** change, 2026-11-29T21:07:00Z, `changes/commits.json:5`

```text
sha=81ee30872e; deployed_at=2026-11-29T21:07:00Z; service=customs-status-sync; author.name=<PERSON#4>; author.email=<EMAIL#5>; message=Fix typo in dashboard tile; files=customs-status-sync/dashboards/tile.json; diff=--- a/customs-status-sync/dashboards/tile.json
+++ b/customs-status-sync/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e21"></a>**E21** change, 2026-11-29T11:00:00Z, `changes/commits.json:3`

```text
sha=db16d200b2; deployed_at=2026-11-29T11:00:00Z; service=build-shipment-facts; author.name=<PERSON#3>; author.email=<EMAIL#4>; message=Add owner to on-call rota file; files=build-shipment-facts/OWNERS; diff=--- a/build-shipment-facts/OWNERS
+++ b/build-shipment-facts/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e5"></a>**E5** shift, 2026-11-30T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
core.shipment_facts rows_added fell to 0 in the hour from 2026-11-30T12:00:00Z, when about 11,890 was expected. It first left its normal range in the hour from 2026-11-30T12:00:00Z (deviation score 25, normal is below 6)
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 30, shown above: 21.
- Case fingerprint, same before and after the run: `e966fcd4fe5f04d9`
- Package fingerprint: `83e0b606e57cefad`
