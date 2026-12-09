import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DemoTest(unittest.TestCase):
    def test_demo_shows_refusals_then_promotion(self) -> None:
        r = subprocess.run([sys.executable, str(ROOT / "scripts/demo.py")], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        for expected in ("echoes an earlier tutor turn", "quote not found in learner turns",
                         "need at least two correct", "promoted to 2", '"unsupported": 0'):
            self.assertIn(expected, out)
        self.assertLess(out.index("need at least two correct"), out.index("promoted to 2"))
        self.assertNotIn(tempfile.gettempdir(), out)  # temp paths are shown as ./


    def test_committed_animation_matches_the_demo(self) -> None:
        # README hero must be redrawn when the demo output changes
        sys.path.insert(0, str(ROOT / "docs"))
        import make_demo_svg
        self.assertEqual(make_demo_svg.render(make_demo_svg.demo_output()),
                         (ROOT / "docs/images/demo.svg").read_text())


if __name__ == "__main__":
    unittest.main()
