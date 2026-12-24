# Development roadmap

| Stage | Deliverable | Completion criterion |
| --- | --- | --- |
| 1. Software prototype | Breathing guide, demo, live USB input, breathing rate, heart-rate chart and swing, CSV | Automated timing, signal, serial and GUI checks pass |
| 2. Bench assembly | ESP32 + optical breakout + GY-6500 on the shared I²C bus | Correct voltages, both I²C devices found, changing raw channels, successful USB reconnect |
| 3. Belt fit and rate validation | Comfortable belt and reliable counts at rest | Compare 60-second manual counts over several comfortable rates; record error and failures |
| 4. Optical validation | Stable pulse and experimental SpO₂ | Compare against a validated reference at normal rest; document contact, motion and invalid-reading behaviour |
| 5. Repeatability | Saved sessions across different days and fits | Quantify warm-up, drift, missing-data rates and repeatability; update thresholds based on evidence |
| 6. Optional refinement | Better signal quality, enclosure, improved sensor mounting | Only add cost after measured benefit; retain raw data and visible uncertainty |

Stages 2–5 require physical hardware and are not completed by compilation or simulated tests.

Status (2026-12-14):

- Stage 1: done.
- Stage 2: built. The ESP32 and both sensors are wired on a breadboard, and the firmware was flashed on 2026-12-01.
- Stage 3: started. Sessions on myself on 2026-12-04 (paced, 4 s in / 6 s out), 2026-12-09 (resonance, [results](../README.md#results-from-a-real-session)) and 2026-12-10 (cyclic sighing and power breathing, [results](../README.md#results-across-methods)); no comparison against manual breath counts yet, so there is still no hardware accuracy result.
- Stages 4–6: not started.

Done in software: device-clock timing, a cycle-by-cycle breath detector with a synthetic stress gate, and the beat-to-beat heart-rate chart with the RSA swing.

Done in firmware and used in every recorded session: the GY-6500 belly-tilt belt (the default breathing signal) on a fixed 25 Hz belt tick, and (since 2026-12-09) the firmware's own beat detector timed by sample count.

Possible later work: beat-detection quality checks (missed/extra beats), the tilt scale `IMU_COUNTS_PER_DEG` checked on more people and on quiet breathing (two sessions on one person so far: one paced, one resonance), sensor-specific calibration UI, better motion rejection, FIFO overflow detection, and independent evaluations across different users and placements. A calibrated or certified oxygen measurement is a separate engineering and validation project, not a software checkbox. Do not add clinical alarms or automatic treatment recommendations to this prototype.
