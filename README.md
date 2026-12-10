# Breathing Biofeedback Trainer

[![CI](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml)

A guided breathing trainer I designed and built. A microcontroller (ESP32) reads a motion sensor strapped to the belly and an optical pulse sensor under a fingertip. A Python desktop app shows whether you are keeping to the guided pace and how your heart rate rises and falls with each breath. A demo mode runs the whole app without any hardware. It is an educational prototype, **not a medical device**.

![Animated 3D model: a seated figure wearing the belt reaches over and puts a finger on the pulse sensor; the heart rate appears and flashes on each beat while a label beside the strap shows breathing in or out and the breathing rate](docs/figures/person_animation.gif)

*Real data on a Blender model of the build: two guided breaths from the 2026-12-09 session. The belly follows the belt sensor (motion scaled up to be visible), the heart flashes on each detected beat, and the rates are the app's live readings. The figure and the reach to the sensor are staged. [How it is made](docs/hardware.md#animation-from-a-real-session).*

**Status:**
- **Software:** done and covered by 64 automated tests.
- **Firmware:** flashed to the ESP32 on 2026-12-01.
- **Hardware:** sensor headers soldered; the ESP32 and both sensors are wired on a breadboard.
- **Real use:** 5-minute resonance sessions on myself on 2026-12-04 and 2026-12-09, then one cyclic sighing and one power breathing session on 2026-12-10; results are [below](#results-across-methods).

## Result

**Measured, one 5-minute session on myself (2026-12-09), guide at 5.5 s in and 5.5 s out (5.5 breaths/min):** after a 65 s warm-up, the breathing rate measured by the belly sensor stayed within 0.3 breaths/min of the guide (mean error 0.06/min). The heart-rate swing per breath had a median of 27 bpm across 27 breaths. The filter rejected 6% of detected beats (45% in the first session, before the new beat detector). The swing has not been checked against a chest strap or ECG.

![Heart rate rising in most shaded guided inhales and falling in the exhales, above the belly movement following the guide, over 60 seconds of the real session](docs/figures/session_window.svg)

*Measured: 60 s of the 2026-12-09 session. Shaded bands are guided inhales. Not checked against a reference device.*

| At a glance | |
| --- | --- |
| **Measured** | Three methods, one session each, on one person: belt breathing rate, pulse, heart-rate swing, and breath size against the tilt scale ([calibration](#how-i-calibrated-it), [methods](#results-across-methods)) |
| **Simulated** | Breath-detector stress test and the heart-rate swing error budget |
| **Assumed** | The 20% beat filter |
| **Not yet checked** | Belt rate against manual breath counts; pulse against a chest strap or reference oximeter; long exhale, box breathing and breath-hold on real sensors |

**Where to look next:** [requirements and error budget](docs/requirements.md) · [test evidence](docs/verification.md) · [raw session data](data/README.md) · [firmware](firmware/esp32_biofeedback/esp32_biofeedback.ino) · [all docs](docs/README.md)

## How I calibrated it

Four checks, all on recordings of myself. They show the chain works and is set up sensibly; none of them is against a reference device yet.

![Top: the belt reading over the whole 5-minute session, every breath well inside the 0 to 4095 sensor range. Bottom: the same 60 seconds of heart rate with the old and the new beat detector; the old one scatters and loses many beats, the new one draws a smooth rise and fall with each guided breath](docs/figures/calibration.svg)

*Measured. Top: raw belt counts for the 2026-12-09 session against the sensor's range. Bottom: heart rate from 120 to 180 s with the old detector (2026-12-04) and the new one (2026-12-09); amber dots are beats the app's 20% filter rejected.*

1. **Tilt scale.** The firmware sends belly tilt on a 0–4095 scale centred at 2048, at 200 counts per degree (`IMU_COUNTS_PER_DEG`). In the 2026-12-09 session each guided breath moved the belt 803–1057 counts (about 4–5° of tilt) and nothing clipped, so there is room for deeper breaths and posture drift.
2. **Belt rate against the guide.** With the guide at a known 5.5 breaths/min, the rate the app computes from the belt had a median of 5.4/min and a mean error of 0.06/min after the 65 s warm-up. This checks the whole chain (sensor, firmware, breath detector), not yet against manual counts.
3. **Beat detector.** The app drops a beat whose interval jumps more than 20% from the one before. With SparkFun's `checkForBeat` (2026-12-04) the filter dropped 45% of beats. I replaced it with my own detector in the firmware, timed by sample count, and the filter dropped 6% (2026-12-09).
4. **Setup.** Two sessions 13 minutes apart on 2026-12-09, same code. In the first, the pulse faded to about a tenth of its size and the belt read 10.6 breaths/min against the 5.5 guide, because shifting in the chair moved the belt more than a breath did. Warm hands, a lightly resting fingertip, a supported forearm, a tighter belt and sitting still fixed both.

## Results across methods

After resonance breathing I tried two of the faster methods. Each row is one session on myself; all numbers are measured.

| Method and guide | Session | Result |
| --- | --- | --- |
| **Resonance**: 5.5 s in, 5.5 s out (5.5 breaths/min) | 2026-12-09, 5 min | Belt rate 5.4/min. Heart-rate swing median 27 bpm over 27 breaths. 6% of beats rejected. |
| **Cyclic sighing**: 2 s in, 1 s top-up sniff, 6 s out (6.7 breaths/min) | 2026-12-10, 3 min | Heart rate rose and fell once per breath (6.8 cycles/min against the 6.7 guide). Swing median 22 bpm (middle half 18–27) over 19 breaths. 19% of beats rejected. |
| **Power breathing** (Wim Hof-style): 30 fast breaths, then a hold, 2 rounds | 2026-12-10, 8 min | Belt rate 20.0/min against the 20/min guide. Heart rate median 93 bpm while breathing fast, 75 bpm in the holds. First hold 123 s. 15% of beats rejected. |

![Cyclic sighing: heart rate climbing through each inhale and top-up sniff and falling through the long exhale, above the belly movement with its small second rise for the top-up](docs/figures/cyclic_sighing.svg)

*Measured: 60 s of the 2026-12-10 cyclic sighing session. The brighter band is the 1 s top-up sniff.*

![Power breathing: heart rate near 100 bpm during each block of 30 fast breaths and dropping to about 75 bpm in the holds that follow, above the belly movement, fast during breathing and flat in the holds](docs/figures/power_breathing.svg)

*Measured: the whole 2026-12-10 power breathing session, two rounds.*

Limits of these two sessions:

- **Cyclic sighing:** the belt rate the app showed read high (median 7.7/min against 6.7), because the top-up sniff makes a second small rise that the breath detector sometimes counts as a breath. I have left the detector's tuned 30% threshold alone for now, since it works for the other methods.
- **Power breathing:** I planned 3 rounds and stopped after 2. The end of the second hold was not marked in the recording, so only the first hold time is reported. Round by round, the median heart rate went from 100 bpm (fast breathing) to 80 bpm (hold) in round 1, and from 90 to 74 bpm in round 2. The SpO₂ estimate dipped during the holds, but it is uncalibrated, so it is not reported as a result.
- One session per method, one person, no reference device.

Make the figures and numbers again with:

```powershell
.\.venv\Scripts\python.exe tools\plot_methods.py
```

## What it does

The trainer closes a loop that a plain breathing app leaves open:

1. **It guides.** A ring grows as you breathe in and shrinks as you breathe out, paced by the method you pick ([six methods](#six-guided-methods)).
2. **It measures.** A GY-6500 (MPU-6500) accelerometer strapped to your belly measures your real breathing rate. A thin outline on the ring shows your own breathing against the guide.
3. **It feeds back.** A MAX30102 optical sensor under your fingertip times every heartbeat. The app shows how much your heart rate rises and falls within each breath, the **heart-rate swing**, and a summary when the session ends.

Why the heart-rate swing: slow breathing at about 6 breaths/min measurably changes it (respiratory sinus arrhythmia, RSA). Your heart rate rises a little on each inhale and falls on each exhale, and at slow, steady breathing that swing gets bigger. Most low-cost trainers show only an animation or a fingertip SpO₂ number. A healthy person reads 95–99% SpO₂ at rest whatever they do, so that number gives no feedback about your breathing.

## Engineering

![System overview: two sensors feed the ESP32 firmware, which streams JSON over USB to the Python app, which shows the guide, readings and chart and records CSV](docs/system_overview.svg)

*Two sensors on one I²C bus, one ESP32, one USB cable, one Python app.*

I wrote the requirements and acceptance checks first ([one page](docs/requirements.md)), then built to them. About 2,700 lines of Python and 320 lines of C++, with 1,200 lines of tests.

### Hardware

| Part | Role | Interface | Settings |
| --- | --- | --- | --- |
| ESP32 DevKit (ESP32-WROOM-32) | Reads both sensors, timestamps every sample, streams to the laptop | USB serial at 115200 baud; I²C master on GPIO21 (SDA) and GPIO22 (SCL) | 3.3 V logic |
| MAX30102 optical sensor | Fingertip pulse: red and infrared light reflected through the skin | I²C at 0x57, 400 kHz | 400 samples/s averaged by 4 on the chip to 100/s, 18-bit ADC, 411 µs LED pulse |
| GY-6500 (MPU-6500 6-axis IMU) | Breathing: the accelerometer measures how the belly tilts as it rises and falls | I²C at 0x68 (or 0x69) | ±2 g range, on-chip ~5 Hz low-pass filter, read at 25 Hz |

![Wiring: the ESP32's 3V3, GND, GPIO21 (SDA) and GPIO22 (SCL) run to both the MAX30102 at 0x57 and the GY-6500 at 0x68; the GY-6500 is on 20 cm leads](docs/figures/wiring.svg)

*Both sensors share one I²C bus, so the build is four wires plus the USB cable. Drawn from [hardware/wiring.md](hardware/wiring.md); a dot means connected.*

Parts cost **$104.45 CAD** before tax with spares ([bill of materials](hardware/bom.md)). Wiring, the 3.3 V pull-up check and the belt build are in [hardware/wiring.md](hardware/wiring.md).

#### 3D model of the build

| Blender | SolidWorks |
| --- | --- |
| ![Blender model: the GY-6500 belt on a torso, its leads running to the breadboard with the ESP32 and the MAX30102](docs/figures/hardware_model_overview.jpg) | ![SolidWorks assembly: the belt lying on the desk, its four leads running to the breadboard](docs/figures/hardware_cad_overview.jpg) |

Both models are built by scripts from nominal vendor dimensions, laid out from photos of the real build. More views, the assumptions and how to rebuild them are in [docs/hardware.md](docs/hardware.md).

### Firmware (C++, Arduino framework, PlatformIO)

[firmware/esp32_biofeedback](firmware/esp32_biofeedback/esp32_biofeedback.ino) runs two loops on the ESP32's millisecond clock:

- **Pulse at 100 Hz.** The MAX30102 samples at 400 Hz and averages 4 readings into each one it stores. The firmware drains that buffer and runs its own beat detector on the infrared signal: a 4 Hz low-pass, then the steepest point of each pulse upstroke, refined between samples with a parabola. Beats are timed by sample count (10 ms each), not by when the buffer is read, which used to clump beat times into the read bursts. On a 71 s finger check (2026-12-09) no beat interval broke the app's 20% rule, against 31% with SparkFun's `checkForBeat` on the 2026-12-04 session. Finger contact is an infrared level window with a 2 s settle time, and only beat intervals of 300–2000 ms (30–200 bpm) are accepted. A beat is sent the moment it is found, so slowing the output to 25 Hz never hides one.
- **Belly tilt at a fixed 25 Hz.** Tilt is `atan2(ax, az)` from the accelerometer, so it stays accurate whether you sit up (gravity on X) or lie back (gravity on Z). A 30 s first-order filter tracks posture and is subtracted, leaving the breathing motion. Angles wrap to ±180°, so lying face down cannot turn a flip into a fake 360° breath.
- **Register-level IMU driver.** MPU-6050 libraries reject the MPU-6500's `WHO_AM_I = 0x70`, so the firmware sets up the chip register by register.
- **Fault recovery.** A missing or unplugged sensor is retried every second, I²C calls time out after 50 ms, and a sampling gap resets the pulse instead of reporting a wrong beat.

Each sample is one versioned JSON line, timestamped on the device:

```json
{"type":"sample","v":1,"t_ms":51234,"ir":112040,"red":98311,"finger":true,"beat":true,"ibi_ms":842,"spo2":null,"resp_raw":2113}
```

### Host software (Python, Tkinter, pyserial only)

- **Serial reader thread.** A background thread parses lines into a bounded queue, so a USB burst never freezes the window.
- **Device clock.** USB delivers lines in bursts, so arrival time is jittery. `DeviceClock` maps each packet's `t_ms` onto host time, anchoring on the least-delayed packet, and every algorithm runs on that timeline.
- **Breath detector.** `BreathTracker` finds each breath's own peak and trough: a turn counts once the smoothed signal reverses by 30% of the recent breath size. It follows shallow and deep breaths and ignores slow drift. Rate = 60 / median of recent breath intervals.
- **Belt orientation.** The app correlates the belt signal with the guide for 20 s to learn whether the reading rises or falls on an inhale, so the belt works either way up.
- **Heart-rate swing.** Beats whose interval jumps more than 20% from the previous beat are dropped as missed or extra beats. The swing is the maximum minus the minimum heart rate within each guided breath, as the median of the last 5 breaths.
- **Session engine.** `Plan` and `Session` turn a method into timed phases, including holds you end yourself (with a hard cap) and rounds with shrinking rests.
- **Recording.** Every session is saved as a CSV with a `demo`/`live` column on every row.

```mermaid
flowchart LR
  MAX["MAX30102<br/>pulse, 100 Hz"] --> FW["ESP32 firmware<br/>beat detect · tilt at 25 Hz"]
  IMU["GY-6500<br/>belly tilt"] --> FW
  FW -- "JSON lines over USB<br/>~25/s + one per beat" --> RD["Reader thread<br/>bounded queue"]
  RD --> CLK["DeviceClock<br/>t_ms to host time"]
  CLK --> BT["BreathTracker<br/>breathing rate"]
  CLK --> HR["clean_beats + hr_swing<br/>20% filter, max − min per breath"]
  BT --> UI["Window and session CSV"]
  HR --> UI
```

### Design decisions

| Decision | Why |
| --- | --- |
| Target pace and measured rate are kept fully separate | Showing the target as a "measurement" would be lying. The breathing rate comes only from the belt. |
| Heart rate per beat, not SpO₂, is the headline | RSA is what paced breathing changes, and the firmware already sends every beat interval. SpO₂ is still shown, labelled experimental. |
| Breaths are found cycle by cycle | The first version used fixed thresholds and went blank on realistic breathing. The adaptive version is tested below. |
| Accelerometer tilt, not a stretch cord | A stretch cord creeps for minutes; tilt from gravity does not. Tilt is sent on the old belt's 0–4095 scale, so the tuned detector needed no change. |
| Algorithms run on the device clock | Each packet carries the ESP32's `t_ms`, so USB timing jitter never reaches the breath or beat maths. |
| Missing data shows a dash, never a default | Stale data (over 1 s old), lost finger contact and an unplugged cable all clear the readings. |
| Demo data is always labelled | A permanent badge, and the `demo`/`live` column in every CSV row. |

### Verification

**Software tests:** 64 automated tests, all passing on Windows 11 with Python 3.13 (see [verification](docs/verification.md)). GitHub Actions runs them on Ubuntu and Windows, and builds the firmware, on every push. They cover:
- the protocol parser and the device clock;
- the guide timing and the six methods (phase order, round holds, the safety check, the session CSV and the summary);
- the serial reader, through pyserial's `loop://` port;
- the breath detector, including a shallow tilt case;
- the heart-rate swing, including 3% missed beats and a split extra beat;
- the full window in demo mode;
- the real-session, calibration and method figures and their numbers.

**Requirements and error budget:** [one page](docs/requirements.md) with the numbered requirements, the simulated error budget for the heart-rate swing, and which test covers each requirement.

**Breath detector stress test (simulated signals, not measured).** Each cell is a 10-minute simulated session with human-like variation: per-breath period jitter (CV), ±25% breath size, a 40:60 inhale:exhale ratio, slow belt drift and sighs. A cell reads *shown / MAE*: the share of time a rate is displayed after warm-up, and the mean error in breaths/min.

| Case | 6/min | 12/min | 18/min |
| --- | --- | --- | --- |
| Near-sine (CV 5%) | 100% / 0.10 | 100% / 0.26 | 100% / 0.35 |
| Typical (CV 15%) | 100% / 0.27 | 100% / 0.48 | 100% / 0.81 |
| Variable (CV 25%) | 98% / 0.49 | 100% / 1.01 | 100% / 1.39 |
| CV 15% + drift 0.3× breath size | 100% / 0.26 | 100% / 0.48 | 100% / 0.81 |
| CV 15% + drift 1× breath size | 62% / 0.38 | 99% / 0.53 | 100% / 0.82 |
| CV 15% + one sigh/min | 97% / 0.30 | 100% / 0.66 | 100% / 0.85 |

The first version of the detector showed a rate only 26–82% of the time on the same cases, and 0% with drift. The table is also a test (`tests/test_breathing_stress.py`): it fails if a case drops below 95% shown or above 1 breath/min MAE. Known limit: at 6/min, drift as large as the breath itself still hides some breaths (62%, gated at a 50% floor so it can't silently get worse). Regenerate the table with:

```powershell
.\.venv\Scripts\python.exe tests\test_breathing_stress.py
```

### What this project shows

| Skill | Where it is in this project |
| --- | --- |
| Sensor bring-up from a datasheet | MPU-6500 driven register by register; MAX30102 LED, sample-rate and ADC settings |
| Orientation from an accelerometer | Tilt from `atan2`, posture baseline removal, angle wrapping |
| Embedded real-time firmware | Two fixed-rate loops on one MCU, immediate beat events, recovery from unplugged sensors |
| Device-to-host protocol | Versioned JSON lines, device timestamps mapped onto host time |
| Signal processing on noisy data | Adaptive breath detection, beat rejection, per-breath heart-rate swing |
| Verification | Requirements traced to tests, a simulated stress table, a real session, CI on two operating systems plus the firmware build |

## Results from a real session

On 2026-12-09 I did a 5-minute resonance session on myself: guide at 5.5 s in and 5.5 s out (5.5 breaths/min), finger resting on the pulse sensor, and the belt sensor on my belly on 20 cm leads. It ran the firmware with the new beat detector (commit `9397bc9`). The recording is [data/sample_live_session.csv](data/sample_live_session.csv) (the app's CSV with the columns the figures need). The figures and numbers below come from it, through the same functions the app uses.

![Measured breathing rate settling to the 5.5 breaths/min target after about a minute and staying there, above the heart-rate swing for each of 27 guided breaths](docs/figures/session_overview.svg)

*Measured: the whole 2026-12-09 session. The first 65 s are warm-up and not scored. The 60 s close-up is [at the top](#result).*

| Measure (all measured) | Value |
| --- | --- |
| Recording | 300 s at 25.3 samples/s, guide 5.5 breaths/min |
| Finger on sensor | 100.0% of samples |
| Belt breathing rate after 65 s | median 5.4/min, range 5.4–5.7, mean error 0.06/min against the 5.45 target |
| Beats detected / kept by the filter | 354 / 334 (6% rejected) |
| Median pulse | 71.5 bpm |
| Heart-rate swing per breath | median 27 bpm (middle half 25–29), 27 breaths |

What it shows:

- **The belt tracks breathing.** Once settled, the measured rate stayed within 0.3 breaths/min of the guide for the rest of the session. In the first minute the rate is blank, then settles; that warm-up is shaded in the figure.
- **The heart-rate swing is clear and steady.** Heart rate rises in the guided inhales and falls in the exhales, and the middle half of breaths swung 25–29 bpm. The swing has not been checked against a chest strap or ECG. The simulated [error budget](docs/requirements.md#heart-rate-swing-error-budget) gives the scale of the doubt: beat-timing jitter of 5 to 20 ms rms alone gives a 90th-percentile swing error of 0.7 to 5.4 bpm.
- **The new beat detector fixed most of the pulse noise.** The first session (2026-12-04, SparkFun's `checkForBeat`) lost 45% of beats to the filter; this one lost 6%. The pulse still weakened in the last 30 s, which left one 4 s gap at 262 s.
- **Setup matters as much as code.** An earlier session the same evening went wrong without any code change; see [How I calibrated it](#how-i-calibrated-it).
- **Belt-lead length matters.** With 60 cm leads (three jumpers chained) the belt sensor dropped out 37 times in 150 s. With one 20 cm jumper per wire there were no dropouts.

Make the figures again from any session CSV:

```powershell
.\.venv\Scripts\python.exe tools\plot_session.py data\sample_live_session.csv
```

## Measurement limits

This is an educational prototype, **not a medical device**. It is not a pulse oximeter, an apnea monitor or an ECG.

- The belt measures belly movement, not airflow. Body movement can look like breathing.
- Pulse comes from an optical sensor and a simple beat detector in the firmware. Motion, cold fingers and light leaks cause missed or extra beats, which show up directly in the heart-rate swing.
- SpO₂ is an uncalibrated estimate from the Maxim reference algorithm. Don't use it for any health decision.
- The heart-rate swing is a simple max minus min per breath, not a validated HRV measure.

**Measured:** one session each of resonance, cyclic sighing and power breathing, on one person (above). In the resonance session the belt followed the guide within 0.3 breaths/min after warm-up, and each breath moved the belt 803–1057 counts (about 4–5° of tilt), well inside the 0–4095 range.

**Not yet checked:**
- belt rate against manual breath counts, and pulse against a reference oximeter or chest strap (procedure in the [testing plan](docs/testing_plan.md));
- the 20% beat-filter limit, a common rule not yet checked against a reference on this sensor;
- long exhale, box breathing and breath-hold on real sensors: so far only resonance, cyclic sighing and power breathing have been recorded live.

Breathe comfortably and stop if you feel dizzy. The Power and Train methods include breath holds and can cause fainting: sit or lie down, never practise in or near water, and read the safety notes in [docs/breathing_methods.md](docs/breathing_methods.md) first.

## Try it on Windows (demo, no hardware)

1. Install [Python](https://www.python.org/downloads/windows/) **3.10 or newer** (tested on 3.13). The standard python.org installer includes Tk, which the window needs.
2. Download or clone this folder and keep its subfolders together.
3. Double-click **Launch_Demo.bat**, or open PowerShell in the project folder and run:

   ```powershell
   py -3 app\trainer.py
   ```

4. Pick a method, click **Start breathing** and follow the ring.

The **Demo · simulated** badge stays visible the whole time, and every session is saved as a CSV in **sessions/**.

<img src="docs/demo_preview.png" width="820" alt="The trainer during a demo session: the breathing ring on the left, heart-rate swing and belt breathing rate on the right">

*The Overview in demo mode. The simulated breathing runs at 12/min on purpose, so the measured rate visibly differs from the 5.5 target.*

## Six guided methods

Each method is a timed sequence of phases (inhale, top-up, hold, exhale, rest) that drives the ring. Methods are defined as data in [app/methods.py](app/methods.py), with their steps, evidence and safety notes; sources are in [docs/breathing_methods.md](docs/breathing_methods.md).

| Method | What it is for | Pattern | Main number | Evidence grade (my reading of the studies) |
| --- | --- | --- | --- | --- |
| **Relax** · Resonance breathing | Relaxing; the heart-rate swing is largest near 6 breaths/min | 5.5 s in, 5.5 s out, 10 min | Heart-rate swing | Strong for short-term HRV; moderate for stress and anxiety |
| **Sleep** · Long exhale | A calm wind-down before bed | 4 s in, 6 s out (or 8 s), 10 min | Heart-rate swing | Moderate for calming down; weak for sleep itself |
| **Reset** · Cyclic sighing | Mood reset and calm focus | 2 s in, 1 s top-up sniff, 6 s out, 5 min | Heart-rate swing | Moderate for mood (one small trial) |
| **Focus** · Box breathing | A steady pattern under pressure | 4 s in, hold 4 s, 4 s out, hold 4 s (or 3 s sides), 5 min | Heart-rate swing | Weak–moderate |
| **Power** · Wim Hof-style | Energy and breath-hold practice | 30 breaths, then a hold you end with **Breathe** (capped at 3:00), then a 15 s recovery hold; 3 rounds | Hold time per round | Weak for health claims |
| **Train** · Breath-hold (CO₂ table) | Breath-hold time and CO₂ tolerance | Normal breathing, then a 20–60 s hold; rests shrink from 2:00 to 0:45 over 6 rounds | Hold time per round | Low |
| **Custom** | Your own timing | 2–10 s in, 2–10 s out, 0.5–30 min, set with **Edit timing** | Heart-rate swing | Not graded |

The grades are this project's own reading of the studies listed in [docs/breathing_methods.md](docs/breathing_methods.md), not an official rating and not medical advice.

<details>
<summary>One screenshot per method (demo mode)</summary>

<table>
  <tr>
    <td><img src="docs/screenshots/methods/resonance.png" width="270" alt="Relax: the ring during an inhale"></td>
    <td><img src="docs/screenshots/methods/long-exhale.png" width="270" alt="Sleep: the ring during the long exhale"></td>
    <td><img src="docs/screenshots/methods/cyclic-sighing.png" width="270" alt="Reset: the ring during the 1 s top-up sniff"></td>
  </tr>
  <tr>
    <td align="center"><b>Relax</b> · inhale</td>
    <td align="center"><b>Sleep</b> · long exhale</td>
    <td align="center"><b>Reset</b> · top-up sniff</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/methods/box-breathing.png" width="270" alt="Focus: the ring paused on a 4 s hold"></td>
    <td><img src="docs/screenshots/methods/power-breathing.png" width="270" alt="Power: breath 7 of 30 in round 1, with the Breathe button and safety line"></td>
    <td><img src="docs/screenshots/methods/breath-hold.png" width="270" alt="Train: a timed hold in round 1 of 6"></td>
  </tr>
  <tr>
    <td align="center"><b>Focus</b> · hold</td>
    <td align="center"><b>Power</b> · breath 7 of 30</td>
    <td align="center"><b>Train</b> · timed hold</td>
  </tr>
</table>

*Demo mode. The white outline is the (simulated) belt reading, so you can see whether you are keeping up with the guide.*

</details>

## Inside the app

Every screenshot in this section is from demo mode, with simulated signals.

**1. Learn the method.** **Method guide** opens three pages for the selected method: **How to** (purpose, pattern, steps and cues), **Example** (a looping preview of the ring) and **Science** (the evidence grade, what the studies found, what they do not support, safety and sources).

| How to | Science |
| --- | --- |
| ![Method guide, How to page for Relax: purpose, pattern, steps and cues](docs/screenshots/method_guide_how_to.png) | ![Method guide, Science page for Relax: evidence grade and study results](docs/screenshots/method_guide_science.png) |

**2. Breathe with the guide.** The **Overview** ([screenshot under Try it](#try-it-on-windows-demo-no-hardware)) shows the heart-rate swing per breath and your belt breathing rate against the target. The rate stays blank for the first 20 s while the belt settles; the swing appears after two full guided breaths. Missing or stale data shows a dash, never a made-up number.

**3. Watch the signals.** **Trends** draws heart rate and belly movement on a shared 60-second timeline, with each guided inhale shaded. Beats that fail the 20% filter are hidden and the line breaks there.

**4. Breath holds are gated.** Power and Train can cause fainting, so the first start of each asks you to confirm a safety check. During the hold, the hold timer becomes the main number.

| Safety check | Power, during a hold |
| --- | --- |
| ![Before you start dialog: safety notes and a confirmation box that unlocks Start](docs/screenshots/safety_check.png) | ![Power method during a breath hold, with the hold timer as the main number](docs/screenshots/power_breath_hold.png) |

**5. Review the session.** **Summary** opens when a session ends, with the result of the whole session.

| Trends | Summary |
| --- | --- |
| ![Trends view: heart rate and belt movement over the last 60 seconds, with guided inhales shaded](docs/screenshots/trends.png) | ![Session summary after a 10-minute demo session](docs/screenshots/session_summary.png) |

## Connect real sensors

1. Buy the parts in [the bill of materials](hardware/bom.md): seven Amazon.ca items, **$104.45 CAD** before tax for stages 1–3, including spares and solder. These are cart prices from November 29, 2026. Planning ranges by build stage are in [the budget](docs/budget.md).
2. Follow [the wiring and belt guide](hardware/wiring.md), including the 3.3 V logic check. Two other guides are web pages. Download the repo, then double-click **docs/wiring_bom.html** (wiring diagram and a shopping list you can tick off) or **docs/assembly_guide.html** (step-by-step build with drawings, checklists and multimeter checks).
3. Upload [the ESP32 firmware](firmware/README.md).
4. Install the one USB dependency in a local virtual environment:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
   .\.venv\Scripts\python.exe app\trainer.py
   ```

   **Launch_Demo.bat** uses `.venv` automatically when it exists.

5. Close the Arduino Serial Monitor. Click **Sensor setup**, pick the ESP32's port and click **Connect USB**. USB adapters are listed first: COM3 on Windows, `/dev/cu.usbserial-…` on a Mac.

   <img src="docs/screenshots/sensor_setup.png" width="300" alt="Sensor setup dialog with a port list, Refresh, Connect USB and Use demo">

6. Rest a finger lightly on the MAX30102. Strap the GY-6500 flat on the belly, X arrow toward your head. Keep still.
7. Pulse appears after about 3 beats. Breathing rate takes 20 s of settling plus a few breaths, up to about a minute at slow rates. Every session is saved to **sessions/** when you press Start.

See [app usage and troubleshooting](app/README.md) for the controls, CSV columns and common problems.

## Project layout

```text
breathing-biofeedback-trainer/
├── Launch_Demo.bat            Double-click to run (uses .venv if present)
├── app/
│   ├── trainer.py             Tk window, chart and CSV recording
│   ├── core.py                Protocol, device clock, session timing, pulse, breath and RSA calculations
│   ├── methods.py             The six breathing methods: steps, evidence, sources, safety
│   ├── sources.py             Demo generator and USB serial reader thread
│   ├── assets/                Breathing-ring artwork and icons, made by me
│   └── requirements.txt       pyserial only; not needed for demo
├── data/                      Real session recordings (three methods, plus the first session) and their column units (README.md)
├── tools/
│   ├── plot_session.py        Figures and numbers from a session CSV (standard library only)
│   ├── plot_methods.py        Calibration and cyclic sighing / power breathing figures
│   └── hr_swing_budget.py     Simulated heart-rate swing error budget in docs/requirements.md
├── firmware/                  ESP32 sketch and pinned PlatformIO build
├── hardware/
│   ├── bom.md                 Parts chosen, prices and purpose of each
│   ├── wiring.md              ESP32, MAX30102 and GY-6500 belt assembly
│   └── model/                 Blender and SolidWorks scripts that build and animate the 3D model, and its .glb export
├── docs/                      Requirements, methods, testing plan, verification, 3D model, guides (index in docs/README.md)
│   ├── figures/               Real-session figures, the wiring diagram, the 3D model renders and the animation
│   └── screenshots/           App screenshots (demo mode), one per method in methods/
├── tests/                     Unit, serial, GUI, stress and figure tests
├── sessions/                  Your own session CSVs (not committed)
└── CHANGELOG.md               What changed, by date
```

## Developer checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

On macOS or Linux: `python3 -m venv .venv && .venv/bin/python -m pip install -r app/requirements.txt && .venv/bin/python -m unittest discover -s tests` (CI runs the suite on Ubuntu).

- The GUI tests need a desktop display, and the 4 serial tests need pyserial; without them those tests are skipped, not failed. The 64-test count is with both.
- The stress test takes about 25 s.
- The firmware builds with `.\.venv\Scripts\pio.exe run -d firmware` after `.\.venv\Scripts\python.exe -m pip install platformio`. The first build downloads the ESP32 toolchain (about 5 min).
- GitHub Actions runs the tests on Ubuntu and Windows with Python 3.13, and the same firmware build, on every push (`.github/workflows/ci.yml`).
