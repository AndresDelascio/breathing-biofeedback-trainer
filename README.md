# Breathing Biofeedback Trainer

[![CI](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml)

A guided breathing trainer I designed and built. A microcontroller (ESP32) reads a motion sensor strapped to the belly and an optical pulse sensor under a fingertip. A Python desktop app shows whether you are keeping to the guided pace and how your heart rate rises and falls with each breath. A demo mode runs the whole app without any hardware. It is an educational prototype, **not a medical device**.

**Status:**
- **Software:** done and covered by 63 automated tests.
- **Firmware:** flashed to the ESP32 on 2026-12-01.
- **Hardware:** sensor headers soldered; the ESP32 and both sensors are wired on a breadboard.
- **Real use:** tested in one 5-minute session on myself on 2026-12-04; results are [below](#results-from-a-real-session).

## Result

**Measured, one 5-minute session on myself (2026-12-04), guide at 6 breaths/min:** after a 65 s warm-up, the breathing rate measured by the belly sensor stayed within 0.2 breaths/min of the guide (mean error 0.07/min). The heart-rate swing per breath had a median of 24 bpm across 25 breaths. The pulse signal is noisy: the filter rejected 45% of detected beats, and the swing has not been checked against a chest strap or ECG.

![Heart rate rising in most shaded guided inhales and falling in the exhales, above the belly movement following the guide, over 60 seconds of the real session](docs/figures/session_window.svg)

*Measured: 60 s of the 2026-12-04 session. Shaded bands are guided inhales. Not checked against a reference device.*

| At a glance | |
| --- | --- |
| **Measured** | One 5-minute session on one person: belt breathing rate, pulse, heart-rate swing, and breath size against the tilt scale ([details](#results-from-a-real-session)) |
| **Simulated** | Breath-detector stress test and the heart-rate swing error budget |
| **Assumed** | The 20% beat filter |
| **Not yet checked** | Belt rate against manual breath counts; pulse against a chest strap or reference oximeter; the six methods on real sensors |

**Where to look next:** [requirements and error budget](docs/requirements.md) · [test evidence](docs/verification.md) · [raw session data](data/README.md) · [firmware](firmware/esp32_biofeedback/esp32_biofeedback.ino) · [all docs](docs/README.md)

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

A Blender model of the prototype as built: the ESP32 and the MAX30102 on the breadboard, and the GY-6500 on its belt at the navel, wired back on long leads.

![Overview: the GY-6500 belt on a torso, its four leads taped together and running to the breadboard with the ESP32 and the MAX30102](docs/figures/hardware_model_overview.jpg)

| Breadboard | Belt sensor (strap hidden) |
| --- | --- |
| ![ESP32 and MAX30102 on the breadboard with the four bus wires](docs/figures/hardware_model_breadboard.jpg) | ![GY-6500 with its header and the four leads](docs/figures/hardware_model_belt.jpg) |

The script builds everything, so the model can be rebuilt or changed without opening Blender:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python hardware/model/build_model.py
```

It writes the three renders above and [`hardware/model/breathing_trainer_hardware.glb`](hardware/model/breathing_trainer_hardware.glb), which opens in Blender or any glTF viewer. Limits:

- Board and breadboard sizes are nominal vendor dimensions, not measured.
- Layout follows photos of the real build. Which wire colour carries which signal, and which way the ESP32 faces, could not be read from the photos, so they are assumed; [hardware/wiring.md](hardware/wiring.md) is the reference for the connections.
- The MAX30102 sits across the centre channel so no two of its pins share a row; on the real board it sits in the top half.
- The belt leads are drawn as photographed: several jumpers joined end to end with tape, longer than the 20 cm leads in the wiring guide.

The same model is also built as a SolidWorks 2026 assembly, one part per board, with the same dimensions and the same assumptions. Here the belt is off the body, lying flat on the desk beside the breadboard, so the whole build and all four GY-6500 leads are visible:

| Overview | Top |
| --- | --- |
| ![SolidWorks assembly: belt strap on the desk with the GY-6500, four leads to the breadboard with the ESP32 and MAX30102](docs/figures/hardware_cad_overview.jpg) | ![SolidWorks top view: strap, leads and breadboard](docs/figures/hardware_cad_top.jpg) |

| Breadboard | ESP32 |
| --- | --- |
| ![SolidWorks: ESP32 and MAX30102 on the breadboard](docs/figures/hardware_cad_breadboard.jpg) | ![SolidWorks: ESP32 close-up with its I2C jumpers](docs/figures/hardware_cad_esp32.jpg) |

| GY-6500 on the strap | Belt leads into the breadboard |
| --- | --- |
| ![SolidWorks: GY-6500 with its header, DuPont housings and leads](docs/figures/hardware_cad_belt.jpg) | ![SolidWorks: the four belt leads landing on the breadboard](docs/figures/hardware_cad_leads.jpg) |

[`hardware/model/build_solidworks.py`](hardware/model/build_solidworks.py) drives SolidWorks through its COM API, so it needs Windows, SolidWorks and `pywin32` in the venv (a dev tool, not an app dependency). It takes about 8 minutes:

```powershell
.\.venv\Scripts\python.exe -m pip install pywin32
.\.venv\Scripts\python.exe hardware\model\build_solidworks.py
```

It writes the parts and `breathing_trainer.SLDASM` to `hardware/model/solidworks/`, a STEP export at `hardware/model/breathing_trainer_hardware.step` (both rebuilt locally, not committed) and the six views above at 3000 x 1800 px.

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

**Software tests:** 63 automated tests, all passing on Windows 11 with Python 3.13 (see [verification](docs/verification.md)). GitHub Actions runs them on Ubuntu and Windows, and builds the firmware, on every push. They cover:
- the protocol parser and the device clock;
- the guide timing and the six methods (phase order, round holds, the safety check, the session CSV and the summary);
- the serial reader, through pyserial's `loop://` port;
- the breath detector, including a shallow tilt case;
- the heart-rate swing, including 3% missed beats and a split extra beat;
- the full window in demo mode;
- the real-session figures and numbers above.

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

On 2026-12-04 I did one 5-minute session on myself: guide at 4 s in and 6 s out (6 breaths/min), finger resting on the pulse sensor, and the belt sensor on my belly on 20 cm leads. The recording is [data/sample_live_session.csv](data/sample_live_session.csv) (the app's CSV with the columns the figures need). The figures and numbers below come from it, through the same functions the app uses.

![Measured breathing rate settling to the 6 breaths/min target after about a minute and staying there, above the heart-rate swing for each of 25 guided breaths](docs/figures/session_overview.svg)

*Measured: the whole 2026-12-04 session. The first 65 s are warm-up and not scored. The 60 s close-up is [at the top](#result).*

| Measure (all measured) | Value |
| --- | --- |
| Recording | 295 s at 25.2 samples/s, guide 6 breaths/min |
| Finger on sensor | 99.4% of samples |
| Belt breathing rate after 65 s | median 6.0/min, range 5.8–6.2, mean error 0.07/min against the 6.0 target |
| Beats detected / kept by the filter | 355 / 195 (45% rejected) |
| Median pulse | 71.7 bpm |
| Heart-rate swing per breath | median 24 bpm (middle half 18–31), 25 breaths |

What it shows:

- **The belt tracks breathing.** Once settled, the measured rate stayed within 0.2 breaths/min of the guide for the rest of the session. In the first minute the rate is blank, then settles from high readings; that warm-up is shaded in the figure.
- **The heart-rate swing is visible.** Heart rate rises in most guided inhales and falls in the exhales, which is the effect the trainer is built to show.
- **The pulse signal is noisy.** The filter rejected 45% of detected beats as missed or extra beats, and the gaps show in the close-up. The 24 bpm swing has not been checked against a chest strap or ECG, so treat it as a rough number. The simulated [error budget](docs/requirements.md#heart-rate-swing-error-budget) shows why: beat-timing jitter of 5 to 20 ms rms alone gives a 90th-percentile swing error of 0.7 to 5.4 bpm, and this detector's jitter is not known. Steadier finger contact and a better beat detector are the next things to improve.
- **Belt-lead length matters.** With 60 cm leads (three jumpers chained) the belt sensor dropped out 37 times in 150 s. With one 20 cm jumper per wire there were no dropouts in this session.

Make the figures again from any session CSV:

```powershell
.\.venv\Scripts\python.exe tools\plot_session.py data\sample_live_session.csv
```

## Measurement limits

This is an educational prototype, **not a medical device**. It is not a pulse oximeter, an apnea monitor or an ECG.

- The belt measures belly movement, not airflow. Body movement can look like breathing.
- Pulse comes from an optical sensor and SparkFun's simple beat detector. Motion, cold fingers and light leaks cause missed or extra beats, which show up directly in the heart-rate swing.
- SpO₂ is an uncalibrated estimate from the Maxim reference algorithm. Don't use it for any health decision.
- The heart-rate swing is a simple max minus min per breath, not a validated HRV measure.

**Measured:** one 5-minute session on one person (above). The belt followed the guide within 0.2 breaths/min after warm-up. In the same recording each breath moved the belt 590–1004 counts (about 3–5° of tilt), so the tilt scale of 200 counts/degree keeps breaths well inside the 0–4095 range.

**Not yet checked:**
- belt rate against manual breath counts, and pulse against a reference oximeter or chest strap (procedure in the [testing plan](docs/testing_plan.md));
- the 20% beat-filter limit, a common rule not yet checked against a reference on this sensor;
- the six methods on real sensors: so far only paced 4 s/6 s breathing has been recorded live.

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
├── data/                      One real session recording and its column units (README.md)
├── tools/
│   ├── plot_session.py        Figures and numbers from a session CSV (standard library only)
│   └── hr_swing_budget.py     Simulated heart-rate swing error budget in docs/requirements.md
├── firmware/                  ESP32 sketch and pinned PlatformIO build
├── hardware/
│   ├── bom.md                 Parts chosen, prices and purpose of each
│   ├── wiring.md              ESP32, MAX30102 and GY-6500 belt assembly
│   └── model/                 Blender and SolidWorks scripts that build the 3D model, and its .glb export
├── docs/                      Requirements, methods, testing plan, verification, guides (index in docs/README.md)
│   ├── figures/               Real-session figures, the wiring diagram and the 3D model renders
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

- The GUI tests need a desktop display, and the 4 serial tests need pyserial; without them those tests are skipped, not failed. The 63-test count is with both.
- The stress test takes about 25 s.
- The firmware builds with `.\.venv\Scripts\pio.exe run -d firmware` after `.\.venv\Scripts\python.exe -m pip install platformio`. The first build downloads the ESP32 toolchain (about 5 min).
- GitHub Actions runs the tests on Ubuntu and Windows with Python 3.13, and the same firmware build, on every push (`.github/workflows/ci.yml`).
