r"""Turn one session CSV into the README figures (SVG) and a table of measured numbers.

Uses the app's own calculations from app/core.py, so the figures show exactly what
the trainer computes. Standard library only: the SVG is written by hand.

    .\.venv\Scripts\python.exe tools\plot_session.py data\sample_live_session.csv
"""
import argparse
import csv
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from core import breath_swings, clean_beats, inhale_sign, moving_average  # noqa: E402

# Colours match the app window (app/appearance.py) so figures and screenshots read as one.
CARD, INK, MUTED, FAINT, GRID, BAND = "#ffffff", "#213746", "#536774", "#8a9aa3", "#d6e1e6", "#d9ecec"
HEART, BELT, AMBER, EDGE = "#a8435a", "#087f83", "#c2571a", "#d6e1e6"
FONT = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"
WIDTH, LEFT, RIGHT = 900, 64, 24  # px
WARMUP_S = 65  # the belt rate is blank, then settling, for about the first minute (see README)
HR_GAP_S = 2.0  # break the heart-rate line where kept beats are further apart (a rejected beat)
TAG = "Measured · one session · 2026-12-09"


def load(path):
    """Rows, guide period (s) and (time_s, bpm) beats from one session CSV written by the app."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or not rows[0]["inhale_s"]:
        sys.exit(f"{path}: needs a paced session with inhale_s and exhale_s set")
    period_s = float(rows[0]["inhale_s"]) + float(rows[0]["exhale_s"])
    beats = [(float(r["session_s"]), 60000 / float(r["ibi_ms"])) for r in rows if r["beat"] == "1" and r["ibi_ms"]]
    return rows, period_s, beats


def inhale_bands(rows):
    """(start_s, end_s) of each guided inhale, read from the phase column."""
    bands, start = [], None
    for r in rows:
        t, inhaling = float(r["session_s"]), r["phase"] == "inhale"
        if inhaling and start is None:
            start = t
        elif not inhaling and start is not None:
            bands.append((start, t))
            start = None
    return bands


def belt_trace(rows, period_s):
    """Belt reading smoothed over 0.4 s and flipped if needed so the inhale points up."""
    inhale_s = float(rows[0]["inhale_s"])
    exhale_s = period_s - inhale_s
    pairs = []
    for r in rows:
        pos = float(r["session_s"]) % period_s  # the guide starts each cycle with the inhale
        guide = pos / inhale_s if pos < inhale_s else 1 - (pos - inhale_s) / exhale_s
        if r["resp_raw"]:  # blank when the belt sample was missing
            pairs.append((float(r["resp_raw"]), guide))
    sign = inhale_sign(pairs) or 1
    return moving_average([(float(r["session_s"]), sign * float(r["resp_raw"]) if r["resp_raw"] else None)
                           for r in rows], 0.4)


def ticks(lo, hi, n=4):
    step = 10 ** math.floor(math.log10((hi - lo) / n))
    step *= next(m for m in (1, 2, 5, 10) if (hi - lo) / (step * m) <= n)
    first = math.ceil(lo / step) * step
    return [first + i * step for i in range(int((hi - first) / step) + 1)]


class Panel:
    """One chart with one y axis, drawn at a vertical offset inside the figure."""

    def __init__(self, top, height, x_range, y_range, title, unit):
        self.top, self.height, self.x_range, self.y_range = top, height, x_range, y_range
        self.title, self.unit, self.parts = title, unit, []

    def x(self, t):
        lo, hi = self.x_range
        return LEFT + (t - lo) / (hi - lo) * (WIDTH - LEFT - RIGHT)

    def y(self, v):
        lo, hi = self.y_range
        return self.top + self.height - (v - lo) / (hi - lo) * self.height

    def bands(self, spans):
        for a, b in spans:
            a, b = max(a, self.x_range[0]), min(b, self.x_range[1])
            if b > a:
                self.parts.append(f"<rect x='{self.x(a):.1f}' y='{self.top}' width='{self.x(b) - self.x(a):.1f}' "
                                  f"height='{self.height}' fill='{BAND}'/>")

    def line(self, points, colour, width=2, dash=""):
        """points: (t, value); None values break the line."""
        runs, run = [], []
        for t, v in points:
            if v is None or not self.x_range[0] <= t <= self.x_range[1]:
                runs, run = runs + [run] if run else runs, []
            else:
                run.append(f"{self.x(t):.1f},{self.y(v):.1f}")
        for r in runs + [run]:
            if len(r) > 1:
                self.parts.append(f"<polyline points='{' '.join(r)}' fill='none' stroke='{colour}' "
                                  f"stroke-width='{width}' stroke-linejoin='round' {dash}/>")

    def dots(self, points, colour, r=3):
        for t, v in points:
            if self.x_range[0] <= t <= self.x_range[1]:
                self.parts.append(f"<circle cx='{self.x(t):.1f}' cy='{self.y(v):.1f}' r='{r}' fill='{colour}' "
                                  f"stroke='{CARD}' stroke-width='1.5'/>")

    def bars(self, items, colour, width):
        for t, v in items:
            self.parts.append(f"<rect x='{self.x(t) - width / 2:.1f}' y='{self.y(v):.1f}' width='{width}' "
                              f"height='{self.y(self.y_range[0]) - self.y(v):.1f}' rx='2' fill='{colour}'/>")

    def label(self, t, v, text, colour=MUTED, anchor="start"):
        self.parts.append(f"<text x='{self.x(t):.1f}' y='{self.y(v):.1f}' fill='{colour}' font-size='12' "
                          f"text-anchor='{anchor}' {FONT}>{text}</text>")

    def svg(self, y_ticks, show_x_axis, x_title):
        out = [f"<text x='{LEFT}' y='{self.top - 12}' fill='{INK}' font-size='14' font-weight='600' {FONT}>"
               f"{self.title}<tspan fill='{MUTED}' font-weight='400'>  {self.unit}</tspan></text>"]
        for v in y_ticks:
            out.append(f"<line x1='{LEFT}' x2='{WIDTH - RIGHT}' y1='{self.y(v):.1f}' y2='{self.y(v):.1f}' "
                       f"stroke='{GRID}'/>")
            out.append(f"<text x='{LEFT - 8}' y='{self.y(v) + 4:.1f}' fill='{MUTED}' font-size='12' "
                       f"text-anchor='end' {FONT}>{v:g}</text>")
        out += self.parts
        if show_x_axis:
            base = self.top + self.height
            for t in ticks(*self.x_range, n=6):
                out.append(f"<text x='{self.x(t):.1f}' y='{base + 18}' fill='{MUTED}' font-size='12' "
                           f"text-anchor='middle' {FONT}>{t:g}</text>")
            out.append(f"<text x='{WIDTH - RIGHT}' y='{base + 38}' fill='{MUTED}' font-size='12' "
                       f"text-anchor='end' {FONT}>{x_title}</text>")
        return out


def figure(panels, height, title, tag_text=TAG):
    tag = f"<text x='{WIDTH - RIGHT}' y='34' fill='{AMBER}' font-size='12' text-anchor='end' {FONT}>{tag_text}</text>"
    body = "\n".join(panels + [tag])
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {WIDTH} {height}' width='{WIDTH}' "
            f"height='{height}' role='img'><title>{title}</title>"
            f"<rect width='{WIDTH}' height='{height}' rx='12' fill='{CARD}'/>\n{body}\n</svg>\n")


def window_figure(rows, period_s, beats, start_s, length_s=60):
    """Heart rate and belly movement over the same 60 s, guided inhales shaded."""
    span = (start_s, start_s + length_s)
    kept = [(t, b) for t, b in clean_beats(beats) if span[0] <= t <= span[1]]
    hr_lo, hr_hi = math.floor(min(b for _, b in kept) / 5) * 5 - 5, math.ceil(max(b for _, b in kept) / 5) * 5 + 5
    hr = Panel(50, 170, span, (hr_lo, hr_hi), "Heart rate, beat by beat",
               "bpm · dots = beats kept by the filter, gaps = rejected beats")
    hr.bands(inhale_bands(rows))
    joined = []
    for a, b in zip(kept, kept[1:] + [None]):
        joined.append(a)
        if b and b[0] - a[0] > HR_GAP_S:
            joined.append((a[0], None))
    hr.line(joined, HEART)
    hr.dots(kept, HEART)
    belt = [(t, v) for t, v in belt_trace(rows, period_s) if span[0] <= t <= span[1]]
    lo, hi = min(v for _, v in belt if v is not None), max(v for _, v in belt if v is not None)
    belly = Panel(290, 130, span, (0, 1), "Belly movement", "relative, up = breathing in")
    belly.bands(inhale_bands(rows))
    belly.line([(t, None if v is None else (v - lo) / (hi - lo)) for t, v in belt], BELT)
    # Legend sits on the belly title row; the heart-rate title row is full.
    legend = (f"<rect x='{WIDTH - RIGHT - 104}' y='268' width='12' height='12' fill='{BAND}' stroke='{FAINT}'/>"
              f"<text x='{WIDTH - RIGHT - 86}' y='278' fill='{MUTED}' font-size='12' {FONT}>guided inhale</text>")
    parts = hr.svg(ticks(hr_lo, hr_hi), False, "") + belly.svg([], True, "Session time (s)") + [legend]
    return figure(parts, 480, "Heart rate and belly movement over 60 s of a real session")


def overview_figure(rows, period_s, beats):
    """Measured breathing rate against the target, and heart-rate swing per guided breath."""
    end_s = float(rows[-1]["session_s"])
    target = 60 / period_s
    # Readings above the 12/min axis are dropped (gaps), not clamped to the top edge.
    rates = [(float(r["session_s"]), float(r["breathing_rate_bpm"])
              if r["breathing_rate_bpm"] and float(r["breathing_rate_bpm"]) <= 12 else None) for r in rows]
    rate = Panel(50, 150, (0, end_s), (0, 12), "Breathing rate measured by the belt", "breaths/min")
    rate.parts.append(f"<rect x='{rate.x(0):.1f}' y='50' width='{rate.x(WARMUP_S) - rate.x(0):.1f}' height='150' "
                      f"fill='{EDGE}'/>")
    rate.label(4, 10.6, "warm-up (not scored)", MUTED)
    rate.line([(0, target), (end_s, target)], MUTED, 1.5, "stroke-dasharray='6 5'")
    rate.line(rates, BELT)
    rate.label(end_s, target + 0.9, f"target {target:.2f}", MUTED, "end")
    swings = breath_swings(beats, period_s)
    cycles = sorted({int(t // period_s) for t, _ in clean_beats(beats)})
    full = [k for k in cycles[:-1] if sum(int(t // period_s) == k for t, _ in clean_beats(beats)) >= 3]
    top = math.ceil(max(swings) / 10) * 10
    swing = Panel(270, 150, (0, end_s), (0, top), "Heart-rate swing per guided breath", "bpm, max − min · gaps = breaths with under 3 kept beats")
    swing.bars([((k + 0.5) * period_s, s) for k, s in zip(full, swings)], HEART, 14)
    med = statistics.median(swings)
    swing.line([(0, med), (end_s, med)], MUTED, 1.5, "stroke-dasharray='6 5'")
    swing.label(end_s, med + top * 0.04, f"median {med:.0f}", MUTED, "end")
    parts = rate.svg([0, 6, 12], False, "") + swing.svg(ticks(0, top), True, "Session time (s)")
    return figure(parts, 480, "Breathing rate and heart-rate swing over a whole real session")


def stats(rows, period_s, beats):
    kept = clean_beats(beats)
    swings = breath_swings(beats, period_s)
    settled = [float(r["breathing_rate_bpm"]) for r in rows
               if r["breathing_rate_bpm"] and float(r["session_s"]) >= WARMUP_S]
    q1, _, q3 = statistics.quantiles(swings, n=4)
    target = 60 / period_s
    dur_s = float(rows[-1]["session_s"]) - float(rows[0]["session_s"])
    return {
        "Recording": f"{dur_s:.0f} s at {len(rows) / dur_s:.1f} samples/s, guide {target:.2g} breaths/min",
        "Finger on sensor": f"{sum(r['finger'] == '1' for r in rows) / len(rows):.1%} of samples",
        f"Belt rate after {WARMUP_S} s": f"median {statistics.median(settled):.1f}/min, range {min(settled):.1f}–"
                                        f"{max(settled):.1f}, mean error {statistics.mean(abs(v - target) for v in settled):.2f}/min",
        "Beats detected / kept by the filter": f"{len(beats)} / {len(kept)} ({1 - len(kept) / len(beats):.0%} rejected)",
        "Median pulse": f"{statistics.median(b for _, b in kept):.1f} bpm",
        "Heart-rate swing per breath": f"median {statistics.median(swings):.0f} bpm (middle half {q1:.0f}–{q3:.0f}), "
                                       f"{len(swings)} breaths",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "figures")
    parser.add_argument("--window-start", type=float, default=120.0, help="start of the 60 s close-up (s)")
    args = parser.parse_args()
    rows, period_s, beats = load(args.csv)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "session_window.svg").write_text(window_figure(rows, period_s, beats, args.window_start), "utf-8")
    (args.out / "session_overview.svg").write_text(overview_figure(rows, period_s, beats), "utf-8")
    print("| Measure | Value |\n| --- | --- |")
    for k, v in stats(rows, period_s, beats).items():
        print(f"| {k} | {v} |")


if __name__ == "__main__":
    main()
