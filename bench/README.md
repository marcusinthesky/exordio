---
description: Compare blank Git and Exordio starters using pinned Zero2Repo cases.
---

# Zero2Repo comparison

See the [research report](research-report.md) for baseline findings and limits,
and the [experiment ledger](experiment-ledger.md) for controls and reproduction.

This pilot compares blank Git and prepared Exordio projects on four pinned
Zero2Repo cases using GPT-6 Luna, medium reasoning effort and the local
ChatGPT subscription. The host runs Pydantic Coder with tools in the case
container. Zero2Repo supplies the task, monitored solve and hidden judge.
Three repetitions per case and arm produce 24 attempts.

The Python image applies Zero2Repo's own audit installer to its prepared interpreter.
Preparation exercises an ordinary import and checks that the native monitor attributes
a controlled access to Python. The TypeScript pilot remains blocked because Bun accepts
an ES module import rejected by the native judge controls. Every selected
case/arm must pass its model-free smoke check before publication.

Preparation builds the language project at /app, initializes Git, installs
the pinned Devenv, and runs setup. The benchmark records campaign preparation
and agent solve times separately. The manifest freezes the [secondary review
rubric](rubric.md) before collection. Per-case results retain individual
repetitions, missing attempts, and invalid attempts.

## Prepare locally

Use native Linux x86-64 with Git, Python 3.13, uv and a local Docker daemon;
this pilot rejects emulation. Read the upstream repository and case-source terms
before running; the corpus is not vendored here. Preparation builds images and
may download dependencies, but makes no model calls.

From the Exordio root, after the ordinary contributor setup:

```bash
git clone https://github.com/Gradient-Data/Zero2Repo.git .cache/zero2repo
git -C .cache/zero2repo checkout c10b60ca3f2d9498a7e2dfea6b4a881037a0cccc
cp bench/config.example.json .cache/agentbench.json
```

The pilot fixes the subscription model and medium effort. Check host access with one model call
using `just bench subscription-smoke`.

```bash
just bench prepare .cache/agentbench.json .cache/campaigns/pilot
just bench run .cache/campaigns/pilot
```

The first command prepares the campaign; the second prints its execution plan.
Review the frozen model, CLI, template, prompts, image identities and budgets
before spending model tokens. Preparation time is separate from agent time.

### Go and Rust development campaign

The opt-in configuration selects Go `case013` (membundle) and Rust `case027`
(trisift). It runs three repetitions each for blank Git, native initialization
and Exordio, for 18 attempts. Native initialization uses `go mod init` or
`cargo init` with neutral names. All three arms use the same pinned
toolchain for their case. The two control arms have no access to the starter
archive in their containers. The template commit comes from `feat/go-support`
and includes both language starters.

```bash
git fetch origin feat/go-support
cp bench/config.go-rust.example.json .cache/agentbench-go-rust.json
just bench prepare .cache/agentbench-go-rust.json .cache/campaigns/go-rust
just bench run .cache/campaigns/go-rust
```

The second configuration presumes the same pinned `.cache/zero2repo` checkout
as the Python and TypeScript pilot. A configuration may select distinct
supported case IDs through `cases`. Omitting it keeps the original four cases.

Preparation tests and builds both generated starters offline under the native
monitor. It then checks that the unchanged upstream judge rejects every
unimplemented seed. Those controls check the starter toolchain and rejection
path. Proving successful native grading still requires an evaluator-owned
known-good control. Review raw case scores alongside separate Exordio-minus-blank
and Exordio-minus-native paired differences. These public cases are for
development and require independent tasks for a blind final holdout.

## Execute and inspect

Use your existing host Codex subscription login for the default model.
The agent container receives workspace tools. The controller handles
credentials and model requests. Subscription cost is reported as unknown.
A setup or infrastructure failure saves diagnostics and stops the schedule.

```bash
just bench run .cache/campaigns/pilot --execute
just bench report .cache/campaigns/pilot
```

