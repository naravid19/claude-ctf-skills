# ADR 0006: The Routing Eval gate compares pass counts with an exact binomial test

## Status
Accepted. Supersedes decision 6 of [ADR 0004](0004-native-routing-eval.md) on how gate B2 compares a run with the baseline.

## Date
2026-12-19

## Context
ADR 0004 stored each case's mean score from one 3-run eval in `evals/baseline.json`, and gate B2 failed any case that scored below it. That rule failed the gate when nothing had changed.

- A case's result is a pass rate, and 3 runs measure it coarsely. With `runs: 3` a case can only score 0, 0.33, 0.67 or 1.00.
- A baseline set from one lucky draw sits above the true rate. `routing-misc-source-review-...` had a baseline of 0.83 from one run, and measured 0.82 on main and 0.81 on a branch at 20 runs each. Under the old rule it failed about half the gates, with no change to the plugin.
- The repository sits inside a Google Drive for desktop folder. Drive hard-links each changed file into its upload folder for 10 to 40 seconds, and `claude plugin eval` refuses every run that starts while a plugin file has a second name. The old gate failed at once on such a file, and a run refused mid-eval failed the gate without measuring anything.
- A long eval meets other one-off run errors. The first 10-run re-baseline made 660 runs: 2 lost the network, 1 hit an OAuth token that expired mid-run, and 1 timed out after 300 seconds. The old rule failed the whole run on those 4 and stored nothing.

## Decision
1. A baseline is a pass rate from at least 10 runs per case. `evals/baseline.json` stores `with` and `without` as the fraction of runs that passed every grader, plus `runs`. `verify.py routing --update-baseline` refuses fewer than 10 runs.
2. A gate run fails a case only when its pass count is too low to come from the baseline rate. The test is an exact binomial tail: the case is flagged when the chance of that few passes at the baseline rate is below 5%. A baseline of N of N passes is read as 1 - 0.5/N, because N runs cannot show a rate of exactly 1.
3. A flagged case is measured again at 10 runs, and the gate fails it only if the second measurement is flagged too. The gate keeps 3 runs per case for its first pass, so a clean sync costs the same as before.
4. Before each eval, the gate waits until no plugin file has had a second name for 60 seconds, up to 15 minutes, then names any file still linked. A run that errored, whether refused as hard-linked, cut off from the network or timed out, measured nothing, so its case is measured again like a flagged case. The gate fails the case only if the recheck errors too, which is what a lost login does.
5. `tests/test_routing_gate.py` pins the rule: an unchanged case fails one check at most 5% of the time, a perfect baseline tolerates one miss in three, and a route that breaks (1.00 to 0.30) is flagged at 3 runs more than 75% of the time and confirmed at 10 runs more than 99% of the time.

## Consequences
- **Positive**: The gate fails for a regression, not for noise. A case whose rate held is failed only if both checks flag it. The runs are independent, so that happens less than 0.25% of the time per case.
- **Positive**: A sync no longer fails because a file synced to Drive at the wrong moment.
- **Trade-off**: Three runs cannot see a small drop. A case that falls from 1.00 to 0.90 usually passes the first check. The gate catches broken routes, not slight drift, and a full re-baseline at 10 runs after each sync shows drift.
- **Trade-off**: A case with a baseline below about 0.64 can never be flagged at 3 runs, because even 0 of 3 passes is likely enough at that rate. Today that is only `routing-misc-source-review-...` (0.40), so check it with `--case <name> --runs 10`, where 1 of 10 or fewer is flagged.
- **Trade-off**: A re-baseline costs about $2 at 10 runs, against $0.62 for a 3-run gate. Every gate waits at least 60 seconds before it starts.
- **Trade-off**: The pass rate is stricter than the mean score. A run with one failing grader counts as a miss. `routing-misc-source-review-...` scored a mean of about 0.82 but passes every grader in only 4 of 10 runs, because the model often skips `ctf-misc`. Its baseline is now 0.40, which records that weak route instead of hiding it.
- **Trade-off**: A one-off run error no longer fails the gate on its own, so a cause that errors only sometimes shows up only as rechecks in the output.
