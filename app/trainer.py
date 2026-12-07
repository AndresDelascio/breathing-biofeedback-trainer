"""Run with `python app/trainer.py`; demo works without third-party packages."""

import argparse
from collections import deque
import csv
from datetime import datetime, timezone
from math import ceil
import os
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from appearance import (AMBER, BG, CARD, EDGE, FAINT, FONT, GUIDE, INK, MINT, MUTED, PHASE_BAND,
                        ROSE, Appearance, BreathRing, enable_dark_caption)
from core import (BreathTracker, DeviceClock, PulseTracker, RunningMean, Session, Settings, breath_level,
                  cue_text, hr_swing, inhale_sign, mmss, moving_average, session_filename, session_swing,
                  smooth_beats)
from methods import METHODS, READING_NOTE, SAFETY_CONFIRM, SOURCES
from sources import DemoSource, SerialSource, list_ports

ROOT = Path(__file__).resolve().parents[1]
# breaths/min. "You" counts as on target within this distance. Display colour only; assumed, not tuned.
PACE_MATCH_BPM = 1.0
EMPTY = "– –"  # placeholder for a big reading with no value; a lone dash looks like a minus


class Trainer:
    def __init__(self, root: tk.Tk, port: str | None = None):
        self.root = root
        root.title("Breathing Biofeedback Trainer")
        width = min(1140, max(900, root.winfo_screenwidth() - 64))
        height = min(800, max(650, root.winfo_screenheight() - 86))
        root.geometry(f"{width}x{height}")
        root.minsize(900, 650)
        root.configure(bg=BG)
        enable_dark_caption(root)
        self.source = DemoSource(time.monotonic())
        self.tracker = PulseTracker()
        self.breath_tracker = BreathTracker()
        self.clock = DeviceClock()
        self.method = METHODS[0]  # Resonance: Start works straight away on a first launch
        self.safety_confirmed = set()  # slugs of hold methods whose safety check was passed since launch
        self.session = Session(Settings())
        self.guide_runs = deque()  # Completed stretches of uninterrupted guiding shown in Trends.
        self.belt = deque(maxlen=1600)  # (time_s, resp_raw), ~64 s at 25 Hz
        self.guided = deque(maxlen=750)  # (resp_raw, guide expansion) while guiding, 30 s
        self.inhale_sign = None          # +1/-1 once the belt is matched to the guide
        self.beats = deque(maxlen=200)  # (time_s, heart rate bpm), one per beat
        self.session_beats = []         # (session_s, bpm) while guiding, for the swing
        # For the end-of-session summary. Computed from the live readings, one value per sample while guiding.
        self.belt_rate_mean = RunningMean()  # breaths/min
        self.pulse_mean = RunningMean()      # bpm
        self.session_samples = 0             # 0 at the end means the session ran as a pacer only
        self.last_sample = None
        self.last_received = None
        self.source_started = time.monotonic()
        self.source_failed = False
        self.record_file = None
        self.record_writer = None
        self.record_path = None
        self.record_pending = None      # session CSV path that waits for the first live sample
        self.session_recording = False  # the open CSV was started by Start, not by Record CSV…
        self.saved_path = None          # last CSV closed without error, for Open folder
        self.sessions_dir = ROOT / "sessions"  # Start records every session here
        self.holds_logged = 0  # user-timed holds already written to the CSV
        self.last_flush = 0.0
        self.closed = False
        self.after_id = None
        self.sensor_window = None
        self.guide_window = None
        self.port_box = None
        self.port = tk.StringVar(master=root)
        self.notice_text = tk.StringVar(master=root)
        self._build()
        root.bind("<space>", self.breathe)
        self.refresh_ports()
        if port:
            self.port.set(port)
            self.connect()
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tick()

    def label(self, parent, text="", size=11, color=INK, weight="normal", family=FONT, **kwargs):
        return tk.Label(parent, text=text, font=(family, size, weight), fg=color, bg=parent["bg"],
                        borderwidth=0, padx=0, pady=0, **kwargs)

    def panel(self, parent, style, fill, padding, **position):
        shell = ttk.Frame(parent, style=style, padding=padding)
        shell.grid(sticky="nsew", **position)
        body = tk.Frame(shell, bg=fill)
        body.pack(fill="both", expand=True)
        return body

    def _build(self):
        self.appearance = Appearance(self.root)
        self.icons = self.appearance.icons
        shell = tk.Frame(self.root, bg=BG, padx=24, pady=14)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = tk.Frame(shell, bg=BG)
        header.grid(row=0, column=0, sticky="ew", pady=(2, 16))
        self.label(header, image=self.icons["mark"]).pack(side="left", padx=(0, 12))
        self.label(header, "Breathing trainer", 23, weight="bold").pack(side="left")
        self.setup_button = ttk.Button(header, text="Sensor setup", image=self.icons["sensor"],
                                       compound="left", style="Header.TButton", command=self.open_sensor_setup)
        self.setup_button.pack(side="right")
        badge = ttk.Frame(header, style="Source.TFrame", padding=(12, 7))
        badge.pack(side="right", padx=(0, 10))
        self.mode = tk.Label(badge, text="●  Demo · simulated", fg=AMBER, bg="#20241e",
                             font=(FONT, 10), borderwidth=0, padx=0, pady=0)
        self.mode.pack()

        content = tk.Frame(shell, bg=BG)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=54, uniform="main")
        content.columnconfigure(1, weight=46, uniform="main")
        content.rowconfigure(0, weight=1)
        guide = self.panel(content, "Guide.TFrame", GUIDE, (22, 17),
                           row=0, column=0, padx=(0, 12))
        self._build_guide(guide)
        feedback = self.panel(content, "Card.TFrame", CARD, (22, 17), row=0, column=1)
        self._build_feedback(feedback)
        controls = self.panel(shell, "Card.TFrame", CARD, (22, 12), row=2, column=0, pady=(12, 0))
        self._build_controls(controls)

        footer = tk.Frame(shell, bg=BG)
        footer.grid(row=3, column=0, sticky="ew", pady=(9, 0))
        footer.columnconfigure(0, weight=1)
        self.note = self.label(footer, textvariable=self.notice_text, size=10, color=AMBER,
                               anchor="w", justify="left")
        self.note.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        self.note.grid_remove()
        footer.bind("<Configure>", lambda event: self.note.configure(wraplength=max(1, event.width)))
        self.label(footer, "Breathe comfortably and stop if you feel dizzy. Educational prototype only.",
                   9, MUTED).grid(row=1, column=0, sticky="w")

    def _build_guide(self, guide):
        header = tk.Frame(guide, bg=GUIDE)
        header.pack(fill="x")
        self.label(header, "Breathing guide", 17, weight="bold").pack(side="left")
        self.rate_label = self.label(header, "", 10, MINT)
        self.rate_label.pack(side="right")
        chooser = tk.Frame(guide, bg=GUIDE)
        chooser.pack(fill="x", pady=(9, 0))
        self.method_box = ttk.Combobox(chooser, values=[method.label for method in METHODS],
                                       state="readonly", font=(FONT, 11))
        self.method_box.current(METHODS.index(self.method))
        self.method_box.pack(side="left", fill="x", expand=True, padx=(0, 7))
        self.method_box.bind("<<ComboboxSelected>>", lambda event: self.select_method())
        ttk.Button(chooser, text="Method guide", width=0, style="Guide.TButton",
                   command=self.open_method_guide).pack(side="right")

        footer = tk.Frame(guide, bg=GUIDE)
        footer.pack(side="bottom", fill="x")
        # Hold methods only: the Breathe button and a safety line. The hold times are in the Overview.
        self.hold_box = tk.Frame(footer, bg=GUIDE)
        self.breathe_button = ttk.Button(self.hold_box, text="Breathe", style="Primary.TButton",
                                         command=self.breathe, state="disabled")
        self.safety_label = self.label(self.hold_box, "", 9, AMBER, justify="center")
        self.safety_label.pack(pady=(3, 0))
        self.hold_box.bind("<Configure>",
                           lambda event: self.safety_label.configure(wraplength=max(1, event.width)))
        self.progress = ttk.Progressbar(footer, maximum=100, style="Session.Horizontal.TProgressbar")
        self.progress.pack(fill="x", pady=(2, 12))
        actions = tk.Frame(footer, bg=GUIDE)
        actions.pack(fill="x")
        self.start_button = ttk.Button(actions, text="Start breathing", command=self.toggle_session,
                                       image=self.icons["play"], compound="left", style="Primary.TButton")
        self.start_button.pack(side="left")
        # Reads "End session" from Start until the session ends.
        self.reset_button = ttk.Button(actions, text="Reset", command=self.reset_session,
                                       image=self.icons["reset"], compound="left", style="Guide.TButton")
        self.reset_button.pack(side="left", padx=(7, 0))
        clock = tk.Frame(actions, bg=GUIDE)
        clock.pack(side="right")
        self.elapsed_label = self.label(clock, "", 16, INK)
        self.elapsed_label.pack(anchor="e")
        self.clock_caption = self.label(clock, "remaining", 9, MUTED)
        self.clock_caption.pack(anchor="e")

        self.pacer = tk.Canvas(guide, bg=GUIDE, highlightthickness=0, height=230, width=250)
        self.pacer.pack(fill="both", expand=True, pady=(3, 4))
        self.ring = BreathRing(self.pacer)

    def _build_feedback(self, feedback):
        header = tk.Frame(feedback, bg=CARD)
        header.pack(fill="x", pady=(0, 9))
        self.label(header, "Biofeedback", 17, weight="bold").pack(side="left")
        tabs = ttk.Frame(header, style="Tabs.TFrame", padding=2)
        tabs.pack(side="right")
        # One frame per view; show_view packs the chosen one. Summary gets its tab after the first session.
        self.views = {}
        for name in ("Overview", "Trends", "Summary"):
            button = ttk.Button(tabs, text=name, width=0, style="Tab.TButton",
                                command=lambda name=name: self.show_view(name))
            if name != "Summary":
                button.pack(side="left")
            self.views[name] = (button, tk.Frame(feedback, bg=CARD))
        ((self.overview_button, self.overview), (self.trends_button, self.trends),
         (self.summary_button, self.summary)) = self.views.values()

        metrics = tk.Frame(self.overview, bg=CARD)
        metrics.pack(side="bottom", fill="x")
        self.breath_label, self.breath_status = self._metric_row(metrics, "Belt breathing rate", "breaths/min", MINT)
        self.pulse_label, self.contact_label = self._metric_row(metrics, "Heart rate", "bpm", ROSE)
        # The beating heart sits after the row title, a third of the artwork's size.
        self.hearts = {name: self.icons[name].subsample(3) for name in ("heart", "heart_beat", "heart_idle")}
        self.heart = self.label(self.pulse_label.master, image=self.hearts["heart_idle"])
        self.heart.pack(side="left", padx=(7, 0))
        area = tk.Frame(self.overview, bg=CARD)
        area.pack(fill="both", expand=True)
        # Shown when a live source sends nothing: the way to the port picker, right where readings are missing.
        self.setup_shortcut = ttk.Button(area, text="Sensor setup", width=0, style="Utility.TButton",
                                         command=self.open_sensor_setup)
        self.hero_area = tk.Frame(area, bg=CARD)
        self.hero_area.pack(fill="both", expand=True)
        # The main number: heart-rate swing for the paced methods, the hold time for the hold methods.
        self.swing_hero, self.swing_label, self.swing_status = self._hero(
            self.hero_area, "Heart-rate swing", "bpm", ROSE)
        self.pace_label = self.label(self.swing_hero, "", 11, MUTED)
        self.pace_label.pack(pady=(7, 0))
        self.hold_hero, self.hold_label, self.hold_status = self._hero(self.hero_area, "Breath hold", "min:s", MINT)
        self.holds_label = self.label(self.hold_hero, "", 11)
        self.holds_label.pack(pady=(7, 0))
        self._build_trends()
        self.show_view("Overview")

    def _hero(self, parent, title, unit, color, size=68):
        """Large centred reading. Returns (frame, value label, caption label); the caller places the frame."""
        frame = tk.Frame(parent, bg=CARD)
        self.label(frame, title, 12, MUTED, weight="bold").pack(pady=(0, 2))
        line = tk.Frame(frame, bg=CARD)
        line.pack()
        value = self.label(line, EMPTY, size, FAINT)
        value.pack(side="left")
        # The bottom padding lifts the small unit to the baseline of the large digits.
        value.unit, value.unit_color = self.label(line, unit, 14, FAINT), color  # read by _set_hero
        value.unit.pack(side="left", anchor="s", pady=(0, round(size * .31)), padx=(5, 0))
        caption = self.label(frame, "", 10, MUTED, wraplength=280, justify="center")
        caption.pack(pady=(1, 0))
        return frame, value, caption

    def _set_hero(self, value, text, color=None):
        """Show text in a _hero value label; empty text shows the placeholder and dims the unit too."""
        value.config(text=text or EMPTY, fg=(color or value.unit_color) if text else FAINT)
        value.unit.config(fg=value.unit_color if text else FAINT)

    def _metric_row(self, parent, title, unit, color):
        tk.Frame(parent, bg=EDGE, height=1).pack(fill="x")
        line = tk.Frame(parent, bg=CARD)
        line.pack(fill="x", pady=(5, 0))
        self.label(line, title, 11, INK, weight="bold").pack(side="left")
        # The number is large and its unit small, like the main reading.
        self.label(line, unit, 10, color).pack(side="right", anchor="s", padx=(4, 0), pady=(0, 5))
        value = self.label(line, "—", 20, FAINT)
        value.pack(side="right")
        note = self.label(parent, "", 9, MUTED, anchor="w", justify="left")
        note.pack(fill="x", pady=(0, 6))
        return value, note

    def _build_trends(self):
        header = tk.Frame(self.trends, bg=CARD)
        header.pack(fill="x", pady=(7, 6))
        self.label(header, "Last 60 seconds", 11, INK, weight="bold").pack(side="left", anchor="n")
        self.trend_contact = self.label(header, "", 9, MUTED, wraplength=165, justify="right")
        self.trend_contact.pack(side="right", anchor="n")
        details = tk.Frame(self.trends, bg=CARD)
        details.pack(side="bottom", fill="x", pady=(8, 0))
        key = tk.Frame(details, bg=CARD)
        key.pack(fill="x", pady=(0, 6))
        swatch = tk.Canvas(key, bg=CARD, width=13, height=13, highlightthickness=0)
        swatch.create_rectangle(1, 2, 11, 11, fill=PHASE_BAND, outline="#648776")
        swatch.pack(side="left", padx=(0, 5))
        self.label(key, "Guided inhale", 9, MUTED).pack(side="left")
        tk.Frame(details, bg=EDGE, height=1).pack(fill="x", pady=(0, 6))
        self.interval_label = self.label(details, "", 10, MUTED)
        self.interval_label.pack(anchor="w")
        oxygen = tk.Frame(details, bg=CARD)
        oxygen.pack(fill="x", pady=(4, 0))
        self.label(oxygen, "SpO₂ · experimental, uncalibrated", 9, MUTED).pack(side="left")
        self.oxygen_label = self.label(oxygen, "— %", 10, INK)
        self.oxygen_label.pack(side="right")
        self.chart = tk.Canvas(self.trends, bg=CARD, highlightthickness=0, width=250, height=130)
        self.chart.pack(fill="both", expand=True)

    def _build_controls(self, controls):
        self.label(controls, image=self.icons["timing"]).pack(side="left", padx=(1, 8))
        self.label(controls, "Session timing", 13, weight="bold").pack(side="left", padx=(0, 23))
        timing = tk.Frame(controls, bg=CARD)
        timing.pack(side="left")
        # Custom shows its three fields; the named methods show fixed choices in the same place.
        self.custom_box = tk.Frame(timing, bg=CARD)
        self.custom_box.grid(row=0, column=0, sticky="w")
        fields = tk.Frame(self.custom_box, bg=CARD)
        fields.pack(side="left")
        self.setting_vars = []
        self.setting_inputs = []
        self.setting_readouts = []
        for column, (caption, unit, default, lower, upper) in enumerate((
                ("Inhale", "s", 4, 2, 10), ("Exhale", "s", 6, 2, 10), ("Duration", "min", 5, .5, 30))):
            fields.columnconfigure(column, minsize=91)
            self.label(fields, caption, 10, MUTED).grid(row=0, column=column, sticky="w")
            field = tk.Frame(fields, bg=CARD)
            field.grid(row=1, column=column, sticky="w", padx=(0, 6))
            value = tk.StringVar(master=self.root, value=str(default))
            reading = self.label(field, textvariable=value, size=16)
            reading.grid(row=0, column=0, sticky="w")
            entry = ttk.Spinbox(field, from_=lower, to=upper, increment=.5,
                                textvariable=value, width=4, font=(FONT, 11))
            entry.grid(row=0, column=0, sticky="w")
            entry.bind("<Return>", lambda event: self._toggle_timing_editor())
            self.label(field, unit, 10, MUTED).grid(row=0, column=1, sticky="sw", padx=(3, 0), pady=(0, 3))
            self.setting_vars.append(value)
            self.setting_inputs.append(entry)
            self.setting_readouts.append(reading)
        action = tk.Frame(self.custom_box, bg=CARD)
        action.pack(side="left", padx=(6, 10))
        self.timing_button = ttk.Button(action, text="Edit timing", width=0, style="Utility.TButton",
                                        command=self._toggle_timing_editor)
        self.timing_button.grid(row=0, column=0, sticky="w")
        # Shown in place of the button while a session holds the timing fixed.
        self.timing_hint = self.label(action, "End session to change", 10, MUTED)
        self.timing_hint.grid(row=0, column=0, sticky="w")
        self.choice_box = tk.Frame(timing, bg=CARD)
        self.choice_box.grid(row=0, column=0, sticky="w")
        self.label(self.choice_box, "Length", 10, MUTED).grid(row=0, column=0, sticky="w")
        self.option_caption = self.label(self.choice_box, "", 10, MUTED)
        self.option_caption.grid(row=0, column=1, sticky="w")
        self.length_box = ttk.Combobox(self.choice_box, state="readonly", width=9, font=(FONT, 11))
        self.length_box.grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(2, 0))
        self.option_box = ttk.Combobox(self.choice_box, state="readonly", width=10, font=(FONT, 11))
        self.option_box.grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(2, 0))
        self.option_box.bind("<<ComboboxSelected>>", lambda event: self._fill_guide())
        self.choice_hint = self.label(self.choice_box, "End session to change", 10, MUTED)
        self.choice_hint.grid(row=1, column=2, sticky="w")
        recording = tk.Frame(controls, bg=CARD)
        recording.pack(side="right", fill="both", expand=True)
        buttons = tk.Frame(recording, bg=CARD)
        buttons.pack(anchor="e")
        self.record_button = ttk.Button(buttons, text="Record CSV…", command=self.toggle_recording,
                                        image=self.icons["record"], compound="left", style="Utility.TButton")
        self.record_button.pack(side="right")
        # Packed left of the record button while there is a saved file to show.
        self.folder_button = ttk.Button(buttons, text="Open folder", width=0, style="Utility.TButton",
                                        command=self.open_folder)
        self.record_label = self.label(recording, "Local recording off", 9, MUTED, justify="right")
        self.record_label.pack(anchor="e", pady=(3, 0))
        recording.bind("<Configure>", lambda event: self.record_label.configure(wraplength=max(1, event.width)))
        self.select_method()

    def select_method(self):
        """Show the controls of the method chosen in the picker. The picker is locked during a session."""
        self.method = method = METHODS[self.method_box.current()]
        custom = method.build is None
        show, hide = (self.custom_box, self.choice_box) if custom else (self.choice_box, self.custom_box)
        hide.grid_remove()
        show.grid()
        if not custom:
            self.length_box.configure(values=[f"{length:g} {method.unit}" for length in method.lengths])
            self.length_box.current(method.lengths.index(method.default_length))
            self.option_caption.configure(text=method.option_caption)
            self.option_box.configure(values=[label for label, _ in method.options])
            if method.options:
                self.option_box.current(0)
                self.option_box.grid()
            else:
                self.option_box.grid_remove()
        self.reset_session()  # a finished session of another method must not stay on the ring
        self._follow_inputs()
        for widget in (self.hold_box, self.breathe_button):
            widget.pack_forget()
        show, hide = (self.hold_hero, self.swing_hero) if method.safety_line else (self.swing_hero, self.hold_hero)
        hide.place_forget()
        show.place(relx=.5, rely=.5, anchor="center")
        if method.safety_line:
            self.safety_label.configure(text=method.safety_line)
            self.hold_box.pack(fill="x", pady=(0, 7), before=self.progress)
            if self.session.plan.open_ended:  # only a hold the user ends needs the button
                self.breathe_button.pack(fill="x", before=self.safety_label)
        self._fill_guide()

    def _session_input(self):
        """What Start will run: the typed Settings for Custom, else the chosen method's Plan."""
        method = self.method
        if method.build is None:
            return self._settings()
        option = method.options[self.option_box.current()][1] if method.options else None
        return method.build(method.lengths[self.length_box.current()], option)

    def _follow_inputs(self):
        """Until Start is pressed, the session follows the picker and the timing fields."""
        try:
            self.session = Session(self._session_input())
            self.rate_label.config(text=self._target_text())
        except ValueError:
            self.rate_label.config(text="Check timing values")

    def _target_text(self):
        plan = self.session.plan
        return f"Target  ·  {plan.breaths_per_minute:.1f} breaths/min" if plan.repeats else plan.length_text

    def _timing_mode(self, *, editing=False, locked=False):
        self.editing_timing = editing
        for box in (self.method_box, self.length_box, self.option_box):
            box.configure(state="disabled" if locked else "readonly")
        if locked:
            self.choice_hint.grid()
        else:
            self.choice_hint.grid_remove()
        for entry, value in zip(self.setting_inputs, self.setting_readouts):
            entry.configure(state="disabled" if locked else "normal")
            show, hide = (entry, value) if editing else (value, entry)
            hide.grid_remove()
            show.grid()
        self.timing_button.configure(text="Done" if editing else "Edit timing",
                                     state="disabled" if locked else "normal")
        show, hide = (self.timing_hint, self.timing_button) if locked else (self.timing_button, self.timing_hint)
        hide.grid_remove()
        show.grid()

    def _toggle_timing_editor(self):
        if self.editing_timing:
            try:
                self._settings()
            except ValueError as exc:
                messagebox.showerror("Check the timing", str(exc), parent=self.root)
                return
        self._timing_mode(editing=not self.editing_timing)
        if self.editing_timing:
            self.setting_inputs[0].focus_set()
            self.setting_inputs[0].selection_range(0, "end")
        else:
            self.timing_button.focus_set()

    def open_sensor_setup(self):
        if self.sensor_window is not None:
            self.sensor_window.lift()
            self.port_box.focus_set()
            return
        window = tk.Toplevel(self.root, bg=CARD)
        self.sensor_window = window
        window.withdraw()
        enable_dark_caption(window)
        window.title("Sensor setup")
        window.transient(self.root)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self.close_sensor_setup)
        window.bind("<Escape>", lambda event: self.close_sensor_setup())
        body = tk.Frame(window, bg=CARD, padx=22, pady=18)
        body.pack(fill="both", expand=True)
        self.label(body, "Sensor setup", 17, weight="bold").pack(anchor="w")
        self.label(body, "Select the USB port for your ESP32.", 11, MUTED).pack(anchor="w", pady=(3, 14))
        self.label(body, "Sensor port", 10, MUTED).pack(anchor="w", pady=(0, 3))
        row = tk.Frame(body, bg=CARD)
        row.pack(fill="x")
        self.port_box = ttk.Combobox(row, textvariable=self.port, width=19, font=(FONT, 11))
        self.port_box.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.port_box.bind("<Return>", lambda event: self.connect())
        ttk.Button(row, text="Refresh", width=0, style="Utility.TButton",
                   command=self.refresh_ports).pack(side="right")
        self.refresh_ports()
        actions = tk.Frame(body, bg=CARD)
        actions.pack(fill="x", pady=(16, 0))
        ttk.Button(actions, text="Connect USB", style="Utility.TButton", command=self.connect).pack(side="left")
        ttk.Button(actions, text="Use demo", style="Utility.TButton", command=self.use_demo).pack(side="right")
        self._centre(window)
        self.port_box.focus_set()

    def _centre(self, window):
        """Show a withdrawn dialog over the middle of the main window."""
        window.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - window.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - window.winfo_reqheight()) // 2
        # Clamp to the main window, not to 0: a monitor left of or above the primary has negative x/y.
        x, y = max(self.root.winfo_rootx(), x), max(self.root.winfo_rooty(), y)
        window.geometry(f"+{x}+{y}")
        window.deiconify()

    def close_sensor_setup(self):
        if self.sensor_window is not None:
            self.sensor_window.destroy()
            self.sensor_window = None
            self.port_box = None
            self.setup_button.focus_set()

    def open_method_guide(self):
        if self.guide_window is not None:
            self.guide_window.lift()
            return
        window = tk.Toplevel(self.root, bg=CARD)
        self.guide_window = window
        window.withdraw()
        enable_dark_caption(window)
        window.title("Method guide")
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self.close_method_guide)
        window.bind("<Escape>", lambda event: self.close_method_guide())
        body = tk.Frame(window, bg=CARD, padx=20, pady=16)
        body.pack(fill="both", expand=True)
        header = tk.Frame(body, bg=CARD)
        header.pack(fill="x", pady=(0, 10))
        self.guide_title = self.label(header, "", 15, weight="bold")
        self.guide_title.pack(side="left", padx=(0, 20))
        tabs = ttk.Frame(header, style="Tabs.TFrame", padding=2)
        tabs.pack(side="right")
        # The pages share one grid cell, so the window keeps the size of the largest.
        pages = tk.Frame(body, bg=CARD)
        pages.pack(fill="both", expand=True)
        pages.columnconfigure(0, weight=1)
        pages.rowconfigure(0, weight=1)
        self.guide_pages = {}
        self.guide_texts = {}
        for name in ("How to", "Example", "Science"):
            page = tk.Frame(pages, bg=CARD)
            page.grid(row=0, column=0, sticky="nsew")
            button = ttk.Button(tabs, text=name, width=0, style="Tab.TButton",
                                command=lambda name=name: self.show_guide_page(name))
            button.pack(side="left")
            self.guide_pages[name] = (button, page)
            if name == "Example":
                continue
            scroll = ttk.Scrollbar(page, orient="vertical")
            scroll.pack(side="right", fill="y")
            words = tk.Text(page, width=66, height=25, wrap="word", bg=CARD, fg=INK, font=(FONT, 10),
                            borderwidth=0, highlightthickness=0, cursor="arrow", yscrollcommand=scroll.set)
            words.pack(side="left", fill="both", expand=True)
            scroll.configure(command=words.yview)
            words.tag_configure("heading", font=(FONT, 10, "bold"), foreground=MINT, spacing1=9, spacing3=3)
            words.tag_configure("item", lmargin2=18, spacing3=3)
            self.guide_texts[name] = words
        example = self.guide_pages["Example"][1]
        self.example_note = self.label(example, "", 10, MUTED, wraplength=440, justify="center")
        self.example_note.pack(side="bottom", pady=(8, 0))
        self.example_canvas = tk.Canvas(example, bg=GUIDE, highlightthickness=0, width=300, height=300)
        self.example_canvas.pack(fill="both", expand=True)
        self.example_ring = BreathRing(self.example_canvas)
        self._fill_guide()
        self.show_guide_page("How to")
        self._centre(window)

    def close_method_guide(self):
        if self.guide_window is not None:
            self.guide_window.destroy()
            self.guide_window = None

    def show_guide_page(self, name):
        self.guide_page = name
        for page_name, (button, page) in self.guide_pages.items():
            button.state(["selected" if page_name == name else "!selected"])
        self.guide_pages[name][1].tkraise()
        self.example_started = time.monotonic()  # the example begins at its first phase

    def _fill_guide(self):
        """Write the chosen method into the guide window, if it is open."""
        if self.guide_window is None:
            return
        method = self.method
        self.guide_title.config(text=method.label)
        sections = {
            "How to": (("What it is for", (method.purpose,), ""), ("Pattern", method.pattern, "•"),
                       ("Steps", method.steps, "1"), ("Cues", (method.cues,), "")),
            "Science": (("Evidence grade", (method.grade,), ""),
                        ("What the studies found", method.evidence, "•"),
                        ("Not supported by the studies", method.unsupported, "•"),
                        ("Safety", method.safety, "•"),
                        ("Sources", [SOURCES[key] for key in method.sources], "•"),
                        ("How to read this", (READING_NOTE,), "")),
        }
        for name, words in self.guide_texts.items():
            words.configure(state="normal")
            words.delete("1.0", "end")
            for heading, lines, marker in sections[name]:
                if lines:
                    words.insert("end", heading + "\n", "heading")
                for number, line in enumerate(lines, 1):
                    bullet = {"": "", "•": "•  ", "1": f"{number}.  "}[marker]
                    words.insert("end", bullet + line + "\n", "item")
            words.configure(state="disabled")
        try:
            # The hold methods have a shortened example; the others loop their real cycle.
            self.example_plan = method.example() if method.example else Session(self._session_input()).plan
        except ValueError:
            self.example_plan = Settings().plan()
        self.example_note.config(text=method.example_note or "The pattern as the guide ring shows it, on repeat.")
        self.example_started = time.monotonic()

    def _draw_example(self, now):
        if self.guide_window is None or self.guide_page != "Example":
            return
        plan = self.example_plan
        phase, into, left = plan.at(now - self.example_started)
        self.example_ring.draw(phase.expansion(into), *cue_text(plan, phase, into, left), MINT,
                               fit=min(phase.start, phase.end))

    def _confirm_safety(self) -> bool:
        """Safety gate for the hold methods. True only after the user ticks the box and presses Start.

        Start asks once per method per app launch; the amber line under the ring is always there.
        """
        window = tk.Toplevel(self.root, bg=CARD)
        window.withdraw()
        enable_dark_caption(window)
        window.title("Before you start")
        window.transient(self.root)
        window.resizable(False, False)
        body = tk.Frame(window, bg=CARD, padx=22, pady=18)
        body.pack(fill="both", expand=True)
        self.label(body, "Before you start", 17, weight="bold").pack(anchor="w")
        self.label(body, self.method.label, 11, MUTED).pack(anchor="w", pady=(3, 10))
        for line in self.method.safety:
            bullet = tk.Frame(body, bg=CARD)
            bullet.pack(anchor="w", pady=(0, 6))
            self.label(bullet, "•", 10).pack(side="left", anchor="n", padx=(0, 8))
            self.label(bullet, line, 10, wraplength=425, justify="left").pack(side="left")
        agreed = tk.BooleanVar(master=window)
        confirmed = []
        actions = tk.Frame(body, bg=CARD)
        start = ttk.Button(actions, text="Start", style="CardPrimary.TButton", state="disabled",
                           command=lambda: (confirmed.append(True), window.destroy()))
        # Kept as attributes so a test can tick the box and press Start.
        self.safety_start = start
        self.safety_check = tk.Checkbutton(
            body, text=SAFETY_CONFIRM, variable=agreed, wraplength=410, justify="left", font=(FONT, 10),
            bg=CARD, fg=AMBER, activebackground=CARD, activeforeground=AMBER, selectcolor=CARD,
            borderwidth=0, highlightthickness=0,
            command=lambda: start.state(["!disabled" if agreed.get() else "disabled"]))
        self.safety_check.pack(anchor="w", pady=(6, 0))
        actions.pack(fill="x", pady=(16, 0))
        start.pack(side="left")
        ttk.Button(actions, text="Cancel", style="Utility.TButton", command=window.destroy).pack(side="right")
        window.bind("<Escape>", lambda event: window.destroy())
        self._centre(window)
        window.grab_set()  # modal: the session cannot start behind the warning
        self.root.wait_window(window)
        return bool(confirmed)

    def breathe(self, event=None):
        """Breathe button or space bar: end the hold the user is timing. Does nothing at other times."""
        self.session.breathe(time.monotonic())

    def _source_notice(self, message):
        self.notice_text.set(message)
        if message:
            self.note.grid()
        else:
            self.note.grid_remove()

    def show_view(self, name):
        """Show one Biofeedback view: Overview, Trends or Summary."""
        self.view = name
        for view_name, (button, frame) in self.views.items():
            frame.pack_forget()
            button.state(["selected" if view_name == name else "!selected"])
        self.views[name][1].pack(fill="both", expand=True)

    def _is_hold(self, phase):
        """The hold a round-based method is about: the one the user times, else the flat one the guide times."""
        return phase.user_ends if self.session.plan.open_ended else phase.paced and phase.start == phase.end

    def _holds(self, elapsed):
        """Length in s of each hold finished by `elapsed`: timed by the user, or set by the guide."""
        session = self.session
        if session.plan.open_ended:
            return session.holds(elapsed)
        return [phase.seconds for phase, end in zip(session.plan.phases, session.ends)
                if self._is_hold(phase) and end <= elapsed]

    def _show_summary(self, now):
        """Fill the Summary view from the session that is ending, and show it.

        Every number here is computed from the session's readings and button presses.
        The view is rebuilt each time, so it stays as it was after the session is reset.
        """
        session, plan = self.session, self.session.plan
        elapsed = session.elapsed(now)
        complete = session.complete(now)
        view = self.summary
        for child in view.winfo_children():
            child.destroy()
        header = tk.Frame(view, bg=CARD)
        header.pack(fill="x", pady=(10, 0))
        self.summary_title = self.label(header, "Session complete" if complete else "Session ended", 13,
                                        weight="bold")
        self.summary_title.pack(side="left")
        demo = isinstance(self.source, DemoSource)
        if demo or not self.session_samples:  # one chip says how far to trust the numbers below
            chip = ttk.Frame(header, style="Source.TFrame", padding=(9, 2))
            chip.pack(side="right")
            tk.Label(chip, text="Simulated" if demo else "No sensor data · pacer only", fg=AMBER, bg="#20241e",
                     font=(FONT, 9), borderwidth=0, padx=0, pady=0).pack()
        self.label(view, self.method.label, 10, MUTED).pack(anchor="w")

        footer = tk.Frame(view, bg=CARD)
        footer.pack(side="bottom", fill="x", pady=(2, 0))
        saved = self.saved_path
        self.summary_saved = self.label(footer, f"Saved {Path(saved).name}" if saved else "Not recorded", 9, MUTED)
        self.summary_saved.pack(anchor="w", pady=(0, 0))

        rows = tk.Frame(view, bg=CARD)
        rows.pack(side="bottom", fill="x")

        def row(title, unit, color, text, note, size=20):
            # Like _metric_row, but the note sits under the title, beside the number, not under the whole row.
            # That is a quarter less height, which lets three rows and the big number fit the 900x650 minimum window.
            tk.Frame(rows, bg=EDGE, height=1).pack(fill="x")
            line = tk.Frame(rows, bg=CARD)
            line.pack(fill="x", pady=(4, 5))
            # The top padding drops the small unit to the baseline of the larger number.
            self.label(line, unit, 10, color).pack(side="right", padx=(4, 0), pady=(round((size - 10) * .8), 0))
            self.label(line, text or "—", size, color if text else FAINT).pack(side="right")
            self.label(line, title, 11, INK, weight="bold").pack(anchor="w")
            self.label(line, note, 9, MUTED).pack(anchor="w")

        if plan.repeats:
            breaths = int(elapsed // plan.cycle_s)
            done = f"{breaths} guided breath{'s' if breaths != 1 else ''}"
        else:
            rounds = plan.rounds if complete else session.phase(elapsed)[0].round - 1
            done = f"{rounds} of {plan.rounds} rounds completed"
        row("Time guided", "min:s", INK, mmss(elapsed), done)
        holds = self._holds(elapsed)
        if plan.repeats:
            belt = self.belt_rate_mean.mean
            row("Average belt rate", "breaths/min", MINT, f"{belt:.1f}" if belt is not None else "",
                f"Mean while guided · target {plan.breaths_per_minute:.1f}")
            swing = session_swing(self.session_beats, plan.cycle_s)
            hero = ("Heart-rate swing", "bpm", ROSE, f"{swing[0]:.1f}" if swing else "",
                    f"median of {swing[1]} guided breaths" if swing else "Needs 2 full guided breaths with a pulse")
        elif plan.open_ended:
            hero = ("Longest hold", "min:s", MINT, mmss(max(holds)) if holds else "",
                    "timed from the last exhale to Breathe" if holds else "No hold finished")
        else:  # the guide sets these holds, so the count is the result, not a time
            hero = ("Holds completed", f"of {plan.rounds}", MINT, str(len(holds)),
                    f"{holds[0]:g} s each, timed by the guide" if holds else "No hold finished")
        if plan.open_ended:
            row("Round holds", "min:s", MINT, " · ".join(mmss(hold) for hold in holds), "One per round", 13)
        else:
            pulse = self.pulse_mean.mean
            row("Average heart rate", "bpm", ROSE, f"{pulse:.0f}" if pulse is not None else "",
                "Mean of the pulse reading while guided")

        area = tk.Frame(view, bg=CARD)
        area.pack(fill="both", expand=True)
        title, unit, color, text, caption = hero
        frame, self.summary_value, self.summary_caption = self._hero(area, title, unit, color, 44)
        self._set_hero(self.summary_value, text)
        self.summary_caption.config(text=caption)
        frame.place(relx=.5, rely=.5, anchor="center")
        self.summary_button.pack(side="left")
        self.show_view("Summary")

    def open_folder(self):
        """Show the folder of the last saved recording in the file manager."""
        folder = str(Path(self.saved_path).parent)
        if sys.platform == "win32":
            os.startfile(folder)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", folder])

    def refresh_ports(self):
        ports = list_ports()
        if self.port_box is not None:
            self.port_box["values"] = ports
        if ports and not self.port.get():
            self.port.set(ports[0])

    def switch_source(self, source):
        pending = self.record_pending
        self.stop_recording()
        self.source.close()
        self.source = source
        self.tracker.clear()
        self.breath_tracker.clear()
        self.clock.clear()
        self.belt.clear()
        self.guided.clear()
        self.inhale_sign = None
        self.beats.clear()
        self.session_beats.clear()
        self.last_sample = None
        self.last_received = None
        self.source_started = time.monotonic()
        self.source_failed = False
        demo = isinstance(source, DemoSource)
        self.mode.config(text="●  Demo · simulated" if demo else "●  Live USB sensor", fg=AMBER if demo else MINT)
        self._source_notice("")
        if pending:  # no row was written yet, so the session's file can still start on the new source
            self._wait_for_data(pending)

    def connect(self):
        port = self.port.get().strip()
        if not port:
            messagebox.showinfo("Select a port", "Choose or enter a serial port, such as COM3 or /dev/cu.usbserial-0001.",
                                parent=self.sensor_window or self.root)
            return
        # Release an existing connection before reconnecting the same port.
        if isinstance(self.source, SerialSource):
            self.switch_source(DemoSource(time.monotonic()))
        try:
            source = SerialSource(port)
        except RuntimeError as exc:
            messagebox.showerror("Connection failed", str(exc), parent=self.sensor_window or self.root)
            return
        self.switch_source(source)
        self.close_sensor_setup()

    def use_demo(self):
        self.switch_source(DemoSource(time.monotonic()))
        self.close_sensor_setup()

    def _settings(self) -> Settings:
        try:
            return Settings(*(float(value.get()) for value in self.setting_vars))
        except ValueError as exc:
            raise ValueError("Use numbers: inhale/exhale 2–10 seconds; session 0.5–30 minutes.") from exc

    def toggle_session(self):
        now = time.monotonic()
        if self.session.running:
            self._pause_guide(now)
            self.start_button.config(text="Resume breathing", image=self.icons["play"])
            self._recording_label()
            return
        if self.session.accumulated == 0 or self.session.complete(now):
            try:
                session = Session(self._session_input())
            except ValueError as exc:
                messagebox.showerror("Check the timing", str(exc))
                return
            if self.method.safety_line and self.method.slug not in self.safety_confirmed:
                if not self._confirm_safety():
                    return
                self.safety_confirmed.add(self.method.slug)
            self.session = session
            self.session_beats.clear()
            self.guide_runs.clear()
            self.belt_rate_mean, self.pulse_mean, self.session_samples = RunningMean(), RunningMean(), 0
            self._auto_record()
            if self.view == "Summary":
                self.show_view("Overview")
            now = time.monotonic()  # the safety dialog may have been open for a while
        self.session.start(now)
        self._recording_label()
        self.start_button.config(text="Pause breathing", image=self.icons["pause"])
        self.reset_button.config(text="End session", image=self.icons["stop"])
        self._timing_mode(locked=True)
        self.rate_label.config(text=self._target_text())

    def _pause_guide(self, now):
        start = self.session.started_at
        offset = self.session.accumulated
        end = min(now, start + self.session.total_s - offset)
        while self.guide_runs and self.guide_runs[0][1] < now - 60:
            self.guide_runs.popleft()
        self.guide_runs.append((start, end, offset))
        self.session.pause(now)

    def reset_session(self):
        """Reset. The button reads End session once a session has started; ending one early shows its summary."""
        now = time.monotonic()
        ended_early = self.session.elapsed(now) > 0 and not self.session.complete(now)
        if self.session.running or self.session.accumulated:
            self.stop_recording()  # a session's recording ends with the session
        if ended_early:
            self._show_summary(now)  # a completed session already has its summary
        self.session = Session(self.session.settings)
        self.session_beats.clear()
        self.guide_runs.clear()
        self.start_button.config(text="Start breathing", image=self.icons["play"])
        self.reset_button.config(text="Reset", image=self.icons["reset"])
        self._timing_mode()

    def toggle_recording(self):
        if self.record_file:
            self.stop_recording()
            return
        directory = self.sessions_dir
        try:
            directory.mkdir(exist_ok=True)
        except OSError:
            directory = Path.home()
        prefix = "demo" if isinstance(self.source, DemoSource) else "live"
        filename = filedialog.asksaveasfilename(
            title="Record pulse samples", initialdir=str(directory),
            initialfile=f"{prefix}_{datetime.now():%Y%m%d_%H%M%S}.csv",
            defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not filename:
            return
        try:
            self._open_recording(filename)
        except OSError as exc:
            self.stop_recording()
            messagebox.showerror("Cannot record", str(exc))

    def _auto_record(self):
        """Record each new session to sessions/<method>_<date>_<time>.csv, with no file dialog."""
        if self.record_file:
            return  # a recording the user started by hand keeps going in its own file
        self._set_saved(None)
        path = self.sessions_dir / session_filename(self.session.plan.method, datetime.now())
        if not isinstance(self.source, DemoSource) and self._stale(time.monotonic()):
            self._wait_for_data(path)
            return
        self._open_session_recording(path)

    def _wait_for_data(self, path):
        """A live source that sends nothing would leave a file with a header and no rows.

        So the file is only made when the first sample of the session arrives (see _record).
        """
        self.record_pending = path
        self.record_label.config(text="No sensor data · pacer only, not recording", fg=AMBER)

    def _open_session_recording(self, path):
        try:
            self.sessions_dir.mkdir(parents=True, exist_ok=True)
            self._open_recording(path)
            self.session_recording = True
        except OSError as exc:
            # No dialog here: a recording that fails must not hold up the breathing session.
            self.stop_recording()
            self.record_label.config(text=f"Session not recorded: {exc}", fg=AMBER)

    def _open_recording(self, path):
        """Start a CSV at `path`. Raises OSError, which the caller reports."""
        self.record_file = open(path, "w", newline="", encoding="utf-8")
        self.record_writer = csv.writer(self.record_file)
        self.record_writer.writerow([
            "utc_received", "source", "device_ms", "session_s", "session_state", "method", "round", "phase",
            "hold_s", "inhale_s", "exhale_s", "session_minutes", "ir", "red", "finger", "beat", "ibi_ms",
            "pulse_bpm", "spo2_pct_experimental", "resp_raw", "breathing_rate_bpm"])
        self.record_path = path
        self.record_pending = None  # a file opened by hand replaces the one the session was waiting to open
        self.last_flush = time.monotonic()
        self._set_saved(None)
        self.record_button.config(text="Stop recording", image=self.icons["stop"])
        self._recording_label()

    def _recording_label(self):
        """Say what the open CSV is doing. A session's own file gets no rows while the guide is paused."""
        if not self.record_file:
            return
        name = Path(self.record_path).name
        prefix = "DEMO" if isinstance(self.source, DemoSource) else "LIVE"
        self.record_label.config(text=f"Recording paused · {name}" if self._record_paused() else
                                 f"Recording {prefix} → {name}", fg=AMBER if self._record_paused() else MUTED)

    def _record_paused(self):
        """True while the guide is paused and the CSV belongs to the session (Start opened it)."""
        return self.session_recording and not self.session.running and 0 < self.session.accumulated

    def _set_saved(self, path):
        """Remember the last saved CSV (or None) and show Open folder only while there is one."""
        self.saved_path = path
        if path:
            self.folder_button.pack(side="right", padx=(0, 7))
        else:
            self.folder_button.pack_forget()

    def _stale(self, now):
        """No sample in the last second."""
        return self.last_received is None or now - self.last_received > 1

    def stop_recording(self):
        if self.record_file:
            try:
                self.record_file.close()
                self.record_label.config(text=f"Saved {Path(self.record_path).name}", fg=MUTED)
                self._set_saved(self.record_path)
            except OSError as exc:
                self.record_label.config(text=f"Recording could not be fully saved: {exc}", fg=AMBER)
        elif self.record_pending:
            self.record_label.config(text="Session not recorded · no sensor data", fg=MUTED)
        self.record_file = None
        self.record_writer = None
        self.record_pending = None
        self.session_recording = False
        self.record_button.config(text="Record CSV…", image=self.icons["record"])

    def _record(self, sample, acquired_at, received_at):
        elapsed = self.session.elapsed(acquired_at)
        # A hold the user timed is written once, on the first row after it ends.
        holds = self.session.holds(elapsed)
        hold_s = f"{holds[-1]:.1f}" if len(holds) > self.holds_logged else ""
        self.holds_logged = len(holds)
        if self.record_pending and self.session.running:
            # First sample of a session that started without sensor data: the recording starts here.
            path, self.record_pending = self.record_pending, None
            self._open_session_recording(path)
        if not self.record_writer or self._record_paused():
            return
        state = ("complete" if self.session.complete(acquired_at) else
                 "running" if self.session.running else "paused" if elapsed else "idle")
        plan = self.session.plan
        phase = self.session.phase(elapsed)[0] if state == "running" else None
        # Seconds the ring grows and shrinks in one cycle. Blank for the round-based methods.
        inhale_s = sum(p.seconds for p in plan.phases if p.end > p.start) if plan.repeats else ""
        exhale_s = sum(p.seconds for p in plan.phases if p.end < p.start) if plan.repeats else ""
        bpm = self.tracker.bpm(acquired_at)
        breathing_rate = self.breath_tracker.rate(acquired_at)
        try:
            # UTC describes host receipt, not the acquisition time of buffered USB data.
            received_utc = datetime.fromtimestamp(
                time.time() - max(0, time.monotonic() - received_at), timezone.utc).isoformat()
            self.record_writer.writerow([
                received_utc, "demo" if isinstance(self.source, DemoSource) else "live",
                sample.t_ms, f"{elapsed:.3f}", state, plan.method, phase.round or "" if phase else "",
                phase.name.lower() if phase else "", hold_s, inhale_s, exhale_s,
                plan.minutes if plan.repeats else "", sample.ir, sample.red, int(sample.finger),
                int(sample.beat),
                sample.ibi_ms if sample.ibi_ms is not None else "", f"{bpm:.1f}" if bpm is not None else "",
                sample.spo2 if sample.spo2 is not None else "",
                sample.resp_raw if sample.resp_raw is not None else "",
                f"{breathing_rate:.1f}" if breathing_rate is not None else ""])
            if received_at - self.last_flush >= 1:
                self.record_file.flush()
                self.last_flush = received_at
        except OSError as exc:
            self.stop_recording()
            self.record_label.config(text=f"Recording stopped: {exc}", fg=AMBER)

    def _draw_pacer(self, now):
        session, plan = self.session, self.session.plan
        elapsed = session.elapsed(now)
        phase, into, left = session.phase(elapsed)
        if session.running:
            cue, detail = cue_text(plan, phase, into, left)
        elif session.complete(now):
            cue, detail = "Complete", plan.length_text
        elif elapsed:
            cue = "Paused"
            detail = f"{phase.name} · {mmss(into)}" if phase.user_ends else f"{phase.name} · {ceil(left)} s left"
        else:
            cue, detail = "Ready", plan.length_text
        level, moving = breath_level(self.belt, now, self.inhale_sign or 1)
        holding = session.running and phase.paced and phase.start == phase.end
        # The line under the ring only speaks while the guide runs.
        if not session.running:
            note, note_color = "", MUTED
        elif holding and phase.user_ends:
            note, note_color = "Press Breathe or the space bar when you need to breathe", MUTED
        elif not phase.paced:
            note, note_color = "Breathe normally", MUTED
        elif not (self.belt and now - self.belt[-1][0] <= 1 and self.belt[-1][1] is not None) or (
                holding and not moving):  # a still belt is the point of a hold, not a fault
            note, note_color = "", MUTED
        elif not moving:
            note, note_color = "You: no breathing movement", AMBER
        elif isinstance(self.source, DemoSource):
            note, note_color = "Outline = simulated breathing", MUTED
        elif self.inhale_sign is None:
            note, note_color = "Outline = you · follow the guide 20 s to set direction", MUTED
        else:
            note, note_color = "Outline = your breathing", MUTED
        paused = elapsed > 0 and not session.running and not session.complete(now)
        self.ring.draw(phase.expansion(into), cue, detail, MINT if session.running else MUTED,
                       level if session.running else None, note, note_color, cue_color=MUTED if paused else INK,
                       fit=min(phase.start, phase.end))
        total_s = session.total_s
        if plan.open_ended:  # the user's holds decide the length, so the clock counts up
            shown, caption = int(elapsed), "elapsed"
        else:
            shown, caption = max(0, ceil(total_s - elapsed)), "remaining"
        self.elapsed_label.config(text=f"{shown // 60:02d}:{shown % 60:02d}")
        self.clock_caption.config(text=caption)
        self.progress["value"] = elapsed / total_s * 100
        if plan.rounds and elapsed:
            self.rate_label.config(text=f"Round {phase.round} of {plan.rounds}")
        if not plan.repeats:
            # Overview main number for the hold methods: the hold in progress, else the last one.
            holds = self._holds(elapsed)
            in_hold = elapsed > 0 and not session.complete(now) and self._is_hold(phase)
            self._set_hero(self.hold_label, mmss(into) if in_hold else mmss(holds[-1]) if holds else "")
            timed = "timed by you" if plan.open_ended else "timed by the guide"
            self.hold_status.config(
                text=f"Holding now · round {phase.round} of {plan.rounds}" if in_hold else
                f"Last hold · round {len(holds)} of {plan.rounds}" if holds else f"Each hold is {timed}")
            self.holds_label.config(
                text="Round holds: " + (", ".join(mmss(hold) for hold in holds) or "—") if plan.open_ended else
                f"Holds done: {len(holds)} of {plan.rounds}")
        if plan.open_ended:
            holding = session.running and phase.user_ends
            if holding and self.breathe_button.instate(["disabled"]):
                self.breathe_button.state(["!disabled"])
                self.breathe_button.focus_set()  # so the space bar presses Breathe, not Pause
            elif not holding:
                self.breathe_button.state(["disabled"])

    def _inhale_bands(self, now, window_s):
        """Clip each guided inhale to the times the guide actually ran."""
        runs = list(self.guide_runs)
        if self.session.running:
            runs.append((self.session.started_at, now, self.session.accumulated))
        plan = self.session.plan
        if not plan.repeats:
            return  # ponytail: no bands for the round-based methods; their phase times move with each hold
        spans = plan.inhale_spans()  # top-up counts as inhale; holds are left unshaded
        period = plan.cycle_s
        for start, end, offset in runs:
            left = max(start, now - window_s)
            if left >= end:
                continue
            origin = start - offset
            cycle = origin + ((left - origin) // period) * period
            while cycle < end:
                for rise, fall in spans:
                    begin, finish = max(left, cycle + rise), min(end, cycle + fall)
                    if finish > begin:
                        yield begin, finish
                cycle += period

    def _draw_chart(self, now, window_s=60):
        """Two time-aligned traces. Only the heart-rate axis is in bpm."""
        canvas = self.chart
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        left, right = 30, w - 8
        if right <= left or h < 115:
            return
        bottom = h - 23
        middle = round(bottom * .53)
        heart_top, heart_bottom = 25, middle - 8
        belt_top, belt_bottom = middle + 26, bottom

        def x(timestamp):
            return right - (now - timestamp) / window_s * (right - left)

        bands = [(x(start), x(end)) for start, end in self._inhale_bands(now, window_s)]
        for begin, end in bands:
            for top, base in ((heart_top, heart_bottom), (belt_top, belt_bottom)):
                canvas.create_rectangle(begin, top, end, base, fill=PHASE_BAND, width=0)
        for top, base in ((heart_top, heart_bottom), (belt_top, belt_bottom)):
            for row in (top, (top + base) / 2, base):
                canvas.create_line(left, row, right, row, fill=EDGE)
            for begin, end in bands:
                canvas.create_line(begin, top, end, top, fill="#789580", width=2)
        for index, caption in enumerate((f"−{window_s:g} s", f"−{window_s/2:g} s", "Now")):
            column = left + (right - left) * index / 2
            canvas.create_text(column, bottom + 12, text=caption, fill=MUTED, font=(FONT, 9),
                               anchor=("w", "center", "e")[index])
        for y, name, units, color in ((0, "Heart rate", "bpm", ROSE),
                                      (middle + 1, "Breathing belt", "relative motion", MINT)):
            canvas.create_text(0, y, text=name, fill=color, font=(FONT, 10, "bold"), anchor="nw")
            canvas.create_text(right, y, text=units, fill=MUTED, font=(FONT, 9), anchor="ne")

        def trace(points, to_y, color, gap_s):
            # Keep a visible gap whenever samples or contact drop out.
            segment = []
            last_time = None
            for timestamp, value in points:
                if last_time is not None and (value is None or timestamp - last_time > gap_s):
                    if len(segment) >= 4:
                        canvas.create_line(*segment, fill=color, width=2, joinstyle="round")
                    segment = []
                if value is not None:
                    segment.extend((x(timestamp), to_y(value)))
                last_time = timestamp
            if len(segment) >= 4:
                canvas.create_line(*segment, fill=color, width=2, joinstyle="round")
            if segment and now - last_time <= gap_s:
                cx, cy = segment[-2:]
                canvas.create_oval(cx-2.5, cy-2.5, cx+2.5, cy+2.5, fill=color, outline=CARD)

        # Display only: false beats dropped and lightly smoothed; the CSV keeps every raw beat.
        beats = smooth_beats([(t, v) for t, v in self.beats if now - window_s <= t <= now])
        if len(beats) >= 3:
            values = [v for _, v in beats]
            low, high = min(values), max(values)
            mid, span = (low + high) / 2, max(10, high - low)

            def heart_y(bpm):
                return (heart_top + heart_bottom) / 2 - (bpm - mid) / span * (heart_bottom - heart_top - 4)

            trace(beats, heart_y, ROSE, 3)
            for value in (mid + span / 2, mid, mid - span / 2):
                canvas.create_text(left-6, heart_y(value), text=f"{value:.0f}", fill=MUTED,
                                   font=(FONT, 9), anchor="e")
        else:
            canvas.create_text((left + right)/2, (heart_top + heart_bottom)/2, text="Waiting for heartbeats",
                               fill=MUTED, font=(FONT, 10))

        belt = moving_average([(t, v) for t, v in self.belt if now - window_s <= t <= now])
        levels = [v for _, v in belt if v is not None]
        if len(levels) >= 2:
            low, high = min(levels), max(levels)
            mid, span = (low + high) / 2, max(20, high - low)

            def belt_y(value):
                return (belt_top + belt_bottom) / 2 - (value - mid) / span * (belt_bottom - belt_top - 4)

            trace(belt, belt_y, MINT, 1)
        else:
            canvas.create_text((left + right)/2, (belt_top + belt_bottom)/2, text="Waiting for belt samples",
                               fill=MUTED, font=(FONT, 10))

    def tick(self):
        if self.closed:
            return
        try:
            self._update()
        finally:
            # Reschedule even after an error, or one bad event freezes the window for good.
            # The error itself still reaches Tk's error report.
            self.after_id = self.root.after(40, self.tick)

    def _update(self):
        now = time.monotonic()
        for event in self.source.poll(now):
            if event.message:
                self._source_notice(event.message)
            # One skipped line must not blank the pulse; IBIs are measured on the device.
            if event.reset:
                self.tracker.clear()
            if event.fatal:
                self.source_failed = True
                self.mode.config(text="●  USB disconnected", fg=AMBER)
                self.stop_recording()
                self.last_received = None
                self.last_sample = None
            if event.sample and not self.source_failed:
                # Do not show a burst of old samples as current pulse feedback.
                if now - event.received_at > 1:
                    # Still record it: the CSV must not have silent gaps when the window stalls.
                    self._record(event.sample, self.clock.to_host(event.sample.t_ms, event.received_at),
                                 event.received_at)
                    self.tracker.clear()
                    self.breath_tracker.clear()
                    continue
                if (self.last_sample is not None and event.sample.t_ms < self.last_sample.t_ms
                        and self.last_sample.t_ms - event.sample.t_ms < 0x80000000):
                    self.tracker.clear()
                    self.breath_tracker.clear()
                    self.belt.clear()
                    self.guided.clear()
                    self.beats.clear()
                self.last_sample = event.sample
                self.last_received = event.received_at
                # Algorithms run on device time (even 40 ms steps), not bursty USB receipt time.
                acquired = self.clock.to_host(event.sample.t_ms, event.received_at)
                self.tracker.update(event.sample, acquired)
                self.breath_tracker.update(event.sample.resp_raw, acquired)
                self.belt.append((acquired, event.sample.resp_raw))
                raw = event.sample.resp_raw
                if self.session.running and raw is not None and 100 <= raw <= 4000:
                    # Learn which way this board reads on the inhale by matching it to the guide.
                    phase, into, _ = self.session.phase(self.session.elapsed(acquired))
                    if phase.paced:  # a rest with normal breathing gives no guide to match
                        self.guided.append((raw, phase.expansion(into)))
                        self.inhale_sign = inhale_sign(self.guided) or self.inhale_sign
                if event.sample.beat:
                    bpm_now = 60000 / event.sample.ibi_ms
                    self.beats.append((acquired, bpm_now))
                    if self.session.running:
                        self.session_beats.append((self.session.elapsed(acquired), bpm_now))
                if self.session.running:
                    self.session_samples += 1
                    self.belt_rate_mean.add(self.breath_tracker.rate(acquired))
                    self.pulse_mean.add(self.tracker.bpm(acquired))
                self._record(event.sample, acquired, event.received_at)
        stale = self._stale(now)
        if stale:
            self.tracker.clear()
            self.breath_tracker.clear()
        bpm = self.tracker.bpm(now)
        self.pulse_label.config(text=f"{bpm:.0f}" if bpm is not None else "—", fg=INK if bpm is not None else FAINT)
        interval = self.tracker.intervals[-1] if self.tracker.intervals else None
        self.interval_label.config(text=f"Last pulse interval: {interval} ms" if interval else "Last pulse interval: —")
        status_color = MUTED
        if self.source_failed:
            status = "Disconnected · reconnect USB"
            status_color = AMBER
        elif stale:
            status = "Waiting for sensor…"
            if now - self.source_started > 5:
                status, status_color = "No fresh data · check USB / firmware", AMBER
        elif not self.last_sample.finger:
            status = "Rest a finger lightly on the sensor"
            status_color = AMBER
        elif bpm is None:
            status = "Acquiring demo pulse…" if isinstance(self.source, DemoSource) else "Collecting pulses · hold still"
        else:
            if isinstance(self.source, DemoSource):
                status = "Simulated signal"
            else:
                status, status_color = "Finger detected · hold still", MINT
        for label in (self.contact_label, self.trend_contact):
            label.config(text=status, fg=status_color)
        heart_icon = "heart_idle"
        if bpm is not None:
            heart_icon = "heart_beat" if 0 <= now - self.tracker.last_beat < .16 else "heart"
        self.heart.configure(image=self.hearts[heart_icon])
        breathing_rate = self.breath_tracker.rate(now)
        self.breath_label.config(text=f"{breathing_rate:.1f}" if breathing_rate is not None else "—",
                                 fg=MINT if breathing_rate is not None else FAINT)
        self.breath_status.config(text=self.breath_tracker.status)
        oxygen = self.last_sample.spo2 if self.last_sample is not None and not stale else None
        self.oxygen_label.config(text=f"{oxygen} %" if oxygen is not None else "— %")
        plan = self.session.plan
        # Only show the swing while the pulse itself is valid, never a stale number.
        # It is the range over one guide cycle, so the round-based hold methods have none
        # (their Overview shows the hold time instead, see _draw_pacer).
        swing = hr_swing(self.session_beats, plan.cycle_s) if bpm is not None and plan.repeats else None
        self._set_hero(self.swing_label, f"{swing:.1f}" if swing is not None else "")
        # A live source that sends nothing: say so, and offer the port picker next to the empty readings.
        no_data = not isinstance(self.source, DemoSource) and (
            self.source_failed or stale and now - self.source_started > 5)
        self.swing_status.config(
            text="No sensor data · pacer only" if no_data else
            "Median range across up to 5 guided breaths" if swing is not None else
            "Start the guide to measure" if not self.session_beats else "Follow the guide for 2 full breaths",
            fg=AMBER if no_data else MUTED)
        if no_data and not self.setup_shortcut.winfo_manager():
            self.setup_shortcut.pack(side="bottom", pady=(0, 8), before=self.hero_area)
        elif not no_data and self.setup_shortcut.winfo_manager():
            self.setup_shortcut.pack_forget()
        if plan.repeats:
            target = plan.breaths_per_minute
            near = breathing_rate is not None and abs(breathing_rate - target) <= PACE_MATCH_BPM
            self.pace_label.config(
                text=f"You {'—' if breathing_rate is None else f'{breathing_rate:.1f}'} · target {target:.1f} breaths/min",
                fg=MUTED if breathing_rate is None else MINT if near else AMBER)
        if self.session.running and self.session.complete(now):
            self._pause_guide(now)
            self.start_button.config(text="Start again", image=self.icons["play"])
            self.reset_button.config(text="Reset", image=self.icons["reset"])
            self._timing_mode()
            self.stop_recording()
            self._show_summary(now)
        if not self.session.running and self.session.accumulated == 0:
            self._follow_inputs()
        self._draw_pacer(now)
        self._draw_example(now)
        if self.view == "Trends":
            self._draw_chart(now)

    def close(self):
        self.closed = True
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.stop_recording()
        self.source.close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="Connect directly to an ESP32 port (e.g. COM3)")
    parser.add_argument("--list-ports", action="store_true", help="List USB serial ports and exit")
    args = parser.parse_args()
    if args.list_ports:
        print("\n".join(list_ports()) or "No serial ports found. Check pyserial, the USB cable and driver.")
        return
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        parser.exit(1, f"Cannot open a desktop window: {exc}\nRun on a desktop with Python's Tk support installed.\n")
    Trainer(root, args.port)
    root.mainloop()


if __name__ == "__main__":
    main()