`--execute` is required for model calls. Runs retain native submission, audit,
usage, logs and workspace artifacts. Re-running skips completed attempts with a
saved `trial.json`; an unfinished attempt directory stops execution rather than
being overwritten or silently retried. Preserve interrupted attempts and prepare
a new campaign for another trial. Changes to prompts, versions or budgets also
require a new campaign.

The native runner normally requires an explicit submission; it also judges work
when the agent times out. Hidden tests are withheld during the agent phase. The
judge receives the resulting `/app` in a fresh container with networking disabled.
This includes generated build outputs and installed dependencies: the judge does
not rebuild or reinstall the project from a source-only checkout. It is the native
acceptance boundary, not an additional clean-build reproducibility test.

## Read the results

The report separates accepted, failed, incomplete and invalid attempts. Retain
every planned repetition; interrupted or missing measurements must not disappear
from the denominator. Compare arms on the same cases, averaging repetitions
within each case before weighting cases equally. Unknown usage or cost remains
unavailable, never zero. Inspect native usage records when comparing efficiency.
Headline pass rates and the paired difference stay unavailable until every planned
attempt is valid and complete; observed rates and coverage counts remain visible.
Native review flags are reported without changing the upstream reward.
For new trials the native transcript log contains scanner-compatible tool
events and the adjacent `.pydantic.json` file preserves the original messages.
The adapter explicitly uses the native wall-clock budget without a Pydantic
response cap. Interrupted rounds retain recorded usage with an incomplete
flag. Reports include available executed test counts without grading details.

