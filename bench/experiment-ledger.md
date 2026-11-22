# Exordio experiment ledger

## Frozen development evidence

| ID | Configuration and artifacts | Outcome and decision |
| --- | --- | --- |
| Z1 | `luna-python-case001-pilot-v2`, `luna-python-case002-pilot-v2`, `luna-python-remaining` under `.cache/campaigns/`. Template `2906348db90094c03cfccae49aa9daaa89973138`, upstream `c10b60ca3f2d9498a7e2dfea6b4a881037a0cccc`, seed 42, three observed repetitions per case and arm. | Twelve valid submissions. Both arms scored zero. Partial correctness differences vary by case and repetition. The prepared and blank images differ. Use for diagnosis and variability only. |
| Z2 | Earlier `luna-python-case001-pilot` interruption. | The worker workspace PID file was unwritable. Retain as an invalid attempt outside Z1's completed pairs. |
| H1 | `python-handoff-v2`, two briefs and three starters, analysis on four matched blocks. Image digest `sha256:9c7f200c07e3d4a03e7249d2c16bf66a51120fb876aa2242cf31451412543289`. `audit.json` freezes replay outcomes. | Exordio had more setup/launcher misses and consumed more time and usage on the matched first stages. All arms tied after the handoff. Publication in the checkout makes these development cases. |
| I1 | Current handoff backend, local image and read-only pinned Nix closure, synthetic canaries, local FunctionModel. | Real containers passed the access controls. Retain as a prerequisite for handoff preparation. |
| I2 | Current model-free handoff controls on the frozen H1 image and dependency archive. | Boundary, retry and snapshot controls passed. Full replay stopped at offline setuptools/wheel provisioning. The unchanged functional control loop passed separately for both briefs. The old cache cannot verify the current full preparation path. |
| I3 | Current Zero2Repo host adapter with synthetic Pydantic history and interruption. | Preserves raw and scanner-compatible events, reports partial model usage, and sets the request cap explicitly to match the native protocol. Native positive control and TypeScript monitor remain open. |
| I4 | Fresh current handoff preparation, one block, same local Ubuntu image as H1. | Completed real Docker boundary and offline packaging, setup, retry, snapshot, and functional positive and negative controls. Preparation published a frozen campaign without calling a model. |
| I5 | Repeated I4 with distinct canary values and a boundary receipt hash in the frozen manifest. | Full preparation passed again. The receipt matched the recorded SHA-256. Subsequent Zero2Repo reporting corrections changed the shared code hash. Re-prepare before live execution. |
| I6 | Final source replay of `validate_judge` with I5's exact image, tool closure and hashed dependency archive in a new directory. | All handoff controls passed again offline. No model calls, grading changes or archive edits. |

The prepared image IDs match across the Z1 campaigns within each case.
Read exact identifiers and execution details from their frozen manifests.
The historical handoff seed and dependency archive identities are
`1fa27ed012882699155cbb5efab1fbb2fdbe4f8e6eaaf41fe16de45f0613f85b` and
`fc1e408010afcfbfc36471b7848c1f09f34a6a94917682c8190333160d63b123`.
Keep archived artifacts in place. Current source hashes make older campaigns
ineligible for resumed execution after adapter changes.

I4 campaign SHA-256 is
`a24773676c849affb696b4590531c0611b61c9bf1484297885e3752a6aa99858`.
The rendered starter archive is
`ecd416b476278e6a606e164725d6f2eb487815e4b04e4c146183d0d3428511c9`
and its dependency archive is
`1ffa8e52ffbbaac3b6daafb5ec2deecc101ef6c42a221f115c10920eb2fae065`.
It was prepared in `/tmp/exordio-handoff-current.8I4FKx/campaign`
with the v2 development briefs. The recorded seed includes the local uncommitted
template edits, and the campaign freezes its archive and implementation hashes.
The I5 receipt is at
`/tmp/exordio-handoff-final.YWHy2o/campaign/boundary-control.json`.
Its digest is `e1e02303fddb9e12d8b2fa79a1a46f5decafaecc731c9b29ac663aebabb901a1`.
I6 wrote a fresh receipt under `/tmp/exordio-handoff-recheck.57wb6q_q`.

