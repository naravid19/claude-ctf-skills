"""The Routing Eval gate's comparison rule (ADR 0006)."""

import argparse
import importlib.util
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

VERIFY = (
    Path(__file__).resolve().parents[1]
    / ".agents"
    / "skills"
    / "verify-ctf-skills"
    / "verify.py"
)
spec = importlib.util.spec_from_file_location("verify", VERIFY)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


def chance_flagged(rate: float, true_rate: float, runs: int) -> float:
    """Exact chance the gate flags a case whose real pass rate is `true_rate`."""
    return sum(
        math.comb(runs, k) * true_rate**k * (1 - true_rate) ** (runs - k)
        for k in range(runs + 1)
        if verify.regressed(rate, verify.BASELINE_RUNS, k, runs)
    )


class RegressedTest(unittest.TestCase):
    def test_an_unchanged_case_fails_at_most_alpha_of_the_time(self):
        for rate in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0):
            for runs in (3, verify.CONFIRM_RUNS):
                with self.subTest(rate=rate, runs=runs):
                    self.assertLessEqual(chance_flagged(rate, rate, runs), verify.ALPHA)

    def test_a_perfect_baseline_tolerates_one_miss_in_three(self):
        self.assertFalse(verify.regressed(1.0, 10, 2, 3))
        self.assertTrue(verify.regressed(1.0, 10, 1, 3))

    def test_a_weaker_baseline_tolerates_more(self):
        self.assertFalse(verify.regressed(0.8, 10, 1, 3))
        self.assertTrue(verify.regressed(0.8, 10, 0, 3))

    def test_a_large_drop_is_caught(self):
        # A route that broke (1.00 -> 0.30) is flagged at 3 runs and confirmed at 10.
        self.assertGreater(chance_flagged(1.0, 0.3, 3), 0.75)
        self.assertGreater(chance_flagged(1.0, 0.3, verify.CONFIRM_RUNS), 0.99)

    def test_doing_better_never_fails(self):
        self.assertFalse(verify.regressed(0.5, 10, 3, 3))


class ArmPassesTest(unittest.TestCase):
    def test_errored_runs_measure_nothing(self):
        case = {
            "arms": {
                "with": [
                    {"passed": True},
                    {"passed": False},
                    {
                        "passed": False,
                        "error": "a file has more than one name (a hard link)",
                    },
                ],
                "without": [{"passed": False, "error": "Not logged in"}],
            }
        }
        self.assertEqual(verify.arm_passes(case), {"with": (1, 2)})


class WaitUnlinkedTest(unittest.TestCase):
    def test_returns_once_the_links_are_gone(self):
        seen = iter([["skills/a.md"], ["skills/a.md"], []])
        with (
            mock.patch.object(verify, "linked_files", lambda: next(seen, [])),
            mock.patch.object(verify.time, "sleep"),
        ):
            self.assertEqual(verify.wait_unlinked(quiet=0, limit=5), [])

    def test_names_the_files_still_linked_at_the_limit(self):
        with (
            mock.patch.object(verify, "linked_files", lambda: ["skills/a.md"]),
            mock.patch.object(verify.time, "sleep"),
        ):
            self.assertEqual(verify.wait_unlinked(quiet=0, limit=0.01), ["skills/a.md"])


class RoutingTest(unittest.TestCase):
    def test_a_glob_that_matches_no_case_fails(self):
        args = argparse.Namespace(case="routing-[a-m]*", runs=3, update_baseline=False)
        with (
            tempfile.TemporaryDirectory() as ev,
            mock.patch.object(verify.shutil, "which", lambda _: "claude"),
            mock.patch.object(verify, "evidence_dir", lambda: Path(ev)),
            mock.patch.object(verify, "run_eval", lambda *_: {"cases": []}),
        ):
            self.assertEqual(verify.routing(args), 1)


if __name__ == "__main__":
    unittest.main()
