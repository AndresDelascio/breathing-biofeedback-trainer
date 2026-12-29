# Python application

Python 3.10+ with Tk is required. Only live USB mode needs `pyserial`; demo mode has no third-party dependencies. Run commands from the project root.

```text
python app/trainer.py
python app/trainer.py --list-ports
python app/trainer.py --port COM3
```

On Windows, use `py -3` or `.venv\Scripts\python.exe` in place of `python`. The root README gives a complete Windows setup. On Linux, use a desktop session and install your distribution's Python Tk package if needed (commonly `python3-tk`). On macOS, the python.org Python distribution includes Tk.

## Controls and readings

| Control or reading | Behaviour |
| --- | --- |
| Method picker | Six guided methods plus **Custom**, under a small **Method** caption. The app opens on **Relax · Resonance breathing**. Each method has its own length choices in the session toolbar (minutes or rounds, and one extra option for some). The picker and the choices are locked during an unfinished session. The methods are described in [docs/breathing_methods.md](../docs/breathing_methods.md) |
| Method guide | Opens a window for the selected method with three tabs. **How to**: purpose, pattern, steps and cues. **Example**: a small ring that loops the pattern with the phase name and countdown. **Science**: evidence grade, what the studies found, what they do not support, safety and sources |
| Start / Pause / Resume breathing | Runs or pauses the guide; paused time does not count toward the session. Start also begins a CSV recording (see Recording). While paused, the ring text turns grey and the toolbar reads "Recording paused" |
| Safety check | Power and Train show their safety notes the first time you start each of them after opening the app. The session begins only after you tick the box. A short amber safety line stays under the ring at all times |
| Breathe (or the space bar) | Power only. Ends the empty-lung hold when you need to breathe; the app times the hold. The count-up is the large text in the ring during the hold, and the Overview lists every hold under **Round holds**. A hold ends by itself at 3:00 |
| Round x of N | Power and Train count rounds instead of minutes. Train rests shrink from 2:00 to 0:45 and never go below 0:45; during a rest the ring shows "Rest" with the time left, and "Breathe normally" under it |
| Reset / End session | Reads **End session** once a session has started. Returns the guide to zero, stops the recording and unlocks the picker and timing controls; sensor streaming continues. Ending a session part-way opens the **Summary** |
| Overview | The large number depends on the method. Paced methods: the heart-rate swing per breath, with "You 5.6 · target 5.5 breaths/min" under it. That line is mint when your belt rate is within 1 breath/min of the target and amber otherwise; the 1 breath/min is a display choice, not a validated limit. Power and Train: the breath hold, counting up during a hold and showing the last hold otherwise. Heart rate and belt breathing rate are the rows below |
| Summary | Opens by itself when a session completes or is ended part-way; its tab keeps that session's numbers until the next session ends. Paced methods: the heart-rate swing of the whole session (median of the per-breath swings of every guided breath, same rule as the live number). Power: the longest hold and each round's hold. Train: holds completed; the guide sets their length, so there is no time to report. Below: time guided, breaths or rounds done, average belt rate against the target (mean of the live rate while the guide ran) and average heart rate. Every number is computed from that session's readings. Demo sessions are marked **Simulated**. A session with no samples says "No sensor data · pacer only". **Open folder** shows the saved CSV in the file manager; **Start again** repeats the session |
| Edit timing | Custom only. Opens the inhale, exhale, and duration fields in the session toolbar. Select Done or start the guide to apply the values. |
| Inhale / Exhale | Custom only. 2–10 seconds each, with no breath holds |
| Session | Custom only. 0.5–30 minutes; timing settings are locked during an unfinished session |
| Target breaths/min | 60 divided by the length of one guided breath cycle in seconds; this is the guide's pace. Power and Train show the number of rounds instead |
| Breathing rate · belly belt | Detected belly-movement cycles; independent of the guide |
| Outline ring (your breathing) | Thin white circle on the guide ring that grows and shrinks with your measured belly movement, scaled to your last 20 s of breathing. Keep it in step with the guide ring. It learns which way your board reads on the inhale after about 20 s of following the guide (correlation with the guide, r ≥ 0.3). "You: no breathing movement" appears when the belt moves less than 30 ADC counts for 6 s; it is a hint, not an alarm. The note under the ring shows only while the guide runs; in demo it reads "Outline = simulated breathing" |
| Pulse | Estimate from the latest 3–8 accepted pulse intervals |
| Experimental SpO₂ | Uncalibrated firmware estimate in small print; `—` means unavailable |
| Trends | Heart rate (rose, bpm) and belt movement (mint, relative scale) share a 60-second time axis. Shaded bands show guided inhales, including the top-up breath in Reset; Power and Train draw no bands. For display only, beats that jump more than 20% from the previous one (double-counted or missed beats) are dropped and the rest drawn as a 3-beat running median; the belt is drawn as a 1 s moving average. CSV recordings keep every raw sample. |
| Heart-rate swing per breath · RSA | Max − min beat heart rate inside each completed guided breath, median of the last 5; needs 2 breaths with at least 3 beats each, blank whenever the pulse is blank. Beats whose interval jumps more than 20% from the previous beat are left out, and so is the beat after each one. Power and Train show the breath hold in its place, because the swing is defined per guided breath |
| Sensor setup → Connect USB | Opens the selected COM/serial port at 115200 baud. Opening it may reset the ESP32. |
| Use demo | Releases the serial connection and resets measurement histories |
| Record CSV… | Starts a recording by hand, to a location you choose, without starting the guide |

