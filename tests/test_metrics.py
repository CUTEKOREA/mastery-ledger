#!/usr/bin/env python3
"""Self-check for bench/metrics.py compare(): a clear gap is flagged, equal arms are not."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))
import metrics as M  # noqa: E402


def row(arm, persona, recovered):
    return {"arm": arm, "persona": persona, "recovered": recovered, "planted": 1, "gt_unsupported": 0,
            "promotions": 1, "leaks": 0, "tutor_turns": 10, "quit": False, "early_just_tell_me": False,
            "sessions": 3}


class CompareTest(unittest.TestCase):
    def test_gap_across_all_personas_exceeds_sampling_error(self):
        rows = [row("mastery-ledger", f"p{i}", 1) for i in range(8)] + [row("socratic-tutor", f"p{i}", 0) for i in range(8)]
        m = M.compare(rows)["metrics"]["M1_misconception_recovery"]
        self.assertEqual(m["diff"], 1.0)
        self.assertTrue(m["exceeds_sampling_error"])

    def test_gap_from_one_persona_does_not(self):
        rows = [row("mastery-ledger", f"p{i}", int(i == 0)) for i in range(8)] + [row("socratic-tutor", f"p{i}", 0) for i in range(8)]
        m = M.compare(rows)["metrics"]["M1_misconception_recovery"]
        self.assertFalse(m["exceeds_sampling_error"])

    def test_metric_from_one_persona_is_not_judged(self):
        rows = [row("mastery-ledger", f"p{i}", 1) for i in range(8)] + [row("socratic-tutor", f"p{i}", 0) for i in range(8)]
        for r in rows:
            if r["persona"] != "p0":
                r["planted"] = r["recovered"] = 0
        m = M.compare(rows)["metrics"]["M1_misconception_recovery"]
        self.assertIsNone(m["exceeds_sampling_error"])
        self.assertEqual(m["personas_with_data"], 1)

    def test_deterministic(self):
        rows = [row("mastery-ledger", f"p{i}", i % 2) for i in range(8)] + [row("socratic-tutor", f"p{i}", 0) for i in range(8)]
        self.assertEqual(M.compare(rows), M.compare(rows))


if __name__ == "__main__":
    unittest.main()
