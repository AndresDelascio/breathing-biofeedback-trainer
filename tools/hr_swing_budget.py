"""Error budget for the heart-rate swing (SIMULATED). Prints the table in docs/requirements.md.

Model: true heart rate 70 ± 5 bpm over 10 s guided breaths (true swing 10 bpm), 5-minute
sessions, beat times rounded to the 10 ms sample grid (MAX30102 at 100 Hz), optional
Gaussian timing jitter per beat and a share of randomly missed beats. Each session gives
one swing reading, as the app shows at the end. 500 sessions per row.

Run: python tools/hr_swing_budget.py
"""

import math
from pathlib import Path
import random
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import core

TRUE_SWING = 10  # bpm


def session(rng, jitter_ms=0.0, missed=0.0):
    t, detected = rng.uniform(0, 1), []
    while t < 300:
        if rng.random() >= missed:
            detected.append(round((t + rng.gauss(0, jitter_ms / 1000)) * 100) * 10)  # ms on the 10 ms grid
        t += 60 / (70 + 5 * math.sin(2 * math.pi * t / 10))
    return [(b / 1000, 60000 / (b - a)) for a, b in zip(detected, detected[1:]) if 300 <= b - a <= 2000]


def p90(jitter_ms=0.0, missed=0.0, n=500):
    rng = random.Random(1)
    readings = [core.hr_swing(session(rng, jitter_ms, missed), 10) for _ in range(n)]
    return (statistics.quantiles([abs(r - TRUE_SWING) for r in readings], n=10)[-1],
            statistics.quantiles(readings, n=10)[-1])


if __name__ == "__main__":
    # One 10 ms step on a ~857 ms interval at 70 bpm, in bpm (computed, not simulated).
    print(f"Grid step at 70 bpm: {60000 * 10 / (60000 / 70) ** 2:.1f} bpm per beat (computed)")
    print("Case | 90th percentile error, bpm | 90th percentile reading, bpm")
    for label, kw in (("10 ms grid only", {}), ("+ 5 ms jitter", dict(jitter_ms=5)),
                      ("+ 10 ms jitter", dict(jitter_ms=10)), ("+ 20 ms jitter", dict(jitter_ms=20)),
                      ("3% missed beats", dict(missed=0.03))):
        error, reading = p90(**kw)
        print(f"{label} | {error:.1f} | {reading:.1f}")
    core.MAX_BEAT_CHANGE = math.inf  # the swing as it was before artifact rejection
    error, reading = p90(missed=0.03)
    print(f"3% missed beats, no rejection | {error:.1f} | {reading:.1f}")
