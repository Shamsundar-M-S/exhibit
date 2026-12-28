# Approval package INC-2105, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | mart.eta_features freshness_minutes is 67.74, above the alert threshold of 39.99 |
| Time | 2026-11-28T09:02:00Z |
| Verdict | Real incident |
| Severity | SEV2 |
| Failure class | Cloud service degradation or misconfiguration |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Provider degradation of BigQuery caused the trouble at mart.eta_features. [E22](#e22) [E9](#e9) [E12](#e12)

Why this confidence:

- H1 scores 9.0. The next best rival scores -2.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- mart.eta_features freshness_minutes rose to 67.74 in the hour from 2026-11-28T08:00:00Z, when about 11.39 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 74, normal is below 6). [E6](#e6)
- build-shipment-facts run_seconds rose to 968 in the hour from 2026-11-28T08:00:00Z, when about 138 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- build-shipment-facts began logging a new error at 2026-11-28T07:34:50Z: backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem. [E12](#e12)

Severity: eta-serving-api is the most critical affected component (critical). 8 components show an effect and 0 more depend on them. No user-facing request failures were observed. The first sign came 3 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Provider degradation of BigQuery at 2026-11-28T06:33:00Z. [E22](#e22)
2. build-shipment-facts starts to fail at 2026-11-28T07:34:50Z: backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem. [E12](#e12)
3. build-shipment-facts run_seconds rose to 968 in the hour from 2026-11-28T08:00:00Z, when about 138 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
4. core.shipment_facts freshness_minutes rose to 66.59 in the hour from 2026-11-28T07:00:00Z, when about 12.66 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 43, normal is below 6). [E4](#e4)
5. build-eta-features run_seconds rose to 401 in the hour from 2026-11-28T08:00:00Z, when about 60.06 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
6. mart.eta_features freshness_minutes rose to 67.74 in the hour from 2026-11-28T08:00:00Z, when about 11.39 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 74, normal is below 6). [E6](#e6)

## Impact

- Directly affected, where trouble began: build-shipment-facts (first sign about 3 h 2 min before the alert).
- Affected through them: build-eta-features (first sign about 3 h 2 min before the alert), build-hub-throughput (first sign about 3 h 2 min before the alert), core.shipment_facts (first sign about 3 h 2 min before the alert), eta-serving-api (first sign about 3 h 2 min before the alert), hub-ops-dashboard (first sign about 3 h 2 min before the alert), mart.eta_features (first sign about 3 h 2 min before the alert), mart.hub_throughput (first sign about 3 h 2 min before the alert).
- Downstream, checked and still normal: none.
- build-eta-features run_seconds rose to 401 in the hour from 2026-11-28T08:00:00Z, when about 60.06 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- build-hub-throughput run_seconds rose to 334 in the hour from 2026-11-28T07:00:00Z, when about 46.63 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6). [E23](#e23)
- build-shipment-facts run_seconds rose to 968 in the hour from 2026-11-28T08:00:00Z, when about 138 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- core.shipment_facts freshness_minutes rose to 66.59 in the hour from 2026-11-28T07:00:00Z, when about 12.66 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 43, normal is below 6). [E4](#e4)
- eta-serving-api feature_age_minutes rose to 72.28 in the hour from 2026-11-28T08:00:00Z, when about 14.91 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 43, normal is below 6). [E5](#e5)
- hub-ops-dashboard data_age_minutes rose to 72.31 in the hour from 2026-11-28T07:00:00Z, when about 18.29 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 28, normal is below 6). [E24](#e24)
- mart.eta_features freshness_minutes rose to 67.74 in the hour from 2026-11-28T08:00:00Z, when about 11.39 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 74, normal is below 6). [E6](#e6)
- mart.hub_throughput freshness_minutes rose to 64.29 in the hour from 2026-11-28T07:00:00Z, when about 12.54 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 38, normal is below 6). [E25](#e25)

## Recommendation (proposals only)

### 1. Wait for the provider, protect the consumers

**PROPOSED - NOT APPLIED**

Do not change build-shipment-facts. Follow the provider incident (the condition in [E22]), lengthen retry backoff, and mark mart.eta_features as stale for its users. [E22](#e22) [E9](#e9)

- Before you start: The owner of build-shipment-facts agrees.
- Impact: Data arrives late but correct. No repair is needed if loads are idempotent.
- Risk: The provider sets the recovery time. Moving region mid-incident is riskier than waiting unless the delay breaks a hard deadline.
- Validate: Provider reports recovery and three runs in a row finish within their normal duration.
- Roll back: Restore the usual retry settings.

### 2. Catch up after recovery

**PROPOSED - NOT APPLIED**

Re-run missed windows of the affected jobs in dependency order. [E6](#e6) [E5](#e5) [E4](#e4)

- Before you start: The first action is done and its validation passed.
- Impact: Closes the remaining gap at mart.eta_features.
- Risk: Everyone catches up at once after an outage. Stagger the runs.
- Validate: No missing hours, and freshness back in its normal range.
- Roll back: Stop the catch-up. Finished partitions stay valid.

## Missing evidence

- Nothing that would change the conclusion.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Provider degradation of BigQuery. | leading | 60 min before the first sign; build-shipment-facts runs on the affected service; the errors are the provider's own |
| H2 | Commit 1fca871cd4 ("Update runbook link in header comment") on scan-stream-loader. | unlikely | nothing in it is a known cause of this kind of failure |
| H3 | Commit c294c7e797 ("Fix typo in dashboard tile") on scan-stream-loader. | unlikely | nothing in it is a known cause of this kind of failure |
| H4 | Commit 744bac1a84 ("Add cost-centre label") on build-hub-throughput. | refuted | refuted: trouble starts upstream of build-hub-throughput; nothing in it is a known cause of this kind of failure |
| H5 | Commit e741ef7b74 ("Add owner to on-call rota file") on eta-serving-api. | refuted | refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H6 | Commit b6f7fb5f69 ("Add cost-centre label") on build-eta-features. | refuted | refuted: trouble starts upstream of build-eta-features; nothing in it is a known cause of this kind of failure; build-shipment-facts logged the provider's error too, on a service the provider reported |
| H7 | Commit e015b48151 ("Add owner to on-call rota file") on build-eta-features. | refuted | refuted: trouble starts upstream of build-eta-features; nothing in it is a known cause of this kind of failure; build-shipment-facts logged the provider's error too, on a service the provider reported |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-28T06:00:00Z | build-eta-features: run_seconds leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-28T06:00:00Z | build-hub-throughput: run_seconds leaves its normal range at some point in the hour that starts here | [E23](#e23) |
| 2026-11-28T06:00:00Z | build-shipment-facts: run_seconds leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-28T06:00:00Z | core.shipment_facts: freshness_minutes leaves its normal range at some point in the hour that starts here | [E4](#e4) |
| 2026-11-28T06:00:00Z | eta-serving-api: feature_age_minutes leaves its normal range at some point in the hour that starts here | [E5](#e5) |
| 2026-11-28T06:00:00Z | hub-ops-dashboard: data_age_minutes leaves its normal range at some point in the hour that starts here | [E24](#e24) |
| 2026-11-28T06:00:00Z | mart.eta_features: freshness_minutes leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-11-28T06:00:00Z | mart.hub_throughput: freshness_minutes leaves its normal range at some point in the hour that starts here | [E25](#e25) |
| 2026-11-28T06:33:00Z | Provider notice | [E22](#e22) |
| 2026-11-28T07:32:30Z | build-eta-features logs a new error: backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem. (4 by the time of the signal) | [E9](#e9) |
| 2026-11-28T07:34:50Z | build-shipment-facts logs a new error: backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem. (4 by the time of the signal) | [E12](#e12) |
| 2026-11-28T07:49:36Z | build-hub-throughput logs a new error: backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem. (4 by the time of the signal) | [E27](#e27) |
| 2026-11-28T09:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 6 person.
- 10 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e22"></a>**E22** status, 2026-11-28T06:33:00Z, `context/status_page.json:2`

```text
provider=Google Cloud; product=BigQuery; region=asia-south1; status=SERVICE_DISRUPTION; start=2026-11-28T06:33:00Z; description=Elevated latency and backend errors for BigQuery jobs in asia-south1. Engineering is investigating.
```

<a id="e9"></a>**E9** log, 2026-11-28T07:32:30Z, `telemetry/logs.jsonl:505`

```text
backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem.
```

<a id="e12"></a>**E12** log, 2026-11-28T07:34:50Z, `telemetry/logs.jsonl:507`

```text
backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem.
```

<a id="e6"></a>**E6** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
mart.eta_features freshness_minutes rose to 67.74 in the hour from 2026-11-28T08:00:00Z, when about 11.39 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 74, normal is below 6)
```

<a id="e3"></a>**E3** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
build-shipment-facts run_seconds rose to 968 in the hour from 2026-11-28T08:00:00Z, when about 138 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e4"></a>**E4** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
core.shipment_facts freshness_minutes rose to 66.59 in the hour from 2026-11-28T07:00:00Z, when about 12.66 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 43, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
build-eta-features run_seconds rose to 401 in the hour from 2026-11-28T08:00:00Z, when about 60.06 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e23"></a>**E23** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
build-hub-throughput run_seconds rose to 334 in the hour from 2026-11-28T07:00:00Z, when about 46.63 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e5"></a>**E5** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
eta-serving-api feature_age_minutes rose to 72.28 in the hour from 2026-11-28T08:00:00Z, when about 14.91 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 43, normal is below 6)
```

<a id="e24"></a>**E24** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
hub-ops-dashboard data_age_minutes rose to 72.31 in the hour from 2026-11-28T07:00:00Z, when about 18.29 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 28, normal is below 6)
```

<a id="e25"></a>**E25** shift, 2026-11-28T06:00:00Z, `telemetry/metrics.csv (177 points)`

```text
mart.hub_throughput freshness_minutes rose to 64.29 in the hour from 2026-11-28T07:00:00Z, when about 12.54 was expected. It first left its normal range in the hour from 2026-11-28T06:00:00Z (deviation score 38, normal is below 6)
```

<a id="e27"></a>**E27** log, 2026-11-28T07:49:36Z, `telemetry/logs.jsonl:513`

```text
backendError: Error encountered during execution. 503 Service Unavailable. Retrying may solve the problem.
```

<a id="e1"></a>**E1** doc, 2026-11-28T09:02:00Z, `signal.json:1`

```text
mart.eta_features freshness_minutes is 67.74, above the alert threshold of 39.99
```

<a id="e16"></a>**E16** change, 2026-11-25T22:02:00Z, `changes/commits.json:1`

```text
sha=1fca871cd4; deployed_at=2026-11-25T22:02:00Z; service=scan-stream-loader; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Update runbook link in header comment; files=scan-stream-loader/README.md; diff=--- a/scan-stream-loader/README.md
+++ b/scan-stream-loader/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e19"></a>**E19** change, 2026-11-27T03:27:00Z, `changes/commits.json:4`

```text
sha=c294c7e797; deployed_at=2026-11-27T03:27:00Z; service=scan-stream-loader; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Fix typo in dashboard tile; files=scan-stream-loader/dashboards/tile.json; diff=--- a/scan-stream-loader/dashboards/tile.json
+++ b/scan-stream-loader/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e21"></a>**E21** change, 2026-11-27T16:32:00Z, `changes/commits.json:6`

```text
sha=744bac1a84; deployed_at=2026-11-27T16:32:00Z; service=build-hub-throughput; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Add cost-centre label; files=build-hub-throughput/deploy/labels.yaml; diff=--- a/build-hub-throughput/deploy/labels.yaml
+++ b/build-hub-throughput/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e20"></a>**E20** change, 2026-11-27T03:38:00Z, `changes/commits.json:5`

```text
sha=e741ef7b74; deployed_at=2026-11-27T03:38:00Z; service=eta-serving-api; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Add owner to on-call rota file; files=eta-serving-api/OWNERS; diff=--- a/eta-serving-api/OWNERS
+++ b/eta-serving-api/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e18"></a>**E18** change, 2026-11-26T10:19:00Z, `changes/commits.json:3`

```text
sha=b6f7fb5f69; deployed_at=2026-11-26T10:19:00Z; service=build-eta-features; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Add cost-centre label; files=build-eta-features/deploy/labels.yaml; diff=--- a/build-eta-features/deploy/labels.yaml
+++ b/build-eta-features/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e17"></a>**E17** change, 2026-11-26T03:58:00Z, `changes/commits.json:2`

```text
sha=e015b48151; deployed_at=2026-11-26T03:58:00Z; service=build-eta-features; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Add owner to on-call rota file; files=build-eta-features/OWNERS; diff=--- a/build-eta-features/OWNERS
+++ b/build-eta-features/OWNERS
@@
-owner: tbd
+owner: data-platform
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 12. Evidence retrieved: 29, shown above: 19.
- Case fingerprint, same before and after the run: `b4cf951b84cb7187`
- Package fingerprint: `39cbe4aeb4a61ee3`
