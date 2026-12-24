# Testing plan

## Automated checks

Run from the project root:

```text
python -m unittest discover -s tests -v
pio run -d firmware
```

The tests cover protocol rejection and missing values, pacing boundaries, pause/resume/completion, stale/contact-loss behaviour, the device clock under bursty USB arrival, noisy synthetic breathing at 4–40 breaths/min with both sensor polarities, the breathing stress gate (jitter, uneven breath size, drift, sighs), the heart-rate swing, demo independence from target pace, CSV recording, and clearing all readings on stale data. The serial test uses a real pyserial `loop://` connection on any OS, including fragmented lines, firmware errors, oversized input recovery and unplug behaviour. The GUI tests require a display. Skips do not establish success for the skipped feature.

Passing these tests verifies software behaviour on synthetic inputs. It does **not** establish that a physical belt counts breaths accurately or that the SpO₂ estimate is clinically accurate. The firmware build verifies compilation, not sensor operation.

## Hardware acceptance checklist

| Test | Method | Expected result / record |
| --- | --- | --- |
| Power check | Before connecting sensors, check 3V3 to GND with a multimeter for a short; confirm nothing connects to 5 V or VIN | No short; both sensor boards on 3V3 only |
| MAX30102 jumper | Inspect the pull-up jumper before power-on | Jumper on `3V3`, not 1.8 V |
| I²C discovery | Boot with both sensors wired | `MAX30102 ready` and `GY-6500 ready at 0x68` messages; nothing else on the bus |
| GY-6500 identity | Same boot | Ready message appears, so `WHO_AM_I` read 0x70. A "not found" message with a board fitted means a wrong part (a GY-521 reads 0x68) or wiring |
| Belt at rest | Strap the board flat on the belly, keep still | `resp_raw` sits near 2048 and moves with each breath; record its peak-to-peak range |
| Belt unplugged | Unplug the GY-6500 leads while running, then plug them back in | `GY-6500 not found` info message, `resp_raw` is null and breathing rate clears; readings return within about 1 s of reconnecting |
| Posture change | Sit up, lean back, stand | `resp_raw` re-centres near 2048 without a reset; record how long it takes |
| 20 cm belt leads (60 cm failed on 2026-12-04) | Breathe and move normally for 5 minutes | No I²C dropouts or "not found" messages; if there are, shorten the leads or twist SDA and SCL with GND |
| Optical alone | Unplug the MAX30102 while power is off, then restart | Optical error reported; `resp_raw` continues; no pulse/SpO₂ shown |
| Finger removal | Remove finger after readings settle | Contact false; pulse/SpO₂ clear; belt continues |
| Optical disturbances | Move finger, change pressure, introduce ordinary ambient light | Record artifacts and invalid windows; note any plausible but wrong readings |
| Flat belt | Leave the belt stationary on a table | No continuing rate after the recent-cycle timeout; no apnea diagnosis |
| USB unplug | Unplug during recording | Live readings clear, recording closes, explicit reconnect works |
| Reset | Press ESP32 reset while connected | Old metric histories clear; reacquisition required |
| 30-minute run | Record at rest with occasional normal repositioning | No crash/unbounded memory; inspect timing gaps, lost data and drift |

## Breathing-rate comparison

Use comfortable normal or paced breathing, without forced deep breathing or breath holds. Count complete breaths (belly rise and fall) for **60 seconds** independently of the guide. Wait for the belt calibration and three cycles before evaluating its displayed value. Repeat at several comfortable rates and after re-fitting the belt.

For each trial record: duration, manual count, guide target (if used), displayed rate and its averaging delay, `resp_raw` range, fit, posture, movement and missing-reading periods. As a **proposed development target**, aim for agreement within **2 breaths/min at rest** after settling. This is an acceptance goal, not demonstrated accuracy. The display averages recent cycles; do not compare it with a single instantaneous breath immediately after changing pace. Investigate harmonics, missed cycles and motion-induced false breaths.

## Beat detection and heart-rate swing

The swing is only as good as each beat interval. Record the CSV while a validated reference that reports beat-to-beat intervals (a chest-strap heart-rate monitor or ECG) runs at the same time. Count missed and extra beats from `ibi_ms` against the reference over several 5-minute paced sessions at rest. Then compare the swing per breath from both sources. A single missed beat creates a false 20–40 bpm spike, so log the missed/extra beat rate before tuning anything.

## Pulse and oxygen comparison

Use a validated commercial pulse oximeter as a **reference**, following its instructions, under ordinary resting conditions. Use another finger/hand as appropriate, allow both to stabilize, and log paired timestamps, pulse, SpO₂, reference values and signal conditions over repeated trials. The devices may average different time windows.

Report differences, spread, unavailable-reading fraction, and repeatability. Normal resting comparisons only assess agreement in that narrow range; they **cannot calibrate or validate low-oxygen performance**. Formal SpO₂ accuracy validation needs specialized equipment and a controlled validation process. Do not try to lower oxygen saturation through breath holding or oxygen restriction to test this prototype.

The firmware's validity flag, 70–100% output bounds, and amplitude gates cannot guarantee that a plausible result is correct. If oxygen readings are inconsistent, keep them experimental and improve or replace the measurement system rather than adjusting a constant merely to match one reference reading.

## Breathing methods on real sensors

Recorded live so far: paced 4 s in / 6 s out (2026-12-04), resonance (2026-12-09), cyclic sighing and power breathing (2026-12-10). Long exhale, box breathing and breath-hold are still to run. Run each method once on COM3, seated, finger on the MAX30102 and belt on the belly. Use the shortest length each method offers. Each session saves a CSV to `sessions/`.

| Method | Length | Check during the session | Record afterwards |
| --- | --- | --- | --- |
| Relax · Resonance | 5 min | After 20 s the note reads "Outline = your breathing" and the outline follows the ring | Belt rate against the 5.5 target; heart-rate swing; Summary |
| Sleep · Long exhale | 5 min | Outline keeps up with the 6 s exhale | Belt rate against 6.0; swing |
| Reset · Cyclic sighing | 3 min | The 1 s top-up shows as a small second rise in the outline | Belt rate against about 6.7; any missed top-ups |
| Focus · Box breathing | 3 min | During each 4 s hold the outline stays still and no amber "no breathing movement" note appears | Belt rate against 3.75 |
| Power · Wim Hof-style | 3 rounds (End session after round 1 is fine), seated or lying, never near water | Hold: the note asks for **Breathe** or the space bar; the outline stays still; the hold timer counts up | Hold time; any belt dropout during the 30 fast breaths |
| Train · Breath-hold | 4 rounds, 20 s target hold | Same hold checks as Power; the rest timer shrinks each round | Hold times; Summary |

Stop at once if you feel dizzy. For each method record pass or fail, the CSV file name and anything unexpected. The belt-rate and pulse comparisons above are separate tests: they need manual breath counts and a reference device.

## Results log

Keep local CSV recordings in `sessions/` and add a dated note for each physical test: board/sensor model, firmware version, settings, reference device, procedure, observed failures and next action. The live sessions (2026-12-04, 2026-12-09, 2026-12-10) are summarised in `verification.md` and the README; no comparison against a reference device has been done yet.
