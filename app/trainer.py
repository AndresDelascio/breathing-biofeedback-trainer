"""Run with `python app/trainer.py`; demo works without third-party packages."""

import argparse
from collections import deque
import csv
from datetime import datetime, timezone
from math import ceil
from pathlib import Path
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from appearance import (AMBER, BG, CARD, EDGE, FAINT, FONT, GUIDE, INK, MINT, MONO, MUTED, PHASE_BAND,
                        ROSE, Appearance, BreathRing, enable_dark_caption)
from core import BreathTracker, DeviceClock, PulseTracker, Session, Settings, hr_swing
from sources import DemoSource, SerialSource, list_ports

ROOT = Path(__file__).resolve().parents[1]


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
        self.session = Session(Settings())
        self.guide_runs = deque()  # Completed stretches of uninterrupted guiding shown in Trends.
        self.belt = deque(maxlen=1600)  # (time_s, resp_raw), ~64 s at 25 Hz
        self.beats = deque(maxlen=200)  # (time_s, heart rate bpm), one per beat
        self.session_beats = []         # (session_s, bpm) while guiding, for the swing
        self.last_sample = None
        self.last_received = None
        self.source_started = time.monotonic()
        self.source_failed = False
        self.record_file = None
        self.record_writer = None
        self.record_path = None
        self.last_flush = 0.0
        self.closed = False
        self.after_id = None
        self.sensor_window = None
        self.port_box = None
        self.port = tk.StringVar(master=root)
        self.notice_text = tk.StringVar(master=root)
        self._build()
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
        badge = ttk.Frame(header, style="Source.TFrame", padding=(11, 4))
        badge.pack(side="right", padx=(0, 10))
        self.mode = tk.Label(badge, text="●  Demo · simulated", fg=AMBER, bg="#20241e",
                             font=(FONT, 10), borderwidth=0, padx=0, pady=0)
        self.mode.pack()

        content = tk.Frame(shell, bg=BG)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=56, uniform="main")
        content.columnconfigure(1, weight=44, uniform="main")
        content.rowconfigure(0, weight=1)
        guide = self.panel(content, "Guide.TFrame", GUIDE, (22, 17),
                           row=0, column=0, padx=(0, 12))
        self._build_guide(guide)
        feedback = self.panel(content, "Card.TFrame", CARD, (19, 17), row=0, column=1)
        self._build_feedback(feedback)
        controls = self.panel(shell, "Card.TFrame", CARD, (18, 12), row=2, column=0, pady=(12, 0))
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

        footer = tk.Frame(guide, bg=GUIDE)
        footer.pack(side="bottom", fill="x")
        self.progress = ttk.Progressbar(footer, maximum=100, style="Session.Horizontal.TProgressbar")
        self.progress.pack(fill="x", pady=(2, 12))
        actions = tk.Frame(footer, bg=GUIDE)
        actions.pack(fill="x")
        self.start_button = ttk.Button(actions, text="Start breathing", command=self.toggle_session,
                                       image=self.icons["play"], compound="left", style="Primary.TButton")
        self.start_button.pack(side="left")
        ttk.Button(actions, text="Reset", command=self.reset_session, image=self.icons["reset"],
                   compound="left", style="Guide.TButton").pack(side="left", padx=(7, 0))
        clock = tk.Frame(actions, bg=GUIDE)
        clock.pack(side="right")
        self.elapsed_label = self.label(clock, "", 16, INK, family=MONO)
        self.elapsed_label.pack(anchor="e")
        self.label(clock, "remaining", 9, MUTED).pack(anchor="e")

        self.pacer = tk.Canvas(guide, bg=GUIDE, highlightthickness=0, height=230, width=250)
        self.pacer.pack(fill="both", expand=True, pady=(3, 4))
        self.ring = BreathRing(self.pacer)

    def _build_feedback(self, feedback):
        header = tk.Frame(feedback, bg=CARD)
        header.pack(fill="x", pady=(0, 9))
        self.label(header, "Biofeedback", 17, weight="bold").pack(side="left")
        views = ttk.Frame(header, style="Tabs.TFrame", padding=2)
        views.pack(side="right")
        self.overview_button = ttk.Button(views, text="Overview", width=0, style="Tab.TButton",
                                          command=lambda: self.show_trends(False))
        self.overview_button.pack(side="left")
        self.trends_button = ttk.Button(views, text="Trends", width=0, style="Tab.TButton",
                                        command=lambda: self.show_trends(True))
        self.trends_button.pack(side="left")

        self.overview = tk.Frame(feedback, bg=CARD)
        self.trends = tk.Frame(feedback, bg=CARD)
        metrics = tk.Frame(self.overview, bg=CARD)
        metrics.pack(side="bottom", fill="x")
        self.breath_label, self.breath_status = self._metric_row(metrics, "Belt breathing rate", "breaths/min", MINT)
        self.swing_label, self.swing_status = self._metric_row(metrics, "Heart-rate swing", "bpm", ROSE)
        area = tk.Frame(self.overview, bg=CARD)
        area.pack(fill="both", expand=True)
        reading = tk.Frame(area, bg=CARD)
        reading.place(relx=.5, rely=.5, anchor="center")
        self.label(reading, "Heart rate", 14, INK, weight="bold").pack()
        pulse = tk.Frame(reading, bg=CARD)
        pulse.pack()
        self.heart = self.label(pulse, image=self.icons["heart_idle"])
        self.heart.pack(side="left", padx=(0, 12))
        self.pulse_label = self.label(pulse, "—", 68, FAINT)
        self.pulse_label.pack(side="left")
        self.label(pulse, "bpm", 14, ROSE).pack(side="left", anchor="s", pady=(0, 21), padx=(5, 0))
        self.contact_label = self.label(reading, "Waiting for pulse", 10, MUTED, wraplength=260,
                                        justify="center")
        self.contact_label.pack(pady=(1, 0))
        self._build_trends()
        self.show_trends(False)

    def _metric_row(self, parent, title, unit, color):
        tk.Frame(parent, bg=EDGE, height=1).pack(fill="x")
        line = tk.Frame(parent, bg=CARD)
        line.pack(fill="x", pady=(5, 0))
        self.label(line, title, 11, INK, weight="bold").pack(side="left")
        # The number is large and its unit small, like the pulse reading.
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
        fields = tk.Frame(controls, bg=CARD)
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
        action = tk.Frame(controls, bg=CARD)
        action.pack(side="left", padx=(6, 10))
        self.timing_button = ttk.Button(action, text="Edit timing", width=0, style="Utility.TButton",
                                        command=self._toggle_timing_editor)
        self.timing_button.grid(row=0, column=0, sticky="w")
        # Shown in place of the button while a session holds the timing fixed.
        self.timing_hint = self.label(action, "Reset to change", 10, MUTED)
        self.timing_hint.grid(row=0, column=0, sticky="w")
        self._timing_mode()
        recording = tk.Frame(controls, bg=CARD)
        recording.pack(side="right", fill="both", expand=True)
        self.record_button = ttk.Button(recording, text="Record CSV…", command=self.toggle_recording,
                                        image=self.icons["record"], compound="left", style="Utility.TButton")
        self.record_button.pack(anchor="e")
        self.record_label = self.label(recording, "Local recording off", 9, MUTED, justify="right")
        self.record_label.pack(anchor="e", pady=(3, 0))
        recording.bind("<Configure>", lambda event: self.record_label.configure(wraplength=max(1, event.width)))

    def _timing_mode(self, *, editing=False, locked=False):
        self.editing_timing = editing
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
        window.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - window.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - window.winfo_reqheight()) // 2
        # Clamp to the main window, not to 0: a monitor left of or above the primary has negative x/y.
        x, y = max(self.root.winfo_rootx(), x), max(self.root.winfo_rooty(), y)
        window.geometry(f"+{x}+{y}")
        window.deiconify()
        self.port_box.focus_set()

    def close_sensor_setup(self):
        if self.sensor_window is not None:
            self.sensor_window.destroy()
            self.sensor_window = None
            self.port_box = None
            self.setup_button.focus_set()

    def _source_notice(self, message):
        self.notice_text.set(message)
        if message:
            self.note.grid()
        else:
            self.note.grid_remove()

    def show_trends(self, visible):
        self.trends_visible = visible
        visible_view, hidden_view = (self.trends, self.overview) if visible else (self.overview, self.trends)
        hidden_view.pack_forget()
        visible_view.pack(fill="both", expand=True)
        self.trends_button.state(["selected" if visible else "!selected"])
        self.overview_button.state(["!selected" if visible else "selected"])

    def refresh_ports(self):
        ports = list_ports()
        if self.port_box is not None:
            self.port_box["values"] = ports
        if ports and not self.port.get():
            self.port.set(ports[0])

    def switch_source(self, source):
        self.stop_recording()
        self.source.close()
        self.source = source
        self.tracker.clear()
        self.breath_tracker.clear()
        self.clock.clear()
        self.belt.clear()
        self.beats.clear()
        self.session_beats.clear()
        self.last_sample = None
        self.last_received = None
        self.source_started = time.monotonic()
        self.source_failed = False
        demo = isinstance(source, DemoSource)
        self.mode.config(text="●  Demo · simulated" if demo else "●  Live USB sensor", fg=AMBER if demo else MINT)
        self._source_notice("")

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
        else:
            if self.session.accumulated == 0 or self.session.complete(now):
                try:
                    self.session = Session(self._settings())
                except ValueError as exc:
                    messagebox.showerror("Check the timing", str(exc))
                    return
                self.session_beats.clear()
                self.guide_runs.clear()
            self.session.start(now)
            self.start_button.config(text="Pause breathing", image=self.icons["pause"])
            self._timing_mode(locked=True)
            self.rate_label.config(text=f"Target  ·  {self.session.settings.breaths_per_minute:.1f} breaths/min")

    def _pause_guide(self, now):
        start = self.session.started_at
        offset = self.session.accumulated
        end = min(now, start + self.session.settings.minutes * 60 - offset)
        while self.guide_runs and self.guide_runs[0][1] < now - 60:
            self.guide_runs.popleft()
        self.guide_runs.append((start, end, offset))
        self.session.pause(now)

    def reset_session(self):
        self.session = Session(self.session.settings)
        self.session_beats.clear()
        self.guide_runs.clear()
        self.start_button.config(text="Start breathing", image=self.icons["play"])
        self._timing_mode()

    def toggle_recording(self):
        if self.record_file:
            self.stop_recording()
            return
        directory = ROOT / "sessions"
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
            self.record_file = open(filename, "w", newline="", encoding="utf-8")
            self.record_writer = csv.writer(self.record_file)
            self.record_writer.writerow([
                "utc_received", "source", "device_ms", "session_s", "session_state", "phase",
                "inhale_s", "exhale_s", "session_minutes", "ir", "red", "finger", "beat", "ibi_ms", "pulse_bpm",
                "spo2_pct_experimental", "resp_raw", "breathing_rate_bpm"])
        except OSError as exc:
            self.stop_recording()
            messagebox.showerror("Cannot record", str(exc))
            return
        self.record_path = filename
        self.last_flush = time.monotonic()
        self.record_button.config(text="Stop recording", image=self.icons["stop"])
        self.record_label.config(text=f"Recording {prefix.upper()} → {Path(filename).name}", fg=AMBER)

    def stop_recording(self):
        if self.record_file:
            try:
                self.record_file.close()
                self.record_label.config(text=f"Saved {self.record_path}", fg=MUTED)
            except OSError as exc:
                self.record_label.config(text=f"Recording could not be fully saved: {exc}", fg=AMBER)
        self.record_file = None
        self.record_writer = None
        self.record_button.config(text="Record CSV…", image=self.icons["record"])

    def _record(self, sample, acquired_at, received_at):
        if not self.record_writer:
            return
        elapsed = self.session.elapsed(acquired_at)
        state = ("complete" if self.session.complete(acquired_at) else
                 "running" if self.session.running else "paused" if elapsed else "idle")
        phase = self.session.settings.phase(elapsed)[0].lower() if state == "running" else ""
        bpm = self.tracker.bpm(acquired_at)
        breathing_rate = self.breath_tracker.rate(acquired_at)
        settings = self.session.settings
        try:
            # UTC describes host receipt, not the acquisition time of buffered USB data.
            received_utc = datetime.fromtimestamp(
                time.time() - max(0, time.monotonic() - received_at), timezone.utc).isoformat()
            self.record_writer.writerow([
                received_utc, "demo" if isinstance(self.source, DemoSource) else "live",
                sample.t_ms, f"{elapsed:.3f}", state, phase, settings.inhale, settings.exhale,
                settings.minutes, sample.ir, sample.red, int(sample.finger), int(sample.beat),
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
        settings = self.session.settings
        elapsed = self.session.elapsed(now)
        phase, expansion, remaining = settings.phase(elapsed)
        seconds = ceil(remaining)
        detail = f"{seconds} second" if seconds == 1 else f"{seconds} seconds"
        if self.session.running:
            cue = phase
        elif self.session.complete(now):
            cue, detail = "Complete", f"{settings.minutes:g} min session"
        elif elapsed:
            cue, detail = "Paused", f"{phase} · {seconds} s left"
        else:
            cue, detail = "Ready", f"{settings.minutes:g} min session"
        self.ring.draw(expansion, cue, detail, MINT if self.session.running else MUTED)
        duration = settings.minutes * 60
        left = max(0, ceil(duration - elapsed))
        self.elapsed_label.config(text=f"{left // 60:02d}:{left % 60:02d}")
        self.progress["value"] = elapsed / duration * 100

    def _inhale_bands(self, now, window_s):
        """Clip each guided inhale to the times the guide actually ran."""
        runs = list(self.guide_runs)
        if self.session.running:
            runs.append((self.session.started_at, now, self.session.accumulated))
        inhale = self.session.settings.inhale
        period = inhale + self.session.settings.exhale
        for start, end, offset in runs:
            left = max(start, now - window_s)
            if left >= end:
                continue
            origin = start - offset
            cycle = origin + ((left - origin) // period) * period
            while cycle < end:
                begin, finish = max(left, cycle), min(end, cycle + inhale)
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

        beats = [(t, v) for t, v in self.beats if now - window_s <= t <= now]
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

        belt = [(t, v) for t, v in self.belt if now - window_s <= t <= now]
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
                    self.beats.clear()
                self.last_sample = event.sample
                self.last_received = event.received_at
                # Algorithms run on device time (even 40 ms steps), not bursty USB receipt time.
                acquired = self.clock.to_host(event.sample.t_ms, event.received_at)
                self.tracker.update(event.sample, acquired)
                self.breath_tracker.update(event.sample.resp_raw, acquired)
                self.belt.append((acquired, event.sample.resp_raw))
                if event.sample.beat:
                    bpm_now = 60000 / event.sample.ibi_ms
                    self.beats.append((acquired, bpm_now))
                    if self.session.running:
                        self.session_beats.append((self.session.elapsed(acquired), bpm_now))
                self._record(event.sample, acquired, event.received_at)
        stale = self.last_received is None or now - self.last_received > 1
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
        self.heart.configure(image=self.icons[heart_icon])
        breathing_rate = self.breath_tracker.rate(now)
        self.breath_label.config(text=f"{breathing_rate:.1f}" if breathing_rate is not None else "—",
                                 fg=MINT if breathing_rate is not None else FAINT)
        self.breath_status.config(text=self.breath_tracker.status)
        oxygen = self.last_sample.spo2 if self.last_sample is not None and not stale else None
        self.oxygen_label.config(text=f"{oxygen} %" if oxygen is not None else "— %")
        settings = self.session.settings
        # Only show the swing while the pulse itself is valid, never a stale number.
        swing = hr_swing(self.session_beats, settings.inhale + settings.exhale) if bpm is not None else None
        self.swing_label.config(text=f"{swing:.1f}" if swing is not None else "—", fg=ROSE if swing is not None else FAINT)
        self.swing_status.config(
            text="Median range across up to 5 guided breaths" if swing is not None else
            "Start the guide to measure" if not self.session_beats else "Follow the guide for 2 full breaths")
        if self.session.running and self.session.complete(now):
            self._pause_guide(now)
            self.start_button.config(text="Start again", image=self.icons["play"])
            self._timing_mode()
            self.stop_recording()
        if not self.session.running and self.session.accumulated == 0:
            try:
                self.session = Session(self._settings())
                self.rate_label.config(text=f"Target  ·  {self.session.settings.breaths_per_minute:.1f} breaths/min")
            except ValueError:
                self.rate_label.config(text="Check timing values")
        self._draw_pacer(now)
        if self.trends_visible:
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
