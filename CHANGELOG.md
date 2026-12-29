# Changelog

## 2026-12-29

- **New: engineering portfolio** in `docs/portfolio/`. A 31-page PDF tells the project from start to finish (requirements, parts, wiring, build photos, CAD, signal processing, what went wrong, every session), and a 2-page summary goes with it.
- **README:** links to both PDFs, a timeline, a diagram of the feedback loop, and a table and chart of every recording, including the ones that went badly.
- **Figures:** the charts and the system diagram now use the portfolio's light colours. The data is unchanged. The system diagram names the current beat detector (it still described the old one). The wiring diagram uses the jumper colours of the real build.
- **Corrected, beat timing:** the README blamed SparkFun's `checkForBeat` for the clumped beat times. The library only says whether a beat was seen; my first sketch stamped the time when it read the sensor buffer.
- **Corrected, numbers and wording:** the cyclic sighing heart rate cycled at 6.7 per minute (was 6.8), the tilt range per breath is 803–1061 counts on 2026-12-09 (was 803–1057) and 607–1032 on 2026-12-04 (was 590–1004), and one breadboard is used with two spare. `requirements.md` states both exceptions to the breath-detector requirement (R4).

## 2026-12-27

- **README, Windows setup:** the steps that create `.venv` now come before the test command that needs it.
- **README, power breathing:** the median heart rate of the first hold reads 79 bpm (was 80). The old figure included beats the filter rejects; the other three medians are unchanged.

## 2026-12-24

- **Sessions named correctly:** the 2026-12-04 session was paced at 4 s in / 6 s out, not resonance. Fixed in the README, `requirements.md` and `roadmap.md`, and the README now lists the sessions that exist: one scored session for each of three methods, plus that paced one.
- **Beat rejection explained:** 45% (2026-12-04) and 6% (2026-12-09) are separate sessions at different paces, and the sensor settings changed along with the detector. The README also says why it quotes both 31% (the 20% rule alone) and 45% (the app also drops the beat after each failed one) for the first session. Both recomputed from `data/first_session_20261204.csv`.
- **Out-of-date text removed:** the parts list, budget, app guide, wiring guide and `wiring_bom.html` no longer say the parts are not ordered or the belt is not tested. They say what was tested and the limits: one person, no reference device, no manual counts. `docs/hardware.md` says the taped belt leads belong to the Blender model, not the current build.
- **Project video:** a poster frame in the README header (`docs/figures/video_poster.jpg`) links to the 73 s narrated video on LinkedIn.
- **Drawings:** the PDF's author field now reads Andres Delascio. The pages are unchanged.
- **README first screen:** links to the CAD files, drawings, parts list, wiring and firmware sit under the opening paragraph, and the result paragraph is shorter. The drop in rejected beats (45% to 6%) is credited to the new detector and the steadier setup. The error budget moved to the results section. No number changed.

## 2026-12-14

- **README rewritten for a cold reader:** a photo of the prototype in use and a 4 s capture of the app on the real sensors (`docs/figures/build_in_use.jpg`, `app_live.gif`) come first, then the measured result with its basis, a "three things that went wrong" table (belt leads, beat detector, setup), the results, the engineering and the limits. A top-down photo of the wired build (`build_wired.jpg`) sits with the parts table. The duplicate left-to-right Mermaid diagram is gone (the system overview image shows the same chain), and the C++ line count is corrected to about 370.
- **New:** `docs/app_guide.md` holds the six methods, the app tour and how to connect the real sensors, moved out of the README.
- **Hardware:** two A3 SolidWorks drawing sheets in `docs/drawings/` (assembly with parts list, breadboard pin layout at 1:1) and `hardware/model/build_drawings.py`, which makes them; linked from `docs/hardware.md` and the README.
- **Hardware:** the SolidWorks parts, assembly and drawing (`hardware/model/solidworks/`) and the STEP export are now committed, so readers can open them without running the build scripts. A "CAD files" table in `docs/hardware.md` says what each file is and how to open it (SOLIDWORKS 2026, the free eDrawings Viewer, or any CAD tool for the STEP). The drawing title block now shows the title and sheet name and "SCALE: AS SHOWN" (it was blank and showed an unused 1:10 sheet scale); views, scales and image sizes are unchanged.
- **Docs brought up to date:** `firmware/README.md` now describes the 400 samples/s setup and the sketch's own beat detector instead of SparkFun's `checkForBeat`; `verification.md`, `requirements.md`, `roadmap.md` and `testing_plan.md` list the 2026-12-09 and 2026-12-10 sessions and name the methods still to record. `docs/README.md` lists the new files, with the historical and planning documents last.

## 2026-12-10

- **New header animation:** `hardware/model/animate_person.py` adds a seated figure to the Blender model. He reaches over and puts a finger on the pulse sensor; then the heart flashes on each detected beat and a label beside the strap shows breathing in or out and the breathing rate. Belly motion, beats and rates come from the 2026-12-09 session; the body and the reach are staged. Rendered to `docs/figures/person_animation.gif`, plus a local MP4 that beeps on each beat. The first animation moved to `docs/hardware.md`.
- **README restructured:** an animated header, then the result, "How I calibrated it" (tilt scale, belt rate against the guide, beat detector 45% → 6% rejected, setup), "Results across methods" (resonance, cyclic sighing, power breathing, one session each), the hardware, and how to run it. The full 3D model gallery and build steps moved to `docs/hardware.md`; two pictures stay in the README.
- **New data:** cyclic sighing and power breathing sessions (2026-12-10) and the first session (2026-12-04) in `data/`.
- **New figures:** `tools/plot_methods.py` makes `calibration.svg`, `cyclic_sighing.svg` and `power_breathing.svg` and prints their numbers; `tests/test_plot_methods.py` checks them.
- **Animation:** `hardware/model/animate_breathing.py` drives the Blender model with one guided breath from the 2026-12-09 session (belly from the belt signal, LED and dot on each beat), rendered to `docs/figures/breathing_animation.gif`.
- **Real-session results:** `data/sample_live_session.csv`, the README figures and numbers now come from a 5-minute resonance session on the new firmware (2026-12-09, 5.5 s in / 5.5 s out): belt rate 5.4/min against 5.45, 6% of beats rejected (45% on 2026-12-04), heart-rate swing median 27 bpm. The README also notes what an earlier, worse session that evening showed about finger and belt setup. `tools/plot_session.py` prints the guide rate to 2 digits and dates its figures 2026-12-09.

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
