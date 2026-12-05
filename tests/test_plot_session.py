"""The README figures and numbers come from tools/plot_session.py run on data/sample_live_session.csv."""
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import plot_session  # noqa: E402

SAMPLE = ROOT / "data" / "sample_live_session.csv"


class PlotSessionTest(unittest.TestCase):
    def test_sample_session_numbers_and_figures(self):
        rows, period_s, beats = plot_session.load(SAMPLE)
        stats = plot_session.stats(rows, period_s, beats)
        # The numbers quoted in the README's "Results from a real session".
        self.assertEqual(stats["Belt rate after 65 s"], "median 6.0/min, range 5.8–6.2, mean error 0.07/min")
        self.assertEqual(stats["Beats detected / kept by the filter"], "355 / 195 (45% rejected)")
        self.assertTrue(stats["Heart-rate swing per breath"].startswith("median 24 bpm"))
        with tempfile.TemporaryDirectory() as out:
            sys.argv = ["plot_session.py", str(SAMPLE), "--out", out]
            plot_session.main()
            for name in ("session_window.svg", "session_overview.svg"):
                ET.parse(Path(out) / name)  # well-formed SVG, so GitHub will render it


if __name__ == "__main__":
    unittest.main()
