---
name: sync-upstream
description: Bring upstream ljagiello/ctf-skills changes into this repository with scripts/sync_upstream.py, from plan to pull request. Use when the weekly "Upstream sync:" issue opens, when asked to sync or update from upstream, or when reference/ctf-skills has new commits.
---

# Sync upstream

The tool is `scripts/sync_upstream.py`. It reads the **Sync Point** and the **Path Mapping** from `.upstream-sync.json` (terms in `CONTEXT.md`). Every command runs from the repo root. `apply` and `check` need PyYAML and pytest, so run them through uv:

```sh
R="uv run --no-project --python 3.14 --with pytest --with pyyaml"
```

## 1. Plan

```sh
git -C reference/ctf-skills fetch origin   # first time: git clone https://github.com/ljagiello/ctf-skills reference/ctf-skills
python scripts/sync_upstream.py plan        # or: plan <sha> to stop at a given commit
```

The plan lists the files to sync, the paths not ported, and the unclassified paths. An unclassified path blocks `apply`. Add a rule for it to `path_mapping` in `.upstream-sync.json` before the rule that would otherwise catch it. Every category except `mirrored` needs a `reason`. Prefer `excluded` for anything that is not skill content.

## 2. Apply on a branch

```sh
git switch -c sync/upstream-<sha7>
$R python scripts/sync_upstream.py apply <sha>
```

`apply` needs a clean tracked tree. It 3-way merges each mirrored, translated and shared file, with upstream at the old Sync Point as the base. It reruns `scripts/port_evals.py` for Ported Files and moves the Sync Point. Running it again at the same commit does nothing.

A `CONFLICT` line means both sides changed the same lines. Our side wins only for a **Documented Divergence**: keep our lines, and record the reason in the pull request. Otherwise take upstream's lines. Remove every conflict marker before you go on.

## 3. Update the Fork-Owned Overlay

Upstream knows nothing about these, so check each one by hand against the diff:

- `README.md` technique counts and skill tables.
- `agents/*.md` when a skill gained a technique its specialist should know.
- `CHANGELOG.md`: a new version section that lists the upstream commits and the "Not ported" paths from the plan.
- Version: a minor bump when skill content changed. Set it in `.claude-plugin/plugin.json`, `.antigravity-plugin/plugin.json` and `.claude-plugin/marketplace.json`. `tests/test_plugin_manifests.py` fails if they disagree.

## 4. Check

```sh
$R python scripts/sync_upstream.py check
```

This runs pytest with `UPSTREAM_REQUIRED=1` (gate G1, parity at the new Sync Point, and G2), plugin registration (G3), and the Antigravity load (G6). Then run the Routing Eval (gate B2). It needs a Claude login and costs about $0.75:

```sh
python .agents/skills/verify-ctf-skills/verify.py routing
```

A new ported case has no baseline yet. Read its scores, and add them with `--case <name> --update-baseline` only when they look right. A case that scores below its baseline is a routing regression: fix it before the pull request.

## 5. Pull request

Title: `sync: upstream <old7>..<new7>`. In the body, paste the plan, every conflict and how you resolved it, and the output of `check` and the routing gate. Reference the "Upstream sync:" issue so that merging closes it.
