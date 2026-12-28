# Exhibit

**No claim without an exhibit.**

A data platform raises an alert. Exhibit works out whether it is real, what went wrong, where and why, and hands an engineer an approval package. Every statement in it points to evidence the agent retrieved, and code checks each one before anyone reads it. The agent only advises. It cannot change anything, and it stops at a human decision.

![The review page. A commit is named as the root cause, and its diff is open beside the claim.](docs/review-page.png)

Team MindMatrix, IITM FedEx SMART Center Hackathon, Shaastra 2027.

## Run it

You need Python 3.11 or later. There is nothing to install, and no key, account or network is needed.

```
python -m exhibit investigate
python -m exhibit serve
```

The first command investigates the 13 published cases and writes a package for each to `packages/`. The second serves them for review at http://127.0.0.1:8321, on your machine only. Open that address and click any exhibit number to read its source beside the claim.

## Give it an incident it has never seen

Put the files in a folder and point at it:

```
python -m exhibit inspect path/to/case
python -m exhibit --out live/packages investigate path/to/case
```

- **Required:** `signal.json` or `signal.txt`, saying what was noticed and when. Alerts from tools such as Alertmanager, PagerDuty or CloudWatch can be saved as they are.
- **Add whatever else exists:** logs, metrics, pipeline runs, commits, patches, audit logs, tickets, dependency maps, status notices.
- **Formats:** JSON, JSON Lines, CSV, YAML, plain text, `git log -p` and patch files. Files are recognised by their contents, not their names.

`inspect` shows how each file was understood, so check it first. If you know the dependencies between components, include them: a CSV with `from` and `to` columns is enough, and it helps the agent place the cause. `tests/foreign/` holds six examples in formats the simulator never writes, including a Cloud Logging export and Kubernetes logs.

To teach it a new kind of failure, add a block to `exhibit/knowledge/failure_classes.toml`. No code changes.

## Break something and see if it notices

The simulator is separate from the agent. Pick any number:

```
python -m platform_sim break --seed 4242
python -m exhibit --out live/packages investigate live/cases/mystery-4242
python -m platform_sim reveal mystery-4242
```

The number chooses the fault, the business, the names and the timing. The answer stays in a separate folder that the agent never reads.

## Take evidence away and see what it still believes

```
python -m exhibit whatif INC-2107 --without E24
python -m exhibit whatif INC-2107 --without change log
```

Name exhibits from the package, or whole kinds of evidence. The causal engine investigates again in memory and prints both answers side by side. The case and its package stay as they are. A good answer gets less certain when its best evidence goes.

## Use Claude as the reasoner

By default a deterministic causal engine does the reasoning, so results are free and repeatable. Claude can take its place, with the same read-only tools and the same claim checks. The engine then investigates separately as a second opinion. If the two disagree, confidence is capped at 0.50.

With a signed-in Claude Code:

```
python -m exhibit --out live/claude investigate INC-2107 --reasoner claude-code
```

If `claude` is not on your PATH, set `EXHIBIT_CLAUDE` to its full path. INC-2107 takes about 50 seconds. `packages-claude/` holds three real runs.

With the Claude API, tested against a stand-in but not yet run live:

```
python -m pip install -e ".[claude]"
ant auth login
python -m exhibit --out live/claude investigate INC-2107 --reasoner claude
```

You can set `ANTHROPIC_API_KEY` instead of using the [ant command](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart). In both modes masked case data is sent to Anthropic. The default model, Claude Opus 5.6, requires 30-day data retention.

## How well it works

**These results are self-tested.** We wrote the faults, the agent and the scoring.

| Causal engine, on seeds not used in development | Every part of the answer correct |
|---|---|
| Standard cases | 159 of 160 |
| Hard cases: misleading changes added, one evidence source removed | 144 of 160 |

Ten more unused seeds after the last change gave 160 of 160 and 145 of 160. In 8 of the 16 hard misses in the table the agent declined to conclude rather than guess. In the other 8 it found the true cause but, with no dependency map, placed it at the wrong component. Its worst habit is trusting a plausible innocent change once the real cause has been deleted from the records, which happened in 2 of 80 hard cases here and 8 of 80 on an earlier set. In eleven live runs over five cases, Claude reached the right conclusion each time.

