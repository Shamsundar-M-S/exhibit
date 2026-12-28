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

Not established. The two leading suspects are the serving runtime image update and the keepalive reduction, both on eta-serving-api. The evidence does not show which one, or whether both together, caused the slowdown. [E14](#e14) [E15](#e15)

Why this confidence:

- Raises: the latency jump is far outside its baseline and begins in the first full hour after two changes to the same service.
- Raises: traffic, error rate, and upstream feature builds show no matching problem.
- Limits: the image update and the keepalive change landed too close together for hourly metrics to separate them.
- Limits: eta-serving-api logs are silent from before both changes, so no error or log line ties either one to the latency.

Second opinion (causal-engine): agrees. Root cause not established. The leading candidate is: Commit f5699b700d ("Update serving runtime image") on eta-serving-api.

## Why this is a real incident

- The latency rise is real: p95 reached 392 ms when about 120 was expected. [E2](#e2)
- Request volume is normal, so a traffic surge does not explain it. [E35](#e35)
- The error rate is normal, so requests are slower but are not failing more often. [E36](#e36)
- The upstream feature build was still succeeding after the latency rose. [E44](#e44) [E43](#e43)

Severity: eta-serving-api is the most critical affected component (critical). 1 component shows an effect and 0 more depend on it. No user-facing request failures were observed.

## Causal chain

1. Suspect 1: the serving image moved from 4.11.2 to 4.12.0, deployed at 2026-11-09T12:43:00Z. [E14](#e14)
2. Suspect 2: keepalive was cut from 75 to 20 seconds, deployed at 2026-11-09T12:50:00Z. [E15](#e15)
3. p95 latency first left its normal range in the hour from 2026-11-09T13:00:00Z, after both changes. [E2](#e2)
4. The alert reported p95 latency of 392.4 against a threshold of 294.5. [E1](#e1)

## Impact

- Affected: eta-serving-api
- Depends on them, no effect seen yet: none

## Recommendation (proposals only)

### 1. Compare the two changes using existing telemetry

Propose pulling per-minute latency by revision, connection metrics and traces for the period around both deployments, before changing anything if impact allows.

- Impact: May identify the cause without a production test.
- Risk: None to the service; read-only.
- Validate: Latency steps up on one specific revision, or connection setup time rises after the keepalive change.
- Roll back: Not needed.

### 2. Test each change separately with a small traffic split

Propose two Cloud Run test revisions: one with the new image and keepalive 75, the other with image 4.11.2 and keepalive 20. Send each a small, equal share of traffic and compare p95.

- Impact: Separates the two suspects and also shows if only the combination is slow.
- Risk: A small share of live requests reaches test revisions. Confirm first that 4.11.2 is still compatible with the current configuration.
- Validate: The revision that returns to about 120 ms identifies which reverted setting matters. If both recover, suspect the combination. If neither does, each change may be harmful alone or the cause may be elsewhere.
- Roll back: Send all traffic back to the current revision.

### 3. If users are being hurt now, revert both changes together

Propose restoring image 4.11.2 and keepalive 75, then reintroducing the changes one at a time.

- Impact: Likely the quickest mitigation if either change is the cause.
- Risk: Loses any fixes in 4.12.0 and does not by itself show which change was responsible.
- Validate: p95 falls below the 294.5 threshold and returns to about 120 ms, with a normal error rate. If it does not, look beyond these two changes.
- Roll back: Redeploy the current image and keepalive setting.

### 4. Find out why eta-serving-api logs stopped

Propose checking the log sink, exclusion filters, log level and service output from 08:15 UTC onward.

- Impact: Restores evidence needed for this case and later ones.
- Risk: None for the check itself.
- Validate: Hourly summary lines appear again.
- Roll back: Not needed for a read-only check.

## Missing evidence

- **Per-minute p95 latency from 12:40 to 13:10 UTC, split by Cloud Run revision.** It could show whether latency rose after the image update or only after the keepalive change. Hourly points cannot.
- **eta-serving-api logs after 2026-11-09T08:15:34Z.** The service went silent before either change, so startup warnings or slow-request messages may be missing. The silence also needs its own explanation.
- **New-connection rate, connection reuse and TLS handshake time.** A rise after the keepalive change would support that suspect. No rise would weaken it.
- **Request traces, CPU, memory, instance count and cold starts by revision.** These would show whether time is spent in the runtime, in connection setup or waiting on a dependency.
- **Release notes for serving 4.12.0.** A changed default or known regression could tie the image to the latency.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | The serving runtime image update made request handling slower. | possible | Right service and right timing, but no log, profile or release note links the new image to latency. It would be refuted if latency stays high on the old image with the new keepalive. |
| H2 | The shorter keepalive causes more connections to be reopened, adding setup time to requests. | possible | Right service and right timing, with a plausible mechanism, but no connection or handshake data was found. It would be refuted if latency stays high with the old keepalive on the new image. |
| H3 | The two changes cause the slowdown only in combination. | possible | Both were deployed before the first abnormal hour, and no data shows either running alone for long enough to judge. |
| H4 | A traffic surge overloaded the service. | refuted | Request count matches the expected value for the hour. |
| H5 | Late or failed upstream feature data slowed the service. | unlikely | Feature builds succeeded with row counts similar to earlier runs, and no upstream metric was flagged as abnormal. |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-09T12:43:00Z | Commit f5699b700d ("Update serving runtime image") on eta-serving-api | [E14](#e14) |
| 2026-11-09T12:50:00Z | Commit dd5b6b1cee ("Tune request handling") on eta-serving-api | [E15](#e15) |
| 2026-11-09T13:00:00Z | eta-serving-api: p95_latency_ms leaves its normal range during this hour | [E2](#e2) |
| 2026-11-09T15:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 8 email, 7 person.
- 9 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e14"></a>**E14** change, 2026-11-09T12:43:00Z, `changes/commits.json:6`

```text
sha=f5699b700d; deployed_at=2026-11-09T12:43:00Z; service=eta-serving-api; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Update serving runtime image; files=deploy/eta-serving-api.yaml; diff=--- a/deploy/eta-serving-api.yaml
+++ b/deploy/eta-serving-api.yaml
@@
-image: serving:4.11.2
+image: serving:4.12.0
```

<a id="e15"></a>**E15** change, 2026-11-09T12:50:00Z, `changes/commits.json:7`

```text
sha=dd5b6b1cee; deployed_at=2026-11-09T12:50:00Z; service=eta-serving-api; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Tune request handling; files=config/eta-serving-api.yaml; diff=--- a/config/eta-serving-api.yaml
+++ b/config/eta-serving-api.yaml
@@
-keepalive_seconds: 75
+keepalive_seconds: 20
```

<a id="e2"></a>**E2** shift, 2026-11-09T13:00:00Z, `telemetry/metrics.csv (183 points)`

```text
eta-serving-api p95_latency_ms rose to 392 in the hour from 2026-11-09T14:00:00Z, when about 120 was expected. It first left its normal range in the hour from 2026-11-09T13:00:00Z (deviation score 48, normal is below 6)
```

<a id="e35"></a>**E35** shift, 2026-11-09T14:00:00Z, `telemetry/metrics.csv (183 points)`

```text
eta-serving-api request_count is 5,134 at 2026-11-09T14:00:00Z, inside its normal range (expected about 5,131, deviation score 0.0)
```

<a id="e36"></a>**E36** shift, 2026-11-09T14:00:00Z, `telemetry/metrics.csv (183 points)`

```text
eta-serving-api error_rate is 0.001206 at 2026-11-09T14:00:00Z, inside its normal range (expected about 0.001622, deviation score 1.2)
```

<a id="e44"></a>**E44** run, 2026-11-09T13:24:16Z, `telemetry/runs.jsonl:309`

```text
run_id=run-90ec26f3; pipeline=build-eta-features; start=2026-11-09T13:24:16Z; end=2026-11-09T13:26:16Z; state=success; rows_written=10402; attempt=1
```

<a id="e43"></a>**E43** run, 2026-11-09T14:26:13Z, `telemetry/runs.jsonl:314`

```text
run_id=run-e29b90ee; pipeline=build-eta-features; start=2026-11-09T14:26:13Z; end=2026-11-09T14:27:37Z; state=success; rows_written=10347; attempt=1
```

<a id="e1"></a>**E1** doc, 2026-11-09T15:02:00Z, `signal.json:1`

```text
eta-serving-api p95_latency_ms is 392.4, above the alert threshold of 294.5
```

<a id="e45"></a>**E45** run, 2026-11-09T12:25:14Z, `telemetry/runs.jsonl:304`

```text
run_id=run-e61dd960; pipeline=build-eta-features; start=2026-11-09T12:25:14Z; end=2026-11-09T12:27:12Z; state=success; rows_written=10725; attempt=1
```

<a id="e38"></a>**E38** metric, 2026-11-09T14:00:00Z, `telemetry/metrics.csv:7498`

```text
timestamp=2026-11-09T14:00:00Z; component=mart.eta_features; metric=freshness_minutes; value=13.867
```

## Provenance

- Reasoner: claude-code, model claude-opus-5-6
- Tool calls: 36, of which 10 by the second opinion. Evidence retrieved: 57, shown above: 10.
- Case fingerprint, same before and after the run: `4284f7910a969eec`
- Package fingerprint: `fb77a8a1a76c0e5f`
