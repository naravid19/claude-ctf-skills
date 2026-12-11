# ctf-skills verification map

This folder is the maintained source for verifying what a user of the ctf-skills plugin sees. Read this index before you drive anything, then use the matching feature file as the recipe.

## Baseline preconditions

- Work from a checkout of this repo. Every command below runs from the repo root.
- Set `H=.agents/skills/verify-ctf-skills/verify.py`, and set `VERIFY_RUN_ID` once per run so that all evidence goes to one folder.
- Run `python "$H" doctor` and require exit 0. Note its `WARN` and `info` lines: they decide which recipes can run.
- A recipe that needs a model turn (`prompt`) also needs `loggedIn=True` from the doctor.
- Never edit, disable or uninstall the user's own installed plugins to make a run pass. `--plugin-dir` already takes the place of an installed `ctf-skills`.

## Driving conventions

- Start every recipe from a clean `git status`, or from the change under test and nothing else.
- Treat every command as literal. Keep quoted prompts, flags and labels as written.
- Run CLIs through `python "$H" run <label> -- ...` so that the transcript is kept.
- Send prompts through `python "$H" prompt "..."`. Keep `--model haiku` and a low `--max-turns` unless the recipe says otherwise.
- Drive the catalog in the browser pane by element id, `data-category` or visible text, not by coordinates.

## Proof and skip reporting

- Proof for loading is `registration.summary.json`, with every check `true` and the plugin `path` equal to the repo.
- Proof for a prompt is the `tool_use` lines in the `.summary.txt`, plus the final result. Text alone is not proof.
- Proof for a CLI is its `run-<label>.txt`, which holds the command, the exit code, stdout and stderr.
- Proof for the catalog is a screenshot and a page snapshot taken after the action.
- If an entry point cannot be reached (no login, a missing module), report the command you tried and the precondition that was not met. Do not count it as verified through another path.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph about what the user sees. It then has exactly four H2 sections, in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with verify.py`, and `Gotchas`.

## Features

- [Plugin registration](./plugin-registration.md) checks that loading the plugin registers every skill, slash command and subagent, from this checkout.
- [Solve a challenge](./solve-challenge.md) checks that a user prompt or `/ctf-skills:solve-challenge` routes to the right category skill or subagent.
- [Exploit scripts](./exploit-scripts.md) checks the crypto, reverse, pwn and web script CLIs and their self-tests.
- [Web catalog](./web-catalog.md) checks that the catalog builds and that its search, filters and empty state work.
