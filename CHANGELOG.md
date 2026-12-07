# Changelog

## 2026-12-07

- **README:** reframed as a guided trainer. New sections:
  - "What it does" (guide, measure, feed back);
  - "Six guided methods": a table with pattern, main number and evidence grade, plus one screenshot per method;
  - "Inside the app": Method guide, Overview, Trends, safety check, Power hold and Summary;
  - "Engineering": hardware table, firmware and host-software notes, an example JSON line, design decisions, verification and a skills table.
- **Screenshots:** 10 new demo-mode captures in `docs/screenshots/` (six methods, two Method guide pages, safety check, Sensor setup).
- No app or firmware code changed. **Tests:** 63, all passing.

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
