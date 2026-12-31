# claude-ctf-skills

All notable changes to this project are documented here. This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Fixed

- The Tests workflow installs `sympy`, `fpylll`, `cysignals`, `pycryptodome` and `httpx`. Without them it skipped 15 crypto tests and one web test on every run. It now fails when a test library does not import, and gives the `ctf-pwn` script import test the binary it needs, so that test runs too.
- `README.md` listed 4 docs for `ctf-ai-ml` (3) and 13 for `ctf-misc` in the diagram (14). `tests/test_readme_counts.py` compares the table, the diagram and the totals with the files on disk, and fails when a skill is not listed.
- The README step in `CONTRIBUTING.md` names the right columns, the diagram and the test that checks them.

## 1.5.0 — 2026-12-31

Upstream sync `dc851bc..0e29246`: install lines that named the wrong package are fixed, and every `SKILL.md` loads in full in Antigravity. The Routing Eval gate no longer fails on noise.

### Security

- Skills and `scripts/install_ctf_tools.sh` no longer tell an agent to install a package that is not the tool (upstream `2454bf2`). `FSEventsParser`, `retdec-decompiler`, `simba-simplifier`, `mcp-server-windbg` and `jadx-mcp-server` are third-party placeholders on PyPI, `tavily` is not Tavily's SDK, `coppersmith` and `bleichenbacher` are unregistered names anyone can claim, and the crates.io `flatter` is an unrelated tool. Version 1.4.0 and earlier contain these lines. `tests/test_install_names.py` fails if one comes back.

### Upstream sync `dc851bc..0e29246`

- Merged with `scripts/sync_upstream.py apply`, no conflicts. Upstream content: `b616f89` (moves one-liner sections of `ctf-crypto`, `ctf-forensics` and `ctf-misc` into a new `field-notes.md` each, so every `SKILL.md` body fits in 24,000 bytes) and `2454bf2` (the install fixes above). `64e914a` only edits upstream's README, and the other three commits bump dependencies of upstream's promptfoo suite.
- Upstream's new `tests/test_install_names.py` and `tests/test_skill_body_size.py` are translated: the first skips the `reference/` clone, the second looks under `skills/`.
- `agents/ctf-crypto.md`, `agents/ctf-forensics.md` and `agents/ctf-misc.md` list `field-notes.md`. `CONTRIBUTING.md` takes upstream's two new rules.
- Not ported (excluded by the Path Mapping): `CONTRIBUTING.md`, `README.md`, `evals/README.md`, `evals/cases/rules.yaml`, `evals/lib/assertions.js`, `evals/package.json` and `evals/package-lock.json`.

### Fixed

- `ctf-solver` now says when to pick it: an unknown category, a bundle that spans several categories, or an end-to-end solve. A mixed bundle went to `ctf-forensics` in 2 of 10 runs before; `subagent-ctf-solver` now passes 43 of 43 runs, and its baseline is 1.00.
- `verify.py routing` fails when `--case` matches no case. It passed without measuring anything.
- `solve-challenge` no longer loads for a plain coding question. A translated rule in `.upstream-sync.json` adds one sentence to its mirrored description; the negative routing case went from 19 of 30 passing runs to 48 of 54.

### Changed

- Gate G6 (`verify.py antigravity`) fails on a truncated `SKILL.md`. It accepted that warning while upstream's three oversized files were unsplit (ADR 0005).
- The Routing Eval gate (`verify.py routing`) no longer fails on noise. Baselines are pass rates from 10 runs per case, a case fails only on an exact binomial test that a 10-run recheck confirms, errored runs are measured again, and each eval waits until no plugin file has been hard-linked for 60 seconds. [ADR 0006](docs/adr/0006-routing-gate-statistics.md) gives the reasons.

## 1.4.0 — 2026-12-11

Upstream sync `2ad85d3..dc851bc` through the new sync tooling, native Antigravity loading, and a Routing Eval with its first baseline.

### Upstream sync `2ad85d3..dc851bc`

