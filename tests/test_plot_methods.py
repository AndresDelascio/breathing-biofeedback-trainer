"""The README's calibration and other-methods numbers come from tools/plot_methods.py run on data/."""
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import plot_methods  # noqa: E402

DATA = ROOT / "data"


class PlotMethodsTest(unittest.TestCase):
    def test_quoted_numbers_and_figures(self):
        share = lambda name: round(plot_methods.rejected_share(plot_methods.load(DATA / name)[1]), 2)
        self.assertEqual(share("first_session_20261204.csv"), 0.45)   # old beat detector
        self.assertEqual(share("sample_live_session.csv"), 0.06)      # new beat detector
        self.assertEqual(share("cyclic_sighing_session.csv"), 0.19)
        stats = plot_methods.power_stats(*plot_methods.load(DATA / "power_breathing_session.csv"))
        self.assertEqual(stats["Median heart rate, fast breathing"], "93 bpm")
        self.assertEqual(stats["Median heart rate, holds"], "75 bpm")
        with tempfile.TemporaryDirectory() as out:
            sys.argv = ["plot_methods.py", "--out", out]
            plot_methods.main()
            for name in ("calibration.svg", "cyclic_sighing.svg", "power_breathing.svg"):
                ET.parse(Path(out) / name)


if __name__ == "__main__":
    unittest.main()
