# Software verification

Last run November 30, 2026 on Windows 11, Python 3.13 with Tk. No physical ESP32 or sensor was connected.

| Check | Result |
| --- | --- |
| Full test suite (`python -m unittest discover -s tests`) | **28 tests passed** (2026-11-30). The serial test skipped on that run because pyserial was not installed in that environment; it last passed with pyserial 3.5 on 2026-11-23. CI installs pyserial and runs all 28 |
| Protocol | Valid samples, ignored boot/info lines, rejection of every malformed field, readable firmware error messages |
| Device clock | Bursty USB arrival (4 lines per burst, 0–30 ms latency) maps back to even 40 ms device spacing; a device reset re-anchors |
| Serial transport | Real pyserial through a `loop://` port: fragmented lines, firmware error → pulse reset, invalid sample → no reset, oversized-line recovery, disconnect |
| Breath detector | Pure sines at 4–40 breaths/min, both polarities, with noise; flat, disconnected, stale and too-short data stay blank |
| Breath detector stress gate | 18 synthetic 10-minute sessions (6/12/18 breaths/min × 6 cases); table in the root README |
| Heart-rate swing | ±5 bpm synthetic RSA over 10 s breaths reads 10 ± 0.6 bpm; blank under 2 completed breaths; with 3% missed beats, the 90th percentile of 100 simulated sessions reads 10 ± 1 bpm (38 bpm before the 20% artifact rule) |
| Desktop workflow | 60 s of demo data: readings, swing within 5–15 bpm, CSV fields, stale-data clearing, pause/resume/completion, source switching, footer visible at the 900×650 minimum window |
| Visual inspection | Demo interface checked at 1140×800 and 900×650; `demo_preview.png` uses simulated readings |
| Window drawing | Measured 2026-11-30 (Windows 11, Python 3.13, demo source): first paint 0.33 s, one 40 ms update with its repaint about 5 ms. Before the stretched images got a 128 px centre these were 11.8 s and about 46 ms. A test fails if an image centre shrinks again |
| ESP32 firmware compilation | Passed 2026-11-23 on Windows 11 with PlatformIO 6.2.0, including the GY-6500 belt code (23,616 B RAM, 295,017 B flash). No warnings from the sketch; one `I2C_BUFFER_LENGTH redefined` warning inside the SparkFun library. Not yet run on a board. Not re-run after the 2026-11-30 tilt-wrap change |
| Continuous integration | `.github/workflows/ci.yml` runs the suite on Ubuntu and Windows and the firmware build. Not yet run: the branch is not pushed |

**Not tested:** ESP32 upload, real I²C/ADC acquisition, belt mechanics, beat-detection quality, pulse or SpO₂ accuracy, motion artifacts on a person, real USB-UART drivers. All breathing and heart-rate inputs above are synthetic. Complete the physical comparisons in `testing_plan.md` before relying on any measured trend.
