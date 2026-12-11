"""ADR 0004: keep the Routing Eval in evals/ in step with skills/ and agents/.

The eval calls a model and costs money, so it runs on demand. These checks are
free: every skill and every subagent must be the target of at least one case.
"""

import re
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

REPO_ROOT = Path(__file__).resolve().parent.parent
TARGET = re.compile(r'"\(ctf-skills:\)\?([a-z0-9-]+)"')


def _targets(tool: str) -> dict[str, set[str]]:
    """Return {name: cases} for every case that requires a `tool` call on name."""
    found: dict[str, set[str]] = {}
    for path in sorted(REPO_ROOT.glob("evals/*/case.yaml")):
        case = yaml.safe_load(path.read_text(encoding="utf-8"))
        for grader in case["graders"]:
            if grader["type"] != "tool_used" or grader["tool"] != tool:
                continue
            if grader.get("min", 1) < 1:
                continue
            match = TARGET.fullmatch(grader.get("input_match", ""))
            if match:
                found.setdefault(match[1], set()).add(case["name"])
    return found


@unittest.skipIf(yaml is None, "needs PyYAML")
class TestRoutingEval(unittest.TestCase):
    def test_case_names_match_their_folders(self):
        for path in REPO_ROOT.glob("evals/*/case.yaml"):
            with self.subTest(case=path.parent.name):
                case = yaml.safe_load(path.read_text(encoding="utf-8"))
                self.assertEqual(case["name"], path.parent.name)

    def test_every_skill_has_a_routing_case(self):
        skills = {p.parent.name for p in REPO_ROOT.glob("skills/*/SKILL.md")}
        targets = _targets("Skill")
        self.assertEqual(sorted(skills - set(targets)), [], "add a routing case")
        self.assertEqual(sorted(set(targets) - skills), [], "no such skill")

    def test_every_subagent_has_a_case(self):
        agents = {p.stem for p in REPO_ROOT.glob("agents/*.md")}
        targets = _targets("Agent")
        self.assertEqual(sorted(agents - set(targets)), [], "add a subagent case")
        self.assertEqual(sorted(set(targets) - agents), [], "no such subagent")


if __name__ == "__main__":
    unittest.main()
