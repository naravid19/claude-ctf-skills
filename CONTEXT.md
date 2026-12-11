# Domain Glossary

Glossary of domain concepts and terminology for `claude-ctf-skills`.

## Terms

### Plugin Layout
A packaged bundle of agent skills, configuration, and subagents conforming to the Claude Code plugin specification, installable via the `/plugin` command.

### Claude Code Plugin
Synonym for Plugin Layout. See above.

### CTF Solver Subagent
An autonomous primary subagent invoked within Claude Code to act as team leader, orchestrating challenge analysis, triage, and delegation to specialist subagents.

### Specialist Subagents
Domain-focused subagents providing deep category expertise, scoped tooling, and direct integration with corresponding category skills and exploit automation scripts.

### Multi-Subagent Hierarchy
The cooperative architecture where the primary CTF Solver Subagent conducts initial triage and delegates category-specific deep work to one or more Specialist Subagents without polluting the parent conversation context.

### Skill-Scoped Scripts
Self-contained helper, exploit, or fuzzing scripts stored directly within an individual skill's folder, allowing the skill to function as an independent portable toolkit.

### Repo Tooling
Infrastructure and developer tools stored in the repository root for catalog generation, security auditing, and environment setup.

### Upstream Mirroring
The process of synchronizing updated CTF attack techniques, reference guides, and algorithmic implementations from the upstream knowledge base into this plugin repository while preserving plugin structure.

### Upstream Content Parity
The invariant where skill reference documents and frontmatter match upstream content verbatim, preventing merge conflicts during Upstream Mirroring. A file may differ only if it is listed as a **Documented Divergence**.

### Sync Point
The upstream commit that this repository last finished mirroring. Every **Upstream Mirroring** cycle starts from one Sync Point and ends by recording the next.
_Avoid_: last sync, baseline commit

### Path Mapping
The table that assigns every upstream path to exactly one category: **Mirrored File**, **Translated File**, **Ported File**, **Shared File**, or **Excluded Path**. An upstream path that the table does not cover stops the sync until a person classifies it.

### Mirrored File
An upstream file copied into this repository unchanged (line endings aside), at the path the **Path Mapping** gives it.

### Translated File
An upstream file copied with fixed, recorded rewrite rules, because this repository's layout moved something it refers to. Every Translated File is also a **Documented Divergence**.

### Ported File
An upstream data file that a script converts into this repository's own format, one upstream file to many of ours, such as upstream's routing cases becoming **Routing Eval** cases. The converted files are never edited by hand. Each sync reruns the conversion.
_Avoid_: Translated File (that one keeps its format)

### Shared File
A file that both upstream and this repository edit, such as a test or the **Catalog Generator**. It is merged three ways during a sync, never overwritten.

### Excluded Path
An upstream file or directory that is never ported, such as most of `evals/`, `.opencode/`, or a file this repository replaces with its own, like `README.md`. Each sync still records what changed in it under "Not ported".
_Avoid_: Excluded Tree

### Documented Divergence
A **Mirrored File** or **Translated File** allowed to differ from upstream, together with the recorded reason why.
_Avoid_: exception, known diff

### Routing Eval
A fixed set of challenge prompts, each with the skill or subagent it should reach, used to score whether the plugin still routes correctly after a change.
_Avoid_: benchmark (too broad), eval suite

### Target Harness
An agent host this plugin ships for and verifies against: Claude Code and Antigravity. Each Target Harness has its own manifest in the **Fork-Owned Overlay** and its own load check.
_Avoid_: platform, IDE

### Fork-Owned Overlay
Capabilities, subagents, exploit generators, and plugin manifests maintained exclusively by this repository that extend upstream knowledge without modifying upstream-mirrored markdown files.

### Catalog Generator
The static website generator that compiles skill metadata, technique docs, and exploit scripts into an interactive, zero-dependency search dashboard.

### Exploit Automation Suite
The collection of verified, ready-to-run exploitation and cryptanalysis templates colocated in skill script directories.

### Triage Roles
The five canonical roles used to classify incoming tasks, issues, and pull requests:
- `needs-triage`: Awaiting evaluation by maintainers.
- `needs-info`: Blocked awaiting additional details from reporter.
- `ready-for-agent`: Fully specified and ready for autonomous agent execution.
- `ready-for-human`: Requires manual human implementation or review.
- `wontfix`: Out of scope or will not be addressed.