The breathing guide can run without valid measurements. Sensor streaming also continues while the guide is idle or paused. Switching sources stops recording so one file cannot silently mix demo and live data. Completing or ending a session stops its recording. Pausing keeps the file open but writes no rows to it until Resume. A recording you started by hand with **Record CSV…** keeps writing through a pause. Close the window or select **Stop recording** to flush and close the file.

The belt shows no rate for its first 20 seconds, then needs three breath intervals. Each peak and trough is confirmed when the smoothed signal reverses by 30% of the median recent breath size (at least 30 ADC counts), so slow belt drift is ignored. The rate is 60 divided by the median of recent peak-to-peak and trough-to-trough intervals, over about **4–40 breaths/min** while stationary. Irregular breathing is flagged ("Variable breathing · showing the median") rather than hidden. It rejects near-rail ADC values and intervals outside 1.4–15.3 s. With no movement, the last rate clears after 1.6 breath periods (at most about 15 s); there is no apnea alarm. This is a prototype algorithm, tested on synthetic signals and used in four recorded sessions on one person. The rate has not been checked against manual breath counts or a reference device (see the root README).

The heart-rate swing uses the guide's own breaths, so it only measures while the guide runs. Demo heart rate follows the demo's 12/min breathing, not the guide, so its swing is a display check, not a physiology result.

## Recording

Start records every session without asking for a file name. The file is `sessions/<method>_<YYYYmmdd>_<HHMMSS>.csv` in the project folder, for example `sessions/box-breathing_20261204_183038.csv`. The folder is created if it is missing. When the session completes or you end it, the file closes and the toolbar shows "Saved" with the file name and an **Open folder** button. If a recording you started by hand is already running, Start keeps writing to that file.

If a live source is sending nothing when you press Start, the app does not claim to record. The toolbar reads "No sensor data · pacer only, not recording", a **Sensor setup** button appears on the Overview, and no file is created. The recording starts by itself with the first sample that arrives during the session.

CSV includes UTC host receipt time, device milliseconds (session time and the algorithms use this device clock, not bursty USB receipt time), source (`demo`/`live`), session elapsed time and state, method, round, guide phase, hold time and settings, raw red/IR, contact and beat flags, pulse intervals, pulse estimate, experimental SpO₂, raw belt ADC, and measured breathing rate. `method` is the method's short name (`resonance`, `long-exhale`, `cyclic-sighing`, `box-breathing`, `power-breathing`, `breath-hold`, `custom`). `phase` is the guide's current phase in lower case, such as `inhale`, `top-up`, `hold`, `retention` or `rest`. `round` is filled for Power and Train. `hold_s` is the measured length of a Power hold in seconds, written once, on the first row after the hold ends. Missing values are empty fields, not zero or normal defaults. `bpm` in the breathing-rate column means **breaths per minute**; in `pulse_bpm` it means **beats per minute**.

Files stay on your computer; the app does not upload or transmit them. Writes flush about once a second, so a sudden crash or power loss may lose the newest buffered rows. Avoid leaving a recording you started by hand on longer than needed; its raw samples accumulate continuously, even while the guide is paused. Device timestamps wrap after roughly 49.7 days and restart after board reset. Host receipt timestamps include USB scheduling delay.

## Troubleshooting

| Problem | Check |
| --- | --- |
| No window | Run on a desktop, not a headless server; verify Tk with `python -m tkinter` |
| No ports | Install requirements, use a data cable, check the USB-UART driver, then Refresh |
| Access denied / port busy | Close Arduino Serial Monitor and other applications holding the same port |
| Linux permission error | Follow your distribution's serial-device access instructions; do not run the GUI as root |
| Optical readings stay blank | Confirm 0x57 wiring, finger placement, ambient-light shielding, contact threshold and signal amplitude |
| SpO₂ blank but pulse available | The oxygen algorithm needs usable red AND IR windows; allow settling and inspect raw data |
| Belt never finishes calibration | Look for `GY-6500 ready at 0x68` at boot. If it says not found, check 3V3, GND, SDA and SCL on the belt leads. `resp_raw` must not be null; keep still for the first 20 s |
| Belt calibrates but no rate | Ensure breathing tilts the GY-6500 (flat on the belly, X arrow toward the head); inspect `resp_raw` for changing, non-saturated counts |
| Values disappear | Data over one second old is cleared; no pulse for three seconds clears pulse history |
| USB unplugged | Reconnect the cable, select the correct port and click Connect USB again; reconnect is explicit |

The app skips oversized/malformed packets, uses a bounded serial queue, and clears stale readings. CSV recording stops on a detected USB disconnect. A prolonged busy GUI can lose samples; the reader reports a backlog instead of replaying old measurements as current.
