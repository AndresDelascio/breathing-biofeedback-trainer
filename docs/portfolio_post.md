# Portfolio post drafts

Drafts only. Nothing here has been posted.

## LinkedIn post

I built a breathing trainer that measures its own effect on my heart rate.

When you breathe slowly, around 6 breaths a minute, your heart rate rises as you breathe in and falls as you breathe out. The bigger that swing, the better the exercise is working. I wanted to see it live instead of guessing.

The build:
- An ESP32 reads a pulse sensor on my finger and a tilt sensor on a belt over my belly, and sends both to my laptop.
- A Python app paces each breath, then shows the heart-rate swing for every one.
- I wrote the requirements and an error budget first, then 63 automated tests that check every change.

First real 5-minute session on myself:
- Breathing rate from the belt: 6.0 per minute against a 6.0 target.
- Heart-rate swing: a median of 24 bpm per breath.
- The pulse signal is noisy. The app rejected 45% of detected beats, so I don't trust the swing number yet. A reference heart-rate strap is the next test.

The most useful lesson came from the wiring. Chained 60 cm leads to the belt caused 37 sensor dropouts in 150 seconds. One 20 cm lead gave none in 5 minutes.

Code, data and figures: [GitHub link]

## Portfolio page entry

**Breathing Biofeedback Trainer** (Nov 2026 – Present)

A breathing trainer that paces slow breathing and shows how much the heart rate swings with each breath. An ESP32 reads a MAX30102 pulse sensor and a GY-6500 tilt sensor on a belly belt; a Python app guides six breathing methods and records every session.

- Owned the requirements, error budget, test plan and acceptance checks; 63 automated tests run on each change.
- First session on myself: belt breathing rate 6.0/min against a 6.0 target. Heart-rate swing median 24 bpm, not yet checked against a reference device.
- Found and fixed sensor dropouts by measuring them: 37 I²C timeouts in 150 s with 60 cm leads, none in 5 min with 20 cm leads.

## GitHub settings (apply by hand)

- **Description:** ESP32 breathing trainer: paces slow breathing and shows the heart-rate swing for each breath.
- **Topics:** `esp32`, `biofeedback`, `heart-rate-variability`, `breathing`, `python`, `tkinter`, `max30102`, `arduino`
- **Social preview image:** `docs/demo_preview.png` (Settings → General → Social preview).
