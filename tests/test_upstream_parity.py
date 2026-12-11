"""Gate G1: Upstream Content Parity against the recorded Sync Point.

Reads the upstream clone named by UPSTREAM_DIR (default reference/ctf-skills).
Without that clone or its Sync Point commit the tests skip, unless
UPSTREAM_REQUIRED=1, which CI sets so a missing clone fails instead.
"""

import os
import re
import subprocess
import unittest
from pathlib import Path

from scripts.upstream_manifest import REPO_ROOT, load, normalize, upstream_tree

MANIFEST = load()
UPSTREAM_DIR = Path(
    os.environ.get("UPSTREAM_DIR", REPO_ROOT / "reference" / "ctf-skills")
)
REQUIRED = os.environ.get("UPSTREAM_REQUIRED") == "1"


def _load_upstream() -> dict[str, bytes] | None:
    try:
        return upstream_tree(UPSTREAM_DIR, MANIFEST.sync_point)
    except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError):
        return None


UPSTREAM = _load_upstream()


class TestManifest(unittest.TestCase):
    def test_sync_point_is_a_full_commit_id(self):
        self.assertRegex(MANIFEST.sync_point, re.compile(r"^[0-9a-f]{40}$"))


@unittest.skipIf(
    UPSTREAM is None and not REQUIRED,
    f"no upstream clone with {MANIFEST.sync_point[:7]} at {UPSTREAM_DIR}",
)
class TestUpstreamParity(unittest.TestCase):
    def setUp(self):
        if UPSTREAM is None:
            self.fail(
                f"UPSTREAM_REQUIRED=1 but {UPSTREAM_DIR} has no {MANIFEST.sync_point}"
            )

    def test_every_upstream_path_is_classified(self):
        unclassified = sorted(p for p in UPSTREAM if MANIFEST.classify(p) is None)
        self.assertEqual(unclassified, [], "add these to the Path Mapping")

    def test_every_rule_still_matches_something(self):
        stale = [
            r.match
            for r in MANIFEST.rules
            if not any(MANIFEST.classify(p) is r for p in UPSTREAM)
        ]
        self.assertEqual(stale, [], "these Path Mapping rules match no upstream path")

    def test_mirrored_and_translated_files_match_upstream(self):
        drift = []
        for path, data in sorted(UPSTREAM.items()):
            rule = MANIFEST.classify(path)
            if rule is None or rule.category not in {"mirrored", "translated"}:
                continue
            ours = REPO_ROOT / rule.target_for(path)
            if not ours.is_file():
                drift.append(
                    f"missing {ours.relative_to(REPO_ROOT).as_posix()} (from {path})"
                )
            elif normalize(ours.read_bytes()) != normalize(rule.translate(data)):
                drift.append(
                    f"differs {ours.relative_to(REPO_ROOT).as_posix()} (from {path})"
                )
        self.assertEqual(drift, [], "fix the file, or record a Documented Divergence")

    def test_ported_files_match_upstream(self):
        # Imported here: the port needs PyYAML, which the other gates do not.
        from scripts.port_evals import committed, port

        want = {p: normalize(d) for p, d in port(UPSTREAM).items()}
        have = {p: normalize(d) for p, d in committed().items()}
        self.assertEqual(sorted(set(want) ^ set(have)), [], "run scripts/port_evals.py")
        stale = sorted(p for p in want if want[p] != have[p])
        self.assertEqual(stale, [], "run scripts/port_evals.py; never edit by hand")

    def test_shared_files_exist(self):
        missing = [
            rule.target_for(path)
            for path in UPSTREAM
            if (rule := MANIFEST.classify(path))
            and rule.category == "shared"
            and not (REPO_ROOT / rule.target_for(path)).is_file()
        ]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
