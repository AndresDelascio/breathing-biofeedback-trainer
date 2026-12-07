"""Breathing methods: phase timing, rounds and holds, then the picker, safety gate and auto-recording."""

import csv
from datetime import datetime
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from core import (CO2_RESTS_S, RECOVERY_HOLD_S, RETENTION_CAP_S, Session, Settings, co2_plan, co2_rests,
                  cue_text, power_plan, session_filename)
from methods import METHODS, SOURCES

SLUGS = [method.slug for method in METHODS]


def build(slug, length=None, option=None):
    """Plan for a method, with its default length and option unless given."""
    method = METHODS[SLUGS.index(slug)]
    if option is None and method.options:
        option = method.options[0][1]
    return method.build(method.default_length if length is None else length, option)


def started(plan, at=0.0):
    session = Session(plan)
    session.start(at)
    return session


class MethodTests(unittest.TestCase):
    def test_picker_order_and_choices(self):
        self.assertEqual([method.label for method in METHODS], [
            "Relax · Resonance breathing", "Sleep · Long exhale wind-down", "Reset · Cyclic sighing",
            "Focus · Box breathing", "Power · Wim Hof-style breathing", "Train · Breath-hold (CO₂ table)",
            "Custom"])
        self.assertEqual([(method.lengths, method.unit) for method in METHODS[:-1]], [
            ((5, 10, 15, 20), "min"), ((5, 10, 15), "min"), ((3, 5, 10), "min"), ((3, 5, 10), "min"),
            ((3, 4), "rounds"), ((4, 6, 8), "rounds")])
        self.assertEqual([value for _, value in METHODS[SLUGS.index("breath-hold")].options], [20, 30, 45, 60])
        self.assertIsNone(METHODS[-1].build)  # Custom keeps the inhale/exhale editor

    def test_cycle_length_and_breaths_per_minute(self):
        for plan, cycle_s, per_minute in (
                (build("resonance"), 11, 5.45), (build("long-exhale"), 10, 6.0),
                (build("long-exhale", option=8), 12, 5.0), (build("cyclic-sighing"), 9, 6.67),
                (build("box-breathing"), 16, 3.75), (build("box-breathing", option=3), 12, 5.0),
                (Settings().plan(), 10, 6.0)):
            with self.subTest(plan.method, cycle_s=cycle_s):
                self.assertEqual(plan.cycle_s, cycle_s)
                self.assertAlmostEqual(plan.breaths_per_minute, per_minute, places=2)
                self.assertEqual(Session(plan).total_s, plan.minutes * 60)

    def test_box_breathing_phase_boundaries(self):
        session = Session(build("box-breathing"))
        for elapsed, name, expansion in ((3.9, "Inhale", None), (4.0, "Hold", 1), (4.1, "Hold", 1),
                                         (8.1, "Exhale", None), (12.1, "Hold empty", 0), (16.0, "Inhale", 0)):
            phase, into, left = session.phase(elapsed)
            self.assertEqual(phase.name, name, elapsed)
            if expansion is not None:
                self.assertAlmostEqual(phase.expansion(into), expansion)
        phase, into, left = session.phase(3.9)
        self.assertAlmostEqual(left, 0.1)
        self.assertGreater(phase.expansion(into), 0.99)

    def test_cyclic_sigh_top_up_keeps_rising(self):
        plan = build("cyclic-sighing")
        phase, into, left = plan.at(2.0)
        self.assertEqual((phase.name, into, left), ("Top-up", 0, 1))
        levels = [plan.at(t)[0].expansion(plan.at(t)[1]) for t in (1.9, 2.0, 2.25, 2.5, 2.75, 2.999)]
        self.assertEqual(levels, sorted(levels))
        self.assertAlmostEqual(levels[1], 0.85)
        self.assertAlmostEqual(levels[-1], 1, places=3)
        self.assertEqual(plan.at(3.0)[0].name, "Exhale")
        self.assertEqual(plan.inhale_spans(), [(0.0, 3.0)])  # inhale and top-up shade as one inhale

    def test_power_round_ends_when_the_user_breathes(self):
        session = started(power_plan(3))
        self.assertEqual((session.plan.rounds, session.plan.breaths), (3, 30))
        self.assertIsNone(session.breathe(45))            # still in the fast breaths
        self.assertEqual(session.phase(89.9)[0].breath, 30)
        phase, into, _ = session.phase(90)                # 30 breaths x 3 s
        self.assertTrue(phase.user_ends)
        self.assertEqual(cue_text(session.plan, phase, 72, 0), ("1:12", "Retention"))  # the time is the big line
        longest = session.total_s
        self.assertEqual(session.breathe(162), 72)
        self.assertIsNone(session.breathe(162.5))         # a second press changes nothing
        self.assertEqual(session.holds(162), [72])
        self.assertAlmostEqual(session.total_s, longest - (RETENTION_CAP_S - 72))
        self.assertEqual(session.phase(162)[0].name, "Breathe in")
        phase, into, left = session.phase(164)
        self.assertEqual((phase.name, left), ("Recovery hold", RECOVERY_HOLD_S))
        self.assertEqual(phase.expansion(into), 1)        # full lungs, flat ring
        self.assertEqual(session.phase(164 + RECOVERY_HOLD_S)[0].name, "Let go")
        phase, _, _ = session.phase(166 + RECOVERY_HOLD_S)
        self.assertEqual((phase.name, phase.round, phase.breath), ("Inhale", 2, 1))

    def test_power_retention_stops_at_the_cap(self):
        session = started(power_plan(3))
        self.assertEqual(session.phase(90 + RETENTION_CAP_S - 0.1)[0].name, "Retention")
        self.assertEqual(session.phase(90 + RETENTION_CAP_S)[0].name, "Breathe in")
        self.assertIsNone(session.breathe(90 + RETENTION_CAP_S + 1))
        self.assertEqual(session.holds(90 + RETENTION_CAP_S), [RETENTION_CAP_S])
        self.assertEqual(session.total_s, 3 * (90 + 180 + 2 + 15 + 2))
        self.assertTrue(session.complete(session.total_s))

    def test_co2_rests_shrink_and_never_go_below_45_s(self):
        self.assertEqual(co2_rests(4), [120, 105, 90, 75])
        self.assertEqual(co2_rests(6), [120, 105, 90, 75, 60, 45])
        self.assertEqual(co2_rests(8), [120, 105, 90, 75, 60, 45, 45, 45])
        self.assertEqual(min(CO2_RESTS_S), 45)
        for rounds in (4, 6, 8):
            plan = co2_plan(rounds, 30)
            session = Session(plan)
            self.assertEqual(plan.rounds, rounds)
            self.assertFalse(plan.open_ended)
            # No fast breathing before a hold: only rest, one breath in, hold.
            self.assertEqual({phase.name for phase in plan.phases}, {"Rest", "Breathe in", "Hold"})
            holds = [(start, end) for phase, start, end in zip(plan.phases, [0, *plan.ends], plan.ends)
                     if phase.name == "Hold"]
            self.assertEqual([end - start for start, end in holds], [30] * rounds)
            previous_end = 0
            for (start, end), rest in zip(holds, co2_rests(rounds)):
                self.assertEqual(start - previous_end, rest)
                previous_end = end
            self.assertEqual(session.total_s, sum(co2_rests(rounds)) + 30 * rounds)
        phase, into, left = Session(co2_plan(6, 20)).phase(10)
        self.assertFalse(phase.paced)
        self.assertEqual(cue_text(co2_plan(6, 20), phase, into, left), ("Rest", "1:47 left"))

    def test_pause_excludes_paused_time_in_a_round_method(self):
        session = started(power_plan(3), 100)
        session.pause(150)
        self.assertEqual(session.elapsed(900), 50)
        self.assertIsNone(session.breathe(900))           # paused: nothing to end
        session.start(1000)
        self.assertEqual(session.phase(session.elapsed(1040))[0].name, "Retention")
        session.pause(1050)                               # 10 s into the hold
        session.start(5000)
        self.assertEqual(session.breathe(5020), 30)       # 10 s before the pause + 20 s after
        self.assertEqual(session.holds(session.elapsed(5020)), [30])
        self.assertEqual(session.phase(session.elapsed(5021))[0].name, "Breathe in")

    def test_session_file_name(self):
        name = session_filename("box-breathing", datetime(2026, 12, 4, 18, 30, 38))
        self.assertEqual(name, "box-breathing_20261204_183038.csv")
        for slug in SLUGS:
            self.assertRegex(slug, r"^[a-z0-9-]+$")
        self.assertEqual(build("power-breathing").method, "power-breathing")

    def test_only_hold_methods_ask_for_the_safety_check(self):
        self.assertEqual([method.slug for method in METHODS if method.safety_line],
                         ["power-breathing", "breath-hold"])
        for method in METHODS:
            self.assertTrue(method.safety and method.steps and method.purpose, method.slug)
            self.assertTrue(all(key in SOURCES for key in method.sources), method.slug)


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Requires a desktop display")
class MethodGuiTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from sources import DemoSource
        from trainer import Trainer
        self.root = tk.Tk()
        self.app = Trainer(self.root)
        sessions = tempfile.TemporaryDirectory()
        self.addCleanup(sessions.cleanup)
        self.sessions = self.app.sessions_dir = Path(sessions.name)
        self.root.after_cancel(self.app.after_id)
        self.root.update_idletasks()
        self.base = float(int(time.monotonic()))
        self.app.source = DemoSource(self.base)

    def tearDown(self):
        self.app.close()

    def choose(self, slug):
        self.app.method_box.current(SLUGS.index(slug))
        self.app.select_method()

    def at(self, now, action):
        with patch("trainer.time.monotonic", return_value=now):
            action()
        if self.app.after_id:
            self.root.after_cancel(self.app.after_id)

    def rows(self, path):
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    def test_start_records_the_session_without_a_dialog(self):
        self.choose("box-breathing")
        self.assertEqual(self.app.rate_label.cget("text"), "Target  ·  3.8 breaths/min")
        with patch("trainer.filedialog.asksaveasfilename") as dialog:
            self.at(self.base, self.app.toggle_session)
            dialog.assert_not_called()
        files = list(self.sessions.iterdir())
        self.assertEqual(len(files), 1)
        self.assertRegex(files[0].name, r"^box-breathing_\d{8}_\d{6}\.csv$")
        for box in (self.app.method_box, self.app.length_box, self.app.option_box):
            self.assertEqual(str(box.cget("state")), "disabled")
        for second in range(1, 10):
            self.at(self.base + second, self.app.tick)
        self.at(self.base + 9, self.app.toggle_session)    # pause
        self.at(self.base + 20, self.app.toggle_session)   # resume: same file
        self.assertEqual(list(self.sessions.iterdir()), files)
        self.assertIsNotNone(self.app.record_file)
        self.app.reset_session()
        self.assertIsNone(self.app.record_file)
        self.assertEqual(self.app.record_label.cget("text"), f"Saved {files[0].name}")
        self.assertTrue(self.app.folder_button.winfo_manager())   # Open folder replaces the long path
        self.assertEqual(str(self.app.method_box.cget("state")), "readonly")
        rows = self.rows(files[0])
        self.assertEqual({row["method"] for row in rows}, {"box-breathing"})
        self.assertEqual({row["phase"] for row in rows if row["session_state"] == "running"},
                         {"inhale", "hold", "exhale"})
        self.assertEqual({row["round"] for row in rows} | {row["hold_s"] for row in rows}, {""})
        self.assertEqual({(row["inhale_s"], row["exhale_s"]) for row in rows}, {("4", "4")})

    def test_inhale_bands_follow_the_method(self):
        self.choose("box-breathing")
        self.at(self.base, self.app.toggle_session)
        self.assertEqual(list(self.app._inhale_bands(self.base + 17, 60)),
                         [(self.base, self.base + 4), (self.base + 16, self.base + 17)])
        self.choose("breath-hold")
        with patch.object(self.app, "_confirm_safety", return_value=True):
            self.at(self.base, self.app.toggle_session)
        self.assertEqual(list(self.app._inhale_bands(self.base + 17, 60)), [])

    def test_hold_method_starts_only_after_the_safety_box_is_ticked(self):
        self.choose("power-breathing")
        with patch.object(self.app, "_confirm_safety", return_value=False):
            self.app.toggle_session()
        self.assertFalse(self.app.session.running)
        self.assertEqual(list(self.sessions.iterdir()), [])
        seen = []

        def answer():
            seen.append(self.app.safety_start.instate(["disabled"]))
            self.app.safety_check.invoke()
            seen.append(self.app.safety_start.instate(["disabled"]))
            self.app.safety_start.invoke()

        self.root.after(50, answer)
        self.app.toggle_session()   # opens the real dialog; `answer` ticks the box and presses Start
        self.assertEqual(seen, [True, False])
        self.assertTrue(self.app.session.running)
        self.assertEqual(len(list(self.sessions.iterdir())), 1)
        self.assertTrue(self.app.safety_label.winfo_manager())

    def test_power_hold_is_timed_shown_and_recorded(self):
        self.choose("power-breathing")
        self.assertEqual(self.app.rate_label.cget("text"), "3 rounds")
        with patch.object(self.app, "_confirm_safety", return_value=True):
            self.at(self.base, self.app.toggle_session)
        self.at(self.base + 45, self.app.tick)
        self.assertTrue(self.app.breathe_button.instate(["disabled"]))
        self.assertEqual(self.app.rate_label.cget("text"), "Round 1 of 3")
        self.at(self.base + 90.5, self.app.tick)
        self.assertTrue(self.app.breathe_button.instate(["!disabled"]))
        self.assertEqual(self.app.hold_label.cget("text"), "0:00")   # counts up while holding
        self.assertEqual(self.app.hold_status.cget("text"), "Holding now · round 1 of 3")
        self.at(self.base + 162, self.app.breathe_button.invoke)
        self.at(self.base + 162.5, self.app.tick)
        self.at(self.base + 163, self.app.tick)
        self.assertEqual(self.app.holds_label.cget("text"), "Round holds: 1:12")
        self.assertTrue(self.app.breathe_button.instate(["disabled"]))
        self.assertEqual(self.app.swing_label.cget("text"), "– –")
        # Hold methods show the hold time as the main number instead of a swing they cannot measure.
        self.assertTrue(self.app.hold_hero.winfo_manager())
        self.assertFalse(self.app.swing_hero.winfo_manager())
        self.assertEqual(self.app.hold_label.cget("text"), "1:12")
        self.assertEqual(self.app.hold_status.cget("text"), "Last hold · round 1 of 3")
        path = Path(self.app.record_path)
        self.assertRegex(path.name, r"^power-breathing_\d{8}_\d{6}\.csv$")
        self.app.reset_session()
        rows = self.rows(path)
        self.assertEqual([(row["hold_s"], row["round"]) for row in rows if row["hold_s"]], [("72.0", "1")])
        self.assertIn("retention", {row["phase"] for row in rows})
        self.assertEqual({row["inhale_s"] for row in rows}, {""})

    def test_opens_on_resonance(self):
        self.assertEqual(self.app.method.slug, "resonance")
        self.assertEqual(self.app.method_box.get(), self.app.method.label)
        self.assertEqual(self.app.rate_label.cget("text"), "Target  ·  5.5 breaths/min")

    def test_safety_check_is_asked_once_per_method(self):
        self.choose("power-breathing")
        with patch.object(self.app, "_confirm_safety", return_value=True) as dialog:
            self.at(self.base, self.app.toggle_session)
            self.app.reset_session()
            self.at(self.base + 5, self.app.toggle_session)
            self.assertEqual(dialog.call_count, 1)        # same method, same launch: not asked again
            self.assertTrue(self.app.session.running)
            self.app.reset_session()
            self.choose("breath-hold")
            self.at(self.base + 9, self.app.toggle_session)
            self.assertEqual(dialog.call_count, 2)        # each hold method has its own check
        self.assertTrue(self.app.safety_label.winfo_manager())   # the amber line never goes away

    def test_reset_becomes_end_session_and_opens_the_summary(self):
        self.choose("box-breathing")
        self.assertEqual(self.app.reset_button.cget("text"), "Reset")
        self.at(self.base, self.app.toggle_session)
        self.assertEqual(self.app.reset_button.cget("text"), "End session")
        for second in range(1, 20):
            self.at(self.base + second, self.app.tick)
        self.assertRegex(self.app.record_label.cget("text"), r"^Recording DEMO → box-breathing_")
        self.at(self.base + 20, self.app.toggle_session)   # pause
        self.assertRegex(self.app.record_label.cget("text"), r"^Recording paused · box-breathing_")
        for second in range(21, 30):
            self.at(self.base + second, self.app.tick)
        self.assertEqual(self.app.reset_button.cget("text"), "End session")
        path = Path(self.app.record_path)
        self.at(self.base + 30, self.app.reset_button.invoke)
        self.assertEqual(self.app.reset_button.cget("text"), "Reset")
        self.assertEqual(self.app.view, "Summary")
        self.assertEqual(self.app.summary_title.cget("text"), "Session ended")
        self.assertEqual(self.app.summary_saved.cget("text"), f"Saved {path.name}")
        self.assertEqual({row["session_state"] for row in self.rows(path)}, {"running"})  # no rows while paused
        self.at(self.base + 40, self.app.reset_button.invoke)   # Reset while idle: nothing to summarise again
        self.at(self.base + 41, self.app.toggle_session)        # a new session goes back to the live view
        self.assertEqual(self.app.view, "Overview")

    def test_silent_live_source_is_not_called_a_recording(self):
        from sources import DemoSource

        class Silent:
            """A live source that sends nothing, like a board that is unplugged."""
            def poll(self, now):
                return []

            def close(self):
                pass

        self.choose("box-breathing")
        self.at(self.base, lambda: self.app.switch_source(Silent()))
        self.at(self.base + 6, self.app.toggle_session)
        self.assertEqual(self.app.record_label.cget("text"), "No sensor data · pacer only, not recording")
        self.assertEqual(list(self.sessions.iterdir()), [])     # no file with only a header
        self.at(self.base + 7, self.app.tick)
        self.assertEqual(self.app.swing_status.cget("text"), "No sensor data · pacer only")
        self.assertTrue(self.app.setup_shortcut.winfo_manager())
        # Connect USB in Sensor setup swaps the source; the session keeps waiting for its first sample.
        self.at(self.base + 7.5, lambda: self.app.switch_source(Silent()))
        self.assertEqual(self.app.record_label.cget("text"), "No sensor data · pacer only, not recording")
        # The sensor starts sending: the recording starts with its first sample.
        demo = DemoSource(self.base + 8)
        self.app.source.poll = demo.poll
        for step in range(1, 26):
            self.at(self.base + 8 + step / 25, self.app.tick)
        files = list(self.sessions.iterdir())
        self.assertEqual(len(files), 1)
        self.assertRegex(self.app.record_label.cget("text"), r"^Recording LIVE → box-breathing_")
        self.assertFalse(self.app.setup_shortcut.winfo_manager())
        self.at(self.base + 10, self.app.reset_session)
        self.assertGreater(len(self.rows(files[0])), 10)
        # A session that never gets a sample leaves no file and says so.
        self.at(self.base + 20, lambda: self.app.switch_source(Silent()))
        self.at(self.base + 26, self.app.toggle_session)
        self.at(self.base + 30, self.app.reset_session)
        self.assertEqual(len(list(self.sessions.iterdir())), 1)
        self.assertEqual(self.app.record_label.cget("text"), "Session not recorded · no sensor data")
        texts, pending = [], [self.app.summary]
        while pending:
            widget = pending.pop()
            pending.extend(widget.winfo_children())
            if widget.winfo_class() == "Label":
                texts.append(str(widget.cget("text")))
        self.assertIn("No sensor data · pacer only", texts)
        self.assertIn("Not recorded", texts)

    def test_method_guide_has_three_tabs_for_every_method(self):
        self.root.update()
        self.app.open_method_guide()
        for slug in SLUGS:
            self.choose(slug)
            self.root.update()
            self.assertEqual(self.app.guide_title.cget("text"), self.app.method.label)
            how_to = self.app.guide_texts["How to"].get("1.0", "end")
            science = self.app.guide_texts["Science"].get("1.0", "end")
            self.assertIn("Steps", how_to)
            self.assertIn(self.app.method.steps[0], how_to)
            self.assertIn("Evidence grade", science)
            self.assertIn("Safety", science)
            self.app.show_guide_page("Example")
            self.root.update()
            started = self.app.example_started
            names = {self.app.example_plan.at(second / 4)[0].name
                     for second in range(int(self.app.example_plan.cycle_s * 4))}
            self.assertGreaterEqual(len(names), 2, slug)
            self.app._draw_example(started + 1)
            self.assertTrue(self.app.example_canvas.winfo_viewable())
        self.app.close_method_guide()
        self.assertIsNone(self.app.guide_window)


if __name__ == "__main__":
    unittest.main()
