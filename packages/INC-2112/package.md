# Approval package INC-2112, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | core.shipment_facts null_rate is 0.2249, above the alert threshold of 0.04603 |
| Time | 2026-11-10T14:02:00Z |
| Verdict | Real incident |
| Severity | SEV3 |
| Failure class | Authentication, permissions or connectivity |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Authentication, permissions or connectivity at customs-status-sync: "HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z", which feeds core.shipment_facts. [E11](#e11) [E12](#e12) [E13](#e13) [E20](#e20) [E3](#e3)

Why this confidence:

- H1 scores 11.0. The next best rival scores -9.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- core.shipment_facts null_rate rose to 0.225 in the hour from 2026-11-10T13:00:00Z, when about 0.005486 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- customs-status-sync api_error_rate rose to 0.9806 in the hour from 2026-11-10T13:00:00Z, when about 0.007202 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- customs-status-sync rows_written fell to 0 in the hour from 2026-11-10T13:00:00Z, when about 2,371 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 25, normal is below 6). [E4](#e4)
- customs-status-sync began logging a new error at 2026-11-10T13:10:19Z: run failed: HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z [E15](#e15)

Severity: core.shipment_facts is the most critical affected component (high). 3 components show an effect and 7 more depend on them. The first sign came 2 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. customs-status-sync starts to fail at 2026-11-10T13:15:51Z: HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z [E11](#e11)
2. customs-status-sync api_error_rate rose to 0.9806 in the hour from 2026-11-10T13:00:00Z, when about 0.007202 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
3. raw.customs_status freshness_minutes rose to 73.09 in the hour from 2026-11-10T13:00:00Z, when about 11.49 was expected. It first left its normal range in the hour from 2026-11-10T13:00:00Z (deviation score 60, normal is below 6). [E5](#e5)
4. core.shipment_facts null_rate rose to 0.225 in the hour from 2026-11-10T13:00:00Z, when about 0.005486 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)

## Impact

- Directly affected, where trouble began: customs-status-sync (first sign about 2 h 2 min before the alert).
- Affected through them: core.shipment_facts (first sign about 2 h 2 min before the alert), raw.customs_status (first sign about 2 h 2 min before the alert).
- Downstream, checked and still normal: build-eta-features, build-hub-throughput, build-shipment-facts, eta-serving-api, hub-ops-dashboard, mart.eta_features, mart.hub_throughput.
- core.shipment_facts null_rate rose to 0.225 in the hour from 2026-11-10T13:00:00Z, when about 0.005486 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- customs-status-sync api_error_rate rose to 0.9806 in the hour from 2026-11-10T13:00:00Z, when about 0.007202 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- raw.customs_status freshness_minutes rose to 73.09 in the hour from 2026-11-10T13:00:00Z, when about 11.49 was expected. It first left its normal range in the hour from 2026-11-10T13:00:00Z (deviation score 60, normal is below 6). [E5](#e5)

## Recommendation (proposals only)

### 1. Renew the credential or path that customs-status-sync depends on

**PROPOSED - NOT APPLIED**

Issue a new credential through the secret manager and point customs-status-sync at the new version. No recent change explains the failure, so check its expiry and ownership. [E11](#e11) [E12](#e12)

- Before you start: The owner of customs-status-sync agrees.
- Impact: customs-status-sync can authenticate again. Missed windows still need a replay.
- Risk: Other jobs may share the credential. List its users before disabling the old version.
- Validate: Make one read-only call with the new credential from a non-production runner.
- Roll back: Point back to the previous secret version.

### 2. Replay the missed window

**PROPOSED - NOT APPLIED**

Once access works, re-run customs-status-sync for the hours it failed and let its readers catch up. [E4](#e4) [E6](#e6)

- Before you start: The first action is done and its validation passed.
- Impact: Clears the staleness seen at core.shipment_facts.
- Risk: A large catch-up can hit quota. Replay in bounded batches.
- Validate: Freshness returns to its normal range and hourly row counts match the source.
- Roll back: Stop the replay. Loads are per partition, so completed hours are safe.

## Missing evidence

- **An abnormal metric at build-shipment-facts.** The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Authentication, permissions or connectivity at customs-status-sync: "HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z". | leading | first logged at 2026-11-10T13:15:51Z; customs-status-sync is where trouble first appears; 4 new errors of this kind |
| H2 | Commit 0f5bc93383 ("Update runbook link in header comment") on build-eta-features. | refuted | refuted: trouble starts upstream of build-eta-features; nothing in it is a known cause of this kind of failure |
| H3 | Commit 42e7396dd3 ("Add cost-centre label") on eta-serving-api. | refuted | refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H4 | Commit 6d9d618577 ("Raise log retention to 45 days") on scan-ingest-api. | refuted | refuted: scan-ingest-api has no path to the failure; nothing in it is a known cause of this kind of failure |
| H5 | Commit d799c1a93c ("Update runbook link in header comment") on build-shipment-facts. | refuted | refuted: trouble starts upstream of build-shipment-facts; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-10T12:00:00Z | core.shipment_facts: null_rate leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-10T12:00:00Z | customs-status-sync: api_error_rate leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-10T13:00:00Z | raw.customs_status: freshness_minutes leaves its normal range at some point in the hour that starts here | [E5](#e5) |
| 2026-11-10T13:10:19Z | customs-status-sync logs a new error: run failed: HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z (1 by the time of the signal) | [E15](#e15) |
| 2026-11-10T13:15:51Z | customs-status-sync logs a new error: HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z (4 by the time of the signal) | [E11](#e11) |
| 2026-11-10T14:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 1 api key, 6 email, 4 person, 1 phone, 1 secret.
- 9 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e11"></a>**E11** log, 2026-11-10T13:15:51Z, `telemetry/logs.jsonl:560`

```text
HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z
```

<a id="e12"></a>**E12** log, 2026-11-10T13:17:00Z, `telemetry/logs.jsonl:561`

```text
HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z
```

<a id="e13"></a>**E13** log, 2026-11-10T13:28:42Z, `telemetry/logs.jsonl:565`

```text
HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z
```

<a id="e20"></a>**E20** config, 2026-05-22T00:00:00Z, `catalog/config_credentials.csv:2`

```text
component=customs-status-sync; credential_name=customs-status-sync-credential; created_at=2026-05-22T00:00:00Z; expires_at=2026-11-10T12:40:00Z
```

<a id="e3"></a>**E3** shift, 2026-11-10T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
customs-status-sync api_error_rate rose to 0.9806 in the hour from 2026-11-10T13:00:00Z, when about 0.007202 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-10T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
core.shipment_facts null_rate rose to 0.225 in the hour from 2026-11-10T13:00:00Z, when about 0.005486 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e4"></a>**E4** shift, 2026-11-10T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
customs-status-sync rows_written fell to 0 in the hour from 2026-11-10T13:00:00Z, when about 2,371 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 25, normal is below 6)
```

<a id="e15"></a>**E15** run, 2026-11-10T13:10:19Z, `telemetry/runs.jsonl:306`

```text
run_id=run-201ab932; pipeline=customs-status-sync; start=2026-11-10T13:10:19Z; end=2026-11-10T13:12:03Z; state=failed; rows_written=0; attempt=3; error=HTTP 401 Unauthorized from customs-partner-api: invalid_client, client secret expired at 2026-11-10T12:40:00Z
```

<a id="e5"></a>**E5** shift, 2026-11-10T13:00:00Z, `telemetry/metrics.csv (182 points)`

```text
raw.customs_status freshness_minutes rose to 73.09 in the hour from 2026-11-10T13:00:00Z, when about 11.49 was expected. It first left its normal range in the hour from 2026-11-10T13:00:00Z (deviation score 60, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-10T14:02:00Z, `signal.json:1`

```text
core.shipment_facts null_rate is 0.2249, above the alert threshold of 0.04603
```

<a id="e17"></a>**E17** change, 2026-11-09T12:20:00Z, `changes/commits.json:2`

```text
sha=0f5bc93383; deployed_at=2026-11-09T12:20:00Z; service=build-eta-features; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Update runbook link in header comment; files=build-eta-features/README.md; diff=--- a/build-eta-features/README.md
+++ b/build-eta-features/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e16"></a>**E16** change, 2026-11-08T04:15:00Z, `changes/commits.json:1`

```text
sha=42e7396dd3; deployed_at=2026-11-08T04:15:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Add cost-centre label; files=eta-serving-api/deploy/labels.yaml; diff=--- a/eta-serving-api/deploy/labels.yaml
+++ b/eta-serving-api/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e18"></a>**E18** change, 2026-11-09T18:23:00Z, `changes/commits.json:3`

```text
sha=6d9d618577; deployed_at=2026-11-09T18:23:00Z; service=scan-ingest-api; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Raise log retention to 45 days; files=scan-ingest-api/deploy/logging.yaml; diff=--- a/scan-ingest-api/deploy/logging.yaml
+++ b/scan-ingest-api/deploy/logging.yaml
@@
-retention_days: 30
+retention_days: 45
```

<a id="e19"></a>**E19** change, 2026-11-09T22:20:00Z, `changes/commits.json:4`

```text
sha=d799c1a93c; deployed_at=2026-11-09T22:20:00Z; service=build-shipment-facts; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Update runbook link in header comment; files=build-shipment-facts/README.md; diff=--- a/build-shipment-facts/README.md
+++ b/build-shipment-facts/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e6"></a>**E6** shift, 2026-11-10T12:00:00Z, `telemetry/metrics.csv (182 points)`

```text
raw.customs_status rows_added fell to 0 in the hour from 2026-11-10T13:00:00Z, when about 2,371 was expected. It first left its normal range in the hour from 2026-11-10T12:00:00Z (deviation score 25, normal is below 6)
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 22, shown above: 15.
- Case fingerprint, same before and after the run: `c83bc3ba09a98551`
- Package fingerprint: `58b71e83a770b457`