The report also gives each arm a standardized reference cost using the
[Artificial Analysis blended-price methodology](https://artificialanalysis.ai/methodology).
It assumes 70% cached input, 20% uncached input and 10% output. The pilot uses
fixed reference prices of $0.01, $0.10 and $0.50 per million tokens respectively.
These reproduce the estimates recorded in the Luna Python pilot transcripts.
The resulting reference rate is $0.077 per million total tokens for either arm,
so percentage differences track total token volume. `aa_reference_cost_usd`
is available for older campaigns with complete token totals. Subscription
charges remain unknown. To estimate cost for the observed mix, apply each
category price to its own token count from the transcripts.

Present comparisons in this order: agent solve time, AA-weighted tokens, then
evaluation scores (fully accepted submissions first, hidden checks passed second).
For AA-weighted tokens, report `aa_input_equivalent_tokens`: the reference
cost expressed in units of one uncached input token. At the pilot's reference
prices this is 0.77 times the raw token total. State which cases and attempts
the comparison covers.

Use this small pilot to check the integration and identify task or environment
failures. Four selected tasks do not establish general superiority. Results are
an Exordio adaptation of Zero2Repo; the changed initial workspace prevents direct
claims against its published leaderboard. Secondary qualitative scoring follows collection.

## Checks

```bash
just test tests/test_agentbench.py tests/test_agentbench_runner.py
just check
```

Tests exercise campaign contracts without calling a model. The actual Docker
image builds and agent trials are explicit local steps. Keep preparation and
trial artifacts under ignored `.cache/`; benchmark code is never emitted into
generated projects.

## Python project handoffs

Run the separate two-stage pilot from the maintainer Devenv shell on a Linux
Docker host with a local Ubuntu 24.04 image. Preparation freezes the rendered
Python/Codex starter, the image ID, the generated project's Nix store closure,
uv version and dependency cache, briefs, judge and harness. Keep the campaign
directory and the Nix store paths for the duration of the experiment.
The common cache supports uv's starter, Hatchling and setuptools builds. An
offline editable-install control verifies the latter before collection. The
cache also contains resolver metadata for the pinned Python dependencies.
Preparation adds a workspace member, regenerates the lock offline, syncs
the workspace and imports the new package through its installed interpreter.
Preparation also checks that the worker can read a public canary while host
and evaluator canaries stay outside its container. This checks the worker
container boundary for the development pilot. A private holdout needs an
evaluator account and storage separate from this checkout.

```bash
just handoff prepare .cache/campaigns/handoff
just handoff run .cache/campaigns/handoff
just handoff run .cache/campaigns/handoff --first-block --execute
just handoff report .cache/campaigns/handoff
```

Inspect the first block's transcripts, source snapshots and per-stage results
before running the remaining blocks with the same command without
`--first-block`. Each of two briefs has three randomized starter orders.
Use `prepare --blocks N` to freeze a shorter prefix before collection.
Eighteen trajectories use up to 36 model sessions. Each stage gets a fresh
conversation, a two-hour solve budget and the pinned agent's 50-request limit.
Timeouts, reaching the request limit, and exhausted tool-argument retries
submit the partial working tree to the judge. The first stage starts from blank
Git, uv init, or the prepared Exordio library and CLI with AgentSync. The
second starts from the submitted source, including uncommitted source. Both
stages have the same pinned tools and isolated offline dependency cache.
Model credentials remain on the host. Preparation uses a local recording model
to verify instruction delivery and exercises independent positive and negative
judge controls before publishing a campaign.

A fresh container checks each submission's documented setup, tests, public
Python interface and CLI. Stage two repeats stage-one checks. Functional
failures advance to the handoff. Infrastructure failures and interrupted
directories remain available for diagnosis and stop collection. Completed
stages are reused. Reporting reads saved results and shows cumulative solve
time, AA-weighted usage and functional scores for observed trajectories at
each milestone, with coverage and separate preparation time. Instruction
hashes describe the normalized content delivered in the first request.

If a provider connection drops, retain the error, transcript, and source archive
for that attempt. Before an explicitly budgeted retry, take the campaign's run
lock and move the failed stage directory intact to a new path under
`infra-attempts/<trajectory>/`. Record the reason there. The runner starts the
stage again from its frozen input. A missing first-stage submission also leaves
its dependent handoff unavailable. Report comparisons on the same completed
blocks when arms have unequal coverage.

### Audit saved results

`just handoff-audit .cache/campaigns/handoff` replays every completed source
snapshot in a new offline container. Pydantic Evals treats each archived stage as
a named case with its arm and repetition as metadata. The custom evaluator
compares the replay with the saved checks, records full acceptance, and probes
whether the documented Python launcher forwards arguments. Inspect
`audit.json` for assertion reasons, unavailable cases, runtime errors, and
transcript usage. The replay's duration measures grading; solve time comes
from the original agent session.
The matched comparison uses only briefs and repetitions with all three starters
observed through the relevant milestone. Alongside the AA fixed-mix result,
`observed_mix_input_equivalent_tokens` applies the same reference prices to the
recorded categories. One cache hit counts as 0.1 uncached input tokens and
one output token counts as 5. Both figures use the same units.
After an implementation change,
`just handoff-audit --compare-current CAMPAIGN` writes a separately labeled
`audit-current.json` using the archived source snapshots and dependency cache.

Acceptance includes the documented launch interface. A README with a fixed
example filename may fail every positive CLI probe and pass error-exit probes
for the wrong reason. Interpret an error-exit result together with its positive
control. The audit separately probes the library from a neutral directory and
records whether it needed an explicit source path. This diagnostic uses the
saved submission and does not change its frozen acceptance score.

Use deterministic execution for product behavior. A separate blinded review
can apply the repository's secondary rubric to maintainability and documentation.
Pin the judge model and rubric, request reasons citing source evidence, and
record judge usage separately if using a model for that review.
See [custom evaluators](https://pydantic.dev/docs/ai/evals/evaluators/custom/),
[framework integrations](https://pydantic.dev/docs/ai/evals/evaluators/framework-integrations/)
and [LLM judges](https://pydantic.dev/docs/ai/evals/evaluators/llm-judge/).

The [Bun YAML development variant](bun-yaml/README.md) includes a public
consumer and a model-free runtime diagnostic for case003.

The [TypeScript/Bun adaptations](bun/README.md) use the public Pathsel,
Prosecheck and Membundle contracts and a dedicated offline worker and judge.
