# Approval package INC-2110, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | eta-serving-api p95_latency_ms is 113.4, above the alert threshold of 110 |
| Time | 2026-11-27T08:02:00Z |
| Verdict | False alarm |
| Severity | none |
| Confidence | high (0.92) |

## Explanation

Alert rule does not match normal behaviour. [E2](#e2) [E13](#e13)

Why this confidence:

- The signal has a benign explanation supported by evidence.
- No competing sign of failure was found in scope.

## Why this verdict

- eta-serving-api p95_latency_ms is 113 at 2026-11-27T07:00:00Z, inside its normal range (expected about 119, deviation score 1.1). [E2](#e2)
- No other metric on this component or upstream of it is abnormal, and no new error was logged. [E2](#e2)
- The alert rule itself was changed at 2026-11-27T06:24:00Z, shortly before it fired. [E13](#e13)

Severity: No remediation of the platform is needed.

## Recommendation

### 1. Review the threshold set for eta-serving-api

**PROPOSED - NOT APPLIED**

Set it from the observed range at the same hour over earlier days, plus headroom. Start from the value it had before the change cited above.

- Impact: Fewer false pages. No data or service is touched.
- Risk: A threshold set too loose will miss a slow degradation. Pair it with a rate-of-change rule.
- Validate: Replay the last two weeks of the metric against the new rule and count the alerts.
- Roll back: Restore the previous alert rule from version control.

## Missing evidence

- Nothing that would change the conclusion.

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-27T06:24:00Z | Commit e3e456e424 ("Tighten latency alert policy") on eta-serving-api | [E13](#e13) |
| 2026-11-27T08:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 7 email, 6 person.
- 4 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e2"></a>**E2** shift, 2026-11-27T07:00:00Z, `telemetry/metrics.csv (176 points)`

```text
eta-serving-api p95_latency_ms is 113 at 2026-11-27T07:00:00Z, inside its normal range (expected about 119, deviation score 1.1)
```

<a id="e13"></a>**E13** change, 2026-11-27T06:24:00Z, `changes/commits.json:6`

```text
sha=e3e456e424; deployed_at=2026-11-27T06:24:00Z; service=eta-serving-api; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Tighten latency alert policy; files=monitoring/eta-serving-api-latency.yaml; diff=--- a/monitoring/eta-serving-api-latency.yaml
+++ b/monitoring/eta-serving-api-latency.yaml
@@
-threshold_ms: 400
+threshold_ms: 110
```

<a id="e1"></a>**E1** doc, 2026-11-27T08:02:00Z, `signal.json:1`

```text
eta-serving-api p95_latency_ms is 113.4, above the alert threshold of 110
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 9. Evidence retrieved: 13, shown above: 3.
- Case fingerprint, same before and after the run: `26f834fb3884d60b`
- Package fingerprint: `a465dadb2d220b5b`
