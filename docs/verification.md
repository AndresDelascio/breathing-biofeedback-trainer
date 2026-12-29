# Software verification

Test suite last run December 14, 2026 on Windows 11, Python 3.13 with Tk. The other rows give their own dates.

| Check | Result |
| --- | --- |
| Full test suite (`python -m unittest discover -s tests`) | **64 tests passed** (2026-12-14, Windows 11, Python 3.13, pyserial installed). Without pyserial the 4 serial tests are skipped; without a display the GUI tests are skipped |
| Protocol | Valid samples, ignored boot/info lines, rejection of every malformed field, readable firmware error messages |
| Device clock | Bursty USB arrival (4 lines per burst, 0–30 ms latency) maps back to even 40 ms device spacing; a device reset re-anchors |
| Serial transport | Real pyserial through a `loop://` port: fragmented lines, firmware error → pulse reset, invalid sample → no reset, oversized-line recovery, disconnect |
| Breath detector | Pure sines at 4–40 breaths/min, both polarities, with noise; flat, disconnected, stale and too-short data stay blank |
| Breath detector stress gate | 18 synthetic 10-minute sessions (6/12/18 breaths/min × 6 cases); table in the root README |
| Heart-rate swing | ±5 bpm synthetic RSA over 10 s breaths reads 10 ± 0.6 bpm; blank under 2 completed breaths; with 3% missed beats, the 90th percentile of 100 simulated sessions reads 10 ± 1 bpm (38 bpm before the 20% artifact rule) |
| Desktop workflow | 60 s of demo data: readings, swing within 5–15 bpm, CSV fields, stale-data clearing, pause/resume/completion, source switching, footer visible at the 900×650 minimum window |
| Visual inspection | Demo interface checked at 1140×800 and 900×650; `demo_preview.png` uses simulated readings |
| Window drawing | Measured 2026-11-30 (Windows 11, Python 3.13, demo source): first paint 0.33 s, one 40 ms update with its repaint about 5 ms. Before the stretched images got a 128 px centre these were 11.8 s and about 46 ms. A test fails if an image centre shrinks again |
| ESP32 firmware compilation | Passed 2026-11-23 on Windows 11 with PlatformIO 6.2.0, including the GY-6500 belt code (23,616 B RAM, 295,017 B flash). No warnings from the sketch; one `I2C_BUFFER_LENGTH redefined` warning inside the SparkFun library. Flashed to the ESP32 on 2026-12-01 and used for the 2026-12-04 session. The beat detector changed in `9397bc9` (2026-12-09); CI builds the current sketch on every push. The RAM and flash sizes are from the 2026-11-23 build and were not re-measured |
| Continuous integration | `.github/workflows/ci.yml` runs the suite on Ubuntu and Windows and the firmware build on every push. Passing on `main` as of 2026-12-10 (latest run, commit `4bdea3a`); the CI badge in the README shows the current status |
| Real session (2026-12-04) | One 5-minute session on myself, ESP32 on USB, 20 cm belt leads: belt rate 6.0/min median after warm-up against a 6.0 target (mean error 0.07/min); finger on 99.4% of samples; 45% of detected beats rejected by the app's filter (31% fail the 20% rule itself; the rest are the beats after them). Old firmware beat detector. Data replaced by the 2026-12-09 session, still in git history |
| Real session (2026-12-09) | 5-minute resonance session on myself, guide 5.5 s in / 5.5 s out, firmware `9397bc9`: belt rate 5.4/min median after warm-up against 5.45 (mean error 0.06/min); finger on 100% of samples; 6% of detected beats rejected; heart-rate swing median 27 bpm. `tests/test_plot_session.py` checks these numbers against `data/sample_live_session.csv` |
| Real sessions (2026-12-10) | Cyclic sighing, 3 min: heart rate rose and fell 6.7 times/min, the same as the guide, swing median 22 bpm over 19 breaths, 19% of beats rejected. Power breathing, 8 min, 2 rounds: belt 20.0/min against 20, median heart rate 93 bpm fast breathing and 75 bpm in holds, first hold 123 s, 15% of beats rejected. Numbers from `tools/plot_methods.py`; `tests/test_plot_methods.py` checks the rejected shares and the power-breathing medians |

**Tilt scale:** `IMU_COUNTS_PER_DEG = 200` was checked on both recordings. Guided breaths swung 607–1032 counts (2026-12-04) and 803–1061 counts (2026-12-09), about 3–5° of tilt (highest minus lowest reading in each guided breath after 65 s), with no clipping after warm-up; see `firmware/README.md`.

**Not tested:** belt rate against manual breath counts, pulse or SpO₂ against a reference device, long exhale, box breathing and breath-hold on the real sensors (resonance, cyclic sighing and power breathing have one session each), motion artifacts, other people. Complete the comparisons in `testing_plan.md` before relying on any measured trend.
