"""Desktop checks; skipped when there is no configured display."""

import csv
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import tkinter as tk
from methods import METHODS
from sources import DemoSource
from trainer import Trainer


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Requires a desktop display")
class GuiTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.app = Trainer(self.root)
        # The app opens on Resonance; these checks use Custom (editable timings, 12 breaths/min demo).
        self.app.method_box.current([method.slug for method in METHODS].index("custom"))
        self.app.select_method()
        # Start records every session; keep those files out of the repo's sessions/ folder.
        sessions = tempfile.TemporaryDirectory()
        self.addCleanup(sessions.cleanup)
        self.app.sessions_dir = Path(sessions.name)
        self.root.after_cancel(self.app.after_id)
        self.root.update_idletasks()
        self.base = float(int(time.monotonic()))  # whole seconds: base + 5 - base is exactly 5, so the 30 s boundary checks cannot fail on float rounding
        self.app.source = DemoSource(self.base)

    def tearDown(self):
        self.app.close()

    def tick_at(self, now):
        with patch("trainer.time.monotonic", return_value=now):
            self.app.tick()
        self.root.after_cancel(self.app.after_id)

    def test_demo_values_csv_and_stale_display(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.csv"
            with patch("trainer.filedialog.asksaveasfilename", return_value=str(path)):
                self.app.toggle_recording()
            with patch("trainer.time.monotonic", return_value=self.base):
                self.app.toggle_session()
            for i in range(1501):
                self.tick_at(self.base + i / 25)
            self.assertIn("12.0", self.app.breath_label.cget("text"))
            self.assertIn("%", self.app.oxygen_label.cget("text"))
            self.assertNotEqual(self.app.oxygen_label.cget("text"), "— %")
            self.assertNotEqual(self.app.pulse_label.cget("text"), "—")
            # Demo HR follows its own breathing between ~65 and ~75 bpm.
            self.assertTrue(5 <= float(self.app.swing_label.cget("text").split()[0]) <= 15)
            self.app.stop_recording()
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertGreater(len(rows), 1400)
            self.assertEqual({row["source"] for row in rows}, {"demo"})
            self.assertAlmostEqual(float(rows[-1]["breathing_rate_bpm"]), 12, delta=0.2)
            self.assertTrue(rows[-1]["spo2_pct_experimental"])
            self.assertEqual(rows[-1]["session_state"], "running")
            with patch.object(self.app.source, "poll", return_value=[]):
                self.tick_at(self.base + 62)
            self.assertEqual(self.app.pulse_label.cget("text"), "—")
            self.assertEqual(self.app.oxygen_label.cget("text"), "— %")
            self.assertEqual(self.app.breath_label.cget("text"), "—")
            self.assertEqual(self.app.swing_label.cget("text"), "– –")

    def test_late_samples_recorded_and_errors_do_not_stop_updates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "late.csv"
            with patch("trainer.filedialog.asksaveasfilename", return_value=str(path)):
                self.app.toggle_recording()
            late = [e for i in range(25) for e in self.app.source.poll(self.base + i / 25)]
            self.assertTrue(late)
            # All 25 samples arrive 5 s late, as after a stalled window: still saved to the CSV.
            with patch.object(self.app.source, "poll", return_value=late):
                self.tick_at(self.base + 5)
            self.app.stop_recording()
            with path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), len(late))
        # One bad update must not freeze the window: the next tick is still scheduled.
        self.app.after_id = None
        with patch.object(self.app.source, "poll", side_effect=RuntimeError("bad event")), \
                self.assertRaises(RuntimeError):
            self.app.tick()
        self.assertIsNotNone(self.app.after_id)
        self.root.after_cancel(self.app.after_id)

    def test_pause_resume_completion_and_source_switch(self):
        self.app.setting_vars[2].set("0.5")
        with patch("trainer.time.monotonic", return_value=self.base):
            self.app.toggle_session()
        with patch("trainer.time.monotonic", return_value=self.base + 5):
            self.app.toggle_session()
        self.assertFalse(self.app.session.running)
        self.assertEqual(self.app.session.elapsed(self.base + 100), 5)
        with patch("trainer.time.monotonic", return_value=self.base + 10):
            self.app.toggle_session()
        self.tick_at(self.base + 35)
        self.assertFalse(self.app.session.running)
        self.assertEqual(self.app.start_button.cget("text"), "Start again")
        self.assertEqual(float(self.app.progress["value"]), 100)
        self.assertEqual(self.app.view, "Summary")   # shown without a click when the session completes
        self.assertEqual(self.app.summary_title.cget("text"), "Session complete")
        self.app.use_demo()
        self.assertIsNone(self.app.last_sample)
        self.app.reset_session()
        self.assertEqual(str(self.app.setting_inputs[0].cget("state")), "normal")

    def test_footer_and_controls_fit_minimum_window(self):
        width, height = self.root.minsize()
        self.root.geometry(f"{width}x{height}")
        for _ in range(5):
            self.root.update()
            time.sleep(0.02)
        pending = list(self.root.winfo_children())
        footer = None
        while pending:
            widget = pending.pop()
            pending.extend(widget.winfo_children())
            if isinstance(widget, tk.Label) and str(widget.cget("text")).startswith("Breathe comfortably"):
                footer = widget
        self.assertIsNotNone(footer)
        self.assertTrue(footer.winfo_ismapped())
        self.assertGreaterEqual(footer.winfo_height(), footer.winfo_reqheight())
        self.assertLessEqual(footer.winfo_rooty() + footer.winfo_height(),
                             self.root.winfo_rooty() + self.root.winfo_height())
        self.assertTrue(self.app.record_button.winfo_ismapped())

    def test_overview_prioritizes_pulse_and_trends_are_available(self):
        self.root.update()
        self.assertTrue(self.app.pulse_label.winfo_viewable())
        self.assertFalse(self.app.chart.winfo_viewable())
        self.app.trends_button.invoke()
        self.root.update()
        self.assertTrue(self.app.chart.winfo_viewable())
        self.assertFalse(self.app.pulse_label.winfo_viewable())
        self.assertTrue(self.app.trends_button.instate(["selected"]))
        self.app.overview_button.invoke()
        self.root.update()
        self.assertTrue(self.app.pulse_label.winfo_viewable())
        self.assertFalse(self.app.chart.winfo_viewable())

    def test_timing_readouts_and_editor_follow_session_state(self):
        self.root.update()
        entry = self.app.setting_inputs[0]
        self.assertFalse(entry.winfo_viewable())
        self.app.timing_button.invoke()
        self.root.update()
        self.assertTrue(entry.winfo_viewable())
        self.app.setting_vars[0].set("1")
        with patch("trainer.messagebox.showerror") as message:
            self.app.timing_button.invoke()
            message.assert_called_once()
        self.assertTrue(entry.winfo_viewable())
        self.app.setting_vars[0].set("3.5")
        self.app.start_button.invoke()
        self.root.update()
        self.assertEqual(self.app.session.settings.inhale, 3.5)
        self.assertFalse(entry.winfo_viewable())
        self.assertTrue(self.app.timing_button.instate(["disabled"]))
        self.app.reset_session()
        self.app.timing_button.invoke()
        self.root.update()
        self.assertTrue(entry.winfo_viewable())

    def test_sensor_setup_reopens_and_preserves_port_selection(self):
        self.app.port.set("")
        with patch("trainer.list_ports", return_value=["COM7", "COM9"]):
            self.app.setup_button.invoke()
            self.root.update()
            self.assertEqual(tuple(self.app.port_box["values"]), ("COM7", "COM9"))
            self.app.port.set("COM9")
            self.app.close_sensor_setup()
            self.app.setup_button.invoke()
            self.root.update()
            self.assertEqual(self.app.port_box.get(), "COM9")
            self.app.use_demo()
            self.assertIsNone(self.app.sensor_window)

    def test_sensor_setup_opens_centred_on_main_window(self):
        # Negative x, like an app on a monitor left of the primary. Old code snapped the dialog to x = 0.
        self.root.update()
        x = min(self.root.winfo_rootx(), -self.root.winfo_reqwidth() // 2)
        self.root.geometry(f"+{x}+60")
        self.root.update()
        with patch("trainer.list_ports", return_value=[]):
            self.app.setup_button.invoke()
        self.root.update()
        window = self.app.sensor_window
        centre = window.winfo_rootx() + window.winfo_width() // 2
        self.assertAlmostEqual(centre, self.root.winfo_rootx() + self.root.winfo_width() // 2, delta=10)
        self.app.close_sensor_setup()

    def test_stretched_images_have_a_wide_centre(self):
        # ttk tiles the centre of each image; a centre of a few pixels made the first paint take 11.8 s.
        self.assertGreaterEqual(min(image.width() for image in self.app.appearance.images), 64)

    def test_session_summary_has_whole_session_swing_and_belt_rate(self):
        self.app.setting_vars[2].set("1")   # 1 min session: 6 guided breaths of 10 s
        self.root.update()
        with patch("trainer.time.monotonic", return_value=self.base):
            self.app.toggle_session()
        self.assertEqual(self.app.view, "Overview")
        for i in range(1, 1530):
            self.tick_at(self.base + i / 25)
        self.root.update()
        self.assertFalse(self.app.session.running)
        self.assertTrue(self.app.summary.winfo_viewable())
        self.assertTrue(self.app.summary_button.instate(["selected"]))
        # Demo belt breathes at 12 breaths/min; the mean covers every reading while guided.
        self.assertAlmostEqual(self.app.belt_rate_mean.mean, 12, delta=0.5)
        self.assertTrue(5 <= float(self.app.summary_value.cget("text")) <= 15)
        self.assertRegex(self.app.summary_caption.cget("text"), r"^median of [3-6] guided breaths$")
        self.assertRegex(self.app.summary_saved.cget("text"), r"^Saved custom_\d{8}_\d{6}\.csv$")
        self.assertTrue(self.app.folder_button.winfo_manager())
        with patch("trainer.os.startfile", create=True) as opened, patch("trainer.sys.platform", "win32"):
            self.app.folder_button.invoke()
        opened.assert_called_once_with(str(self.app.sessions_dir))
        self.app.overview_button.invoke()
        self.root.update()
        self.assertTrue(self.app.pulse_label.winfo_viewable())

    def test_ring_cue_shrinks_to_fit_the_hole(self):
        from tkinter import font as tkfont
        ring = self.app.ring
        self.assertEqual(ring.fitted("Hold", 40, 150), 40)
        size_px = ring.fitted("Breathe normally", 40, 150)
        self.assertLess(size_px, 40)
        width_px = tkfont.Font(root=self.root, family=ring.ruler.cget("family"), size=-size_px).measure("Breathe normally")
        self.assertLessEqual(width_px, 152)   # 150 px hole, 2 px for font hinting

    def test_inhale_shading_skips_paused_time(self):
        for offset in (0, 2, 12):
            with patch("trainer.time.monotonic", return_value=self.base + offset):
                self.app.toggle_session()
        bands = list(self.app._inhale_bands(self.base + 17, 60))
        self.assertEqual(bands, [(self.base, self.base + 2), (self.base + 12, self.base + 14)])


if __name__ == "__main__":
    unittest.main()
