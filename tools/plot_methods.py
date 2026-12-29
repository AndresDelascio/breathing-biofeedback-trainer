r"""Figures and numbers for the README's calibration and other-methods sections.

Reuses the drawing code in plot_session.py and the app's own beat filter (app/core.py).

    .\.venv\Scripts\python.exe tools\plot_methods.py
"""
import argparse
import csv
import statistics
from pathlib import Path

from plot_session import (breath_swings, AMBER, BAND, BELT, EDGE, FAINT, GRID, HEART, HR_GAP_S, MUTED, RIGHT, WIDTH, FONT, ROOT,
                          Panel, belt_trace, clean_beats, figure, inhale_bands, moving_average, ticks)

DATA = ROOT / "data"
TOPUP = "#91d8d0"   # a stronger shade than BAND for the cyclic-sighing top-up sniff
WINDOW_S = (120, 180)  # the 60 s close-ups, s


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    beats = [(float(r["session_s"]), 60000 / float(r["ibi_ms"])) for r in rows if r["beat"] == "1" and r["ibi_ms"]]
    return rows, beats


def spans(rows, phases):
    """(start_s, end_s) of each run of rows whose phase is in phases."""
    out, start, t = [], None, 0.0
    for r in rows:
        t, inside = float(r["session_s"]), r["phase"] in phases
        if inside and start is None:
            start = t
        elif not inside and start is not None:
            out.append((start, t))
            start = None
    return out + ([(start, t)] if start is not None else [])


def hr_line(kept):
    """Kept beats as a line, broken where a rejected beat left a gap."""
    out = []
    for a, b in zip(kept, kept[1:] + [None]):
        out.append(a)
        if b and b[0] - a[0] > HR_GAP_S:
            out.append((a[0], None))
    return out


def rejected_share(beats):
    return 1 - len(clean_beats(beats)) / len(beats)


def fill(panel, spans_s, colour):
    """Shade time spans in any colour (Panel.bands only does the inhale colour)."""
    lo, hi = panel.x_range
    for a, b in spans_s:
        a, b = max(a, lo), min(b, hi)
        if b > a:
            panel.parts.append(f"<rect x='{panel.x(a):.1f}' y='{panel.top}' width='{panel.x(b) - panel.x(a):.1f}' "
                               f"height='{panel.height}' fill='{colour}'/>")


def legend(x, y, items):
    out = []
    for colour, text in items:
        out.append(f"<rect x='{x}' y='{y - 10}' width='12' height='12' fill='{colour}' stroke='{FAINT}'/>"
                   f"<text x='{x + 18}' y='{y}' fill='{MUTED}' font-size='12' {FONT}>{text}</text>")
        x += 30 + 7 * len(text)
    return out


def calibration_figure(sample, first):
    """Belt headroom in counts, then the old and new beat detectors over the same 60 s."""
    rows, _ = sample
    end_s = float(rows[-1]["session_s"])
    belt = Panel(50, 120, (0, end_s), (0, 4095), "Belt reading against the sensor's range",
                 "counts · 200 counts ≈ 1° of tilt")
    belt.line([(float(r["session_s"]), float(r["resp_raw"]) if r["resp_raw"] else None) for r in rows], BELT, 1)
    for v in (0, 4095):
        belt.line([(0, v), (end_s, v)], AMBER, 1.5, "stroke-dasharray='6 5'")
    belt.label(end_s, 4095 - 380, "sensor limit", AMBER, "end")
    parts = belt.svg([0, 2048, 4095], True, "Session time (s)")
    for (session_rows, beats), top, name in ((first, 250, "Old beat detector · 2026-12-04"),
                                              (sample, 395, "New beat detector · 2026-12-09")):
        kept = clean_beats(beats)
        kept_t = {t for t, _ in kept}
        hr = Panel(top, 110, WINDOW_S, (40, 200), name,
                   f"bpm · {rejected_share(beats):.0%} of the session's beats rejected")
        hr.bands(inhale_bands(session_rows))
        hr.line(hr_line([b for b in kept if WINDOW_S[0] <= b[0] <= WINDOW_S[1]]), HEART)
        hr.dots([b for b in beats if b[0] not in kept_t], AMBER, 3.5)
        hr.dots(kept, HEART)
        parts += hr.svg([40, 120, 200], top == 395, "Session time (s)")
    parts += legend(WIDTH - RIGHT - 330, 236, [(HEART, "kept beat"), (AMBER, "rejected beat"), (BAND, "guided inhale")])
    return figure(parts, 560, "Belt headroom and the beat detector before and after the rewrite",
                  "Measured · two sessions · 2026-12-04 and 2026-12-09")


