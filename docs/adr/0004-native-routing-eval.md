# ADR 0004: Native Routing Eval with `claude plugin eval`

## Status
Accepted. Partially supersedes [ADR 0002](0002-upstream-sync-scope-exclusions.md) for eval cases only.

## Date
2026-12-11

## Context
ADR 0002 kept upstream's `evals/` (a promptfoo suite on Node.js) out of every sync, and accepted that this repository would have no check of whether the plugin still routes a challenge to the right skill. That gap matters most right after an **Upstream Mirroring** cycle, because new technique text changes how skills describe themselves.

Claude Code now ships `claude plugin eval`. It runs eval cases against a plugin, scores them with free and LLM graders (`tool_used: Skill` among them), repeats each case (`--runs`), caps spend (`--max-cost-usd`), and adds a no-plugin baseline arm. This is the native harness ADR 0002 said would need its own decision.

Upstream's routing data is plain YAML: `evals/cases/routing.yaml` (18 cases plus one negative case) and `evals/cases/solve.yaml` (3 cases). A routing case has a task, the expected skill, and forbidden skills. A solve case has a fixture and the SHA-256 of its flag. `evals/cases/rules.yaml` (20 cases) depends on staged fixture workspaces.

## Decision
1. Build the **Routing Eval** on `claude plugin eval`, in this repository's `evals/` directory (the tool's default). Upstream's `evals/` stays an **Excluded Path**. The **Path Mapping** makes the shared name unambiguous.
2. Treat `evals/cases/routing.yaml` as a **Ported File**. `scripts/port_evals.py` converts each case into `evals/routing-<name>/case.yaml`, and gate G1 reruns the conversion against upstream at the **Sync Point**. Everything else in upstream `evals/` stays excluded. Port `rules.yaml` later, in its own change, because it needs fixtures. Port `solve.yaml` later too: `claude plugin eval` has no grader that can check a flag's SHA-256, and a `regex` grader would put the flag in the repository, which upstream avoids on purpose.
3. Add fork-owned cases for routing to the subagents in `agents/`, which upstream does not have.
4. Port upstream's coverage rule as a pytest test: every skill directory must be the expected target of at least one routing case.
5. Run the eval locally from the sync workflow, never in CI, through `verify.py routing` (gate B2). It runs `--model haiku --runs 3 --max-cost-usd 3 --no-publish` with the default with-without ablation. Every grader uses `arm: both`, so a `tool_used: Skill` or `Agent` check counts in the score of both arms instead of being display-only. CI would need the maintainer's credential as a secret and would spend money on every push.
6. Store the accepted scores in `evals/baseline.json`. A sync passes this gate only if no case scores below its baseline. A run that ends in an error, such as a lost login, scores 0 without measuring anything, so it fails the gate and never updates the baseline. A run that `claude plugin eval` refuses because a file in the repo has a second name fails too: the cause is another process writing in the repo during the eval, and rerunning does not measure the plugin. The pull request shows the with-plugin and without-plugin delta next to the previous baseline. *Superseded by [ADR 0006](0006-routing-gate-statistics.md): the baseline is a pass rate from 10 runs, a case fails only on a binomial test confirmed by a 10-run recheck, and an errored or hard-linked run is measured again.*
7. On Antigravity, run only the cases tagged `smoke`, through `agy -p --output-format stream-json`, against an isolated install. Setting `USERPROFILE` and `HOME` to a scratch folder isolates `agy`: `agy plugin install <repo>` there installed 12 skills and 9 agents and left the real install untouched. `GEMINI_HOME` and `ANTIGRAVITY_GEMINI_DIR` do not isolate it. The isolated home has no login, so the smoke runner must solve sign-in without copying credential files. When Gemini quota is too low, skip this run and record the skip in the pull request.

## Consequences
- **Positive**: Each sync now has evidence that routing still works, not only that files match upstream. Upstream's case data keeps flowing in through the same sync, with no Node.js runtime.
- **Positive**: The no-plugin arm shows how much the plugin itself adds, so a regression cannot hide behind a strong base model.
- **Trade-off**: The eval gate depends on a person running it locally. CI cannot enforce it, so the sync pull request template must ask for the report.
- **Trade-off**: Model-graded scores vary between runs. Three runs per case and a baseline comparison, rather than a fixed threshold, keep noise from failing a sync.
- **Deferred**: Rule-following cases (`rules.yaml`) and full Antigravity coverage.
