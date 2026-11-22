# Exordio coding-agent performance

The clearest repair is to verify the consumer interface from the directory and
runtime a user will actually use. A saved Python handoff passed its independent
library check but failed its documented CLI because uv could not find the nested
project from the repository root. The standalone layout requested by Zero2Repo
also differs from Exordio's workspace. All six saved Python Exordio submissions
nevertheless created the required root package. Their remaining failures were
primarily behavioral. These findings came from the initial diagnostic audit.
The [experiment ledger](experiment-ledger.md#budgeted-development-follow-up)
tracks the later budgeted development runs.

## Baseline and evidence

This audit started on `feat/zero2repo-agentbench` at `ee8f946` with existing
uncommitted handoff and documentation changes. The historical Zero2Repo runs
used template `2906348db90094c03cfccae49aa9daaa89973138`, upstream
`c10b60ca3f2d9498a7e2dfea6b4a881037a0cccc`, Pydantic Coder 0.68.0, Pydantic AI
2.68.0 and `openai-codex:gpt-6-luna` at medium effort. The manifest had a
7,200-second solve limit and 2,100-second stall window. The adapter also
inherited a 50-response cap. Model routing was a named alias. It does not prove
the provider will serve the same model snapshot in a later reproduction.
The current working tree also enables repository-context discovery in the
worker. Treat a rerun as a new baseline and keep that policy fixed across arms.

The table sums three valid attempts per task and arm. Token counts are recorded
model usage including cached input. Preparation is excluded from solve time.

| Task | Starter | Solve seconds | Tokens | Tool calls | Accepted | Tests passed |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TOML library | Blank Git | 435.02 | 636,522 | 46 | 0/3 | 836/906 |
| TOML library | Exordio | 528.71 | 916,087 | 65 | 0/3 | 834/906 |
| Environment-file library | Blank Git | 423.52 | 641,944 | 41 | 0/3 | 780/843 |
| Environment-file library | Exordio | 411.17 | 800,323 | 59 | 0/3 | 798/843 |

Within-task paired differences in passed checks were −10, +14, −6 for TOML and
+17, −1, +2 for the environment-file library. Repetitions vary substantially and
there are two independent tasks. Individual checks share requirements and
implementations. A test-count or repetition-level confidence interval would
overstate what this sample establishes about new tasks.

Exordio made 47 explicit file reads against blank's 19. Twenty-five early reads
in Exordio were starter documentation or demo files. The time to the first
product write or edit request was longer in five of six repetition-number pairs.
Every attempt created the expected root package and probed it directly through
Python. The frozen public instruction used source-mode judging with
`PYTHONPATH=src`. None invoked the starter check or test recipes or pytest. Tool returns
for the shell can have a successful envelope while the child exits nonzero,
so command outcomes require the child exit status and output. The data support
scaffold discovery overhead and recurring product edge cases. They provide
little evidence that the starter's check ordering or test scope caused the
Zero2Repo scores. Four TOML attempts across both arms issued five commands
where a behavioral probe failed before an unconditional write of the
submission marker. The shell returned zero from the marker write. This makes
verification sequencing a separate worker hypothesis. The prepared arm also changes dependencies and command
resolution, so the comparison cannot identify a layout-only effect.

The handoff pilot uses an offline environment shared by blank Git, `uv init`
and Exordio, separate conversations for creation and extension, and a fresh
source-only judge. Four blocks have all three arms observed through both stages.
On those blocks, first-stage acceptance was 3/4 blank, 4/4 uv and 1/4 Exordio.
Second-stage acceptance was 3/4 in each arm. Exordio's cumulative first-stage
solve time was 426.82 seconds versus 331.43 and 280.10. Its usage was 322,813.8
uncached-input-equivalent tokens at the observed token mix versus 128,832.2
and 116,745.2. The handoff evidence includes unscoped root CLI commands and
offline setup failures in different arms. For example, cache misses and a
missing pip module can prevent later product checks altogether. Differences in
instruction delivery and startup files remain confounded. The blocks are
development evidence and incomplete coverage bars broader performance claims.

## Failure mechanisms

| Finding | Evidence and competing explanation | Disposition |
| --- | --- | --- |
| Root launcher resolves the wrong uv project | The archived handoff CLI failed from the root with no manifest found. An unscoped command reproduced that failure in a fresh render; the scoped command passed with two inputs. The built-in nested `just python::run` already selects its workspace. | Keep explicit scope in the rendered README and execute that command in runtime CI. This proves the documented command works. Future paired runs must measure whether agents adopt it. |
| Local gates can miss a separate product | A deliberately failing root test was skipped by both Python and TypeScript workspace test commands. The same test failed when pointed to explicitly. Existing scope is coherent for the emitted demo. | Align checks with any future standalone preset. Preserve current workspace isolation and all quality gates. |
| Runtime and package defaults conflict with standalone contracts | A fresh Bun CLI bundle worked under Bun and failed under Node 24.19.0 at `Bun.argv`. Python workspace and member metadata each require 3.13, independently of product compatibility. The observed Python submissions used the requested source path. | Keep Bun defaults for the existing application. Verify a public library build from its consumer runtime and its declared language minimum when testing a new preset. |
| Public exports can be classified as unused | Knip's `includeEntryExports` is enabled for the private core package. The runtime regression verifies that it rejects unused exports. There is no TypeScript worker evidence in these archives. | Exempt public entry exports only in a public-library candidate and preserve internal unused-code detection. [Knip configuration](https://knip.dev/reference/configuration) |
| Tool placement can affect monitor classification | The template venv lives under the product tree. The Python development attempts show no access events and no pytest calls. | Pending native reproduction with the actual supported pytest command and unchanged monitor. Keep the workaround out of the template pending that evidence. |
| Architecture enforcement has a limited default scope | A rendered library-to-app reverse import passed the supported Tach check. Pinned Tach classified the peer as external and its external dependency check detected the undeclared import. | Retain the documented opt-in. A separately tested external-dependency gate would change the starter's declared dependency policy. |
| Binary acceptance loses diagnostic resolution | All 12 valid attempts scored zero with most executable checks passing. An earlier attempt failed before solving because the Docker workspace PID directory was unwritable. | Preserve native rewards. Report executed check counts and distinguish missing, invalid, completed and interrupted runs. |

## Evaluation integrity and access boundaries

The Zero2Repo adapter now explicitly selects the native wall-clock protocol
without a Pydantic response cap. Interrupted rounds retain the captured usage
with a completeness flag. It saves original Pydantic message history and emits
scanner-compatible tool calls and results at the native log path. Saved older
logs contained parsed calls despite native `no_tool_calls` verdicts. A synthetic
regression checks both formats and interruption behavior. Summaries expose
test counts without test names and preserve native reward semantics.

Zero2Repo preparation retains the empty-submission control result. Rejection
can happen before test execution when a missing product prevents collection.
Successful rejection alone cannot establish an operational positive path.
The pinned upstream checkout and evaluator-owned known-good fixture are needed
for a full native positive/negative replay. The Bun ESM monitor incompatibility
remains a separate TypeScript blocker. Preserve the native protections and
compare worker/judge executable resolution, versions, current directory, and
package entry points before interpreting either environment as equivalent.

The handoff preflight checks its effective Docker mounts and network and runs
a local recording model through the normal worker tool path. A synthetic worker
canary was readable by the worker. A host-only file, evaluator-only file and
Docker socket were inaccessible to it. The evaluator read its file and did not
see the worker's marker. A fresh one-block preparation also passed the offline
dependency and grading controls with the rendered toolchain. The full replay
against the older handoff archive stopped at the setuptools/wheel cache check.
Its boundary and unchanged functional grading controls passed separately.

The controller, source checkout and development artifacts share a host account.
The tracked handoff fixtures are development fixtures. The Zero2Repo runner
keeps evaluator asset paths and campaign metadata alongside its artifacts. An
agent with host access to that storage is outside the Docker worker boundary.
Neither campaign qualifies as an optimizer-blind final holdout.

A protected campaign requires a separate evaluator account or service and
storage inaccessible to optimizer and development identities. The evaluator
accepts immutable candidate revisions or archives by digest, renders approved
template paths, constructs the public worker payload on the evaluator side and
uses fresh offline containers without evaluator or Docker mounts. Keep private
tests and references in evaluator-owned storage. For untrusted products, apply
private black-box stimuli from outside the product container and compare
expected values on the evaluator side. Verify positive and negative controls
and failed read/list attempts with both actual worker and optimizer identities,
including through the real tool backend. Record the access evidence and access
policy before opening a new private pool. Limit validation releases to
predeclared aggregate fields and a fixed query budget. Freeze the candidate and
perform the one-time final measurement before releasing any test-level evidence.

## Candidate selection

The root-launcher documentation and executable regression are a retained
functional repair. In six later development pairs, the guidance arm passed the
base CLI check in all six runs at each stage, versus three for the control.
Full acceptance was 5/6 versus 3/6 at stage one and 4/6 versus 3/6 at stage two.
Offline replay confirmed the two control launcher failures. The pairs cover
two public briefs and leave transfer to unseen tasks open. The other
interventions remain candidates. The [experiment ledger](experiment-ledger.md)
records costs, failures and reproduction instructions.

For a broader screen, include new public development tasks that require both an
installed library and an argument-taking CLI, plus existing-workspace tasks
where the command should remain useful. Compare the default workspace with a
minimal single-library variant, holding behavior and tool versions fixed. Use
the same public briefs, artifact
checks, initial budgets and independent grading in each pair. Predeclare a
meaningful improvement and acceptable regression margin before collecting
effects. Record paired differences per task, report missing or invalid blocks
and use task-level uncertainty when enough independent tasks are available.
For multi-stage tasks, preserve the pair and its complete handoff history.

Keep functional acceptance primary. Measure partial coverage, time to first
usable product interface, time to first meaningful successful verification,
setup and adaptation effort, unnecessary edits, usage and costs separately.
Reserve secondary judge reviews for frozen artifacts and rubrics with version
labels suppressed. For pairwise judgment, compare both orders and audit
disagreement against human review. No secondary judge has been used to promote
a candidate. [Judge position-bias study](https://arxiv.org/abs/2406.07791)

## Literature and scope

- SWE-Skills-Bench documents an injected workflow template displacing a required
  path, reducing one requirement from 16/16 to 2/16. Across 98 skills, 92 had no
  significant effect. This supports measuring scaffold cues and adaptation.
  [SWE-Skills-Bench](https://arxiv.org/html/2603.15401v2)
- RepoMirage changes repository context while preserving behavior. Its
  combined perturbations increase files accessed and decrease resolution.
  Exordio's extra early reads motivate a discoverability experiment and leave
  the best repository shape open. [RepoMirage](https://arxiv.org/html/2605.26177v1)
- Generated context increased inference cost by about 20–23% in Gloaguen et al.
  with no reliable overall success improvement or clear length effect. Lulla et
  al. found lower median runtime and output tokens on a different paired suite
  without assessing correctness. Verify instructions delivered and work induced.
  [Evaluating AGENTS.md](https://arxiv.org/html/2602.11988v3) ·
  [AGENTS.md efficiency study](https://arxiv.org/html/2601.20404v2)
- The current Zero2Repo paper covers 17 tasks. It reports 95 of 121 judged
  failures passing at least 90% of checks and 51 of 172 unsuccessful runs
  without a complete judge result. These are upstream denominators.
  [Zero2Repo](https://arxiv.org/html/2609.38269)
- VeRO motivates restricted edits, versioned candidates and fixed evaluation
  budgets while documenting limited transfer. Repeated aggregate feedback
  also permits adaptive reuse, so a final test must stay untouched.
  [VeRO](https://arxiv.org/html/2602.22480v3) ·
  [Adaptive holdout reuse](https://www.science.org/doi/10.1126/science.aaa9375)

Generalization still requires an independently provisioned protected evaluator
with unseen tasks and a known-good native control for any Zero2Repo campaign
used for selection. The historical runs and deterministic template and handoff
controls support the consumer-interface repair. They leave population-level
performance and cross-agent transfer open.
