---
name: verify-ctf-skills
description: Drive the ctf-skills plugin in this repo the way a user does and capture proof, in Claude Code and Antigravity. Loads the checkout as an inline plugin in a headless `claude -p` session, checks that every skill, slash command and subagent registers, sends real user prompts (for example `/ctf-skills:solve-challenge`), validates the Antigravity load (gate G6), runs the exploit-script CLIs, and builds and browses the web catalog. Use it after changing anything under skills/, agents/, .claude-plugin/, .antigravity-plugin/, scripts/ or skills/*/scripts/, or when you need evidence that the plugin works beyond pytest.
---

# Verify ctf-skills

This repo is a Claude Code plugin, not a server. A user touches it in four ways, and each one has a recipe in [features/](features/README.md):

- They load it into Claude Code (`claude --plugin-dir <repo>` or a marketplace install), and its 12 skills, 12 slash commands and 9 subagents appear. This is the primary surface.
- They type a prompt or a slash command, such as `/ctf-skills:solve-challenge`, and Claude routes it to a skill.
- They run the exploit scripts in `skills/*/scripts/` from a shell.
- They browse the generated web catalog (`_site/index.html`).

Everything goes through one stdlib helper, `verify.py`, which sits next to this file. Run it with the Python that runs the repo (3.12 or later), from any folder. It resolves the repo root itself.

```bash
H=".agents/skills/verify-ctf-skills/verify.py"   # path from the repo root
export VERIFY_RUN_ID="$(date +%Y%m%d-%H%M%S)"     # one evidence folder for the whole run
python "$H" doctor
python "$H" registration
python "$H" antigravity
python "$H" prompt "<user prompt>" [--model haiku] [--max-turns 4] [--allowed-tools "Skill Read Glob Grep"]
python "$H" run <label> -- <command> [args...]
```

Every subcommand prints `evidence: <path>` as its last line. Exit code 0 means the check passed.

## Launch

You don't need to build anything. "Launching" means starting a fresh headless Claude Code session with the checkout loaded as an inline plugin. `verify.py` does this for you with:

```bash
claude -p --plugin-dir <repo> --output-format stream-json --verbose ...
```

Each `registration` or `prompt` call starts its own session and exits when it finishes. No process stays alive between calls.

A session is ready when its stream-json output holds a `system`/`init` event. That event lists `plugins`, `skills`, `agents` and `slash_commands`. Claude Code sends it before it contacts the model, so a missing login does not hide it.

For the exploit scripts, `run` executes the command from the repo root. For the catalog, `run catalog -- python scripts/generate_catalog.py` writes `_site/index.html`, which is gitignored and also built by CI. You open that file in the browser pane.

## Doctor

```bash
python .agents/skills/verify-ctf-skills/verify.py doctor
```

The doctor is read-only. It fails (exit 1) when any of these is wrong:

- the repo has no `.claude-plugin/plugin.json`
- Python is older than 3.12
- `claude` is not on PATH
- `claude plugin validate <repo>` fails

It also prints facts that change what you can drive:

- `WARN claude auth: loggedIn=False` means `prompt` will fail with `Failed to authenticate`. `registration`, `run` and the catalog still work. Ask the user to run `claude auth login`, or to set `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token`. Never type credentials yourself.
- `info module pwn: missing` (and the same for `unicorn`, `galois`, `requests`, `pytest`) tells you which script families can run. The pwn scripts import `pwn`, `unicorn_trace_emu.py` imports `unicorn`, and `async_fuzz.py` imports `requests`. Install them only if the user agrees: `pip install "pwntools==4.15.0" "galois==0.4.11" unicorn requests pytest` (the first two pins match CI).
- `info git: N changed path(s)` shows how much of the checkout differs from HEAD. A headless session loads the working tree, not HEAD.

Run the doctor first, and again whenever a result looks wrong.

## Drive

Use the recipe in the matching `features/*.md` file. Each one gives the exact commands and the end state that proves the feature works. The building blocks are:

- **Registration:** run `python "$H" registration`. It starts a session on the cheapest model (`haiku`, 1 turn) and compares the `init` event against the filesystem. Every `skills/*/SKILL.md` must appear as `ctf-skills:<dir>` in both `skills` and `slash_commands`. Every `agents/*.md` must appear as `ctf-skills:<stem>` in `agents`. There must be exactly one `ctf-skills` plugin entry, and its `path` must be this repo. The expected lists come from the files on disk, so they track new skills without edits.
- **Antigravity load (gate G6):** run `python "$H" antigravity`. It runs `agy plugin validate <repo> --json`, and requires the number of skills and agents Antigravity loads to equal the number on disk. Every error fails the gate. A warning fails it too, with two known exceptions: a `SKILL.md` cut at 24,000 bytes when it is a Mirrored File (ADR 0005: fix upstream), and `AGENTS.md` "never loaded" (contributor instructions, not a plugin rule). It needs `agy` on PATH, never a login, and changes nothing in the user's Antigravity install.
- **Routing Eval (gate B2):** run `python "$H" routing`. It runs `claude plugin eval` on `evals/` with `haiku`, 3 runs and a $3 cap, and counts each case's with-plugin runs that passed every grader. It fails a case only when that count is too unlikely at the case's pass rate in `evals/baseline.json` (an exact binomial tail below 5%) and a 10-run recheck agrees. ADR 0006 gives the rule. A case whose run errored (a hard link, a network drop, a timeout) is rechecked too, and fails only if the recheck errors again, as after a lost login. A partial run fails. `--case <glob>` runs a subset, and `--update-baseline` stores pass rates only with `--runs 10` or more and only when the gate passed. It needs a login and spends money, so run it only when a sync or a change to `skills/` or `agents/` asks for it. It writes results outside `evals/`, because results left in `evals/results/` are hard-linked and make the next run refuse every case. Delete that folder if a plain `claude plugin eval` run left it. The CLI also refuses every run that starts while any file in the repo has a second name, even for a few seconds. Google Drive's upload folder and ruff's cache did this, so `pyproject.toml` keeps ruff's cache in `~/.cache/ruff`. Before each eval the command waits until no plugin file has had a second name for 60 seconds, up to 15 minutes, then names any file still linked. Run nothing in the repo while the eval runs. Subagent cases grade the `Agent` tool: that is the name in tool calls, though the `init` event lists `Task`.
- **User prompt:** run `python "$H" prompt "/ctf-skills:solve-challenge crypto ..."`. The helper prints every `tool_use` the session made (look for `Skill` with `{"skill": "ctf-skills:..."}`, or `Agent`/`Task` naming a `ctf-skills:` subagent) and the final result. Tools are limited to `Skill Read Glob Grep` unless you widen `--allowed-tools`. Widen it only for a recipe that needs more, and never with `--dangerously-skip-permissions`.
- **CLI:** run `python "$H" run <label> -- python skills/<cat>/scripts/<script>.py <args>`. The transcript records the command, the cwd, the exit code, stdout and stderr.
- **Catalog:** build it with `run catalog -- python scripts/generate_catalog.py`, then open `file:///<repo>/_site/index.html` in the browser pane. Drive it by its stable handles: `#searchInput`, `.card[data-category="<skill>"]`, `#noResults` (which gains `.visible`), and `.filter-pill[data-filter="<skill>"]`.

## Evidence

All evidence goes to `<tempdir>/verify-ctf-skills/$VERIFY_RUN_ID/`, which is outside the repo so it never dirties `git status`. On this machine that is `%TEMP%\verify-ctf-skills\<run-id>\`.

| File | What it proves |
| --- | --- |
| `registration.stream.jsonl` | The raw session output, including the `init` event. |
| `registration.summary.json` | The wanted and registered skills and agents, the slash commands, each check's result, and the model turn's outcome. |
| `prompt-<time>.stream.jsonl` and `.summary.txt` | The tool calls the session made and its final answer. |
| `run-<label>.txt` | The full CLI transcript. |
| `catalog-*.png` and `*.aria.txt` | Screenshots and page snapshots that you save from the browser pane. |

Proof standards:

- Drive the real user path. That means `--plugin-dir` plus a real prompt, or the script's real CLI flags. Never import a module and call it directly.
- Capture the action and the resulting state. For a prompt, that is the `tool_use` lines, not only the final text.
- `registration` passing proves loading only. It does not prove that a skill behaves well when invoked. That needs `prompt`.
- A script's `--test` mode uses mock oracles that the script ships with. State that it proves the attack logic, not a live target.
- `model turn: WARN Failed to authenticate` inside a passing `registration` is a reportable gap, not a pass for any prompt-driven feature.

## Cleanup

- Headless sessions exit by themselves. `verify.py` kills its own child if a session runs past `--timeout`. Never kill `claude` processes by name: the user's own sessions share that name.
- Close every browser-pane tab you opened.
- `_site/` is gitignored and rebuilt by CI, so leave it in place.
- Remove any temporary skill or agent files you created to test a failure. Afterwards, `git status --short` must show only the changes you meant to make.
- Never delete the evidence folder. After cleanup, run `ls "$TMP/verify-ctf-skills/$VERIFY_RUN_ID"` (or `dir "%TEMP%\verify-ctf-skills\<run-id>"`) and confirm the files are still there.

## Isolation

Runs are safe to do side by side. Each headless session gets its own session id, and the plugin is read-only to it. Evidence folders are separated by run id.

A headless session still loads the user's global plugins and hooks. Expect a dozen `hook_started` events and a few extra seconds per session. When the checkout is passed with `--plugin-dir`, it takes the place of any installed `ctf-skills`: the `init` event shows `"source": "ctf-skills@inline"` and the repo path. `registration` fails if any other copy shows up.

## Gotchas

- A `SKILL.md` with malformed frontmatter still shows up in `slash_commands`, but it drops out of `skills`, so the model cannot pick it. `registration` reports this as `FAIL every skills/*/SKILL.md registered as a skill`. This failure was confirmed by planting a broken temporary skill.
- Every `prompt` call costs real tokens on the user's account. Default to `--model haiku` and a low `--max-turns`. Use a bigger model only when a recipe needs one.
- On Windows Git Bash, pass Windows paths inside Python code, not `/tmp/...`. The helper uses `tempfile.gettempdir()` for this reason.
