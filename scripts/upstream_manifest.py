"""Read the upstream sync manifest and the upstream tree it points at.

The manifest (`.upstream-sync.json`) records the Sync Point and the Path
Mapping. Rules are tried in order and the first whose `match` fits the
upstream path wins. `match` uses fnmatch, so `*` also crosses `/`.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / ".upstream-sync.json"
CATEGORIES = {"mirrored", "translated", "ported", "shared", "excluded"}


@dataclass(frozen=True)
class Rule:
    match: str
    category: str
    target: str | None
    rewrites: tuple[tuple[str, str], ...]
    reason: str | None

    def target_for(self, path: str) -> str | None:
        return self.target.replace("{path}", path) if self.target else None

    def translate(self, data: bytes) -> bytes:
        for old, new in self.rewrites:
            data = data.replace(old.encode(), new.encode())
        return data


@dataclass(frozen=True)
class Manifest:
    upstream: str
    sync_point: str
    rules: tuple[Rule, ...]

    def classify(self, path: str) -> Rule | None:
        return next((r for r in self.rules if fnmatchcase(path, r.match)), None)


def load(path: Path = MANIFEST) -> Manifest:
    raw = json.loads(path.read_text(encoding="utf-8"))
    rules = []
    for entry in raw["path_mapping"]:
        category = entry["category"]
        if category not in CATEGORIES:
            raise ValueError(f"{entry['match']}: unknown category {category!r}")
        if category != "excluded" and not entry.get("target"):
            raise ValueError(f"{entry['match']}: {category} rule needs a target")
        if category != "mirrored" and not entry.get("reason"):
            raise ValueError(f"{entry['match']}: {category} rule needs a reason")
        rules.append(
            Rule(
                match=entry["match"],
                category=category,
                target=entry.get("target"),
                rewrites=tuple(tuple(pair) for pair in entry.get("rewrites", [])),
                reason=entry.get("reason"),
            )
        )
    return Manifest(raw["upstream"], raw["sync_point"], tuple(rules))


def normalize(data: bytes) -> bytes:
    """Compare content, not line endings: Windows checkouts use CRLF."""
    return data.replace(b"\r\n", b"\n")


def upstream_tree(repo: Path, commit: str) -> dict[str, bytes]:
    """Return {path: content} for every file in `commit` of the upstream clone."""
    listing = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-r", "-z", commit],
        capture_output=True,
        check=True,
    ).stdout
    blobs = []
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        meta, path = entry.split(b"\t", 1)
        _mode, kind, sha = meta.split()
        if kind == b"blob":
            blobs.append((path.decode(), sha))
    batch = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=b"".join(sha + b"\n" for _, sha in blobs),
        capture_output=True,
        check=True,
    ).stdout
    tree, offset = {}, 0
    for path, _sha in blobs:
        header_end = batch.index(b"\n", offset)
        size = int(batch[offset:header_end].split()[2])
        start = header_end + 1
        tree[path] = batch[start : start + size]
        offset = start + size + 1
    return tree
