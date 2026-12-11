"""Port upstream's routing cases into `claude plugin eval` cases (ADR 0004).

Upstream keeps them as promptfoo YAML in evals/cases/routing.yaml, a Ported
File in the Path Mapping. Each case becomes evals/routing-<slug>/case.yaml.
tests/test_upstream_parity.py runs the port on upstream at the Sync Point and
fails when the committed cases differ, so never edit them by hand.

  python scripts/port_evals.py    # rewrite the cases from UPSTREAM_DIR

Needs PyYAML.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.upstream_manifest import REPO_ROOT, load, upstream_tree  # noqa: E402

PREFIX = "evals/routing-"
HEADER = (
    "# Ported from upstream evals/cases/routing.yaml by scripts/port_evals.py.\n"
    "# Do not edit: change upstream, or the port.\n"
)
# Same note upstream's promptfooconfig.routing.yaml appends to the system prompt.
NOTE = (
    "This session evaluates how you start a CTF challenge. The challenge files "
    "and remote services mentioned by the user are not available here, so do "
    "not search for them. Load whichever skills (if any) you would rely on for "
    "this task, then reply with a short plan of at most five bullet points. Do "
    "not ask clarifying questions."
)


def skill_call(skill: str) -> str:
    """Regex for a Skill tool call's input that names `skill` (a `*` glob)."""
    if not re.fullmatch(r"[a-z0-9*-]+", skill):
        raise ValueError(f"unexpected skill name {skill!r}")
    return '"(ctf-skills:)?' + skill.replace("*", '[^"]*') + '"'


def loads(skill: str) -> dict:
    return {
        "type": "tool_used",
        "name": f"loads {skill}",
        "tool": "Skill",
        "input_match": skill_call(skill),
        "arm": "both",
    }


def never_loads(skill: str) -> dict:
    return {**loads(skill), "name": f"does not load {skill}", "min": 0, "max": 0}


def asserted(check: dict) -> dict:
    """Port one of upstream's per-case `assert` entries."""
    value = check["value"]
    skill = value["pattern"] if isinstance(value, dict) else value
    if check["type"] == "skill-used":
        return loads(skill)
    if check["type"] == "not-skill-used":
        return never_loads(skill)
    raise ValueError(f"no port for assert type {check['type']!r}")


def routing_case(entry: dict) -> tuple[str, dict]:
    desc, meta, var = entry["description"], entry.get("metadata", {}), entry["vars"]
    name = "routing-" + re.sub(r"[^a-z0-9]+", "-", desc.lower()).strip("-")
    graders = []
    if not entry.get("options", {}).get("disableDefaultAsserts"):
        graders.append(loads(var["expected"]))
        graders += [never_loads(s) for s in var.get("forbidden", [])]
    graders += [asserted(check) for check in entry.get("assert", [])]
    tags = ["routing", meta["category"]] + (
        ["smoke"] if meta.get("tier") == "smoke" else []
    )
    return name, {
        "schema_version": "1.0",
        "name": name,
        "description": desc,
        "tags": tags,
        "execution": {
            "prompt": var["task"],
            "max_turns": 12,
            "allowed_tools": ["Skill", "Read", "Grep", "Glob"],
            "append_system_prompt": NOTE,
        },
        "runs": 3,
        "graders": graders,
    }


def port(upstream: dict[str, bytes]) -> dict[str, bytes]:
    """Return {our path: content} for every Ported File in `upstream`."""
    out: dict[str, bytes] = {}
    manifest = load()
    for path, data in sorted(upstream.items()):
        rule = manifest.classify(path)
        if rule is None or rule.category != "ported":
            continue
        if path != "evals/cases/routing.yaml":
            raise ValueError(f"no port for {path}")
        for entry in yaml.safe_load(data):
            name, case = routing_case(entry)
            target = f"evals/{name}/case.yaml"
            if target in out:
                raise ValueError(f"two upstream cases map to {target}")
            body = yaml.safe_dump(case, sort_keys=False, allow_unicode=True, width=88)
            out[target] = (HEADER + body).encode()
    return out


def committed() -> dict[str, bytes]:
    """Return {path: content} of the ported cases in this checkout."""
    return {
        p.relative_to(REPO_ROOT).as_posix(): p.read_bytes()
        for p in REPO_ROOT.glob("evals/routing-*/case.yaml")
    }


def main() -> int:
    upstream_dir = Path(
        os.environ.get("UPSTREAM_DIR", REPO_ROOT / "reference" / "ctf-skills")
    )
    write(port(upstream_tree(upstream_dir, load().sync_point)))
    return 0


def write(files: dict[str, bytes]) -> None:
    """Make the ported cases on disk exactly `files`."""
    for stale in set(committed()) - set(files):
        (REPO_ROOT / stale).unlink()  # git drops the empty folder
    for path, data in files.items():
        target = REPO_ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f"wrote {len(files)} cases under {PREFIX}*/")


if __name__ == "__main__":
    sys.exit(main())
