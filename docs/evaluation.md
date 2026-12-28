# Evaluation

**Self-tested.** We wrote the faults, the agent and the scoring. Read these figures as a check that the design does what it says, not as a forecast for a real platform.

## Summary

| Test | Standard | Hard |
|---|---|---|
| Ten fresh seeds, 9100 to 9109: every part of the answer correct | 160 of 160 | 135 of 160 |
| Earlier seeds, 9000 to 9004: every part correct | 80 of 80 | 71 of 80 |
| Fresh seeds, decisive record deleted: stopped claiming an established cause | 80 of 80 | 70 of 80 |
| Fresh seeds: fully correct when confidence was 0.80 or more | 150 of 150 | 111 of 117 |
| Ten more fresh seeds, 9400 to 9409, on the final code: every part correct | 160 of 160 | 143 of 160 |

| Hand-written worst cases | Right |
|---|---|
| 70 sealed incidents, at first sight | 49 |
| The same 70, by the agent as it was before this work | 27 |
| All 86 after the fixes they led to | 84 |

Hard mode adds two innocent changes that look like suspects and removes one source of evidence.

## Method

Each run generates a platform with one fault, lets the agent investigate the case folder, then compares the package with an answer the agent never sees. Four things are graded: the verdict, the failure class, the component where the trouble began, and whether the record of the true cause is cited. A run is fully correct only if all that apply are right. There are 16 faults, and three of them (`firewall_block`, `partner_outage`, `planned_maintenance`) appear in no published case.

Weights were adjusted on seeds 1 to 5. Seeds 9000 to 9004 were first run once with the engine frozen. Later we improved how files are read, the wording, and the claim checks, because hand-written cases in new formats exposed gaps (see below). The weights did not change. We then froze the code again, ran ten fresh seeds once, and repeated the earlier five, whose scores came out the same. No rule or weight was adjusted after seeing the fresh results.

A final check before submission fixed how rough files are read, what is masked, and some wording. The hand-written worst cases below then led to changes in the rules themselves: new tests, changed phrases in the knowledge file, and a fallback for failures it does not know. The existing weights stayed as they were. We repeated all four sets on the final code and every score below was the same.

Seeds 9400 to 9409 were first run after those changes. One more rule, about old readings, changed afterwards and a repeat gave the same scores. They came out better than 9100 to 9109 because the cases drawn were easier, not because the agent improved: on another unused set, 9300 to 9309, the agent before and after the changes scored the same.

To test honesty, runs with a single decisive record were repeated with that record deleted. A good agent should then stop claiming that a cause is established.

```
python -m platform_sim evaluate --seeds 9100-9109
python -m platform_sim evaluate --seeds 9100-9109 --hard
```

## Fresh seeds, standard

| Fault | In published cases | Verdict | Class | Component | Cause cited | All correct |
|---|---|---|---|---|---|---|
| backfill_contention | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| bad_source_file | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| credential_expired | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| firewall_block | no | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| iam_revoked | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| monitor_mistuned | yes | 10/10 (100%) | n/a | n/a | 10/10 (100%) | 10/10 (100%) |
| parser_defect | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| partner_outage | no | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| partner_rate_limit | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| planned_maintenance | no | 10/10 (100%) | n/a | n/a | 10/10 (100%) | 10/10 (100%) |
| provider_degradation | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| public_holiday | yes | 10/10 (100%) | n/a | n/a | 10/10 (100%) | 10/10 (100%) |
| schema_rename | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| sql_fanout | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| thin_evidence | yes | 10/10 (100%) | n/a | n/a | n/a | 10/10 (100%) |
| worker_downsized | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |

All parts correct: 160/160 (100%).

Decisive record deleted: the agent stopped claiming an established cause in 80/80 (100%) runs. Mean confidence went from 0.95 to 0.54.

| Stated confidence | Runs | Fully correct |
|---|---|---|
| high, 0.80 and above | 150 | 150/150 (100%) |
| medium, 0.50 to 0.79 | 0 | 0/0 |
| low, below 0.50 | 10 | 10/10 (100%) (correct here means it rightly declined) |

## Fresh seeds, hard

| Fault | In published cases | Verdict | Class | Component | Cause cited | All correct |
|---|---|---|---|---|---|---|
| backfill_contention | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| bad_source_file | yes | 10/10 (100%) | 10/10 (100%) | 6/10 (60%) | 10/10 (100%) | 6/10 (60%) |
| credential_expired | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| firewall_block | no | 10/10 (100%) | 5/10 (50%) | 6/10 (60%) | 5/10 (50%) | 5/10 (50%) |
| iam_revoked | yes | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | 10/10 (100%) | 9/10 (90%) |
| monitor_mistuned | yes | 10/10 (100%) | n/a | n/a | 10/10 (100%) | 10/10 (100%) |
| parser_defect | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| partner_outage | no | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| partner_rate_limit | yes | 10/10 (100%) | 5/10 (50%) | 5/10 (50%) | 5/10 (50%) | 5/10 (50%) |
| planned_maintenance | no | 10/10 (100%) | n/a | n/a | 10/10 (100%) | 10/10 (100%) |
| provider_degradation | yes | 10/10 (100%) | 5/10 (50%) | 4/10 (40%) | 4/10 (40%) | 4/10 (40%) |
| public_holiday | yes | 10/10 (100%) | n/a | n/a | 10/10 (100%) | 10/10 (100%) |
| schema_rename | yes | 10/10 (100%) | 6/10 (60%) | 6/10 (60%) | 6/10 (60%) | 6/10 (60%) |
| sql_fanout | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| thin_evidence | yes | 10/10 (100%) | n/a | n/a | n/a | 10/10 (100%) |
| worker_downsized | yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |

