# Plugin registration

When a user loads the plugin, Claude Code shows the 12 `ctf-skills:*` skills (each also a slash command) and the 9 `ctf-skills:*` subagents, all from the copy the user loaded.

## Sub-features

- `reg-validate` means the manifest and the component files pass `claude plugin validate`.
- `reg-source` means exactly one `ctf-skills` plugin is loaded, and it comes from this checkout (`ctf-skills@inline`).
- `reg-skills` means every `skills/*/SKILL.md` is registered as the skill `ctf-skills:<dir>`.
- `reg-commands` means every skill is also offered as the slash command `/ctf-skills:<dir>`.
- `reg-agents` means every `agents/*.md` is registered as the subagent `ctf-skills:<stem>`.
- `reg-antigravity` means Antigravity loads the repo as-is, with every skill and agent, and only known warnings.

## How to get to it (user POV)

- Start Claude Code with `claude --plugin-dir <repo>`, then type `/` or `/agents`.
- Install from the marketplace with `/plugin marketplace add naravid19/claude-ctf-skills`, then `/plugin install ctf-skills@claude-ctf-skills`. This path installs from GitHub, not from this checkout. Verify it only after a push.

## Driving it with verify.py

Preconditions:

- `python "$H" doctor` exits 0.

- **Validate.** Run `python "$H" doctor`. The line `ok   plugin validate: exit 0` appears. The `ICON_MISSING` warning from validate is known, and it does not fail the check.
- **Load and compare.** Run `python "$H" registration`. Four `ok` lines appear: one plugin from this repo, all skills registered, all skills offered as slash commands, and all agents registered. Then `info 12 skills, 9 agents, 12 slash commands`. The counts follow the files on disk.
- **Antigravity.** Run `python "$H" antigravity`. It prints `ok   skills: 12 loaded, 12 on disk` and `ok   agents: 9 loaded, 9 on disk`. Each other line starts with `known`, and the command exits 0.
- **Proof.** Open `registration.summary.json` in the printed evidence folder. Every value in `checks` is `true`, and `plugin[0].path` is the repo root.

## Gotchas

- A `SKILL.md` with malformed YAML frontmatter still shows up as a slash command, but it drops out of `skills`. Only `reg-skills` fails. Read the `want` and `got` lists in the summary to find the culprit.
- This check needs no login. The `info model turn: WARN Failed to authenticate` line does not affect it, but it does block [Solve a challenge](./solve-challenge.md).
- The session loads the working tree, including files that are not committed. Check `git status` before you claim a commit is verified.
