# ADR 0004: Native Routing Eval with `claude plugin eval`

## Status
Accepted. Partially supersedes [ADR 0002](0002-upstream-sync-scope-exclusions.md) for eval cases only.

## Date
2026-12-11

## Context
ADR 0002 kept upstream's `evals/` (a promptfoo suite on Node.js) out of every sync, and accepted that this repository would have no check of whether the plugin still routes a challenge to the right skill. That gap matters most right after an **Upstream Mirroring** cycle, because new technique text changes how skills describe themselves.

Claude Code now ships `claude plugin eval`. It runs eval cases against a plugin, scores them with free and LLM graders (`tool_used: Skill` among them), repeats each case (`--runs`), caps spend (`--max-cost-usd`), and adds a no-plugin baseline arm. This is the native harness ADR 0002 said would need its own decision.

Upstream's routing data is plain YAML: `evals/cases/routing.yaml` (24 cases) and `evals/cases/solve.yaml` (3 cases), each with a task, the expected skill, and forbidden skills. `evals/cases/rules.yaml` (20 cases) depends on staged fixture workspaces.

## Decision
1. Build the **Routing Eval** on `claude plugin eval`, in this repository's `evals/` directory (the tool's default). Upstream's `evals/` stays an **Excluded Path**. The **Path Mapping** makes the shared name unambiguous.
2. Treat `evals/cases/routing.yaml` and `evals/cases/solve.yaml` as **Translated Files**. `scripts/port_evals.py` converts them into `claude plugin eval` cases. Everything else in upstream `evals/` stays excluded. Port `rules.yaml` later, in its own change, because it needs fixtures.
3. Add fork-owned cases for routing to the subagents in `agents/`, which upstream does not have.
4. Port upstream's coverage rule as a pytest test: every skill directory must be the expected target of at least one routing case.
5. Run the eval locally from the sync workflow, never in CI. Use `--model haiku --runs 3 --max-cost-usd 3` with the default with-without ablation. CI would need the maintainer's credential as a secret and would spend money on every push.
6. Store the accepted scores in `evals/baseline.json`. A sync passes this gate only if no case scores below its baseline. The pull request shows the with-plugin and without-plugin delta next to the previous baseline.
7. On Antigravity, run only the cases tagged `smoke`, through `agy -p --output-format stream-json`, against an isolated install. Setting `USERPROFILE` and `HOME` to a scratch folder isolates `agy`: `agy plugin install <repo>` there installed 12 skills and 9 agents and left the real install untouched. `GEMINI_HOME` and `ANTIGRAVITY_GEMINI_DIR` do not isolate it. The isolated home has no login, so the smoke runner must solve sign-in without copying credential files. When Gemini quota is too low, skip this run and record the skip in the pull request.

## Consequences
- **Positive**: Each sync now has evidence that routing still works, not only that files match upstream. Upstream's case data keeps flowing in through the same sync, with no Node.js runtime.
- **Positive**: The no-plugin arm shows how much the plugin itself adds, so a regression cannot hide behind a strong base model.
- **Trade-off**: The eval gate depends on a person running it locally. CI cannot enforce it, so the sync pull request template must ask for the report.
- **Trade-off**: Model-graded scores vary between runs. Three runs per case and a baseline comparison, rather than a fixed threshold, keep noise from failing a sync.
- **Deferred**: Rule-following cases (`rules.yaml`) and full Antigravity coverage.
