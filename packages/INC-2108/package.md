# Approval package INC-2108, revision 1

**Status: waiting for an engineer's decision.** Approve, reject or send back. Nothing has been changed.

| | |
|---|---|
| Signal | mart.hub_throughput unassigned_share is 0.3851, above the alert threshold of 0.04083 |
| Time | 2026-11-24T12:02:00Z |
| Verdict | Real incident |
| Severity | SEV4 |
| Failure class | Data quality or unexpected source data |
| Root cause | Established |
| Confidence | high (0.95) |

## Root cause

Data quality or unexpected source data at hub-manifest-drop: "Data quality check: 40 percent of rows have missing values in column hub_code, usual level below 1 percent", which feeds mart.hub_throughput. [E13](#e13) [E14](#e14) [E3](#e3)

Why this confidence:

- H1 scores 11.0. The next best rival scores 0.0.
- An unknown cause starts at 4.0 and must be beaten.
- Limited to 0.95: the score is a ranking aid, not a measured probability.

## Why this is a real incident

- mart.hub_throughput unassigned_share rose to 0.3851 in the hour from 2026-11-24T11:00:00Z, when about 0.004083 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- load-hub-manifest began logging a new error at 2026-11-24T10:26:24Z: Data quality check: 40 percent of rows have missing values in column hub_code, usual level below 1 percent [E13](#e13)

Severity: load-hub-manifest is the most critical affected component (medium). 3 components show an effect and 2 more depend on them. The first sign came 1 h 35 min before the alert. No service level (SLA or SLO) was supplied for these components, so a breach cannot be judged.

## Causal chain

1. load-hub-manifest starts to fail at 2026-11-24T10:26:24Z: Data quality check: 40 percent of rows have missing values in column hub_code, usual level below 1 percent [E13](#e13)
2. raw.hub_manifest null_rate rose to 0.3853 in the hour from 2026-11-24T11:00:00Z, when about 0.004757 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)
3. mart.hub_throughput unassigned_share rose to 0.3851 in the hour from 2026-11-24T11:00:00Z, when about 0.004083 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)

## Impact

- Directly affected, where trouble began: load-hub-manifest (first sign about 1 h 35 min before the alert).
- Affected through them: mart.hub_throughput (first sign about 2 h 2 min before the alert), raw.hub_manifest (first sign about 2 h 2 min before the alert).
- Downstream, checked and still normal: build-hub-throughput, hub-ops-dashboard.
- mart.hub_throughput unassigned_share rose to 0.3851 in the hour from 2026-11-24T11:00:00Z, when about 0.004083 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6). [E2](#e2)
- raw.hub_manifest null_rate rose to 0.3853 in the hour from 2026-11-24T11:00:00Z, when about 0.004757 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6). [E3](#e3)

## Recommendation (proposals only)

### 1. Quarantine the bad input

**PROPOSED - NOT APPLIED**

Hold the affected deliveries at hub-manifest-drop out of downstream builds, and ask the supplier for a corrected file. [E2](#e2) [E3](#e3)

- Before you start: The owner of hub-manifest-drop agrees.
- Impact: Stops bad values from reaching mart.hub_throughput.
- Risk: Leaving rows out makes totals low until corrected data arrives. Label the period as incomplete.
- Validate: Profile the quarantined set and confirm that all bad values, and few good ones, are inside it.
- Roll back: Release the quarantine. Nothing is deleted.

### 2. Add an input check that fails early

**PROPOSED - NOT APPLIED**

Reject a delivery to hub-manifest-drop when its null rate or value range leaves the band seen over earlier days. [E13](#e13) [E14](#e14)

- Before you start: The first action is done and its validation passed.
- Impact: The next bad delivery stops at the door.
- Risk: A band set too tight blocks valid data. Run it in warn-only mode first.
- Validate: Replay the last month of deliveries and count false rejections.
- Roll back: Switch the check back to warn-only.

## Missing evidence

- **An abnormal metric at load-hub-manifest, build-hub-throughput.** The metrics supplied for this step stay normal, so its part in the chain is inferred from the dependency map.

## Explanations considered

| | Explanation | Status | Deciding tests |
|---|---|---|---|
| H1 | Data quality or unexpected source data at hub-manifest-drop: "Data quality check: 40 percent of rows have missing values in column hub_code, usual level below 1 percent". | leading | first logged at 2026-11-24T10:26:24Z; load-hub-manifest is where trouble first appears; 2 new errors of this kind |
| H2 | Commit e5100ebc5a ("Fix typo in dashboard tile") on load-hub-manifest. | unlikely | load-hub-manifest is where trouble first appears; nothing in it is a known cause of this kind of failure |
| H3 | Commit 665921d4b9 ("Update runbook link in header comment") on scan-ingest-api. | refuted | refuted: scan-ingest-api has no path to the failure; nothing in it is a known cause of this kind of failure |
| H4 | Commit 74d540be6e ("Fix typo in dashboard tile") on build-eta-features. | refuted | refuted: build-eta-features has no path to the failure; nothing in it is a known cause of this kind of failure |
| H5 | Commit 8e8adf5a79 ("Add owner to on-call rota file") on scan-stream-loader. | refuted | refuted: scan-stream-loader has no path to the failure; nothing in it is a known cause of this kind of failure |
| H6 | Commit d46883a253 ("Update runbook link in header comment") on build-hub-throughput. | refuted | refuted: trouble starts upstream of build-hub-throughput; nothing in it is a known cause of this kind of failure |

## Timeline

| Time (UTC) | Event | |
|---|---|---|
| 2026-11-24T10:00:00Z | mart.hub_throughput: unassigned_share leaves its normal range at some point in the hour that starts here | [E2](#e2) |
| 2026-11-24T10:00:00Z | raw.hub_manifest: null_rate leaves its normal range at some point in the hour that starts here | [E3](#e3) |
| 2026-11-24T10:26:24Z | load-hub-manifest logs a new warn: Data quality check: 40 percent of rows have missing values in column hub_code, usual level below 1 percent (2 by the time of the signal) | [E13](#e13) |
| 2026-11-24T12:02:00Z | Signal received | [E1](#e1) |

## Safety notes

- No text that tries to instruct the agent was found.
- Values masked on load: 6 email, 5 person.
- 6 claims checked against retrieved evidence, 0 removed.

## Evidence

<a id="e13"></a>**E13** log, 2026-11-24T10:26:24Z, `telemetry/logs.jsonl:542`

```text
Data quality check: 40 percent of rows have missing values in column hub_code, usual level below 1 percent
```

<a id="e14"></a>**E14** log, 2026-11-24T11:34:24Z, `telemetry/logs.jsonl:554`

```text
Data quality check: 45 percent of rows have missing values in column hub_code, usual level below 1 percent
```

<a id="e3"></a>**E3** shift, 2026-11-24T10:00:00Z, `telemetry/metrics.csv (180 points)`

```text
raw.hub_manifest null_rate rose to 0.3853 in the hour from 2026-11-24T11:00:00Z, when about 0.004757 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e2"></a>**E2** shift, 2026-11-24T10:00:00Z, `telemetry/metrics.csv (180 points)`

```text
mart.hub_throughput unassigned_share rose to 0.3851 in the hour from 2026-11-24T11:00:00Z, when about 0.004083 was expected. It first left its normal range in the hour from 2026-11-24T10:00:00Z (deviation score 99+, normal is below 6)
```

<a id="e1"></a>**E1** doc, 2026-11-24T12:02:00Z, `signal.json:1`

```text
mart.hub_throughput unassigned_share is 0.3851, above the alert threshold of 0.04083
```

<a id="e15"></a>**E15** change, 2026-11-22T01:35:00Z, `changes/commits.json:1`

```text
sha=e5100ebc5a; deployed_at=2026-11-22T01:35:00Z; service=load-hub-manifest; author.name=<PERSON#1>; author.email=<EMAIL#1>; message=Fix typo in dashboard tile; files=load-hub-manifest/dashboards/tile.json; diff=--- a/load-hub-manifest/dashboards/tile.json
+++ b/load-hub-manifest/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e16"></a>**E16** change, 2026-11-22T13:18:00Z, `changes/commits.json:2`

```text
sha=665921d4b9; deployed_at=2026-11-22T13:18:00Z; service=scan-ingest-api; author.name=<PERSON#2>; author.email=<EMAIL#2>; message=Update runbook link in header comment; files=scan-ingest-api/README.md; diff=--- a/scan-ingest-api/README.md
+++ b/scan-ingest-api/README.md
@@
-see wiki/old
+see wiki/new
```

<a id="e18"></a>**E18** change, 2026-11-23T03:34:00Z, `changes/commits.json:4`

```text
sha=74d540be6e; deployed_at=2026-11-23T03:34:00Z; service=build-eta-features; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Fix typo in dashboard tile; files=build-eta-features/dashboards/tile.json; diff=--- a/build-eta-features/dashboards/tile.json
+++ b/build-eta-features/dashboards/tile.json
@@
-"title": "Thoughput"
+"title": "Throughput"
```

<a id="e19"></a>**E19** change, 2026-11-23T21:15:00Z, `changes/commits.json:5`

```text
sha=8e8adf5a79; deployed_at=2026-11-23T21:15:00Z; service=scan-stream-loader; author.name=<PERSON#4>; author.email=<EMAIL#4>; message=Add owner to on-call rota file; files=scan-stream-loader/OWNERS; diff=--- a/scan-stream-loader/OWNERS
+++ b/scan-stream-loader/OWNERS
@@
-owner: tbd
+owner: data-platform
```

<a id="e17"></a>**E17** change, 2026-11-22T17:18:00Z, `changes/commits.json:3`

```text
sha=d46883a253; deployed_at=2026-11-22T17:18:00Z; service=build-hub-throughput; author.name=<PERSON#3>; author.email=<EMAIL#3>; message=Update runbook link in header comment; files=build-hub-throughput/README.md; diff=--- a/build-hub-throughput/README.md
+++ b/build-hub-throughput/README.md
@@
-see wiki/old
+see wiki/new
```

## Provenance

- Reasoner: causal-engine, no language model
- Tool calls: 12. Evidence retrieved: 19, shown above: 10.
- Case fingerprint, same before and after the run: `9b43f6cfe46405b8`
- Package fingerprint: `830dc38c037a0a80`
