"""scripts/sync_upstream.py: what a sync would change, and how it merges."""

import subprocess
import unittest

from scripts.sync_upstream import UPSTREAM_DIR, merge3, plan
from scripts.upstream_manifest import load, upstream_tree

MANIFEST = load()
# Upstream commit with two content commits after the first recorded Sync Point.
LATER = "dc851bc2769c118bc3445fc002ea0c7bc002d3e7"
FIRST = "2ad85d368a86c2bc1ce13143a3768f4e55fd1c61"


def _tree(commit):
    try:
        return upstream_tree(UPSTREAM_DIR, commit)
    except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError):
        return None


class TestMerge3(unittest.TestCase):
    def test_takes_upstream_change_and_keeps_ours(self):
        base = b"a\nb\nc\nd\ne\n"
        ours = b"a\r\nB\r\nc\r\nd\r\ne\r\n"  # a Windows checkout
        merged, conflicted = merge3(base, ours, b"a\nb\nc\nD\ne\n")
        self.assertFalse(conflicted)
        self.assertEqual(merged, b"a\nB\nc\nD\ne\n")

    def test_same_line_changed_on_both_sides_conflicts(self):
        merged, conflicted = merge3(b"a\nb\n", b"a\nours\n", b"a\ntheirs\n")
        self.assertTrue(conflicted)
        self.assertIn(b"<<<<<<< ours", merged)
        self.assertIn(b">>>>>>> upstream", merged)

    def test_new_file_is_taken_whole(self):
        merged, conflicted = merge3(b"", b"", b"new\n")
        self.assertFalse(conflicted)
        self.assertEqual(merged, b"new\n")


class TestPlan(unittest.TestCase):
    def test_classifies_each_kind_of_change(self):
        old = {"ctf-web/a.md": b"1", "ctf-web/gone.md": b"x", "README.md": b"r"}
        new = {
            "ctf-web/a.md": b"2",
            "ctf-web/new.md": b"n",
            "README.md": b"r",
            "nowhere/x.txt": b"?",
        }
        got = {(c.path, c.status, c.category) for c in plan(MANIFEST, old, new)}
        self.assertEqual(
            got,
            {
                ("ctf-web/a.md", "modified", "mirrored"),
                ("ctf-web/gone.md", "deleted", "mirrored"),
                ("ctf-web/new.md", "added", "mirrored"),
                ("nowhere/x.txt", "added", "unclassified"),
            },
        )

    def test_line_endings_alone_are_not_a_change(self):
        self.assertEqual(plan(MANIFEST, {"x.md": b"a\r\n"}, {"x.md": b"a\n"}), [])

    def test_first_upstream_update_needs_ten_files(self):
        old, new = _tree(FIRST), _tree(LATER)
        if old is None or new is None:
            self.skipTest(f"no upstream clone with {FIRST[:7]} and {LATER[:7]}")
        act = {
            c.path
            for c in plan(MANIFEST, old, new)
            if c.category not in {"excluded", "unclassified"}
        }
        self.assertEqual(
            act,
            {
                "ctf-forensics/SKILL.md",
                "ctf-forensics/network-advanced.md",
                "ctf-forensics/steganography.md",
                "ctf-forensics/stego-advanced-2.md",
                "ctf-forensics/stego-advanced.md",
                "ctf-malware/SKILL.md",
                "ctf-misc/SKILL.md",
                "ctf-misc/encodings.md",
                "ctf-web/SKILL.md",
                "evals/cases/routing.yaml",
            },
        )


if __name__ == "__main__":
    unittest.main()
