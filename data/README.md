# Session data

`sample_live_session.csv` is the only hardware recording in this repo: one 5-minute session on myself on 2026-12-04. It holds the columns of the app's session CSV that the figures need (7,417 rows, all `live`).

**Recording conditions** (as stated in the [README](../README.md#results-from-a-real-session)): ESP32 on USB, guide at 4 s in and 6 s out (6 breaths/min), finger resting on the MAX30102, GY-6500 strapped to the belly on 20 cm leads. The firmware commit and app version were not recorded with the file.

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

`tests/test_plot_session.py` checks the quoted numbers against this file.
