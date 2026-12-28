# Exhibit: design

Team MindMatrix. IITM FedEx SMART Center Hackathon, Level 2, Shaastra 2027.

## 1. The idea

An incident report is only as useful as the engineer's trust in it. A fluent explanation that cites nothing has to be investigated again. Exhibit therefore treats an investigation like a case file: each piece of evidence the agent retrieves gets an exhibit number, each claim cites exhibits, and a separate check removes any claim its exhibits do not support. The engineer can follow every sentence back to a file and line.

Three commitments follow:

- **The agent advises.** It has no tool that writes, and it stops when the package is ready.
- **Ignorance is an answer.** "Unknown cause" competes with every hypothesis, and wins when evidence is thin.
- **Principles, not incidents.** The code contains no table, job or past incident by name.

## 2. How it works

```
 case folder        read-only tools        reasoner            checks           person
+-------------+    +---------------+    +-------------+    +-------------+    +----------+
| signal      |    | metrics, logs |    | causal      |    | cited?      |    | approve  |
| logs        | -> | changes, runs | -> | engine, or  | -> | unchanged?  | -> | reject   |
| metrics     |    | topology      |    | Claude plus |    | quoted      |    | send     |
| changes ... |    | coverage ...  |    | the engine  |    | exactly?    |    | back     |
+-------------+    +---------------+    +-------------+    +-------------+    +----------+
  masked and         every result         tests that         failed claims      recorded in
  flagged on         gets an exhibit      try to refute      are removed        a hash chain
  loading            number               each cause         and listed
```

| Stage | What happens | What comes out |
|---|---|---|
| Observe | Compare metrics with their own seasonal history; read the signal | Real incident, false alarm or inconclusive; severity |
| Investigate | Walk upstream to the first broken link; gather changes, errors, notices and gaps in the logs | Hypotheses, timeline, dependencies |
| Diagnose | Put every hypothesis through the same tests | Root cause, causal chain, confidence |
| Impact | Measure every component downstream of the failure, on all branches | Who is hit directly, who through them, who was checked and is normal, who was not measured |
| Recommend | Choose proposals for the failure class. A repair such as a rebuild needs evidence of the damage it repairs | Proposals marked "not applied", with place, prerequisite, impact, risk, validation and rollback |
| Package | Check every claim, write the files, stop | A package waiting for a decision |

**Loading.** Files are recognised by the shape of their contents, so a case from another platform needs no adapter. Six hand-written cases in other formats test this, including a Cloud Logging export and Kubernetes logs. Secrets and personal data are masked as records load, before any reasoner sees them.

**Two reasoners, one set of rules.** The default causal engine is deterministic, needs no model and gives the same package every time. Claude can take its place, using the same twelve read-only tools and facing the same checks. The engine then investigates separately. If the two disagree, including on which change is to blame, confidence is capped at 0.50 and the page shows both views side by side. If Claude runs out of turns or time (20 minutes), the engine finishes the case and the package says so. In live runs the difference is one of depth: on INC-2107 Claude reached the same cause and also noticed that the rejected timestamps are dated weeks ahead, which matters before any replay.

## 3. How a cause is judged

Every recent change, provider notice, new error and odd data profile becomes a hypothesis. Most tests exist to rule it out.

| Test | Question | Effect on score |
|---|---|---|
| Timing | Did it come before the first sign of trouble? | +2 to -8 |
| Position | Is it at or upstream of the first broken link? | +2 to -6 |
| Mechanism | Could it produce this kind of failure? | +2.5 to -3 |
| Specific link | Do the errors name the thing that changed? | +3 or 0 |
| Direction | Did it push towards the failure or away from it? | +2 to -4 |
| Prior occurrence | Was this already happening before? | +0.5 to -4 |
| Contrast | Are the inputs normal? Did anything it cannot reach fail the same way? | +2 to -2 |
| No change needed | Does the error state its own cause, with no change to explain it? | +1 or 0 |

An unknown cause starts at 4.0. Scores become a confidence, which is then capped where a known weakness applies:

| Weakness | Cap |
|---|---|
| Nothing observed ties the cause to the failure | 0.45 |
| It is known what broke but not what set it off | 0.62 |
| Right kind of change, right time, nothing singles it out | 0.65 |
| Several components misbehave and no dependency map was supplied | 0.65 |
| All support comes from one kind of evidence | 0.80 |
| Any conclusion drawn from records alone | 0.95 |

A cause is called established from 0.70 and probable from 0.50. Below that, the package says the root cause is not established and lists the evidence to collect. The weights are our judgement, not learned values, and confidence is a ranking aid rather than a probability.