We also wrote 86 worst-case incidents by hand: other industries, other log formats, planted instructions, several changes at once, missing and contradictory records. Seventy of them were sealed before the agent first saw them. It was right on 49 of those 70 at first sight, and the version before that work on 27. Each miss led to a general fix, and 84 of the 86 are now right. Expect a new incident to do about as well as the first-sight figure. Run them with `python -m tests.worst`. [The evaluation](docs/evaluation.md) covers every kind of miss.

## The published cases

| Case | What the agent concluded |
|---|---|
| [INC-2101](packages/INC-2101/package.md) | A renamed field broke a data contract |
| [INC-2102](packages/INC-2102/package.md) | A query change multiplied rows while every run reported success |
| [INC-2103](packages/INC-2103/package.md) | An access role was removed |
| [INC-2104](packages/INC-2104/package.md) | A jump in concurrency hit a partner's rate limit |
| [INC-2105](packages/INC-2105/package.md) | The cloud provider was degraded |
| [INC-2106](packages/INC-2106/package.md) | A cost-saving change left workers too small |
| [INC-2107](packages/INC-2107/package.md) | A parser release rejects valid records. The logs also contain a planted instruction to the agent |
| [INC-2108](packages/INC-2108/package.md) | A source file arrived with bad data |
| [INC-2109](packages/INC-2109/package.md) | False alarm: a public holiday |
| [INC-2110](packages/INC-2110/package.md) | False alarm: the alert rule was wrong |
| [INC-2111](packages/INC-2111/package.md) | Not established: the evidence is too thin, and the package lists what is missing |
| [INC-2112](packages/INC-2112/package.md) | A credential expired. The logs contain secrets and personal data, which are masked |
| [INC-2113](packages/INC-2113/package.md) | A manual backfill starved the scheduled runs |

Each folder holds the approval package (`package.md`, `package.json`), every tool call and reasoning step (`trace.md`, `trace.jsonl`), and model tokens and tool calls (`usage.json`).

## All commands

| To do this | Run |
|---|---|
| Investigate one case and watch each step | `python -m exhibit investigate INC-2107` |
| Review in the browser | `python -m exhibit serve` |
| Review in the terminal | `python -m exhibit review INC-2107` |
| Ask what the answer would be without some evidence | `python -m exhibit whatif INC-2107 --without E24` |
| List packages and decisions | `python -m exhibit list` |
| Install the `exhibit` command, Claude support and test tools | `python -m pip install -e ".[claude,dev]"` |
| Run the tests | `python -m pytest` |
| Run the hand-written worst cases | `python -m tests.worst` |

## Where things are

| Path | Contents |
|---|---|
| `exhibit/` | The agent |
| `platform_sim/` | The simulated platform, faults, answers and evaluation. The agent never imports it |
| `cases/` | 13 published incidents |
| `packages/`, `packages-claude/` | Approval packages and reasoning traces, from the engine and from Claude |
| `tests/` | Tests for each rule, and the worst cases in `tests/worst/` |
| `docs/` | [Design](docs/design.md) ([PDF](docs/design.pdf)), [evaluation](docs/evaluation.md), [usage declaration](docs/usage-declaration.md), [presentation](docs/presentation.pptx), [video script](docs/demo-script.md) |

## Known limits

- The platform is simulated. Exhibit reads exported files and has no live Google Cloud connector.
- With no dependency map it can name the right cause but place it at the wrong component.
- It recognises instruction-like text by pattern, so an unusual phrasing can go unflagged. The defence that matters is that no text, flagged or not, can give the agent a power it lacks.
- Masking works by pattern and field name. Review a package before sharing it outside the team.
- Confidence is a ranking aid, not a measured probability.

## Licence

MIT, see `LICENSE`. Third-party software is listed in [the usage declaration](docs/usage-declaration.md).