- Merged with `scripts/sync_upstream.py apply`, no conflicts. Upstream content: `976fa55` (PDF incremental-update revision recovery, malicious PDF triage, C2PA JUMBF manifests and hidden APPn segments in `ctf-forensics`; Trojan Source BiDi controls in `ctf-misc`) and `553ec0b` (an unreachable Trojan Source link replaced by the arXiv paper). The other ten commits only bump dependencies of upstream's promptfoo suite.
- 5 new routing cases ported from upstream (24 in all): JPEG content credentials, PDF revision recovery, a phishing PDF on the forensics-vs-malware boundary, source review where displayed logic differs, and a Trojan Source PHP parameter.
- `agents/ctf-forensics.md` and `agents/ctf-misc.md` name the new techniques.
- Not ported (excluded by the Path Mapping): `README.md`, `evals/README.md`, `evals/cases/rules.yaml`, `evals/fixtures/**`, `evals/fixtures-src/**` (PDF-revision and BiDi fixtures for upstream's rules suite), `evals/lib/assertions.js`, `evals/package.json` and `evals/package-lock.json`.

### Fixed

- `scripts/install_ctf_tools.sh` linked PayloadsAllTheThings to `ctf-web/payloads/`, upstream's layout. It now uses `skills/ctf-web/payloads/` through a translated Path Mapping rule, and `.gitignore` ignores that folder.

### Added

- `.upstream-sync.json` records the upstream **Sync Point** (`2ad85d3`) and the **Path Mapping**, which classifies every upstream path as mirrored, translated, shared or excluded.
- `tests/test_upstream_parity.py` (gate G1) fails when a mirrored or translated file drifts from upstream at the Sync Point, when an upstream path is unclassified, or when a mapping rule matches nothing. The Tests workflow checks out upstream at the Sync Point and requires this gate.
- Antigravity is now a Target Harness (ADR 0005). `.antigravity-plugin/plugin.json` lets `agy plugin install` load the repository as-is: all 12 skills and 9 subagents. `tests/test_plugin_manifests.py` keeps both manifests and the marketplace entry on one name and version.
- `verify-ctf-skills` (in `.agents/skills/`, with a Claude Code stub in `.claude/skills/`) drives the plugin like a user in both harnesses. Its `antigravity` command is gate G6: it fails when Antigravity skips a skill or agent, or reports a warning that is not known.
- Routing Eval (ADR 0004) on `claude plugin eval`, in `evals/`: 19 cases ported from upstream's routing cases by `scripts/port_evals.py` (a Ported File, rechecked by gate G1), plus 9 fork-owned cases that check which subagent a challenge goes to. `tests/test_routing_eval.py` requires a case for every skill and every subagent. `verify.py routing` (gate B2) runs the eval locally and fails when a case scores below `evals/baseline.json` or a run errors.
- `scripts/sync_upstream.py` syncs from upstream in three steps. `plan` lists what changed since the Sync Point, and how each path maps here. `apply` merges those changes with a 3-way merge, using upstream at the old Sync Point as the base, then reruns the port and moves the Sync Point. `check` runs the local gates. The `sync-upstream` skill walks a maintainer from plan to pull request. The weekly **Upstream watch** workflow opens or updates one `Upstream sync:` issue when upstream moves.
- Glossary terms for the sync workflow in `CONTEXT.md`, and ADR 0004 (native Routing Eval) and ADR 0005 (Claude Code and Antigravity as Target Harnesses). Both ADRs are accepted, and later changes implement them.

### Changed

- Subagents in `agents/` declare `tools:` as a YAML list. Antigravity skipped all nine when it was a string. `tests/test_agents.py` now enforces the list form.

## 1.3.0 — 2026-11-07

Upstream metadata synchronization through commit `2ad85d3`, multi-subagent specialist architecture expansion, and exploit automation suite expansion with cryptography and reverse engineering generator suites.

### Added

- **Multi-Subagent Specialist Architecture** (`agents/`):
  - Refactored `agents/ctf-solver.md` as the primary CTF Team Leader & Triage Orchestrator (`mode: primary`).
  - Added 8 dedicated specialist subagents under `agents/`:
    - `ctf-pwn.md` (binary exploitation, ROP, heap, format strings)
    - `ctf-web.md` (web security, auth bypass, injection, fuzzing)
    - `ctf-crypto.md` (mathematical cryptanalysis, RSA, ECC, lattices)
    - `ctf-reverse.md` (decompilation, emulation, MBA simplification)
    - `ctf-forensics.md` (PCAP, memory analysis, disk images, stego)
    - `ctf-malware.md` (script deobfuscation, shellcode, YARA rules)
    - `ctf-misc.md` (pyjail/bashjail sandbox escapes, esoteric ciphers)
    - `ctf-osint.md` (geolocation, identity correlation, DNS recon)
  - Documented architectural decisions in `docs/adr/0003-multi-subagent-specialist-architecture.md`.
  - Enforced Zero-Diff Upstream Content Parity across all 12 skills (135/136 markdown files matching upstream byte-for-byte), with Fork-Owned Overlay boundaries documented in `CONTEXT.md`, `CONTRIBUTING.md`, and ADR 0003.
  - Added `tests/test_agents.py` validating agent definitions, frontmatter schema, and tool allowances.
- **Exploit Automation Suite Expansion**:
  - `skills/ctf-crypto/scripts/padding_oracle_suite.py`: Automated CBC PKCS#7 (Vaudenay) byte-by-byte decryption (`decrypt_ciphertext`), arbitrary block forgery (`forge_ciphertext`), intermediate state recovery (`get_intermediate_block`), and RSA PKCS#1 v1.5 (Bleichenbacher) adaptive chosen-ciphertext padding oracle solver (`bleichenbacher_attack`) with mock oracle self-tests.
  - `skills/ctf-crypto/scripts/rsa_attack_suite.py`: Multi-vector RSA attack suite covering Wiener's continued fractions attack, Fermat's close-prime factorization, Common Factor attack via pairwise GCD, Common Modulus attack, and Hastad's broadcast attack via CRT and integer root.
  - `skills/ctf-reverse/scripts/unicorn_trace_emu.py`: CPU emulation tracer for x86 (32-bit) and x86_64 (64-bit) shellcode using Unicorn Engine, tracking instructions, registers (`eax`/`rax`, `esp`/`rsp`, `eip`/`rip`), and memory without host execution.
  - Added test suites: `tests/test_crypto_scripts.py` and `tests/test_reverse_scripts.py`.
- **Upstream Metadata Alignment**:
  - Added `author: Lukasz Jagiello` across all 12 category skills (`skills/*/SKILL.md`).
  - Added `CITATION.cff` for academic and software attribution.
  - Added Schema.org `SoftwareSourceCode` JSON-LD, upstream write-up link, and author meta tags in `scripts/generate_catalog.py`.

### Changed

- Updated `.github/workflows/markdown-lint.yml` to `DavidAnson/markdownlint-cli2-action@v25`.
- Updated `scripts/generate_catalog.py` with SEO metadata, author footer attribution, and automatic discovery of 10 exploit scripts.
- Updated `README.md`: bumped version badge to 1.3.0, documented 9 subagents and 10 exploit scripts, added upstream write-up and sponsors links.
- Bumped plugin and marketplace manifests (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`) to `1.3.0`.

### Not ported

Per [ADR 0002](docs/adr/0002-upstream-sync-scope-exclusions.md), the following upstream directories and configurations are excluded from `claude-ctf-skills`:
- `evals/`: Node.js / promptfoo benchmark harness and challenge dataset (this plugin is a pure, zero-dependency Claude Code agent skills repository).
- `.opencode/`: OpenCode agent tool definitions and metadata (translated into native Claude Code subagent definitions in `agents/` per [ADR 0003](docs/adr/0003-multi-subagent-specialist-architecture.md)).

### Verification

- `python -m pytest` passes 100% (113 passed, 9 skipped across 122 tests).
- Catalog generation (`scripts/generate_catalog.py`) verified with 12 skills, 124 techniques, and 10 exploit scripts.

## 1.2.0 — 2026-10-24

Upstream sync from [ljagiello/ctf-skills](https://github.com/ljagiello/ctf-skills) (`c332c7b` through `2b396aa`, 13 commits), translating `<skill>/` paths to `skills/<skill>/` per ADR 0001.

### Added

- **New skill**: `ctf-similar-search` — Tavily-API-backed search/extract for similar CTF writeups (needs `TAVILY_API_KEY`); scripts relocated to `skills/ctf-similar-search/scripts/` to match the repo's skill-scoped-script convention.
- **`ctf-pwn/pwnable-tw/`**: 43 solved pwnable.tw challenge writeups plus an index `README.md`, as reference material for `ctf-pwn` and the `ctf-solver` subagent.
- **New technique docs**: `ctf-reverse/mba-simplification.md` (msynth), `ctf-reverse/radare2-r2pipe.md` (r2ghidra, ESIL, r2frida), `ctf-pwn/attack-playbook.md`, `ctf-pwn/static-signals.md`, `ctf-web/auth-infra.md`, `ctf-web/auth-jwt.md`, `ctf-web/client-side.md`, `ctf-misc/audio.md`, `solve-challenge/difficulty-routing.md`.
- **MCP server integration guides** (`tools-mcp.md`) for `ctf-pwn`, `ctf-reverse`, `ctf-web`, `ctf-osint`, `ctf-malware` (IDA/Ghidra/JADX/WinDbg/Playwright/Burp).
- `tests/test_reverse_r2_snippets.py` for the new radare2/r2pipe snippets.

### Changed

- Updated crypto/forensics/osint/misc/pwn/reverse/web technique docs, `scripts/install_ctf_tools.sh`, `tests/test_pwn_scripts.py`, and `skills/ctf-pwn/scripts/shellcraft_asm.py` with upstream fixes and additions.
- README category table and architecture diagram counts refreshed for the categories touched by this sync.
- CONTRIBUTING.md: documented the `TAVILY_API_KEY` external-service requirement for `ctf-similar-search`, next to the existing PayloadsAllTheThings note.

### Fixed

- `tests/test_pwn_scripts.py`: the real-import test pointed `_SCRIPTS_DIR` at the pre-plugin `ctf-pwn/scripts/` path (missed in the ADR 0001 path translation); now `skills/ctf-pwn/scripts/`. The test still skips when `pwntools` is absent.

### Not ported

- Upstream's `evals/` (promptfoo/Node eval suite with its own `package-lock.json` and binary fixtures) — different stack from this repo's pytest `tests/`; not adopted.
- Upstream's `.opencode/` agent definitions — a different agent framework, not the Claude Code plugin shape this repo targets.

### Verification

- `pytest tests/` (minus the pre-existing, unrelated `test_skill_security_auditor.py` import error), `scripts/verify_crypto_examples.py`, and `markdownlint-cli2` ran clean on every phase.
- `lychee` (link checking) was **not** run for this sync — it needs network access this session didn't exercise. Flagging it here rather than leaving it a silent gap; a future sync (or this repo's CI) should run `lychee` over the new/changed files before relying on this entry as a complete verification record.

## 1.1.0 — 2026-09-27

Major upstream sync from [ljagiello/ctf-skills](https://github.com/ljagiello/ctf-skills) (modernization commit `61c2efe` through `c332c7b`), incorporating over 10,000 lines of modern CTF attack techniques, scripts, and test suites.

### Added

- **New CTF reference techniques**:
  - `skills/ctf-crypto/dh-attacks.md`: Classic and modern Diffie-Hellman attacks (confinement, Lim-Lee, small subgroup).
  - `skills/ctf-crypto/modern-ciphers-4.md`: Poly1305 key recovery, ChaCha20/Poly1305 state manipulation.
  - `skills/ctf-crypto/post-quantum.md`: Post-quantum cryptography vulnerabilities and lattice foundations.
  - `skills/ctf-reverse/unicorn-emulation.md`: Comprehensive Unicorn Engine CPU emulation guide for shellcode, custom archs, and crypto routine recovery.
  - `skills/ctf-web/pat-reference.md`: Port Address Translation and advanced network tunneling reference.
  - `skills/ctf-web/python-requests.md`: Robust Python HTTP exploitation patterns and concurrency.
- **Skill-scoped exploit scripts**:
  - `skills/ctf-pwn/scripts/`: `fmtstr_payload_suite.py`, `ret2libc_two_stage.py`, `seccomp_orw_generator.py`, `shellcraft_asm.py`, `srop_execve.py`.
  - `skills/ctf-web/scripts/`: `async_fuzz.py` for high-throughput asynchronous parameter fuzzing.
- **New test suites**:
  - `tests/test_crypto_snippets.py`, `tests/test_misc_snippets.py`, `tests/test_pwn_scripts.py`, `tests/test_web_requests_snippets.py`.
- **Engineering documentation & architecture**:
  - `CONTEXT.md`: Project domain glossary for Claude Code plugin layout and conventions.
  - `docs/adr/0001-claude-plugin-layout.md`: Architectural decision record for plugin directory separation.
  - `docs/adr/0002-catalog-ui-and-documentation-architecture.md`: Architectural decision record for web catalog UI and documentation standards.
  - `docs/agents/`: Configuration for issue tracker, triage labels, and domain doc consumption.
- **Web Catalog (GitHub Pages)**:
  - Redesigned `scripts/generate_catalog.py` with Terminal Cyber Dark aesthetic (Zinc-950/Cyan/Emerald palette).
  - Added zero-dependency, real-time client-side search across skills, techniques, and scripts.
  - Added category filter pills and 1-click clipboard copy widget for `/plugin marketplace add`.
  - Added first-class discovery and tags for skill-scoped exploit scripts.

### Changed

- Complete overhaul of `README.md`: Added Mermaid workflow diagram, comprehensive category and tool matrix (11 categories, 113 technique documents, 6 exploit scripts), detailed exploit template guides, toolchain installation groups, and testing/auditing workflows.
- Modernized `ctf-crypto` techniques away from SageMath reliance toward pure Python, `fpylll`, `gmpy2`, and `sympy`.
- Greatly expanded `ctf-misc/pyjails.md` and `ctf-misc/bashjails.md` with modern audit hook trampolines and BASH_ENV vectors.
- Enhanced `scripts/install_ctf_tools.sh` with installations for `unicorn`, `capstone`, `ropper`, and `fpylll`.
- Updated `CONTRIBUTING.md` with PayloadsAllTheThings external bulk wordlist guidelines and crypto verification testing commands.
- Enhanced `scripts/verify_crypto_examples.py` with automatic `skills/` path detection for plugin directory layouts.

### Fixed

- `scripts/skill_security_auditor.py`: Redacted credentials (`[REDACTED]`) to prevent CodeQL clear-text logging alerts and secret leaks.
- Removed dead `libc.blukat.me` links in format-string documentation.
- Fixed `skill-security-audit-comment.yml` workflow to skip gracefully when report artifacts are absent.

## 1.0.0 — 2026-09-08

First release of **claude-ctf-skills** as a Claude Code plugin, built on [ljagiello/ctf-skills](https://github.com/ljagiello/ctf-skills) (MIT).

### Added

- **Claude Code plugin manifest** (`.claude-plugin/plugin.json`) — installs as the `ctf-skills` plugin.
- **Self-marketplace** (`.claude-plugin/marketplace.json`) — the repo is its own marketplace, so `/plugin marketplace add naravid19/claude-ctf-skills` then `/plugin install ctf-skills@claude-ctf-skills` works.
- **`ctf-solver` subagent** — autonomous end-to-end challenge triage and solving in its own context (`@ctf-skills:ctf-solver`).
- **9 category skills** — `ctf-web`, `ctf-pwn`, `ctf-reverse`, `ctf-crypto`, `ctf-forensics`, `ctf-misc`, `ctf-ai-ml`, `ctf-malware`, `ctf-osint` — model-invoked, selected automatically by challenge context.
- **2 orchestrator skills** — `/ctf-skills:solve-challenge` (triage and route) and `/ctf-skills:ctf-writeup` (submission-style writeup).
- **GitHub Pages skill catalog** — generated from `SKILL.md` frontmatter, deployed on push to `main`.

### Changed

- Relocated all skills into `skills/<name>/SKILL.md` per the Claude Code plugin layout; skill discovery, the catalog generator, and CI updated to match.
- Rewrote the README around the plugin (install paths, model-invoked vs user-invoked skills, workflow, updating) and credited the upstream project.
- Dual-attributed the MIT `LICENSE` — original author retained, plugin packaging added.

### Fixed

- GitHub Pages catalog links now use the repo-relative `skills/…` path, so technique and `SKILL.md` links resolve instead of 404ing. Guarded by `tests/test_catalog_links.py`.
