# Breathing Biofeedback Trainer

[![CI](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml)

**A breathing guide that checks whether you are actually following it.** An ESP32 reads a tilt sensor strapped to the belly and an optical pulse sensor under a fingertip; a Python app paces your breathing and shows how your heart rate rises and falls with each breath. Designed, built and tested on myself by Andres Delascio, Mechanical Engineering Graduate. An educational prototype, **not a medical device**.

**Engineering portfolio:** [the whole project in 31 pages (PDF)](docs/portfolio/Andres_Delascio_Breathing_Trainer_Portfolio.pdf) · [2-page summary (PDF)](docs/portfolio/Andres_Delascio_Breathing_Trainer_Summary.pdf)

**Build files:** [SolidWorks and STEP files](docs/hardware.md#cad-files) · [drawings (PDF)](docs/drawings/breathing_trainer_drawings.pdf) · [bill of materials](hardware/bom.md) · [wiring](hardware/wiring.md) · [firmware](firmware/esp32_biofeedback/esp32_biofeedback.ino)

<p align="center">
  <img src="docs/figures/build_in_use.jpg" width="23%" alt="The prototype in use: a belt around the belly with the tilt sensor on it, four leads to a breadboard on the desk, and a fingertip resting on the pulse sensor next to the ESP32">
  <img src="docs/figures/app_live.gif" width="46%" alt="The app during a live session: the breathing ring on the left, and on the right the last 60 seconds of heart rate and belt movement, with guided inhales shaded and a Live USB sensor badge at the top">
  <a href="https://www.linkedin.com/feed/update/urn:li:activity:7539756111932030977/"><img src="docs/figures/video_poster.jpg" width="26%" alt="Project video on LinkedIn. Frame shown: belt at 5.4 breaths per minute against a 5.5 guide, above the belt signal rising in each guided inhale"></a>
</p>

**[Project video on LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7539756111932030977/)** (73 s, narrated).

*Left: the breadboard prototype in use, belt on and fingertip on the pulse sensor. Centre: the app on the real sensors (screen recording, 2026-12-13, at the start of a session that is not in the repo; the scored numbers below come from the 2026-12-09 recording in [data/](data/README.md)). Right: a frame from the video.*

**Result (measured, one 5-minute session on myself, 2026-12-09, guide at 5.5 breaths/min):** after a 65 s warm-up the belt read a median of **5.4 breaths/min**, and heart rate rose and fell with each breath by a median of **27 bpm**. My own beat detector and a steadier setup cut the beats the app rejects from 45% (2026-12-04) to 6%, one session each. Not yet checked against a chest strap or ECG ([full results](#results-from-a-real-session), [what went wrong first](#three-things-that-went-wrong-and-what-fixed-them)).

![Heart rate rising in most shaded guided inhales and falling in the exhales, above the belly movement following the guide, over 60 seconds of the real session](docs/figures/session_window.svg)

*Measured: 60 s of the 2026-12-09 session. Shaded bands are guided inhales. Not checked against a reference device.*

| At a glance | |
| --- | --- |
| **Measured** | Eight live recordings on one person, 2026-12-04 to 2026-12-16 ([all of them](#every-recording)). The scored numbers come from three methods with one published session each, plus an earlier paced session (4 s in, 6 s out): belt breathing rate, pulse, heart-rate swing, and breath size against the tilt scale ([results](#results-from-a-real-session), [methods](#results-across-methods)) |
| **Simulated** | Breath-detector stress test and the heart-rate swing error budget |
| **Assumed** | The 20% beat filter |
| **Not yet checked** | Belt rate against manual breath counts; pulse against a chest strap or reference oximeter; long exhale, box breathing and breath-hold on real sensors |

**Jump to:** [start to finish](#from-start-to-finish) · [what I built](#what-i-built) · [three things that went wrong](#three-things-that-went-wrong-and-what-fixed-them) · [results](#results-from-a-real-session) · [every recording](#every-recording) · [engineering](#engineering) · [limits](#measurement-limits-and-what-is-next) · [run the demo](#try-the-demo-on-windows-no-hardware) · [all docs](docs/README.md)

## Why

A breathing app that only sets the pace cannot tell whether you follow it. Slow breathing near 6 breaths/min makes heart rate rise on each inhale and fall on each exhale (respiratory sinus arrhythmia, RSA), and that **heart-rate swing** grows when the breathing is slow and steady. So the trainer measures both sides of the loop:

1. **It guides.** A ring grows as you breathe in and shrinks as you breathe out, paced by the method you pick ([six methods](docs/app_guide.md#six-guided-methods)).
2. **It measures.** A GY-6500 (MPU-6500) accelerometer on the belly measures your real breathing rate. A thin outline on the ring shows your breathing against the guide.
3. **It feeds back.** A MAX30102 optical sensor times every heartbeat. The app shows the heart-rate swing for each breath and a summary when the session ends.

Most low-cost trainers show only an animation or a fingertip SpO₂ number, but a healthy person reads 95–99% SpO₂ at rest whatever they do, so that number gives no feedback about breathing.

<p align="center">
  <img src="docs/figures/loop.svg" width="60%" alt="The guide sets the pace and you breathe; two sensors read your belly and pulse; the app compares the two and shows your real breathing and pulse back to you. A pacing-only app stops after setting the pace">
</p>

*Diagram: a pacing-only app stops at the first step. The sensors and the app close the loop.*

## From start to finish

![Timeline from 23 November to 27 December 2026: design, build, measure and fix, then document and publish](docs/figures/timeline.svg)

*Dates from the commit history and the session files.*

The [engineering portfolio](docs/portfolio/Andres_Delascio_Breathing_Trainer_Portfolio.pdf) tells the same story in 31 pages: the requirements, the parts and wiring, the build photos and CAD, how each signal is processed, what went wrong, and the data from every session.

[![Four pages of the engineering portfolio: the cover, the system diagram, the first problem and the main result](docs/figures/portfolio_preview.jpg)](docs/portfolio/Andres_Delascio_Breathing_Trainer_Portfolio.pdf)

## What I built

**What I did:** wrote the requirements and acceptance checks first ([one page](docs/requirements.md)); chose the parts; soldered the sensor headers and wired the prototype; wrote the ESP32 firmware, including its own beat detector and a register-level IMU driver; wrote the Python app and its 64 automated tests; modelled the build in Blender and SolidWorks with two drawing sheets; and recorded and analysed the sessions on myself.

**Status:**
- **Software:** done and covered by 64 automated tests, run in CI on Ubuntu and Windows with the firmware build.
- **Firmware:** flashed to the ESP32 on 2026-12-01; beat detector replaced on 2026-12-09.
- **Hardware:** breadboard prototype, sensor headers soldered, ESP32 and both sensors on one I²C bus.
- **Real use:** eight live recordings on myself from 2026-12-04 to 2026-12-16: one paced at 4 s in and 6 s out, four of resonance breathing, one of cyclic sighing and two of power breathing ([table](#every-recording)).

![System overview: two sensors feed the ESP32 firmware, which streams JSON over USB to the Python app, which shows the guide, readings and chart and records CSV](docs/system_overview.svg)

*Two sensors on one I²C bus, one ESP32, one USB cable, one Python app.*

| Part | Role | Interface | Settings |
| --- | --- | --- | --- |
| ESP32 DevKit (ESP32-WROOM-32) | Reads both sensors, timestamps every sample, streams to the laptop | USB serial at 115200 baud; I²C master on GPIO21 (SDA) and GPIO22 (SCL) | 3.3 V logic |
| MAX30102 optical sensor | Fingertip pulse: red and infrared light reflected through the skin | I²C at 0x57, 400 kHz | 400 samples/s averaged by 4 on the chip to 100/s, 18-bit ADC, 411 µs LED pulse |
| GY-6500 (MPU-6500 6-axis IMU) | Breathing: the accelerometer measures how the belly tilts as it rises and falls | I²C at 0x68 (or 0x69) | ±2 g range, on-chip ~5 Hz low-pass filter, read at 25 Hz |

Parts cost **$104.45 CAD** before tax with spares, at listed prices ([bill of materials](hardware/bom.md)).

<p align="center">
  <img src="docs/figures/build_wired.jpg" width="80%" alt="Top view of the prototype: the ESP32 and the MAX30102 with lit LEDs on a breadboard, four coloured leads running to the GY-6500 on the belt">
</p>

*The prototype from above: the ESP32 and the MAX30102 (LEDs lit) on the breadboard, and four leads to the GY-6500 on the belt.*

![Wiring: the ESP32's 3V3, GND, GPIO21 (SDA) and GPIO22 (SCL) run to both the MAX30102 at 0x57 and the GY-6500 at 0x68; the GY-6500 is on 20 cm leads](docs/figures/wiring.svg)

*Both sensors share one I²C bus, so the build is four wires plus the USB cable. Drawn from [hardware/wiring.md](hardware/wiring.md); a dot means connected.*

### 3D model and drawings

![Animated 3D model: a seated figure wearing the belt reaches over and puts a finger on the pulse sensor; the heart rate appears and flashes on each beat while a label beside the strap shows breathing in or out and the breathing rate](docs/figures/person_animation.gif)

*Real data on a Blender model of the build: two guided breaths from the 2026-12-09 session. The belly follows the belt sensor (motion scaled up to be visible), the heart flashes on each detected beat, and the rates are the app's live readings. The figure and the reach to the sensor are staged. [How it is made](docs/hardware.md#animation-from-a-real-session).*

![SolidWorks assembly: the belt lying on the desk, its four leads running to the breadboard](docs/figures/hardware_cad_overview.jpg)

*SolidWorks assembly of the build, built by a script from nominal vendor dimensions and laid out from photos of the real build.*

Two A3 drawing sheets come from the same assembly ([PDF](docs/drawings/breathing_trainer_drawings.pdf)): the assembly with item balloons and the parts list, and the breadboard pin layout at 1:1. Every dimension is tagged with its source ([S] standard, [V] vendor listing, [E] estimate), and they are nominal model dimensions, not caliper measurements. The Blender model, more views and how to rebuild everything are in [docs/hardware.md](docs/hardware.md). The SolidWorks parts, assembly and drawing, and a STEP file, are committed: [CAD files](docs/hardware.md#cad-files) says what each one is and how to open it without SolidWorks.

## Three things that went wrong, and what fixed them

All measured on my own build. Each fix is in the repo; the numbers are from the files linked.

| Problem | Cause | Fix | Result |
| --- | --- | --- | --- |
| **Belt sensor dropped out.** With 60 cm leads (three jumpers chained) the belt sensor dropped out 37 times in 150 s. | Likely the long I²C wires at the 400 kHz clock, which can fail (cause not isolated). | One 20 cm jumper per wire. | No dropouts in a 5-minute session ([wiring.md](hardware/wiring.md)). |
| **Heart-rate trace was noisy.** The app's 20% filter rejected 45% of detected beats (2026-12-04). | My first sketch used SparkFun's `checkForBeat` and timed each beat when the sensor buffer was read, which clumped beat times into the read bursts. | My own beat detector in the firmware, timed by sample count (10 ms each). | 6% rejected in the 2026-12-09 session ([firmware](#firmware-c-arduino-framework-platformio)). The steadier setup in the next row also helped, and the two sessions differ in pace and sensor settings, so the detector does not get all of the credit. |
| **Belt read 10.6 breaths/min against a 5.5 guide** in the first session on 2026-12-09, and the pulse faded to about a tenth of its size. | Setup, not code: shifting in the chair moved the belt more than a breath did. | Warm hands, a lightly resting fingertip, a supported forearm, a tighter belt, sitting still. Same code. | In a session started 13 minutes later: 5.4 breaths/min against 5.5, 6% of beats rejected. |

![Top: the belt reading over the whole 5-minute session, every breath well inside the 0 to 4095 sensor range. Bottom: the same 60 seconds of heart rate with the old and the new beat detector; the old one scatters and loses many beats, the new one draws a smooth rise and fall with each guided breath](docs/figures/calibration.svg)

*Measured. Top: raw belt counts for the 2026-12-09 session against the sensor's range. Bottom: heart rate from 120 to 180 s with the old detector (2026-12-04) and the new one (2026-12-09); amber dots are beats the app's 20% filter rejected.*

Two more checks on the same recordings:

- **Tilt scale.** The firmware sends belly tilt on a 0–4095 scale centred at 2048, at 200 counts per degree (`IMU_COUNTS_PER_DEG`). In the 2026-12-09 session each guided breath moved the belt 803–1061 counts (about 4–5° of tilt) and nothing clipped, so there is room for deeper breaths and posture drift.
- **Belt rate against the guide.** With the guide at a known 5.5 breaths/min, the belt rate had a median of 5.4/min and a mean error of 0.06/min after the 65 s warm-up. This checks the whole chain (sensor, firmware, breath detector), not yet against manual counts.

## Results from a real session

On 2026-12-09 I did a 5-minute resonance session on myself: guide at 5.5 s in and 5.5 s out (5.5 breaths/min), finger resting on the pulse sensor, and the belt sensor on my belly on 20 cm leads. It ran the firmware with the new beat detector (commit `9397bc9`). The recording is [data/sample_live_session.csv](data/sample_live_session.csv), and the figures and numbers come from it through the same functions the app uses; `tests/test_plot_session.py` checks them.

![Measured breathing rate settling to the 5.5 breaths/min target after about a minute and staying there, above the heart-rate swing for each of 27 guided breaths](docs/figures/session_overview.svg)

*Measured: the whole 2026-12-09 session. The first 65 s are warm-up and not scored.*

| Measure (all measured) | Value |
| --- | --- |
| Recording | 300 s at 25.3 samples/s, guide 5.5 breaths/min |
| Finger on sensor | 100.0% of samples |
| Belt breathing rate after 65 s | median 5.4/min, range 5.4–5.7, mean error 0.06/min against the 5.45 target |
| Beats detected / kept by the filter | 354 / 334 (6% rejected) |
| Median pulse | 71.5 bpm |
| Heart-rate swing per breath | median 27 bpm (middle half 25–29), 27 breaths |

- **The belt tracks breathing.** Once settled, the measured rate stayed within 0.3 breaths/min of the guide for the rest of the session.
- **The heart-rate swing is clear and steady.** The middle half of breaths swung 25–29 bpm. Not checked against a chest strap or ECG; the simulated [error budget](docs/requirements.md#heart-rate-swing-error-budget) puts the 90th-percentile swing error at 0.7–5.4 bpm for 5–20 ms of beat-timing jitter.
- **The pulse still weakened in the last 30 s**, which left one 4 s gap at 262 s.

```powershell
.\.venv\Scripts\python.exe tools\plot_session.py data\sample_live_session.csv
```

## Results across methods

After resonance breathing I tried two of the faster methods. Each row is one session on myself; all numbers are measured.

| Method and guide | Session | Result |
| --- | --- | --- |
| **Resonance**: 5.5 s in, 5.5 s out (5.5 breaths/min) | 2026-12-09, 5 min | Belt rate 5.4/min. Heart-rate swing median 27 bpm over 27 breaths. 6% of beats rejected. |
| **Cyclic sighing**: 2 s in, 1 s top-up sniff, 6 s out (6.7 breaths/min) | 2026-12-10, 3 min | Heart rate rose and fell once per breath (6.7 cycles/min, the same as the guide). Swing median 22 bpm (middle half 18–27) over 19 breaths. 19% of beats rejected. |
| **Power breathing** (Wim Hof-style): 30 fast breaths, then a hold, 2 rounds | 2026-12-10, 8 min | Belt rate 20.0/min against the 20/min guide. Heart rate median 93 bpm while breathing fast, 75 bpm in the holds. First hold 123 s. 15% of beats rejected. |

![Cyclic sighing: heart rate climbing through each inhale and top-up sniff and falling through the long exhale, above the belly movement with its small second rise for the top-up](docs/figures/cyclic_sighing.svg)

*Measured: 60 s of the 2026-12-10 cyclic sighing session. The brighter band is the 1 s top-up sniff.*

![Power breathing: heart rate near 100 bpm during each block of 30 fast breaths and dropping to about 75 bpm in the holds that follow, above the belly movement, fast during breathing and flat in the holds](docs/figures/power_breathing.svg)

*Measured: the whole 2026-12-10 power breathing session, two rounds.*

Limits of these two sessions:

- **Cyclic sighing:** the belt rate the app showed read high (median 7.7/min against 6.7), because the top-up sniff makes a second small rise that the breath detector sometimes counts as a breath. I have left the detector's tuned 30% threshold alone for now, since it works for the other methods.
- **Power breathing:** I planned 3 rounds and stopped after 2. The end of the second hold was not marked in the recording, so only the first hold time is reported. Round by round, the median heart rate went from 100 bpm (fast breathing) to 79 bpm (hold) in round 1, and from 90 to 74 bpm in round 2. The SpO₂ estimate dipped during the holds, but it is uncalibrated, so it is not reported as a result.
- One published session per method, one person, no reference device.

```powershell
.\.venv\Scripts\python.exe tools\plot_methods.py
```

### Every recording

The results above come from the sessions worth scoring. These are all of them, including the ones that went badly. One recording is left out of the table: a 16 s start with no finger on the pulse sensor.

![One bar per recording, drawn to the same time scale, with a mark for every beat the filter rejected and shading for the breath holds](docs/figures/sessions_strip.svg)

*Measured: every live recording, including the 16 s start, on one time scale. Each orange mark is a rejected beat.*

| Date and method | Length | Belt against the guide (breaths/min) | Beats rejected | Median pulse | What it shows |
| --- | --- | --- | --- | --- | --- |
| 2026-12-04, paced 4 s in, 6 s out | 5 min | 6.0 against 6.0 | 45% | 72 bpm | First session, old beat detector |
| 2026-12-09, resonance | 5 min | 10.6 against 5.5 | 10% | 75 bpm | Shifting in the chair moved the belt more than breathing did |
| 2026-12-09, resonance | 85 s | belt not sensing | 10% | 69 bpm | Stopped early |
| 2026-12-09, resonance | 5 min | 5.4 against 5.5 | 6% | 72 bpm | The published result |
| 2026-12-10, cyclic sighing | 3 min | 7.7 against 6.7 | 19% | 80 bpm | The top-up sniff is sometimes counted as a breath |
| 2026-12-10, power breathing | 8 min, 2 rounds | 20.0 against 20 | 15% | 86 bpm | First hold 123 s |
| 2026-12-13, resonance | 46 s | still settling | 8% | 62 bpm | Stopped after 4 breaths; the app capture at the top is from this one |
| 2026-12-16, power breathing | 7 min, 2 rounds | 20.2 against 20 | 19% | 85 bpm | First hold 94 s; paused for 89 s in round 2 |

*Measured on one person. The belt column is the median rate the app showed; there was no manual count or reference device. The recordings from 2026-12-13 and 2026-12-16, and the first two resonance attempts, are not in the repo; the other four are in [data/](data/README.md).*

## Engineering

About 2,700 lines of Python and 370 lines of C++, with 1,200 lines of tests.

### Firmware (C++, Arduino framework, PlatformIO)

[firmware/esp32_biofeedback](firmware/esp32_biofeedback/esp32_biofeedback.ino) runs two loops on the ESP32's millisecond clock:

- **Pulse at 100 Hz.** The MAX30102 samples at 400 Hz and averages 4 readings into each one it stores. The firmware drains that buffer and runs its own beat detector on the infrared signal: a 4 Hz low-pass, then the steepest point of each pulse upstroke, refined between samples with a parabola. Beats are timed by sample count (10 ms each), not by when the buffer is read, which used to clump beat times into the read bursts. On a 71 s finger check (2026-12-09) no beat interval broke the app's 20% rule, against 31% with SparkFun's `checkForBeat` on the 2026-12-04 session. (That 31% is the 20% rule alone; the 45% quoted for the same session also counts the beat after each failed one, which the app drops too.) Finger contact is an infrared level window with a 2 s settle time, and only beat intervals of 300–2000 ms (30–200 bpm) are accepted. A beat is sent the moment it is found, so slowing the output to 25 Hz never hides one.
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

### Design decisions

| Decision | Why |
| --- | --- |
| Accelerometer tilt, not a stretch cord | A stretch cord creeps for minutes; tilt from gravity does not. Tilt is sent on the old belt's 0–4095 scale, so the tuned detector needed no change. |
| Heart rate per beat, not SpO₂, is the headline | RSA is what paced breathing changes, and the firmware already sends every beat interval. SpO₂ is still shown, labelled experimental. |
| Algorithms run on the device clock | Each packet carries the ESP32's `t_ms`, so USB timing jitter never reaches the breath or beat maths. |
| Breaths are found cycle by cycle | The first version used fixed thresholds and went blank on realistic breathing. The adaptive version is tested below. |
| Target pace and measured rate are kept fully separate | Showing the target as a "measurement" would be lying. The breathing rate comes only from the belt. |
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

<details>
<summary><b>Breath detector stress test</b> (simulated signals, not measured)</summary>

Each cell is a 10-minute simulated session with human-like variation: per-breath period jitter (CV), ±25% breath size, a 40:60 inhale:exhale ratio, slow belt drift and sighs. A cell reads *shown / MAE*: the share of time a rate is displayed after warm-up, and the mean error in breaths/min.

| Case | 6/min | 12/min | 18/min |
| --- | --- | --- | --- |
| Near-sine (CV 5%) | 100% / 0.10 | 100% / 0.26 | 100% / 0.35 |
| Typical (CV 15%) | 100% / 0.27 | 100% / 0.48 | 100% / 0.81 |
| Variable (CV 25%) | 98% / 0.49 | 100% / 1.01 | 100% / 1.39 |
| CV 15% + drift 0.3× breath size | 100% / 0.26 | 100% / 0.48 | 100% / 0.81 |
| CV 15% + drift 1× breath size | 62% / 0.38 | 99% / 0.53 | 100% / 0.82 |
| CV 15% + one sigh/min | 97% / 0.30 | 100% / 0.66 | 100% / 0.85 |

The first version of the detector showed a rate only 26–82% of the time on the same cases, and 0% with drift. The table is also a test (`tests/test_breathing_stress.py`): it fails if a case drops below 95% shown or above 1 breath/min MAE. The most irregular case (CV 25%) is allowed an error of 10% of the rate instead, so 1.2 at 12/min and 1.8 at 18/min. Known limit: at 6/min, drift as large as the breath itself still hides some breaths (62%, gated at a 50% floor so it can't silently get worse). Regenerate the table with:

```powershell
.\.venv\Scripts\python.exe tests\test_breathing_stress.py
```

</details>

### What this project shows

| Skill | Where it is in this project |
| --- | --- |
| Requirements before build | Numbered requirements, acceptance checks and an error budget written first, traced to tests |
| Sensor bring-up from a datasheet | MPU-6500 driven register by register; MAX30102 LED, sample-rate and ADC settings |
| Orientation from an accelerometer | Tilt from `atan2`, posture baseline removal, angle wrapping |
| Embedded real-time firmware | Two fixed-rate loops on one MCU, immediate beat events, recovery from unplugged sensors |
| Device-to-host protocol | Versioned JSON lines, device timestamps mapped onto host time |
| Signal processing on noisy data | Own beat detector, adaptive breath detection, beat rejection, per-breath heart-rate swing |
| Debugging on real hardware | Lead length, beat timing and sensor setup each found from a recording and fixed |
| CAD and drawings | Blender and SolidWorks models built by script; two A3 drawing sheets with a parts list and source-tagged dimensions |
| Verification | Requirements traced to tests, a simulated stress table, real sessions, CI on two operating systems plus the firmware build |

## Measurement limits and what is next

This is an educational prototype, **not a medical device**. It is not a pulse oximeter, an apnea monitor or an ECG.

- The belt measures belly movement, not airflow. Body movement can look like breathing.
- Pulse comes from an optical sensor and a simple beat detector in the firmware. Motion, cold fingers and light leaks cause missed or extra beats, which show up directly in the heart-rate swing.
- SpO₂ is an uncalibrated estimate from the Maxim reference algorithm. Don't use it for any health decision.
- The heart-rate swing is a simple max minus min per breath, not a validated HRV measure.
- Everything measured so far is on one person: one scored session for each of three methods, plus one paced session (4 s in, 6 s out).

**Next:**
- check the belt rate against manual breath counts, and the pulse against a reference oximeter or chest strap (procedure in the [testing plan](docs/testing_plan.md));
- check the 20% beat-filter limit, a common rule not yet checked against a reference on this sensor;
- record long exhale, box breathing and breath-hold on the real sensors;
- stop the cyclic sighing top-up sniff from being counted as a second breath.

Breathe comfortably and stop if you feel dizzy. The Power and Train methods include breath holds and can cause fainting: sit or lie down, never practise in or near water, and read the safety notes in [docs/breathing_methods.md](docs/breathing_methods.md) first.

## Try the demo on Windows (no hardware)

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

The six methods, a tour of the app and how to connect the real sensors are in [docs/app_guide.md](docs/app_guide.md).

## Project layout and developer checks

<details>
<summary>Folders</summary>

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
│   └── model/                 Blender and SolidWorks scripts that build the 3D model, animations and drawings, the .glb export, the STEP file and the SolidWorks files (solidworks/)
├── docs/                      Requirements, app guide, methods, testing plan, verification, 3D model (index in docs/README.md)
│   ├── drawings/              Two A3 SolidWorks drawing sheets (PDF and PNG)
│   ├── figures/               Real-session figures, photos of the build, the wiring diagram, the 3D model renders and the animations
│   └── screenshots/           App screenshots (demo mode), one per method in methods/
├── tests/                     Unit, serial, GUI, stress and figure tests
├── sessions/                  Your own session CSVs (not committed)
└── CHANGELOG.md               What changed, by date
```

</details>

On Windows, create the `.venv` folder once. Every `.\.venv\Scripts\python.exe` command in this README uses it:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
```

Then run the tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

On macOS or Linux: `python3 -m venv .venv && .venv/bin/python -m pip install -r app/requirements.txt && .venv/bin/python -m unittest discover -s tests` (CI runs the suite on Ubuntu).

- The GUI tests need a desktop display, and the 4 serial tests need pyserial; without them those tests are skipped, not failed. The 64-test count is with both.
- The stress test takes about 25 s.
- The firmware builds with `.\.venv\Scripts\pio.exe run -d firmware` after `.\.venv\Scripts\python.exe -m pip install platformio`. The first build downloads the ESP32 toolchain (about 5 min).
- GitHub Actions runs the tests on Ubuntu and Windows with Python 3.13, and the same firmware build, on every push (`.github/workflows/ci.yml`).
