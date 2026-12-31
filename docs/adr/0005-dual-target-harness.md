# ADR 0005: Claude Code and Antigravity as Target Harnesses

## Status
Accepted

## Date
2026-12-11

## Context
This plugin was built for Claude Code. Antigravity can install it today only through its converter (`agy plugin install`), and the converted copy loads badly. `agy plugin validate` on the installed 1.3.0 copy reported:

- `skills 12 · agents 0`. All nine subagents are skipped, because `tools: Bash, Read, ...` is a string and Antigravity's loader expects a YAML list.
- Three `SKILL.md` bodies are larger than the 24,000 bytes Antigravity loads: `ctf-crypto` (41,753), `ctf-forensics` (36,661) and `ctf-misc` (28,043). The rest is cut off.
- The converted manifest has no `version`, so Antigravity's marketplace cannot list it.

`agy plugin validate` on this repository finds no Antigravity manifest at all. Antigravity reads project skills from `.agents/skills/`. Claude Code reads them from `.claude/skills/`.

A probe plugin showed that `tools: [Bash, Read, Grep]` loads in both Claude Code and Antigravity, and that `.antigravity-plugin/plugin.json` can sit next to `.claude-plugin/plugin.json`.

## Decision
1. Claude Code and Antigravity are both **Target Harnesses**. Both manifests are part of the **Fork-Owned Overlay**: `.claude-plugin/plugin.json` and `.antigravity-plugin/plugin.json`. A test keeps their `name`, `version` and `description` identical.
2. Every agent in `agents/` declares `tools:` as a YAML list.
3. Repository-level skills (for example `sync-upstream` and `verify-ctf-skills`) live in `.agents/skills/<name>/`. A short stub in `.claude/skills/<name>/SKILL.md` points to it. No symlinks, because they are unreliable on Windows checkouts.
4. Gate G6 (`verify.py antigravity`) runs `agy plugin validate --json` on every sync. It fails when Antigravity loads fewer skills or agents than exist on disk, on any error, and on any warning except two known ones: truncation of a `SKILL.md` that the **Path Mapping** marks as a **Mirrored File**, and `AGENTS.md` being "never loaded", which is correct because it holds contributor instructions, not a plugin rule. It does not use `--strict`, because the known warnings would always fail it. G6 runs locally, not in CI, because CI has no `agy`.
5. Do not split oversized `SKILL.md` files in this fork, because they are **Mirrored Files** and splitting them would break **Upstream Content Parity**. Propose the split upstream instead. Until upstream splits them, the sync report lists the bytes over the limit for each file, and the Antigravity smoke eval ([ADR 0004](0004-native-routing-eval.md)) shows whether the cut-off text changes routing.

## Consequences
- **Positive**: Antigravity users get all nine subagents and a listable plugin without relying on the converter.
- **Positive**: One copy of each repository skill serves both harnesses.
- **Trade-off**: Two manifests can drift. The manifest test exists to catch that.
- **Trade-off**: Antigravity users still lose the tail of three skills until upstream changes, and this repository cannot fix that alone.

## Update 2026-12-31
Upstream split the three files (ljagiello/ctf-skills#136), and the sync to `0e29246` brought the split here. Every `SKILL.md` now fits, `tests/test_skill_body_size.py` keeps it so, and gate G6 no longer accepts a truncation warning. This retires decision 5, the truncation exception in decision 4 and the last trade-off.