## Template hypotheses

| ID | Problem and mechanism | Intervention and predicted effect | Regression and decision rule |
| --- | --- | --- | --- |
| T1 | A documented root command cannot resolve the nested project. The handoff replay and fresh-render negative control gave the same uv error. | Keep the scoped command in the Python README and assert its actual output with two inputs in generated runtime CI. Measure successful consumer invocations and setup or CLI failures. | Functional repair retained. Six development pairs favored the guidance on the CLI check. Unseen-task transfer remains open. To roll back the new edit, revert the command's inherited-environment scrub and its executable regression together. |
| T2 | Nested gates skip a separate root product. Injected root tests were invisible to the supported workspace commands and failed when addressed directly. | In a standalone candidate, wire all checks to that package and expose a public import check. Measure time to relevant verification and examples-only green checks. | Cross-project globs can mix unrelated environments. Keep current recipe scope. Reject a candidate that misses an injected product failure or adds unneeded full-check work. |
| T3 | The TypeScript starter produces a Bun CLI, with incompatible runtime and exports for a requested Node library. The same bundle required Bun in the probe. | Try a generic public-library variant with a Node-compatible built entry and intended exports exempt from Knip's internal-use rule. Compare it on a consumer import and the same task acceptance rules. | Package manager, runtime and build can confound layout. Test the deliverable boundary separately and retain the Bun application preset. Independent worker outcome pending the native monitor. |
| T4 | Exordio workers read more starter files before writing product code. In Z1 they consistently found the required path anyway. | Compare a small product entry-point and command guide against the current rendered docs with identical code and tools. Verify loaded context and measure reads, usage and first meaningful edit. | A guide can add tokens and push agents toward the demo. Reject on unchanged discovery cost or weaker functional outcomes. Defer until the scoped-command candidate is independently measured. |
| T5 | Python workspace metadata, tool targets and dependency caches can conflict with a product's compatibility and setup contract. | In a library candidate, declare the actual minimum separately from the dev interpreter, verify minimum-version install and record resolver cache coverage. Expect earlier diagnosis of unsupported code. | Older runtime constraints can limit dependencies and handoff reproducibility. Preserve the 3.13 workspace; require positive and negative package controls for each claimed support range. |
| T6 | Some worker shell probes can fail and still be followed by submission. Five commands in four TOML attempts across both arms had this shape. | On fresh public development tasks, compare unmodified worker feedback with an explicit separate final check and submission step. Measure failed verification before submit and final-edit rechecks. | Extra instructions or checks consume budget. Reject if the worker already repeats relevant assertions or if correctness falls. This is a harness hypothesis and stays out of this template patch. |

## Reproduce the findings

Enter the pinned contributor shell with Python path variables scrubbed. Run the
focused regressions and the generated Python runtime:

```bash
env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV devenv shell
uv run --frozen --group bench pytest --no-testmon tests/test_agentbench.py \
  tests/test_agentbench_runner.py tests/test_agentbench_subscription.py \
  tests/test_handoff_boundary.py
PROJECT_LANGUAGES='["python"]' uv run --frozen python -m tests.check_project
just check
```

For a fresh Python render, initialize Git, enter the generated pinned shell
and run `just setup`. From its root, use the rendered README CLI with `Ada`
and `Grace Hopper`. Remove `--project src/python` for the negative control.
Create `tests/test_public_behavior.py` containing a failing assertion. Compare
`just python::test` with `src/python/.venv/bin/python -m pytest -q tests`.
In a TypeScript render, use a deliberately failing root `tests/` file and
compare `just typescript::test` with `bun test tests`. Build the baseline
frontend-free Bun CLI from `src/typescript` and invoke `dist/main.js` with
both Bun and Node 24 from the same directory. These controls use a disposable
project and only public dependencies.

