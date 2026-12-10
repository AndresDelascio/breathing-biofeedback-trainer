# Session data

Four hardware recordings, all of me, all rows `live`:

| File | Session | Used for |
| --- | --- | --- |
| `sample_live_session.csv` | Resonance, 5 min, 2026-12-09 | The README result and `tools/plot_session.py` figures |
| `first_session_20261204.csv` | Paced breathing, 2026-12-04, old SparkFun beat detector (7,417 rows) | The before/after beat-detector panel in the calibration figure |
| `cyclic_sighing_session.csv` | Cyclic sighing, 3 min, 2026-12-10 (4,556 rows), from `sessions/cyclic-sighing_20261210_000455.csv` | `tools/plot_methods.py` |
| `power_breathing_session.csv` | Power breathing, 2 rounds, 2026-12-10 (12,081 rows), from `sessions/power-breathing_20261210_000956.csv`; adds a `round` column | `tools/plot_methods.py` |

The resonance file is described below. It holds the columns of the app's session CSV that the figures need (7,592 rows, all `live`). It replaced the first recording as the sample; that one is kept as `first_session_20261204.csv`.

**Recording conditions** (as stated in the [README](../README.md#results-from-a-real-session)): ESP32 on USB, guide at 5.5 s in and 5.5 s out (5.5 breaths/min), finger resting on the MAX30102, GY-6500 strapped to the belly on 20 cm leads, firmware commit `9397bc9`. Copied from the app's `sessions/resonance_20261209_235325.csv`.

| Column | Unit or values | Meaning |
| --- | --- | --- |
| `source` | `live` or `demo` | Where the row came from; every row here is `live` |
| `session_s` | s | Session time on the ESP32's clock |
| `session_state` | `running`, ... | Guide state |
| `phase` | `inhale`, `exhale`, ... | Guide phase at that moment |
| `inhale_s`, `exhale_s` | s | Guide timing |
| `session_minutes` | min | Planned session length |
| `finger` | 0 or 1 | Finger contact on the pulse sensor |
| `beat` | 0 or 1 | A beat was detected in this packet |
| `ibi_ms` | ms | Interval since the previous beat, on beat rows |
| `pulse_bpm` | beats/min | Pulse estimate from recent intervals |
| `resp_raw` | counts, 0–4095 | Belly tilt; 2048 is the posture baseline, 200 counts per degree (an estimate, see [firmware](../firmware/README.md)) |
| `breathing_rate_bpm` | breaths/min | Breathing rate measured from the belt; empty while it settles |

Empty fields mean no value, never zero. Regenerate the README figures and numbers from this file:

```text
python tools/plot_session.py data/sample_live_session.csv
```

`tests/test_plot_session.py` checks the quoted numbers against this file. The calibration and method figures come from `python tools/plot_methods.py`, checked by `tests/test_plot_methods.py`. In the cyclic sighing file `inhale_s` is 3 (2 s in plus the 1 s top-up); in the power breathing file it is empty, since the phases are counted breaths and holds.
