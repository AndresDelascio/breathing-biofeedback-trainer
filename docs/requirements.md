# Requirements and error budget

One page: what the trainer must do, how big the heart-rate swing error can get, and which test or record shows each requirement. Every number is labelled: **computed** (worked out by hand), **simulated** (from a script on synthetic data), **assumed** (my working value, not checked) or **datasheet**. Every error-budget number below is computed, simulated or assumed, not measured. The hardware measurements so far are two 5-minute sessions on myself, paced at 4 s in / 6 s out on 2026-12-04 and resonance on 2026-12-09 (the latter in [data/sample_live_session.csv](../data/sample_live_session.csv), results in the [README](../README.md#results-from-a-real-session)), plus one cyclic sighing (3 min) and one power breathing (8 min) session on 2026-12-10 ([results](../README.md#results-across-methods)); R12 and R13 are still open. This is an educational prototype, not a medical device.

## Requirements

| ID | Requirement |
| --- | --- |
| R1 | The guide paces inhale and exhale at 2–10 s each, for 0.5–30 min. Paused time does not count. |
| R2 | The breathing rate comes only from the belt signal, never from the guide's target. |
| R3 | On clean synthetic breathing at 4–40 breaths/min, either sensor polarity, the rate is within 0.7 breaths/min. |
| R4 | On the synthetic stress cases (jitter, uneven breaths, drift, sighs), a rate is shown at least 95% of the time with MAE at most 1 breath/min. Two exceptions: the most irregular breathing (period CV 25%) is allowed an MAE of 10% of the rate, and 6/min with drift as large as the breath is gated at 50% shown. |
| R5 | A shallow belly tilt (0.2° peak to peak, **assumed**) is still detected at 6–20 breaths/min. |
| R6 | Missing, stale (over 1 s) or out-of-range data shows `—`, never a default value. |
| R7 | Malformed or wrong-version protocol lines are rejected. |
| R8 | Algorithms run on the ESP32's clock, so bursty USB arrival does not change sample spacing. |
| R9 | The heart-rate swing reads a true 10 bpm swing within 1 bpm at the 90th percentile, with 3% missed beats. |
| R10 | Demo data is always labelled on screen and in every CSV row. |
| R11 | The firmware compiles for the ESP32 DevKit. |
| R12 | On hardware: breathing rate within 2 breaths/min of a 60 s manual count at rest (development target, **assumed**). |
| R13 | On hardware: missed and extra beats counted against a chest-strap reference before the swing is trusted. |

## Heart-rate swing error budget

Model: true heart rate 70 ± 5 bpm over 10 s guided breaths, so the true swing is 10 bpm. Beat times land on the 10 ms sample grid (MAX30102 at 100 Hz, set in the firmware). 500 simulated 5-minute sessions per row, one swing reading each. Reproduce with `python tools/hr_swing_budget.py`.

| Error source | Size | Label |
| --- | --- | --- |
| 10 ms grid: one step on an 857 ms interval at 70 bpm | 0.8 bpm per beat | computed |
| 10 ms grid only, 90th percentile swing error | 0.2 bpm | simulated |
| Beat timing jitter 5 ms rms, 90th percentile error | 0.7 bpm | simulated |
| Beat timing jitter 10 ms rms, 90th percentile error | 2.4 bpm | simulated |
| Beat timing jitter 20 ms rms, 90th percentile error | 5.4 bpm | simulated |
| 3% missed beats, no artifact rejection: 90th percentile reading | 38.0 bpm (true 10) | simulated |
| 3% missed beats, with the 20% artifact rule: 90th percentile reading | 9.8 bpm (true 10) | simulated |
| Artifact rule: drop a beat whose interval changes over 20% from the previous one (the beat after it goes too, because it is compared with the bad one) | 20% | assumed |

What this says: the grid itself is small. Beat timing jitter is the real limit, and it grows quickly because the swing takes the max and the min, the two worst beats. SparkFun's beat detector was replaced on 2026-12-09 by one timed by sample count; its jitter has not been measured against a reference yet. A missed beat was the largest error by far before the artifact rule. The 20% rule is a common beat-interval cleaning rule, but it is not yet checked on recorded beats from this sensor. A person with a very large swing could trip it, so check it on recordings with a reference (R13).

## Trace: requirement → test → evidence

| ID | Test | Evidence |
| --- | --- | --- |
| R1 | `test_core.TimingTests` (3 tests) | Test suite, [verification](verification.md) |
| R2 | `test_core.BreathingTests.test_demo_measured_rate_is_independent_of_guide` | Demo breathes at 12/min while the guide runs at 6/min |
| R3 | `test_core.BreathingTests.test_known_breathing_rates_both_polarities` | Test suite |
| R4 | `test_breathing_stress.BreathingStressTests.test_acceptance_gates` | Stress table in the [README](../README.md#verification) (simulated) |
| R5 | `test_core.BreathingTests.test_shallow_gy6500_tilt_is_detected` | Test suite; tilt size and sensor noise are **assumed** |
| R6 | `test_core.BreathingTests` (flat, stale, gap), `test_core.PulseTests`, `test_gui.GuiTests.test_demo_values_csv_and_stale_display`, `test_serial` | Test suite |
| R7 | `test_core.ProtocolTests` | Test suite |
| R8 | `test_core.DeviceClockTests` | Test suite |
| R9 | `test_core.HeartRateSwingTests.test_missed_beats_do_not_inflate_swing` | Error budget above, `tools/hr_swing_budget.py` |
| R10 | `test_gui.GuiTests.test_demo_values_csv_and_stale_display` (CSV `source` column) | Test suite; the on-screen badge is checked by eye only |
| R11 | CI firmware job | PlatformIO build, [verification](verification.md) |
| R12 | None yet | Open: [testing plan](testing_plan.md), breathing-rate comparison |
| R13 | None yet | Open: [testing plan](testing_plan.md), beat detection and heart-rate swing |