## 4. The rules, and what enforces them

| Rule | Enforcement | Proof |
|---|---|---|
| Never change anything | No writing tool exists. A runtime guard refuses file writes, process launches and connections while the agent investigates. The case folder is hashed before and after | Tests attempt each kind of change |
| Stop for a person | Only the review page and terminal command can record a decision. The person gives a name and types the case number. Piped input is refused | Gate tests |
| Cite real evidence | Each exhibit must have been retrieved, still match its source or recompute to the same result, contain the quoted words, and hold the figures, times and commit ids claimed. A claim may not name a component its evidence has nothing to do with, and a cause may not come after its effect | Tests feed it false claims |
| No hard-coding | Simulated names, faults and answers live outside the agent | A test scans the agent for them; others run each fault on a differently named platform |
| Evidence is data | Text that addresses an AI is flagged and cannot support a claim. For Claude, evidence is fenced with a random marker | A planted instruction leaves the diagnosis unchanged |
| Protect secrets | Masking on load, before any reasoner, file or screen | Tests search all output for the planted secrets |

Two layers matter for planted instructions. Flagging is helpful but can miss a new phrasing. The stronger protection is structural: whatever a log line says, the agent has no tool that could obey it.

**After the decision.** Approval records consent and does nothing else; an engineer carries out the change through the usual process. Rejecting needs a reason. Asking for further investigation can rule out an explanation. The next revision obeys it and shows both conclusions side by side. Decisions are linked by hash to each other and to the exact package reviewed, so a later edit to either shows. Deleting the whole log would not.

## 5. The simulated platform

The simulator models 18 connected components in the style of Google Cloud (Pub/Sub, Dataflow, BigQuery, Composer, Cloud Run, Cloud Storage) over 192 hours, with daily and weekly rhythm, harmless background errors and unrelated changes. A fault alters the model and its effects flow downstream. Sixteen faults cover all nine failure classes in the brief, plus false alarms and thin evidence. Three name sets (parcel, retail, energy) change the business without changing the physics.

A seed fully determines a case, so a judge can choose any number, watch the agent investigate, and then open the sealed answer.

## 6. Results

**Self-tested: we wrote the faults, the agent and the scoring.** After the last change the code was frozen and run once on ten fresh seeds, 9800 to 9809. Three of the sixteen faults appear in no published case.

| Causal engine, fresh seeds | Standard | Hard |
|---|---|---|
| Verdict, class, component and cited cause all correct | 159 of 160 | 144 of 160 |
| Stopped claiming an established cause when the decisive record was deleted | 80 of 80 | 78 of 80 |
| Correct when confidence was 0.80 or more | 149 of 149 | 107 of 107 |

Hard mode adds two innocent changes that look suspicious and removes one source of evidence. In 8 of the 16 misses the agent declined to conclude. In the other 8 it cited the true cause but placed it at the wrong component, having no dependency map. The clearest weakness: with the true cause deleted, it can still call an innocent change the established cause, in 2 of 80 runs here and 8 of 80 on an earlier set.

**Worst cases.** We wrote 86 hostile incidents by hand and sealed 70 before the agent saw them. It was right on 49 of the 70 at first sight, against 27 for the version before, and on 84 of the 86 after general fixes. The first-sight figure is the fair guide to a new incident.

Claude was run live eleven times over five cases and matched the known answer each time. That checks the connection and the rules, not accuracy. `docs/evaluation.md` has every table.

## 7. Extending it

| To add | Do this |
|---|---|
| An incident | Put its files in a folder with a signal |
| A failure class | Add a block to `failure_classes.toml`: typical errors, changes, metrics and proposals |
| A model | Write a class with `start` and `send` in `providers.py` |
| A live platform | Export its logs, metrics and changes to a folder using a read-only identity |

## 8. Limits and next steps

- There is no live Google Cloud connector. The next step is a read-only exporter, which would leave the agent itself unchanged.
- The claim check compares names, figures, times and quotes. It cannot judge meaning, so a vague false sentence about the right component could pass. The person is the last check.
- A service-level breach is judged only when the case supplies the limit. Without one, the package says so.
- One root cause is reported per incident. Two independent faults at once would show as a leading cause and a rival.
- Weights should be calibrated on real, labelled incidents.
- The runtime guard protects against mistakes in our code. It is not a sandbox for hostile native code, and the agent never runs code found in evidence.
- Claude has been run live through Claude Code only, on five cases. The 13 published packages come from the causal engine.