def cyclic_figure(rows, beats):
    """60 s of cyclic sighing: heart rate and belly with the inhale, top-up and exhale shaded."""
    kept = [b for b in clean_beats(beats) if WINDOW_S[0] <= b[0] <= WINDOW_S[1]]
    lo, hi = min(b for _, b in kept) // 5 * 5 - 5, max(b for _, b in kept) // 5 * 5 + 10

    def shade(panel):
        fill(panel, spans(rows, {"inhale"}), BAND)
        fill(panel, spans(rows, {"top-up"}), TOPUP)

    hr = Panel(50, 170, WINDOW_S, (lo, hi), "Heart rate, beat by beat", "bpm · gaps = rejected beats")
    shade(hr)
    hr.line(hr_line(kept), HEART)
    hr.dots(kept, HEART)
    period_s = float(rows[0]["inhale_s"]) + float(rows[0]["exhale_s"])
    trace = [(t, v) for t, v in belt_trace(rows, period_s) if WINDOW_S[0] <= t <= WINDOW_S[1]]
    vals = [v for _, v in trace if v is not None]
    belly = Panel(290, 130, WINDOW_S, (0, 1), "Belly movement", "relative, up = breathing in")
    shade(belly)
    belly.line([(t, None if v is None else (v - min(vals)) / (max(vals) - min(vals))) for t, v in trace], BELT)
    parts = (hr.svg(ticks(lo, hi), False, "") + belly.svg([], True, "Session time (s)")
             + legend(WIDTH - RIGHT - 270, 278, [(BAND, "inhale"), (TOPUP, "top-up"), (GRID, "long exhale")]))
    return figure(parts, 480, "Heart rate and belly movement over 60 s of cyclic sighing",
                  "Measured · one session · 2026-12-10")


def belt_sign(rows):
    """+1 if the belt reads higher with full lungs (recovery hold) than empty (retention)."""
    full = statistics.mean(float(r["resp_raw"]) for r in rows if r["phase"] == "recovery hold" and r["resp_raw"])
    empty = statistics.mean(float(r["resp_raw"]) for r in rows if r["phase"] == "retention" and r["resp_raw"])
    return 1 if full > empty else -1


