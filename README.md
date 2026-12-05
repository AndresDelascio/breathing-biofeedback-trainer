# Breathing Biofeedback Trainer

[![CI](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/AndresDelascio/breathing-biofeedback-trainer/actions/workflows/ci.yml)

A low-cost desktop trainer that paces your breathing and shows, breath by breath, how your heart rate responds. An ESP32 reads a fingertip pulse sensor and a tilt sensor strapped to the belly and streams both to a Python app over USB. A built-in demo mode lets you try it before buying any parts.

**Status:**
- **Software:** done and covered by 63 automated tests.
- **Firmware:** flashed to the ESP32 on 2026-12-01.
- **Hardware:** sensors wired on a breadboard (not soldered).
- **Real use:** tested in one 5-minute session on myself on 2026-12-04; results are [below](#results-from-a-real-session).

![The trainer during a demo session: the breathing ring on the left, heart-rate swing and belt breathing rate on the right](docs/demo_preview.png)

## Try it on Windows (demo, no hardware)

1. Install [Python](https://www.python.org/downloads/windows/) **3.10 or newer**. The standard python.org installer includes Tk, which the window needs.
2. Download or clone this folder and keep its subfolders together.
3. Double-click **Launch_Demo.bat**, or open PowerShell in the project folder and run:

   ```powershell
   py -3 app\trainer.py
   ```

4. Click **Start breathing** and follow the woven ring. It grows during each inhale and shrinks during each exhale. The thin outline ring is your own breathing, measured by the belt; try to keep it in step with the guide. The app opens on **Relax · Resonance breathing**: 5.5 s in and 5.5 s out for 10 minutes.
5. The picker above the ring has six guided methods besides **Custom**: Relax, Sleep, Reset, Focus, Power and Train.
   - **Custom** has **Edit timing** for your own inhale, exhale and session length.
   - **Method guide** explains the selected method in three tabs: how to do it, a looping example, and what the studies do and do not support. The methods, their evidence and their sources are in [docs/breathing_methods.md](docs/breathing_methods.md).
   - Power and Train include breath holds, so the app asks you to confirm a short safety check the first time you start each of them after opening the app.
6. Every session records itself to a CSV file in **sessions/** when you press Start. When the session ends, **Summary** opens with the result of the whole session, and **Open folder** takes you to the file.
7. The **Demo · simulated** badge stays visible. Demo breathing runs at 12 breaths/min while the guide runs at 5.5, so you can see that the measured rate never just copies the target.
8. **Overview** leads with the heart-rate swing per breath and your belt rate against the target. For Power and Train it shows the breath hold instead. The current heart rate is below. Select **Trends** to compare heart rate and belt movement on a shared 60-second timeline. The shaded bands mark guided inhales.

The breathing rate stays blank for the first 20 s while the belt settles. The heart-rate swing appears after two complete guided breaths.

| End-of-session summary | Breath-hold method (Power) |
| --- | --- |
| ![Summary view after a resonance session: median heart-rate swing, belt rate against target and the saved CSV file](docs/screenshots/session_summary.png) | ![Power method during a breath hold, with the hold timer as the main number](docs/screenshots/power_breath_hold.png) |

## Results from a real session

On 2026-12-04 I did one 5-minute session on myself: guide at 4 s in and 6 s out (6 breaths/min), finger resting on the pulse sensor, and the belt sensor on my belly on 20 cm leads. The recording is [data/sample_live_session.csv](data/sample_live_session.csv) (the app's CSV with the columns the figures need). The figures and numbers below come from it, through the same functions the app uses.

![Heart rate rising in each shaded guided inhale and falling in each exhale, above the belly movement following the guide, over 60 seconds of the real session](docs/figures/session_window.svg)

![Measured breathing rate settling to the 6 breaths/min target after about a minute and staying there, above the heart-rate swing for each of 25 guided breaths](docs/figures/session_overview.svg)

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
- **The pulse signal is noisy.** The filter rejected 45% of detected beats as missed or extra beats, and the gaps show in the close-up. The 24 bpm swing has not been checked against a chest strap or ECG, so treat it as a rough number. Steadier finger contact and a better beat detector are the next things to improve.
- **Belt-lead length matters.** With 60 cm leads (three jumpers chained) the belt sensor dropped out 37 times in 150 s. With one 20 cm jumper per wire there were no dropouts in this session.

Make the figures again from any session CSV:

```powershell
.\.venv\Scripts\python.exe tools\plot_session.py data\sample_live_session.csv
```

## The problem

Slow paced breathing at about 6 breaths/min is a common relaxation technique. The thing it measurably changes is **respiratory sinus arrhythmia (RSA)**: your heart rate rises a little on each inhale and falls on each exhale. At slow, steady breathing that swing gets bigger. Most low-cost "breathing trainers" either show only a pacing animation or headline a fingertip SpO₂ number. A healthy person reads 95–99% SpO₂ at rest whatever they do, so that number gives you no feedback about your breathing.

This project shows the feedback that actually responds:

- a pacing guide (the target), with six published breathing methods to choose from,
- your **measured** breathing rate from a belly-tilt belt (what you actually did),
- your **beat-to-beat heart rate** drawn over the guide's inhale bands, plus one number: the **heart-rate swing per breath** (max minus min heart rate in each guided breath, median of the last 5).

## Design

![System overview: two sensors feed the ESP32 firmware, which streams JSON over USB to the Python app, which shows the guide, readings and chart and records CSV](docs/system_overview.svg)

I wrote the requirements and acceptance checks ([one page](docs/requirements.md)) and made the design decisions below. Each change is checked by the automated tests and a run of the app.

| Decision | Why |
| --- | --- |
| Target pace and measured rate are kept fully separate | A trainer that displays its own target as a "measurement" is lying. The breathing rate comes only from the belt signal. |
| Heart rate per beat, not SpO₂, is the headline | RSA is what paced breathing changes. The firmware already sends every beat interval, so this needed no new hardware. SpO₂ is still shown, labelled experimental. |
| Breaths are found cycle by cycle | Each peak and trough is confirmed when the signal reverses by 30% of the user's recent breath size. That follows weak and deep breaths and ignores slow belt drift. The first version (fixed thresholds on a 20 s window) blanked out on realistic breathing; see Evidence. |
| Belly tilt (GY-6500 accelerometer), not a stretch cord | Rubber stretch cord creeps and drifts for minutes, the worst case for breath detection. Tilt from gravity has no creep. The firmware sends it on the same 0–4095 scale as the old belt, so the tuned detector and its tests needed no change. The stretch cord stays as a compile-time option for comparison. |
| Algorithms run on the device clock | USB delivers lines in bursts, so host receipt time jitters. Each packet carries the ESP32's `t_ms`, which `DeviceClock` maps onto host time. |
| Missing data shows `—`, never a default | No plausible-looking number is ever invented. Stale data (over 1 s old), lost finger contact and an unplugged cable all clear the readings. |
| Demo data is always labelled | A permanent badge, and a `demo`/`live` column in every CSV row, so simulated and real data can't be mixed silently. |

## Evidence

**Software tests:** 63 automated tests, all passing on Windows 11 with Python 3.13 (see [verification](docs/verification.md)). They cover:
- the protocol parser and the device clock;
- the guide timing and the six breathing methods (phase order, round holds, the safety check, the session CSV and the session summary);
- the serial reader, through pyserial's `loop://` port;
- the breath detector, including a shallow GY-6500 tilt case;
- the heart-rate swing, including 3% missed beats and a split extra beat;
- the full GUI in demo mode;
- the real-session figures and numbers above.

**Requirements and error budget:** [one page](docs/requirements.md) with the numbered requirements, the simulated error budget for the heart-rate swing, and which test covers each requirement.

**Breath detector stress test (SYNTHETIC signals).** Each cell is a 10-minute simulated session with human-like variation: per-breath period jitter (CV), ±25% breath size, a 40:60 inhale:exhale ratio, slow belt drift and sighs. *Shown* is the share of time a rate is displayed after warm-up. *MAE* is the mean error in breaths/min.

| Case | 6/min shown / MAE | 12/min | 18/min |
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

**Not yet measured:**
- **Reference checks:** belt rate against manual breath counts, and pulse against a reference oximeter or chest strap. The [testing plan](docs/testing_plan.md) lists the procedure.
- **Tilt scale:** `IMU_COUNTS_PER_DEG = 200` is an estimate. The live session shows the belt follows breathing; it does not check the scale.

## Connect real sensors

1. Buy the parts in [the bill of materials](hardware/bom.md): seven Amazon.ca items, **$104.45 CAD** before tax for stages 1–3, including spares and solder. These are cart prices from November 29, 2026. The list also gives the purpose of each part and the checks to do before building. The original planning ranges by build stage (US$15–33) are in [the budget](docs/budget.md).
2. Follow [the wiring and belt guide](hardware/wiring.md), including the 3.3 V logic check. Two other guides open in a browser:
   - [`docs/wiring_bom.html`](docs/wiring_bom.html): a wiring diagram and a shopping list you can tick off;
   - [`docs/assembly_guide.html`](docs/assembly_guide.html): a step-by-step build with drawings, checklists and multimeter checks.
3. Upload [the ESP32 firmware](firmware/README.md).
4. Install the one USB dependency in a local virtual environment:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
   .\.venv\Scripts\python.exe app\trainer.py
   ```

   **Launch_Demo.bat** uses `.venv` automatically when it exists.

5. Close the Arduino Serial Monitor. In **Sensor setup**, pick the ESP32's port and click **Connect USB**. USB adapters are listed first: COM3 on Windows, `/dev/cu.usbserial-…` on a Mac.
6. Rest a finger lightly on the MAX30102. Strap the GY-6500 flat on the belly, X arrow toward your head. Keep still.
7. Pulse appears after about 3 beats. Breathing rate takes 20 s of settling plus a few breaths, up to about a minute at slow rates. Every session is saved to **sessions/** when you press Start.

See [app usage and troubleshooting](app/README.md) for the controls, CSV columns and common problems.

## Measurement limits

This is an educational prototype, **not a medical device**. It is not a pulse oximeter, an apnea monitor or an ECG.

- The belt measures belly movement, not airflow. Body movement can look like breathing.
- Pulse comes from an optical sensor and SparkFun's simple beat detector. Motion, cold fingers and light leaks cause missed or extra beats, which show up directly in the heart-rate swing. In the real session above, 45% of detected beats were rejected.
- SpO₂ is an uncalibrated estimate from the Maxim reference algorithm. Don't use it for any health decision.
- The heart-rate swing is a simple max minus min per breath, not a validated HRV measure. Beats whose interval jumps more than 20% from the previous beat are left out first, so one missed beat doesn't inflate it. That 20% limit is a common rule, not yet checked against a reference on this sensor.

Breathe comfortably and stop if you feel dizzy. The Power and Train methods include breath holds and can cause fainting: sit or lie down, never practise in or near water, and read the safety notes in [docs/breathing_methods.md](docs/breathing_methods.md) first.

## Project layout

```text
Breathing_Biofeedback_Trainer/
├── Launch_Demo.bat            Double-click to run (uses .venv if present)
├── app/
│   ├── trainer.py             Tk window, chart and CSV recording
│   ├── core.py                Protocol, timing, pulse, breath and RSA calculations
│   ├── methods.py             The six breathing methods: steps, evidence, sources, safety
│   ├── sources.py             Demo generator and USB serial reader
│   └── requirements.txt       pyserial only; not needed for demo
├── data/                      One real session recording (sample_live_session.csv)
├── tools/plot_session.py      Figures and numbers from a session CSV (standard library only)
├── firmware/                  ESP32 sketch and pinned PlatformIO build
├── hardware/
│   ├── bom.md                 Parts chosen, prices and purpose of each
│   └── wiring.md              ESP32, MAX30102 and GY-6500 belt assembly
├── docs/                      Requirements, methods, testing plan, verification, guides
│   ├── figures/               Real-session figures used above
│   └── screenshots/           App screenshots (demo mode)
├── tests/                     Unit, serial, GUI, stress and figure tests
├── sessions/                  Your own session CSVs (not committed)
└── CHANGELOG.md               What changed, by date
```

## Developer checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

- The GUI tests need a desktop display.
- The stress test takes about 25 s.
- The firmware builds with `.\.venv\Scripts\pio.exe run -d firmware` after `.\.venv\Scripts\python.exe -m pip install platformio`. The first build downloads the ESP32 toolchain (about 5 min).
- GitHub Actions runs the tests on Ubuntu and Windows with Python 3.13, and the same firmware build, on every push (`.github/workflows/ci.yml`).