For the historical Zero2Repo table, use `runs/*/trial.json`,
`final_report.json` aggregate fields, and `agent.log` in the three Z1
campaign directories. Filter for
`run_valid is True`. Split the attempt directory name into case, repetition
and arm. Sum `solve_seconds` and `token_usage.total_tokens` per case and arm.
For the test table, use `final.passed_count` and `final.total_count` in each
native `final_report.json` and release counts only. Count `part_kind == "tool-call"`
in the archived Pydantic messages and `tool_name == "read_file"` for explicit
reads. The product edit time is the timestamp of the first `write_file` or
`edit_file` request under the public package's path, relative to the first
recorded request. Join returns by `tool_call_id`. Check the shell child exit
status and output inside the return. On newer runs use the raw
`agent.log.pydantic.json` sidecar.

For the failed-then-submit example, inspect zero-based message indices 15–16
and 25–26 of `case001-01-exordio` in the v2 TOML campaign. An assertion failed
in the first probe before the shell wrote the submission marker and returned
zero. The final probe only rechecked the targeted date-time case. For an
example of useful feedback, inspect indices 13–22 of `case002-03-exordio` in
the remaining campaign. The worker observed missing version and CLI modules,
implemented them, and reran the direct import and CLI probes successfully.
Those public commands do not exercise an installed package. The worker
instruction explicitly used source mode for these Python judge runs.

For H1 use the `matched_comparison` field of the archived `audit.json`.
Inspect only development artifacts for setup and launcher failures. A new
`just handoff prepare PATH --blocks 1` runs the boundary, dependency and
functional controls without contacting a model. Examine
`boundary-control.json` inside the fresh destination. I4 installed the pinned
package inputs during preparation, then ran the controls offline. The old H1 dependency
archive can reproduce the boundary and frozen functional checks, but it
does not include the setuptools and wheel artifacts now required in preparation.
To repeat I6, copy I5's dependency archive into a fresh directory, verify
its SHA-256 against the manifest, and call `validate_judge(directory, environment)`
with I5's frozen `environment` in the bench dependency group. This executes the
controls without running the live campaign.

## Prospective experiment gate

Before new collection, record immutable baseline and candidate template
revisions, resolved model or alias and date, dependency/image digests, budget,
task-pool lineage, worker prompt and grading versions, and the split owner.
Compare with paired tasks under the same worker environment. Start with T1
alone. Use T2 and T3 only as the product-appropriate variants require them.
Report incompatible runtime results and missing attempts even when only
matched valid pairs contribute to an effect estimate.

The evaluator owns independent unseen task families and their grading assets.
Do not reuse a final pool for screening or ablations. For development,
keep detailed traces and aggregate or mask sensitive inputs before sharing.
For validation, record the release fields and query limit before the first
candidate. Report paired changes, functional regressions, and cost and latency
trade-offs. After a candidate is frozen, run the untouched test pool once.
The initial audit spent no model budget. The later comparison below uses
public development tasks. There was no holdout promotion.

## Budgeted development follow-up

The follow-up uses GPT-6 Luna at medium effort with one model session at a
time and a ceiling of 100 million recorded model tokens. The subscription
window is checked independently of raw token counts. The model workers
receive the existing public development briefs in the offline handoff
environment. This follow-up does not use a protected holdout.

The pilot and frozen launcher comparison are in
`.cache/campaigns/luna-medium-sequential-development` and
`.cache/campaigns/luna-docs-paired`. The comparison uses the same rendered
starter except for the root launcher section in `src/python/README.md`.
The control removes only that section. A member-level archive comparison
verified that all other paths, modes, symlinks, and file contents match.
The plan randomizes the condition order within each task and repetition.
The directory contains the preparation and sequential execution scripts.
The two-stage judge and its functional acceptance criteria stay fixed.

