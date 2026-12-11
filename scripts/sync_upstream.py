"""Sync this repository with upstream ljagiello/ctf-skills.

Reads the Path Mapping and Sync Point from .upstream-sync.json and the
upstream clone at UPSTREAM_DIR (default reference/ctf-skills).

  python scripts/sync_upstream.py plan  [REV] [--fetch]   # what changed, read-only
  python scripts/sync_upstream.py apply [REV] [--fetch]   # merge, move the Sync Point
  python scripts/sync_upstream.py check                   # run the local gates

REV defaults to origin/HEAD of the clone. `apply` 3-way merges every mirrored,
translated and shared file (base: upstream at the old Sync Point; ours: this
checkout; theirs: upstream at REV), reruns the port for Ported Files, and
leaves conflict markers where both sides changed the same lines. Running it
again at the same REV does nothing. `apply` and the port need PyYAML.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.upstream_manifest import (  # noqa: E402
    MANIFEST,
    REPO_ROOT,
    Manifest,
    Rule,
    load,
    normalize,
    upstream_tree,
)

UPSTREAM_DIR = Path(
    os.environ.get("UPSTREAM_DIR", REPO_ROOT / "reference" / "ctf-skills")
)


@dataclass(frozen=True)
class Change:
    path: str  # upstream path
    status: str  # added | modified | deleted
    rule: Rule | None  # None: not in the Path Mapping, blocks apply

    @property
    def category(self) -> str:
        return self.rule.category if self.rule else "unclassified"

    @property
    def target(self) -> str:
        if self.rule is None or self.rule.category == "excluded":
            return "-"
        if self.rule.category == "ported":
            return self.rule.target
        return self.rule.target_for(self.path)


def git(*args: str, repo: Path = UPSTREAM_DIR) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def plan(manifest: Manifest, old: dict, new: dict) -> list[Change]:
    changes = []
    for path in sorted(set(old) | set(new)):
        if path not in new:
            status = "deleted"
        elif path not in old:
            status = "added"
        elif normalize(old[path]) != normalize(new[path]):
            status = "modified"
        else:
            continue
        changes.append(Change(path, status, manifest.classify(path)))
    return changes


def merge3(base: bytes, ours: bytes, theirs: bytes) -> tuple[bytes, bool]:
    """Return (merged, conflicted) from `git merge-file`, compared as LF text."""
    with tempfile.TemporaryDirectory() as tmp:
        names = []
        for label, data in (("ours", ours), ("base", base), ("theirs", theirs)):
            f = Path(tmp) / label
            f.write_bytes(normalize(data))
            names.append(str(f))
        proc = subprocess.run(
            ["git", "merge-file", "-p", "-L", "ours", "-L", "base", "-L", "upstream"]
            + names,
            capture_output=True,
        )
    if proc.returncode < 0 or proc.returncode > 127:
        raise RuntimeError(proc.stderr.decode(errors="replace"))
    return proc.stdout, proc.returncode > 0


def resolve(rev: str, fetch: bool) -> str:
    if fetch:
        git("fetch", "--quiet", "origin")
    return git("rev-parse", f"{rev}^{{commit}}")


def show_plan(manifest: Manifest, rev: str, changes: list[Change]) -> None:
    count = git("rev-list", "--count", f"{manifest.sync_point}..{rev}")
    print(f"Sync Point {manifest.sync_point[:7]} -> {rev[:7]} ({count} commits)\n")
    act = [c for c in changes if c.category not in {"excluded", "unclassified"}]
    print(f"To sync ({len(act)}):")
    for c in act:
        print(f"- {c.category} {c.status}: `{c.path}` -> `{c.target}`")
    skip = [c for c in changes if c.category == "excluded"]
    print(f"\nNot ported ({len(skip)}):")
    for c in skip:
        print(f"- {c.status}: `{c.path}`")
    bad = [c for c in changes if c.category == "unclassified"]
    print(f"\nUnclassified ({len(bad)}): add these to the Path Mapping first")
    for c in bad:
        print(f"- {c.status}: `{c.path}`")


def apply(manifest: Manifest, old: dict, new: dict, rev: str) -> int:
    changes = plan(manifest, old, new)
    if any(c.rule is None for c in changes):
        print("refusing: classify the unclassified paths first (run plan)")
        return 1
    if git("status", "--porcelain", "--untracked-files=no", repo=REPO_ROOT):
        print("refusing: commit or stash your tracked changes first")
        return 1
    conflicts, ported = [], False
    for c in changes:
        if c.category == "excluded":
            continue
        if c.category == "ported":
            ported = True
            continue
        rule, ours_path = c.rule, REPO_ROOT / c.target
        base = rule.translate(old.get(c.path, b""))
        theirs = rule.translate(new.get(c.path, b""))
        ours = ours_path.read_bytes() if ours_path.is_file() else b""
        if c.status == "deleted":
            if not ours_path.is_file() or normalize(ours) == normalize(base):
                ours_path.unlink(missing_ok=True)
                print(f"deleted {c.target}")
            else:
                conflicts.append(f"{c.target} (deleted upstream, changed here)")
            continue
        merged, conflicted = merge3(base, ours, theirs)
        ours_path.parent.mkdir(parents=True, exist_ok=True)
        ours_path.write_bytes(merged)
        print(f"{'CONFLICT' if conflicted else 'merged'} {c.target}")
        if conflicted:
            conflicts.append(c.target)
    if ported:
        from scripts.port_evals import port, write

        write(port(new))
    text = MANIFEST.read_text(encoding="utf-8")
    MANIFEST.write_text(text.replace(manifest.sync_point, rev), encoding="utf-8")
    print(f"Sync Point -> {rev}")
    for c in conflicts:
        print(f"resolve: {c}")
    return 1 if conflicts else 0


def check() -> int:
    """Run the local gates in order and stop at the first failure."""
    verify = REPO_ROOT / ".agents" / "skills" / "verify-ctf-skills" / "verify.py"
    env = {**os.environ, "UPSTREAM_REQUIRED": "1"}
    steps = [
        ("G1+G2 pytest", [sys.executable, "-m", "pytest", "tests", "-q"]),
        ("G3 registration", [sys.executable, str(verify), "registration"]),
    ]
    if shutil.which("agy"):
        steps.append(("G6 antigravity", [sys.executable, str(verify), "antigravity"]))
    else:
        print("skip G6: agy is not on PATH")
    for label, cmd in steps:
        print(f"== {label}", flush=True)
        if subprocess.run(cmd, cwd=REPO_ROOT, env=env).returncode != 0:
            print(f"FAIL {label}")
            return 1
    print(
        "ok. Before the pull request, run gate B2: "
        f"python {verify.relative_to(REPO_ROOT).as_posix()} routing"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("cmd", choices=["plan", "apply", "check"])
    ap.add_argument("rev", nargs="?", default="origin/HEAD")
    ap.add_argument("--fetch", action="store_true", help="git fetch the clone first")
    args = ap.parse_args()
    if args.cmd == "check":
        return check()
    manifest = load()
    rev = resolve(args.rev, args.fetch)
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise SystemExit(f"cannot resolve {args.rev}")
    old = upstream_tree(UPSTREAM_DIR, manifest.sync_point)
    new = upstream_tree(UPSTREAM_DIR, rev)
    if args.cmd == "plan":
        show_plan(manifest, rev, plan(manifest, old, new))
        return 0
    return apply(manifest, old, new, rev)


if __name__ == "__main__":
    sys.exit(main())
