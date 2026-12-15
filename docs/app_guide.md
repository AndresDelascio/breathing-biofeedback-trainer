# Using the app

How the app works, the six guided methods, and how to connect the real sensors. Every screenshot here is from demo mode, with simulated signals. To run the demo without hardware, see [Try the demo](../README.md#try-the-demo-on-windows-no-hardware) in the main README.

## Six guided methods

Each method is a timed sequence of phases (inhale, top-up, hold, exhale, rest) that drives the ring. Methods are defined as data in [app/methods.py](../app/methods.py), with their steps, evidence and safety notes; sources are in [breathing_methods.md](breathing_methods.md).

| Method | What it is for | Pattern | Main number | Evidence grade (my reading of the studies) |
| --- | --- | --- | --- | --- |
| **Relax** · Resonance breathing | Relaxing; the heart-rate swing is largest near 6 breaths/min | 5.5 s in, 5.5 s out, 10 min | Heart-rate swing | Strong for short-term HRV; moderate for stress and anxiety |
| **Sleep** · Long exhale | A calm wind-down before bed | 4 s in, 6 s out (or 8 s), 10 min | Heart-rate swing | Moderate for calming down; weak for sleep itself |
| **Reset** · Cyclic sighing | Mood reset and calm focus | 2 s in, 1 s top-up sniff, 6 s out, 5 min | Heart-rate swing | Moderate for mood (one small trial) |
| **Focus** · Box breathing | A steady pattern under pressure | 4 s in, hold 4 s, 4 s out, hold 4 s (or 3 s sides), 5 min | Heart-rate swing | Weak–moderate |
| **Power** · Wim Hof-style | Energy and breath-hold practice | 30 breaths, then a hold you end with **Breathe** (capped at 3:00), then a 15 s recovery hold; 3 rounds | Hold time per round | Weak for health claims |
| **Train** · Breath-hold (CO₂ table) | Breath-hold time and CO₂ tolerance | Normal breathing, then a 20–60 s hold; rests shrink from 2:00 to 0:45 over 6 rounds | Hold time per round | Low |
| **Custom** | Your own timing | 2–10 s in, 2–10 s out, 0.5–30 min, set with **Edit timing** | Heart-rate swing | Not graded |

The grades are this project's own reading of the studies listed in [breathing_methods.md](breathing_methods.md), not an official rating and not medical advice.

<details>
<summary>One screenshot per method (demo mode)</summary>

<table>
  <tr>
    <td><img src="screenshots/methods/resonance.png" width="270" alt="Relax: the ring during an inhale"></td>
    <td><img src="screenshots/methods/long-exhale.png" width="270" alt="Sleep: the ring during the long exhale"></td>
    <td><img src="screenshots/methods/cyclic-sighing.png" width="270" alt="Reset: the ring during the 1 s top-up sniff"></td>
  </tr>
  <tr>
    <td align="center"><b>Relax</b> · inhale</td>
    <td align="center"><b>Sleep</b> · long exhale</td>
    <td align="center"><b>Reset</b> · top-up sniff</td>
  </tr>
  <tr>
    <td><img src="screenshots/methods/box-breathing.png" width="270" alt="Focus: the ring paused on a 4 s hold"></td>
    <td><img src="screenshots/methods/power-breathing.png" width="270" alt="Power: breath 7 of 30 in round 1, with the Breathe button and safety line"></td>
    <td><img src="screenshots/methods/breath-hold.png" width="270" alt="Train: a timed hold in round 1 of 6"></td>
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
| ![Method guide, How to page for Relax: purpose, pattern, steps and cues](screenshots/method_guide_how_to.png) | ![Method guide, Science page for Relax: evidence grade and study results](screenshots/method_guide_science.png) |

**2. Breathe with the guide.** The **Overview** ([screenshot under Try it](../README.md#try-the-demo-on-windows-no-hardware)) shows the heart-rate swing per breath and your belt breathing rate against the target. The rate stays blank for the first 20 s while the belt settles; the swing appears after two full guided breaths. Missing or stale data shows a dash, never a made-up number.

**3. Watch the signals.** **Trends** draws heart rate and belly movement on a shared 60-second timeline, with each guided inhale shaded. Beats that fail the 20% filter are hidden and the line breaks there.

**4. Breath holds are gated.** Power and Train can cause fainting, so the first start of each asks you to confirm a safety check. During the hold, the hold timer becomes the main number.

| Safety check | Power, during a hold |
| --- | --- |
| ![Before you start dialog: safety notes and a confirmation box that unlocks Start](screenshots/safety_check.png) | ![Power method during a breath hold, with the hold timer as the main number](screenshots/power_breath_hold.png) |

**5. Review the session.** **Summary** opens when a session ends, with the result of the whole session.

| Trends | Summary |
| --- | --- |
| ![Trends view: heart rate and belt movement over the last 60 seconds, with guided inhales shaded](screenshots/trends.png) | ![Session summary after a 10-minute demo session](screenshots/session_summary.png) |

## Connect real sensors

1. Buy the parts in [the bill of materials](../hardware/bom.md): seven Amazon.ca items, **$104.45 CAD** before tax for stages 1–3, including spares and solder. These are cart prices from November 29, 2026. Planning ranges by build stage are in [the budget](budget.md).
2. Follow [the wiring and belt guide](../hardware/wiring.md), including the 3.3 V logic check. Two other guides are web pages. Download the repo, then double-click **docs/wiring_bom.html** (wiring diagram and a shopping list you can tick off) or **docs/assembly_guide.html** (step-by-step build with drawings, checklists and multimeter checks).
3. Upload [the ESP32 firmware](../firmware/README.md).
4. Install the one USB dependency in a local virtual environment:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
   .\.venv\Scripts\python.exe app\trainer.py
   ```

   **Launch_Demo.bat** uses `.venv` automatically when it exists.

5. Close the Arduino Serial Monitor. Click **Sensor setup**, pick the ESP32's port and click **Connect USB**. USB adapters are listed first: COM3 on Windows, `/dev/cu.usbserial-…` on a Mac.

   <img src="screenshots/sensor_setup.png" width="300" alt="Sensor setup dialog with a port list, Refresh, Connect USB and Use demo">

6. Rest a finger lightly on the MAX30102. Strap the GY-6500 flat on the belly, X arrow toward your head. Keep still.
7. Pulse appears after about 3 beats. Breathing rate takes 20 s of settling plus a few breaths, up to about a minute at slow rates. Every session is saved to **sessions/** when you press Start.

See [app usage and troubleshooting](../app/README.md) for the controls, CSV columns and common problems.
