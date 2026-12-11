"""ADR 0005: each Target Harness has its own manifest, and they must agree."""

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLAUDE = REPO_ROOT / ".claude-plugin" / "plugin.json"
ANTIGRAVITY = REPO_ROOT / ".antigravity-plugin" / "plugin.json"
MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"
SHARED_FIELDS = ("name", "version", "description")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class TestPluginManifests(unittest.TestCase):
    def test_both_target_harness_manifests_exist(self):
        for path in (CLAUDE, ANTIGRAVITY):
            with self.subTest(manifest=path.relative_to(REPO_ROOT).as_posix()):
                self.assertTrue(path.is_file())

    def test_manifests_agree_on_identity_and_version(self):
        claude, antigravity = _load(CLAUDE), _load(ANTIGRAVITY)
        for field in SHARED_FIELDS:
            with self.subTest(field=field):
                self.assertIn(field, antigravity)
                self.assertEqual(antigravity[field], claude[field])

    def test_marketplace_lists_the_manifest_version(self):
        claude = _load(CLAUDE)
        entry = next(
            p for p in _load(MARKETPLACE)["plugins"] if p["name"] == claude["name"]
        )
        self.assertEqual(entry["version"], claude["version"])


if __name__ == "__main__":
    unittest.main()
