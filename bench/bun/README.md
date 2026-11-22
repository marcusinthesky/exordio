# TypeScript development tasks on Bun

The adaptations use public cases 011 (Pathsel), 016 (Prosecheck detector) and
013 (Membundle CLI subset) at the pinned Zero2Repo revision. Each brief
overrides upstream language and entry-point requirements. The worker receives
the brief, public PRD and public interface contract. The primary development
score is the fraction of executable checks passing. Full acceptance requires
every development check. This measures sampled behavior and carries no native
Zero2Repo score. Membundle measures transfer to a previously discussed task.

Each task has three repetitions on blank Git, bun init and Exordio. The runner
pins the Bun binary, tool closure, offline Ubuntu image, seed archives,
public prompts and evaluation code. All arms have the same tools. Their
preinstalled project dependencies belong to their respective starters.
Model calls use Luna medium, a 20-minute wall limit and 80 responses per
attempt. Containers have loopback networking only. Worker and grader run in
separate containers. The grader runs the submitted product through an external
consumer, with its control logic on the host. The development checks are
public. The grader canaries validate the sampled interfaces only.

The prepare command takes a campaign directory containing native.tgz and
exordio.tgz, the upstream Git checkout and Nix store roots for Bun, Git,
Python, just and GNU Make. Prepare native.tgz with bun init -y and its
installed dependencies. Prepare exordio.tgz from the setup-complete TypeScript
starter at 2906348, excluding .git and .devenv. Run the module through the
maintainer devenv and frozen bench dependency group.

```sh
uv run --frozen --group bench python -m bench.bun.campaign prepare CAMPAIGN UPSTREAM BUN GIT PYTHON JUST MAKE
uv run --frozen --group bench python -m bench.bun.campaign run CAMPAIGN
```

The manifest records the archive hashes. Results and full transcripts are
under runs. Existing completed trials are skipped. An interrupted trial
directory is preserved for investigation. Each seed must fail the empty-product
controls. A sampled valid canary, broken entry and wrong-behavior canary also
exercise each grader before the campaign manifest is published.

To summarize both campaigns, run the following from the maintainer root.

```sh
uv run --frozen --group bench python -m bench.language_report NATIVE_CAMPAIGN BUN_CAMPAIGN
```

The native score is the fraction of native tests passed per valid attempt.
The Bun score is the fraction of development checks passed per graded attempt.
The table averages each attempt equally within its task and starter.
Weighted tokens count cache reads at 0.1, uncached input at 1 and output at 5.
Solve time excludes starter preparation and grading. Read usage.json for Bun
termination reasons and trial.json for native invalid-attempt diagnostics.