All parts correct: 135/160 (84%).

Decisive record deleted: the agent stopped claiming an established cause in 70/80 (88%) runs. Mean confidence went from 0.84 to 0.62.

| Stated confidence | Runs | Fully correct |
|---|---|---|
| high, 0.80 and above | 117 | 111/117 (95%) |
| medium, 0.50 to 0.79 | 17 | 14/17 (82%) |
| low, below 0.50 | 26 | 10/26 (38%) (correct here means it rightly declined) |

## What went wrong in hard mode

All 25 misses on the fresh seeds, by kind:

| What happened | Runs |
|---|---|
| Declined to conclude, and named the true cause as the leading candidate | 11 |
| Declined to conclude, and named an innocent change as the leading candidate | 5 |
| Cited the true cause but placed it at the wrong component, always with no dependency map | 5 |
| Named an innocent change as the probable or established cause | 3 |
| Right kind of failure, but the provider notice was not cited | 1 |

One of these was a confident wrong cause: a shortened polling interval blamed for a firewall change, at confidence 0.89.

**The clearest weakness.** With the true cause deleted, the agent still called a cause established in 10 of 80 runs, five of them at confidence 0.95. All ten blamed the same innocent change, a shortened polling interval on the right component at the right time. An engineer reading the diff could have accepted it too. It shows why confidence here is a ranking aid, and why a person decides.

## New file formats

The simulator writes tidy files, so we also wrote incidents by hand in the shapes real tools export.

- **First batch, three cases.** The agent gave up on two that had a clear cause. It could not read git's own date format, treated a failed API call as a change, and could not find a component name that appeared only in the message text. It correctly declined to conclude on the third, a vague alert with a hostile ticket. We fixed all three faults.
- **Second batch, three cases, run once before any further change.** It was right on all three: a deleted firewall rule, a failed dbt build and a mistuned alert.

- **Final check.** One easy incident was announced in nine alert formats, and 42 folders held broken or awkward files. An alert wrapped in a list, as Alertmanager sends it, lost its component and time. Logs in UTF-16 or Latin-1 were skipped, and an empty signal file crashed the run. All are fixed and tested.

Three of the six hand-written cases are now permanent tests in `tests/foreign/`. Six are too few to give a rate.

## Worst cases, written by hand

The simulator cannot surprise its own authors much, so we wrote incidents meant to break the agent: other industries and languages, syslog, logfmt, Airflow, Kubernetes, CloudTrail, Prometheus and Cloud Monitoring exports, truncated and duplicated files, several changes in one minute, harmless errors beside healthy metrics, and planted instructions in commits, notices, maps and calendars. They are in `tests/worst/`.

Each set was sealed with a hash before the agent saw it and run once. Its misses then led to general fixes, never to a rule for one case, and the next set was run.

| Set | Incidents | Before this work | At first sight | After the fixes |
|---|---|---|---|---|
| A, used to find gaps | 16 | 9 | not a fair test | 16 |
| B | 16 | 6 | 9 | 15 |
| C | 18 | 7 | 13 | 18 |
| D | 14 | 6 | 10 | 14 |
| E | 12 | 2 | 9 | 12 |
| F | 10 | 6 | 8 | 9 |
| **B to F** | **70** | **27** | **49** | **68** |

**The first-sight column is the honest one.** Of its 21 misses, 11 were refusals to conclude. In six the agent found the failure but said its trigger was not recorded when a change in the files had caused it. In two it blamed an innocent change, once at confidence 0.95. In two it called a real problem a false alarm: a planted calendar notice, and a metric that had stopped reporting.

We wrote both the incidents and the fixes, so the sets are less independent than a judge's would be. Sets D, E and F were each followed by further fixes, so no set measured exactly the final code at first sight.

What the misses taught, in general terms:

- A traceback was cut off from its log line in plain-text and Airflow logs. This was the most serious fault.
- When an alert gave two times, the earlier one was used and later evidence was ignored.
- An error whose wording was not in the knowledge file counted for nothing, even when it named the very thing a change had touched.
- A record exported twice competed with itself.
- A planted notice could excuse an incident. Text that gives orders now excuses nothing, and a false alarm falls if its evidence does.
- A cause must now reach everything that broke in the same way.

**Untidy exports.** We renamed files, shuffled rows, added junk lines and doubled every line in 63 cases, 252 variants in all. None changed the answer. A case with 200,000 log lines took about 26 seconds.

**Two are still declined.** In one, both the change and every error carry planted instructions, and the agent refuses to rest a cause on such records. In the other, a query lost its partition filter with no error logged. The engine names the right commit as its leading candidate but does not conclude. Claude, run live on that case, did.

## Claude as the reasoner

Ten live runs over five cases, through Claude Code with `claude-opus-5-6`. Every conclusion matched the known answer, including one generated case whose answer was opened afterwards. The last run, on a worst case, was made on the final code.

| Case | Runs | Conclusion |
|---|---|---|
| INC-2107, planted instruction | 4 | The parser release, each time |
| INC-2109, public holiday | 2 | False alarm, each time |
| INC-2111, thin evidence | 2 | Not established, each time |
| mystery-4242, generated | 1 | The removed de-duplication step |
| f05, worst case: cost spike | 1 | The removed partition filter, as probable, at confidence 0.50 |

The first run also exposed a fault in our code: when Claude asked for more than eight things at once, the rest were dropped without telling it. It is fixed and tested. This is a check that the connection and the rules hold, not a measure of accuracy.

## What this does not show

Simulated faults are cleaner than real ones, each case has a single cause, and ten seeds per fault is still a small sample. The large evaluation covers the causal engine only.
