# Usage declaration

## Models used by the agent

| | `packages/`, 13 cases | `packages-claude/`, 3 cases |
|---|---|---|
| Reasoner | Causal engine 1.0.0, deterministic code in this repository | Claude, through Claude Code 2.1.358 |
| Model | None | `claude-opus-5-6`, the default. Change it with `--model` |

The direct Anthropic API connection is also included. It is tested against a local stand-in and has **not** been run live.

## Totals

| Measure | `packages/` | `packages-claude/` |
|---|---|---|
| Model calls | 0 | 8 |
| Input tokens, not cached | 0 | 16 |
| Input tokens, written to cache | 0 | 73,331 |
| Input tokens, read from cache | 0 | 11,656 |
| Output tokens | 0 | 12,990 |
| Tool calls | 155 (8 to 13 per case) | 94, of which 28 by the second opinion |
| Cost at list price, as reported by Claude Code | none | 0.85 US dollars. The runs used a Claude Pro plan |

Eight other live runs were made while testing and are described in [the evaluation](evaluation.md). Their tokens are not in these totals.

The three packages in `packages-claude/` were made before the impact check covered every branch, so their lists of affected components can be too short. Their diagnoses are unaffected.

Each package's `usage.json` holds its own figures. A run with Claude records its calls, tokens and the model that answered in the same file.

## Prompts, seeds and configuration

| Item | Where or what |
|---|---|
| Prompt | `exhibit/prompts/investigator.md`, used only by the Claude reasoner |
| Weights, caps and thresholds | Top of `exhibit/engine.py` |
| Failure knowledge | `exhibit/knowledge/failure_classes.toml` |
| Published cases | Seeds and settings in `CATALOGUE`, `platform_sim/build.py`. `python -m platform_sim rebuild` recreates them |
| Evaluation | Seeds 1 to 5 for development, 9800 to 9809 for the headline results, 9900 to 9909 after the last change, and 9000 to 9004, 9100 to 9109, 9400 to 9409, 9600 to 9609 and 9700 to 9709 for earlier rounds |
| Claude settings | Effort `medium`, at most 16 turns, 12 requests per turn, 60 tool calls, 2 correction rounds and 20 minutes in all. No temperature or seed is sent, so its wording can vary between runs |

The causal engine uses no randomness. The same case gives an identical package.

## External services

None for the published packages, tests or evaluation. With `--reasoner claude` or `claude-code`, masked case data is sent to Anthropic. The review page runs on the local machine only.

## Software

| Software | Version used | Licence | Used for |
|---|---|---|---|
| Python | 3.14.0. Written for 3.11 or later, but run only on 3.14 | PSF | Everything |
| anthropic | 2.25.0 | Apache-2.0 | Optional Claude reasoner |
| pytest | 9.2.0 | MIT | Tests |
| reportlab | 5.2.0 | BSD | Making `docs/design.pdf` |
| python-pptx | 1.0.2 | MIT | Making `docs/presentation.pptx` |

The agent and simulator need only the Python standard library. No third-party code or data is copied into this repository.

## Data

All cases are synthetic. Names, addresses, keys and records are invented by the simulator or written by hand for the tests.

## AI assistance in building this project

The code, tests and documents were written with Claude Code, an AI coding assistant by Anthropic, directed by Team MindMatrix. This development use is separate from the agent totals above and was not metered in this repository.
