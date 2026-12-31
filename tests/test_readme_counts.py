"""README.md lists every skill and states file counts. Compare with disk."""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
README = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
TABLE_ROW = re.compile(
    r"^\| \[\*\*(ctf-[\w-]+)\*\*\]\(skills/[^)]+\) \| (\d+)[^|]*\| (\d+|—) \|", re.M
)
DIAGRAM_NODE = re.compile(r'\["(ctf-[\w-]+) \((\d+) docs')


def _docs(skill: str) -> int:
    folder = REPO_ROOT / "skills" / skill
    return sum(p.name != "SKILL.md" for p in folder.glob("*.md"))


def _scripts(skill: str) -> int:
    folder = REPO_ROOT / "skills" / skill / "scripts"
    return sum(p.suffix in {".py", ".sh"} for p in folder.glob("*"))


class TestReadmeCounts(unittest.TestCase):
    def test_table_matches_disk(self):
        rows = TABLE_ROW.findall(README)
        self.assertTrue(rows, "no skill rows found in README.md")
        for skill, docs, scripts in rows:
            with self.subTest(skill=skill):
                self.assertEqual(int(docs), _docs(skill))
                self.assertEqual(0 if scripts == "—" else int(scripts), _scripts(skill))

    def test_diagram_covers_the_table_and_matches_disk(self):
        nodes = dict(DIAGRAM_NODE.findall(README))
        self.assertEqual(set(nodes), {row[0] for row in TABLE_ROW.findall(README)})
        for skill, docs in nodes.items():
            with self.subTest(skill=skill):
                self.assertEqual(int(docs), _docs(skill))

    def test_every_skill_is_listed(self):
        for skill in (REPO_ROOT / "skills").glob("*/SKILL.md"):
            link = skill.relative_to(REPO_ROOT).as_posix()
            with self.subTest(link=link):
                self.assertIn(f"]({link})", README)

    def test_totals_match_disk(self):
        skills = len(list((REPO_ROOT / "skills").glob("*/SKILL.md")))
        agents = len(list((REPO_ROOT / "agents").glob("*.md")))
        self.assertIn(f"all {skills} skills and {agents} subagents", README)

    def test_writeup_counts_match_disk(self):
        folder = REPO_ROOT / "skills" / "ctf-pwn" / "pwnable-tw"
        writeups = sum(p.name != "README.md" for p in folder.glob("*.md"))
        stated = re.findall(r"(\d+) pwnable\.tw writeups", README)
        self.assertEqual({int(n) for n in stated}, {writeups})


if __name__ == "__main__":
    unittest.main()