The initial records block finished in six sequential sessions using 580,502
recorded tokens. All three starters passed stage one. Blank Git and Exordio
passed stage two. The uv worker at stage two sent invalid payloads to the shell
tool and exhausted its retries before implementing the CSV extension. That
failure is evidence about the worker path. A single block cannot estimate
the effect of the starter.

Two manifest pairs reproduced consumer failures in the control. In the
first, the generated CLI ran unscoped uv from the repository root. In the
second, the CLI used system Python while setup had installed the library in
the workspace virtual environment. Fresh offline replays reproduced the
missing `pyproject.toml` and `ModuleNotFoundError` diagnostics. The second
guided launcher replayed successfully with the same input and frozen tools.
The records comparisons also produced tool-argument retry exhaustion in
both conditions, independently of the launcher mechanism.

All six pairs completed with no invalid stages. The table uses six submissions
per condition at each milestone. Stage-two time and tokens include stage one.

| Milestone | Condition | Solve seconds | Recorded tokens | Full acceptance | Base CLI check |
| --- | --- | ---: | ---: | ---: | ---: |
| Stage one | Control | 605.32 | 2,496,579 | 3/6 | 3/6 |
| Stage one | Launcher guidance | 693.19 | 1,847,807 | 5/6 | 6/6 |
| Stage two | Control | 1,158.60 | 3,401,647 | 3/6 | 3/6 |
| Stage two | Launcher guidance | 1,215.37 | 3,232,173 | 4/6 | 6/6 |

The full-acceptance advantage shrank at handoff. The guided third manifest
submission used a no-op setup and invoked pytest from the system interpreter.
Offline replay returned `No module named pytest`. The guided third records
handoff passed the base CLI check and missed the CSV behavior after exhausting
tool retries. Retain the focused launcher guidance. These results support
consumer-invocation improvements in this development environment. They leave
setup reliability, model tool errors and transfer to unseen tasks open.

The pilot and paired experiment consumed 7,214,322 recorded tokens across
30 sequential sessions. Raw usage adds cached input, uncached input and output.
To reproduce the table, run `python3 summarize_pair.py` in the paired campaign
directory. The frozen plan and per-attempt results identify the paired runs
used by that summary. Collection stopped at the end of the fixed plan, below
the 100 million token ceiling. The final subscription read reported 93% used
for its weekly window. The separate `budget-final.json` records that snapshot.

### Bun YAML development feasibility

Pinned case003 public contract, local Bun 1.4.4. The independent package
consumer control loaded a built ESM entry and rejected its missing artifact.
Neither upstream import probe produced the required rejection on this host.
The runtime also parsed a YAML mapping through its built-in API. Retain
the development diagnostic. Defer worker trials and any performance
comparison pending equivalent enforced restrictions in the frozen images.
The package control covers resolution only. Reproduction is documented in
[the Bun development variant](bun-yaml/README.md).

## Go, Rust and Bun sequential development campaign

Native Go case013 and Rust case027 use the frozen upstream grading protocol.
The Bun campaign uses public adaptations of case011, case016 and a case013
subset. Its arms are blank Git, native bun init and the prepared Exordio
TypeScript starter. Each task has three repetitions per arm. The transfer
case follows the other Bun tasks. All model workers use Luna medium
sequentially. Native and Bun scores use different denominators.

On Bun 1.3.13, a delimiter after the script name is consumed by the runtime.
An isolated argv probe reproduced this. The detector invocation now passes
one runtime delimiter before the actual detector arguments. All nine
task/starter configurations passed the sampled positive, wrong-behavior and
broken-entry controls. The same canaries passed a separate archive-to-fresh-
judge replay for all three tasks before Bun model trials. The capped public
checks measure sampled behavior. They do not certify full PRD compliance.

The completed run table and the post-run package-location replay are in
[the language campaign results](language-results.md). The replay alters only
the consumer location for diagnosis and does not replace the original score.