def power_figure(rows, beats):
    """The whole power-breathing session: heart rate and belly through fast breathing, holds and recovery."""
    end_s = float(rows[-1]["session_s"])
    kept = clean_beats(beats)
    fast = spans(rows, {"inhale", "exhale"})
    holds = spans(rows, {"retention"})
    recovery = spans(rows, {"breathe in", "recovery hold", "let go"})
    hr = Panel(50, 170, (0, end_s), (50, 130), "Heart rate, beat by beat", "bpm · gaps = rejected beats")
    fill(hr, fast, BAND)
    fill(hr, recovery, EDGE)
    off_scale = [b for b in kept if b[1] > 130]   # two detector errors the 20% filter let through
    hr.line([(t, None if b and b > 130 else b) for t, b in hr_line(kept)], HEART, 1.5)
    hr.label(end_s - 3, 53, f"{len(off_scale)} beats above 130 bpm not drawn", MUTED, "end")
    notes = ["30 fast breaths", f"hold {holds[0][1] - holds[0][0]:.0f} s", "30 fast breaths", "hold (end not marked)"]
    for (a, _), text in zip(sorted(fast[:1] + fast[-1:] + holds), notes):
        hr.label(a + 3, 126, text, MUTED)
    sign = belt_sign(rows)
    belt = moving_average([(float(r["session_s"]), sign * float(r["resp_raw"]) if r["resp_raw"] else None)
                           for r in rows], 0.4)
    vals = sorted(v for _, v in belt if v is not None)
    lo, hi = vals[len(vals) // 100], vals[-len(vals) // 100]   # 1st–99th percentile, so one spike can't flatten it
    belly = Panel(290, 130, (0, end_s), (0, 1), "Belly movement", "relative, up = more air in the lungs")
    belly.bands(fast)
    belly.line([(t, None if v is None else min(1, max(0, (v - lo) / (hi - lo)))) for t, v in belt], BELT, 1)
    parts = (hr.svg([50, 70, 90, 110, 130], False, "") + belly.svg([], True, "Session time (s)")
             + legend(WIDTH - RIGHT - 280, 278, [(BAND, "fast breathing"), (EDGE, "recovery breath")]))
    return figure(parts, 480, "Heart rate and belly movement over two rounds of power breathing",
                  "Measured · one session · 2026-12-10")


def logged_rate(rows, phases, after_s):
    """The belt breathing rate the app showed (CSV column) in these phases after after_s: median, min, max."""
    rates = [float(r["breathing_rate_bpm"]) for r in rows
             if r["breathing_rate_bpm"] and r["phase"] in phases and float(r["session_s"]) > after_s]
    return f"median {statistics.median(rates):.1f}/min, range {min(rates):.1f}–{max(rates):.1f}"


def cyclic_stats(rows, beats):
    kept = clean_beats(beats)
    period_s = float(rows[0]["inhale_s"]) + float(rows[0]["exhale_s"])
    swings = sorted(breath_swings(beats, period_s))
    q = len(swings) // 4
    return {"Guide": f"{period_s:g} s per breath ({60 / period_s:.1f} breaths/min)",
            "Beats detected / kept": f"{len(beats)} / {len(kept)} ({rejected_share(beats):.0%} rejected)",
            "Heart-rate swing per breath": f"median {statistics.median(swings):.0f} bpm "
                                           f"(middle half {swings[q]:.0f}–{swings[-q - 1]:.0f}), {len(swings)} breaths",
            "Belt rate shown after 65 s": logged_rate(rows, {"inhale", "top-up", "exhale"}, 65)}


def power_stats(rows, beats):
    kept = clean_beats(beats)
    out = {"Beats detected / kept": f"{len(beats)} / {len(kept)} ({rejected_share(beats):.0%} rejected)"}
    for name, phases in (("fast breathing", {"inhale", "exhale"}), ("holds", {"retention"})):
        ss = spans(rows, phases)
        hr = [b for t, b in kept if any(a <= t < e for a, e in ss)]
        out[f"Median heart rate, {name}"] = f"{statistics.median(hr):.0f} bpm"
    out["Belt rate shown, fast breathing"] = logged_rate(rows, {"inhale", "exhale"}, 0)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "figures")
    args = parser.parse_args()
    sample, first = load(DATA / "sample_live_session.csv"), load(DATA / "first_session_20261204.csv")
    cyclic, power = load(DATA / "cyclic_sighing_session.csv"), load(DATA / "power_breathing_session.csv")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "calibration.svg").write_text(calibration_figure(sample, first), "utf-8")
    (args.out / "cyclic_sighing.svg").write_text(cyclic_figure(*cyclic), "utf-8")
    (args.out / "power_breathing.svg").write_text(power_figure(*power), "utf-8")
    print(f"Beats rejected: old detector {rejected_share(first[1]):.0%}, new {rejected_share(sample[1]):.0%}, "
          f"cyclic sighing {rejected_share(cyclic[1]):.0%}")
    for name, numbers in (("Cyclic sighing", cyclic_stats(*cyclic)), ("Power breathing", power_stats(*power))):
        for k, v in numbers.items():
            print(f"{name} | {k} | {v}")


if __name__ == "__main__":
    main()
