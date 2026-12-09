import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import plot  # noqa: E402


class PlotTest(unittest.TestCase):
    def test_committed_chart_matches_the_results(self) -> None:
        # the README image must be redrawn whenever summary.json changes
        summary = json.loads((ROOT / "bench/results/2026-12-09/summary.json").read_text())
        self.assertEqual(plot.render(summary), (ROOT / "docs/images/bench-differences.svg").read_text())

    def test_every_metric_value_is_printed(self) -> None:
        summary = json.loads((ROOT / "bench/results/2026-12-09/summary.json").read_text())
        svg = plot.render(summary)
        for m in summary["comparison"]["metrics"].values():
            self.assertIn(f'{m["diff"]:+.3f}  [{m["ci95"][0]:.3f}, {m["ci95"][1]:.3f}]', svg)


if __name__ == "__main__":
    unittest.main()
