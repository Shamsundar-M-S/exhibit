# Approval package INC-2104, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | core.shipment_facts null_rate is 0.1769, above the alert threshold of 0.05184 |
| Time | 2026-11-21T10:02:00Z |
| Verdict | Real incident |
| Severity | SEV3 |
| Failure class | API failure, rate limit or dependency issue |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Commit 377dbede28 ("Speed up partner sync") on customs-status-sync caused the trouble at core.shipment_facts. [E18](#e18) [E10](#e10) [E3](#e3)

Why this confidence:

- H1 scores 9.5. The next best rival scores 1.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- core.shipment_facts null_rate rose to 0.1769 in the hour from 2026-11-21T09:00:00Z, when about 0.006892 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- customs-status-sync api_error_rate rose to 0.7597 in the hour from 2026-11-21T09:00:00Z, when about 0.007197 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- customs-status-sync run_seconds rose to 235 in the hour from 2026-11-21T09:00:00Z, when about 95.88 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 34, normal is below 6). [E5](#e5)
- customs-status-sync began logging a new error at 2026-11-21T09:16:01Z: HTTP 429 Too Many Requests from customs-partner-api: rate limit 10 rps exceeded, Retry-After: 120 [E10](#e10)

Severity: core.shipment_facts is the most critical affected component (high). 3 components show an effect and 7 more depend on them. The first sign came 2 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. Commit 377dbede28 ("Speed up partner sync") on customs-status-sync at 2026-11-21T08:12:00Z. [E18](#e18)
2. customs-status-sync starts to fail at 2026-11-21T09:16:01Z: HTTP 429 Too Many Requests from customs-partner-api: rate limit 10 rps exceeded, Retry-After: 120 [E10](#e10)
3. customs-status-sync api_error_rate rose to 0.7597 in the hour from 2026-11-21T09:00:00Z, when about 0.007197 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
4. raw.customs_status rows_added fell to 432 in the hour from 2026-11-21T09:00:00Z, when about 1,975 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 20, normal is below 6). [E6](#e6)
5. core.shipment_facts null_rate rose to 0.1769 in the hour from 2026-11-21T09:00:00Z, when about 0.006892 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)

## Impact

- Directly affected, where trouble began: customs-status-sync (first sign about 2 h 2 min before the alert).
- Affected through them: core.shipment_facts (first sign about 2 h 2 min before the alert), raw.customs_status (first sign about 2 h 2 min before the alert).
- Downstream, checked and still normal: build-eta-features, build-hub-throughput, build-shipment-facts, eta-serving-api, hub-ops-dashboard, mart.eta_features, mart.hub_throughput.
- core.shipment_facts null_rate rose to 0.1769 in the hour from 2026-11-21T09:00:00Z, when about 0.006892 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- customs-status-sync api_error_rate rose to 0.7597 in the hour from 2026-11-21T09:00:00Z, when about 0.007197 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
- raw.customs_status rows_added fell to 432 in the hour from 2026-11-21T09:00:00Z, when about 1,975 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 20, normal is below 6). [E6](#e6)

## Recommendation (proposals only)

Where to look:

- Commit: `377dbede28` [E18](#e18)
- File: `config/customs-status-sync.yaml` [E18](#e18)

### 1. Return to a request rate the dependency accepts

**PROPOSED - NOT APPLIED**

Revert commit 377dbede28 [E18] on customs-status-sync, and honour Retry-After with exponential backoff and jitter. [E18](#e18) [E10](#e10)

- Before you start: The owner of customs-status-sync agrees. No later change to it is on record.
- Impact: Calls succeed again and core.shipment_facts recovers as the backlog drains.
- Risk: Lower throughput lengthens each run. Check it still fits its schedule.
- Validate: Run one cycle in staging at the old rate and confirm the share of rejected calls returns to baseline.
- Roll back: Restore the new setting. It is one configuration value.

Proposed change, for review only:

```diff
# PROPOSED - NOT APPLIED. The cited change turned around, for review.
--- a/config/customs-status-sync.yaml
+++ b/config/customs-status-sync.yaml
@@
-max_concurrency: 32
+max_concurrency: 4
```

## Missing evidence

- **An abnormal metric at build-shipment-facts.** The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Commit 377dbede28 ("Speed up partner sync") on customs-status-sync. | leading | 64 min before the first sign; customs-status-sync is where trouble first appears; errors after it are typical of this kind of change (api failure, rate limit or dependency issue) |
| H2 | Commit 8a705d19c4 ("Add cost-centre label") on customs-status-sync. | unlikely | customs-status-sync is where trouble first appears; nothing in it is a known cause of this kind of failure |
| H3 | Commit ea542134d2 ("Add owner to on-call rota file") on scan-ingest-api. | refuted | 130 min before the first sign; refuted: scan-ingest-api has no path to the failure; nothing in it is a known cause of this kind of failure |
| H4 | Commit fc70242ecd ("Update runbook link in header comment") on eta-serving-api. | refuted | 160 min before the first sign; refuted: trouble starts upstream of eta-serving-api; nothing in it is a known cause of this kind of failure |
| H5 | Commit 1d962bf403 ("Add owner to on-call rota file") on scan-ingest-api. | refuted | refuted: scan-ingest-api has no path to the failure; nothing in it is a known cause of this kind of failure |
| H6 | Commit 8c070e44a5 ("Add owner to on-call rota file") on build-shipment-facts. | refuted | refuted: trouble starts upstream of build-shipment-facts; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-21T04:09:00Z | Commit 8a705d19c4 ("Add cost-centre label") on customs-status-sync | [E15](#e15) |
| 2026-11-21T06:20:00Z | Commit fc70242ecd ("Update runbook link in header comment") on eta-serving-api | [E16](#e16) |
| 2026-11-21T06:50:00Z | Commit ea542134d2 ("Add owner to on-call rota file") on scan-ingest-api | [E17](#e17) |
| 2026-11-21T08:00:00Z | core.shipment_facts: null_rate leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-21T08:00:00Z | customs-status-sync: api_error_rate leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-21T08:00:00Z | raw.customs_status: rows_added leaves its normal range at some point in the hour that starts here | [E6](#e6) |
| 2026-11-21T08:12:00Z | Commit 377dbede28 ("Speed up partner sync") on customs-status-sync | [E18](#e18) |
| 2026-11-21T09:16:01Z | customs-status-sync logs a new error: HTTP 429 Too Many Requests from customs-partner-api: rate limit 10 rps exceeded, Retry-After: 120 (7 by the time of the signal) | [E10](#e10) |
| 2026-11-21T10:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 6 person.
- 10 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e18"></a>**E18** change, 2026-11-21T08:12:00Z, `changes/commits.json:6`

```text
sha=377dbede28; deployed_at=2026-11-21T08:12:00Z; service=customs-status-sync; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Speed up partner sync; files=config/customs-status-sync.yaml; diff=--- a/config/customs-status-sync.yaml
+++ b/config/customs-status-sync.yaml
@@
-max_concurrency: 4
+max_concurrency: 32
```

<a id="e10"></a>**E10** log, 2026-11-21T09:16:01Z, `telemetry/logs.jsonl:521`

```text
HTTP 429 Too Many Requests from customs-partner-api: rate limit 10 rps exceeded, Retry-After: 120
```

<a id="e3"></a>**E3** shift, 2026-11-21T08:00:00Z, `telemetry/metrics.csv (178 points)`

```text
customs-status-sync api_error_rate rose to 0.7597 in the hour from 2026-11-21T09:00:00Z, when about 0.007197 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-21T08:00:00Z, `telemetry/metrics.csv (178 points)`

```text
core.shipment_facts null_rate rose to 0.1769 in the hour from 2026-11-21T09:00:00Z, when about 0.006892 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e5"></a>**E5** shift, 2026-11-21T08:00:00Z, `telemetry/metrics.csv (178 points)`

```text
customs-status-sync run_seconds rose to 235 in the hour from 2026-11-21T09:00:00Z, when about 95.88 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 34, normal is below 6)
```

<a id="e6"></a>**E6** shift, 2026-11-21T08:00:00Z, `telemetry/metrics.csv (178 points)`

```text
raw.customs_status rows_added fell to 432 in the hour from 2026-11-21T09:00:00Z, when about 1,975 was expected. It first left its normal range in the hour from 2026-11-21T08:00:00Z (deviation score 20, normal is below 6)
```

<a id="e15"></a>**E15** change, 2026-11-21T04:09:00Z, `changes/commits.json:3`

```text
sha=8a705d19c4; deployed_at=2026-11-21T04:09:00Z; service=customs-status-sync; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Add cost-centre label; files=customs-status-sync/deploy/labels.yaml; diff=--- a/customs-status-sync/deploy/labels.yaml
+++ b/customs-status-sync/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e16"></a>**E16** change, 2026-11-21T06:20:00Z, `changes/commits.json:4`

```text
sha=fc70242ecd; deployed_at=2026-11-21T06:20:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Update runbook link in header comment; files=eta-serving-api/README.md; diff=--- a/eta-serving-api/README.md
+++ b/eta-serving-api/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e17"></a>**E17** change, 2026-11-21T06:50:00Z, `changes/commits.json:5`

```text
sha=ea542134d2; deployed_at=2026-11-21T06:50:00Z; service=scan-ingest-api; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Add owner to on-call rota file; files=scan-ingest-api/OWNERS; diff=--- a/scan-ingest-api/OWNERS
+++ b/scan-ingest-api/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e1"></a>**E1** doc, 2026-11-21T10:02:00Z, `signal.json:1`

```text
core.shipment_facts null_rate is 0.1769, above the alert threshold of 0.05184
```

<a id="e14"></a>**E14** change, 2026-11-20T23:38:00Z, `changes/commits.json:2`

```text
sha=1d962bf403; deployed_at=2026-11-20T23:38:00Z; service=scan-ingest-api; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Add owner to on-call rota file; files=scan-ingest-api/OWNERS; diff=--- a/scan-ingest-api/OWNERS
+++ b/scan-ingest-api/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e13"></a>**E13** change, 2026-11-19T18:03:00Z, `changes/commits.json:1`

```text
sha=8c070e44a5; deployed_at=2026-11-19T18:03:00Z; service=build-shipment-facts; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Add owner to on-call rota file; files=build-shipment-facts/OWNERS; diff=--- a/build-shipment-facts/OWNERS
+++ b/build-shipment-facts/OWNERS
@@
-owner: tbd
+owner: data-platform
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 13. Evidence retrieved: 19, shown above: 12.
- Case fingerprint, same before and after the run: `6aa5d3eaa470c5d2`
- Package fingerprint: `3729c6df7f824c57`
