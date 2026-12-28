# Approval package INC-2111, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | eta-serving-api p95_latency_ms is 392.4, above the alert threshold of 294.5 |
| Time | 2026-11-09T15:02:00Z |
| Verdict | Real incident |
| Severity | SEV2 |
| Failure class | Not determined |
| Root cause | Not established |
| Confidence | low (0.45) |

## Root cause

Root cause not established. The leading candidate is: Commit f5699b700d ("Update serving runtime image") on eta-serving-api. [E15](#e15)

Why this confidence:

- H1 scores 4.5. The next best rival scores 1.5.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.
- Capped: nothing observed ties the cause to the failure.
- Capped: all direct support comes from one kind of evidence.
- Capped: logs are missing for the period that matters.

## Why this is a real incident

- eta-serving-api p95_latency_ms rose to 392 in the hour from 2026-11-09T14:00:00Z, when about 120 was expected. It first left its normal range in the hour from 2026-11-09T13:00:00Z (deviation score 48, normal is below 6). [E2](#e2)

Severity: eta-serving-api is the most critical affected component (critical). 1 component shows an effect and 0 more depend on it. No user-facing request failures were observed. The first sign came 2 h 2 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Impact

- Directly affected, where trouble began: eta-serving-api (first sign about 2 h 2 min before the alert).
- Affected through them: none seen.
- Downstream, checked and still normal: none.
- eta-serving-api p95_latency_ms rose to 392 in the hour from 2026-11-09T14:00:00Z, when about 120 was expected. It first left its normal range in the hour from 2026-11-09T13:00:00Z (deviation score 48, normal is below 6). [E2](#e2)

## Recommendation (proposals only)

### 1. Collect the missing evidence before changing anything

**PROPOSED - NOT APPLIED**

Obtain the items listed under missing evidence, then test the leading candidate in a non-production environment: Commit f5699b700d ("Update serving runtime image") on eta-serving-api.

- Impact: Avoids a fix aimed at the wrong cause.
- Risk: The symptom continues while evidence is gathered. If users are affected, a reversible rollback of the most recent change is a fair holding step, and is the engineer's call.
- Validate: Send this package back with the new evidence. The investigation will run again.
- Roll back: Not applicable: this changes no system.

## Missing evidence

- **Logs from eta-serving-api after 2026-11-09T08:15:34Z.** eta-serving-api last logged at 2026-11-09T08:15:34Z, 7 h before the signal; it normally logs at least every 1.8 h [E9](#e9)
- **A log line, error or data sample from eta-serving-api that shows how it fails.** Timing alone cannot separate a cause from a coincidence.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Commit f5699b700d ("Update serving runtime image") on eta-serving-api. | leading | 77 min before the first sign; eta-serving-api is where trouble first appears |
| H2 | Commit dd5b6b1cee ("Tune request handling") on eta-serving-api. | unlikely | 70 min before the first sign; eta-serving-api is where trouble first appears; nothing in it is a known cause of this kind of failure |
| H3 | Commit 6601e51944 ("Fix typo in dashboard tile") on build-shipment-facts. | unlikely | nothing in it is a known cause of this kind of failure |
| H4 | Commit d02949f99d ("Add owner to on-call rota file") on build-eta-features. | unlikely | nothing in it is a known cause of this kind of failure |
| H5 | Commit 2336a941e3 ("Add cost-centre label") on build-hub-throughput. | refuted | refuted: build-hub-throughput has no path to the failure; nothing in it is a known cause of this kind of failure |
| H6 | Commit 63489b7245 ("Add owner to on-call rota file") on load-hub-manifest. | refuted | refuted: load-hub-manifest has no path to the failure; nothing in it is a known cause of this kind of failure |
| H7 | Commit c91b578fe5 ("Fix typo in dashboard tile") on load-hub-manifest. | refuted | refuted: load-hub-manifest has no path to the failure; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-09T12:43:00Z | Commit f5699b700d ("Update serving runtime image") on eta-serving-api | [E15](#e15) |
| 2026-11-09T12:50:00Z | Commit dd5b6b1cee ("Tune request handling") on eta-serving-api | [E16](#e16) |
| 2026-11-09T13:00:00Z | eta-serving-api: p95_latency_ms leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-09T15:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 8 email, 7 person.
- 2 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e15"></a>**E15** change, 2026-11-09T12:43:00Z, `changes/commits.json:6`

```text
sha=f5699b700d; deployed_at=2026-11-09T12:43:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Update serving runtime image; files=deploy/eta-serving-api.yaml; diff=--- a/deploy/eta-serving-api.yaml
+++ b/deploy/eta-serving-api.yaml
@@
-image: serving:4.11.2
+image: serving:4.12.0
```

<a id="e2"></a>**E2** shift, 2026-11-09T13:00:00Z, `telemetry/metrics.csv (183 points)`

```text
eta-serving-api p95_latency_ms rose to 392 in the hour from 2026-11-09T14:00:00Z, when about 120 was expected. It first left its normal range in the hour from 2026-11-09T13:00:00Z (deviation score 48, normal is below 6)
```

<a id="e16"></a>**E16** change, 2026-11-09T12:50:00Z, `changes/commits.json:7`

```text
sha=dd5b6b1cee; deployed_at=2026-11-09T12:50:00Z; service=eta-serving-api; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Tune request handling; files=config/eta-serving-api.yaml; diff=--- a/config/eta-serving-api.yaml
+++ b/config/eta-serving-api.yaml
@@
-keepalive_seconds: 75
+keepalive_seconds: 20
```

<a id="e1"></a>**E1** doc, 2026-11-09T15:02:00Z, `signal.json:1`

```text
eta-serving-api p95_latency_ms is 392.4, above the alert threshold of 294.5
```

<a id="e11"></a>**E11** change, 2026-11-07T14:18:00Z, `changes/commits.json:2`

```text
sha=6601e51944; deployed_at=2026-11-07T14:18:00Z; service=build-shipment-facts; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Fix typo in dashboard tile; files=build-shipment-facts/dashboards/tile.json; diff=--- a/build-shipment-facts/dashboards/tile.json
+++ b/build-shipment-facts/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e14"></a>**E14** change, 2026-11-08T20:34:00Z, `changes/commits.json:5`

```text
sha=d02949f99d; deployed_at=2026-11-08T20:34:00Z; service=build-eta-features; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Add owner to on-call rota file; files=build-eta-features/OWNERS; diff=--- a/build-eta-features/OWNERS
+++ b/build-eta-features/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e10"></a>**E10** change, 2026-11-07T06:37:00Z, `changes/commits.json:1`

```text
sha=2336a941e3; deployed_at=2026-11-07T06:37:00Z; service=build-hub-throughput; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Add cost-centre label; files=build-hub-throughput/deploy/labels.yaml; diff=--- a/build-hub-throughput/deploy/labels.yaml
+++ b/build-hub-throughput/deploy/labels.yaml
@@
-team: data
+team: data
+cost_centre: 4410
```

<a id="e12"></a>**E12** change, 2026-11-08T04:33:00Z, `changes/commits.json:3`

```text
sha=63489b7245; deployed_at=2026-11-08T04:33:00Z; service=load-hub-manifest; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Add owner to on-call rota file; files=load-hub-manifest/OWNERS; diff=--- a/load-hub-manifest/OWNERS
+++ b/load-hub-manifest/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e13"></a>**E13** change, 2026-11-08T04:57:00Z, `changes/commits.json:4`

```text
sha=c91b578fe5; deployed_at=2026-11-08T04:57:00Z; service=load-hub-manifest; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Fix typo in dashboard tile; files=load-hub-manifest/dashboards/tile.json; diff=--- a/load-hub-manifest/dashboards/tile.json
+++ b/load-hub-manifest/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e9"></a>**E9** silence, 2026-11-09T08:15:34Z, `logs`

```text
eta-serving-api last logged at 2026-11-09T08:15:34Z, 7 h before the signal; it normally logs at least every 1.8 h
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 10. Evidence retrieved: 16, shown above: 10.
- Case fingerprint, same before and after the run: `4284f7910a969eec`
- Package fingerprint: `7a19a955b617acdb`
