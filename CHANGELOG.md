# Changelog

## 2026-12-09

- **Firmware:** own beat detector instead of SparkFun's `checkForBeat`, beats timed by sample count instead of buffer-read time, and the MAX30102 at 400 samples/s averaged by 4. Measured on a 71 s finger check: 78 beats, median beat-to-beat change 40 ms, none over 200 ms and none rejected by the app (the 2026-12-04 session had 21% over 200 ms and 31% rejected). The old session CSVs were deleted to record every method again.
- **Hardware:** the same model as a SolidWorks 2026 assembly, built through the COM API by `hardware/model/build_solidworks.py` (about 8 minutes). One part per board, a STEP export, and three views in `docs/figures/hardware_cad_*.jpg`, shown in the README. The parts, assembly and STEP are rebuilt locally and not committed.
- **Hardware:** the SolidWorks model now shows the belt strap lying on the desk beside the breadboard instead of on a torso, with the GY-6500 header, DuPont housings and all four leads wired to the board. Six views at 3000 x 1800 px: overview, top, breadboard, ESP32, GY-6500 close-up and the leads landing on the breadboard.

## 2026-12-08

- **Hardware:** a Blender model of the build (breadboard, ESP32, MAX30102, GY-6500 belt and wiring), made by `hardware/model/build_model.py`. It exports `breathing_trainer_hardware.glb` and three renders in `docs/figures/`, shown in the README with the assumptions it makes.
- **README:** the project layout lists `app/assets/` and says the breathing-ring artwork and icons are my own.

## 2026-12-07

- **README order:** a measured Result block, an at-a-glance table (measured, simulated, assumed, not yet checked) and links to the key documents now come first; the engineering and the real-session results come before the app tour. The per-method screenshots fold into a `<details>` block.
- **Wiring diagram:** `docs/figures/wiring.svg`, drawn from `hardware/wiring.md`, shown in the README and the wiring guide (the HTML guides do not render on GitHub).
- **Signal chain:** a Mermaid diagram of the host pipeline in the README.
- **Docs brought in line with the 2026-12-04 session:** requirements, roadmap, the 2026-11-20 engineering review (now marked historical) and verification no longer say no hardware was built. Fixed the dead `#evidence` link in the requirements trace.
- **New:** `docs/README.md` (document index with status) and `data/README.md` (recording conditions and column units).
- **Moved:** `tests/hr_swing_budget.py` to `tools/`; it is a script, not a test.
- **README:** reframed as a guided trainer. New sections:
  - "What it does" (guide, measure, feed back);
  - "Six guided methods": a table with pattern, main number and evidence grade, plus one screenshot per method;
  - "Inside the app": Method guide, Overview, Trends, safety check, Power hold and Summary;
  - "Engineering": hardware table, firmware and host-software notes, an example JSON line, design decisions, verification and a skills table.
- **Screenshots:** 10 new demo-mode captures in `docs/screenshots/` (six methods, two Method guide pages, safety check, Sensor setup).
- **Tilt scale checked:** in the 2026-12-04 recording each guided breath swung 590–1004 counts (about 3–5° of tilt), with no clipping after warm-up, so `IMU_COUNTS_PER_DEG = 200` stays as it is. README, `firmware/README.md`, `docs/verification.md` and the sketch comment now say so.
- **Testing plan:** a per-method checklist for the first live run of all six methods.
- No app or firmware logic changed. **Tests:** 63, all passing.

## 2026-12-06

- **Figures:** the heart-rate line breaks at rejected beats instead of bridging them; breathing-rate readings above the axis show as gaps, not clamped to the top; wider swing bars; a "Measured" tag on each figure.
- **System diagram:** dark palette to match the app; the stale test count and status strip are gone.
- **App UI:**
  - big readings with no value show a dimmed "– –" placeholder and a dimmed unit;
  - the Summary chip is rounded like the header badge, and its duplicate Start again and Open folder buttons are gone (the controls bar has both);
  - the "you" outline on the ring shows only while the guide runs;
  - tidier spacing, field styling and safety-note bullets.
- **README:** a four-step Try it, a "What you will see" table, a Trends screenshot, figure captions, and one Measurement limits section that says what is measured and what is not yet checked.
- **Tests:** 63, all passing.

## 2026-12-05

- **Real-session results:** one 5-minute session on myself (2026-12-04) is in `data/sample_live_session.csv`.
  - `tools/plot_session.py` turns it into the README figures and numbers.
  - A test keeps the quoted numbers in step with the data.
- **App: six guided breathing methods plus Custom.**
  - The six methods are Relax, Sleep, Reset, Focus, Power and Train.
  - A three-tab Method guide, with sources in `docs/breathing_methods.md`.
  - A safety check before the breath-hold methods.
  - Automatic CSV recording for every session.
- **App UI:**
  - an end-of-session Summary;
  - heart-rate swing as the main Overview number, with a "you vs target" breathing line;
  - a no-sensor-data state;
  - End session and Open folder buttons.
- **Hardware docs:** belt leads are one 20 cm jumper per wire. Measured on 2026-12-04: 60 cm chained leads gave 37 I²C timeouts in 150 s; 20 cm leads gave none in 5 min.
- **Tests:** 63, all passing.

## 2026-12-04

- First live session on the assembled breadboard.
- Trends now hides beats that fail the 20% rule and draws a 3-beat median.

## 2026-12-03

- **Docs:** belt-lead recipe, README test count and firmware status.

## 2026-12-01

- **Firmware:** flashed to the ESP32.
- **App:** fixed six review bugs (heart-rate swing, CSV recording, serial reader, port choice).
- **App:** Sensor setup opens centred on the main window.
- **Docs:** step-by-step assembly guide with wiring drawings.

## 2026-11-30

- **App:** redesigned window with Overview and Trends tabs; first paint in 0.3 s (was 11.8 s).
- **Heart-rate swing:** missed and extra beats are left out before max minus min.
- **Docs:** requirements, heart-rate swing error budget and test trace.
- **CI:** tests on Ubuntu and Windows, plus the firmware build.
- **Firmware:** belly tilt wraps to ±180° before the baseline is removed.

## 2026-11-29

- **Hardware:** bill of materials with chosen parts and CAD prices.
- **Repo:** MIT licence.

## 2026-11-23

- **First version:** breathing trainer with the GY-6500 belly-tilt belt.
