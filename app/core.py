"""Pure timing, protocol and pulse calculations; no GUI or serial dependency."""

from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
from itertools import accumulate
import json
import math
import statistics


@dataclass(frozen=True)
class Sample:
    t_ms: int
    ir: int
    red: int
    finger: bool
    beat: bool
    ibi_ms: int | None
    spo2: int | None = None
    resp_raw: int | None = None


def parse_sample(line: str) -> Sample | None:
    """Parse protocol v1. Ignore boot/info messages, reject malformed samples."""
    try:
        data = json.loads(line)
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict) or data.get("type") != "sample":
        return None
    if type(data.get("v")) is not int or data["v"] != 1:
        raise ValueError("Unsupported sample protocol version")
    for key, maximum in (("t_ms", 0xFFFFFFFF), ("ir", 262143), ("red", 262143)):
        value = data.get(key)
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError(f"Invalid {key}")
    if type(data.get("finger")) is not bool or type(data.get("beat")) is not bool:
        raise ValueError("finger and beat must be booleans")
    ibi = data.get("ibi_ms")
    if data["beat"]:
        if not data["finger"] or type(ibi) is not int or not 300 <= ibi <= 2000:
            raise ValueError("Beat requires contact and a 300–2000 ms interval")
    elif ibi is not None:
        raise ValueError("Non-beat samples must have a null interval")
    spo2 = data.get("spo2")
    if spo2 is not None and (type(spo2) is not int or not 70 <= spo2 <= 100 or not data["finger"]):
        raise ValueError("SpO2 requires contact and a 70–100% value, or null")
    resp = data.get("resp_raw")
    if resp is not None and (type(resp) is not int or not 0 <= resp <= 4095):
        raise ValueError("resp_raw must be a 12-bit ADC value or null")
    return Sample(data["t_ms"], data["ir"], data["red"], data["finger"], data["beat"], ibi, spo2, resp)


def parse_message(line: str) -> tuple[str, bool] | None:
    """Return (readable text, is_error) for a firmware error or info packet, else None.

    Info packets carry setup hints such as "GY-6500 not found ... check 3V3, GND, SDA and SCL".
    """
    try:
        data = json.loads(line)
    except (ValueError, TypeError):
        return None
    if isinstance(data, dict) and data.get("type") in ("error", "info"):
        is_error = data["type"] == "error"
        return str(data.get("message") or ("Sensor error" if is_error else "Sensor info"))[:200], is_error
    return None


class DeviceClock:
    """Map the device's t_ms onto host monotonic seconds.

    USB delivers lines in bursts, so receipt time is jittery. The device clock is
    not. Anchor on the least-delayed packet seen so far: a packet that would map
    after its own receipt is faster than the anchor, so it becomes the anchor.
    A lag over 1 s means a device reset, a t_ms wrap or a long stall: re-anchor.
    Known limit: clock drift is not modelled. At about 50 ppm crystal error (assumed)
    the lag reaches 1 s and the clock re-anchors roughly every 5 h.
    """

    def __init__(self):
        self.offset: float | None = None

    def clear(self):
        self.offset = None

    def to_host(self, t_ms: int, received_at: float) -> float:
        t = t_ms / 1000
        if self.offset is None or not 0 <= received_at - (t + self.offset) <= 1:
            self.offset = received_at - t
        return t + self.offset


@dataclass(frozen=True)
class Phase:
    """One step of a breathing pattern. The guide ring moves from start to end (0 = empty, 1 = full)."""

    name: str
    seconds: float            # for a hold the user ends, this is the hard cap
    start: float = 0.0
    end: float = 0.0
    user_ends: bool = False   # a hold that runs until Session.breathe(); shown counting up
    paced: bool = True        # False: normal breathing, the ring sets no pace
    round: int = 0            # 1-based; 0 in methods without rounds
    breath: int = 0           # 1-based count inside fast breathing; 0 elsewhere

    def expansion(self, into: float) -> float:
        """Ring expansion `into` seconds after the phase starts. Half-cosine easing; holds stay flat."""
        progress = min(1.0, into / self.seconds) if self.seconds else 1.0
        return self.start + (self.end - self.start) * (1 - math.cos(math.pi * progress)) / 2


def phase_at(phases, ends, position: float) -> tuple[Phase, float, float]:
    """Phase at `position` seconds along a list of phases that finish at `ends`.

    Returns (phase, seconds into it, seconds left in it). A phase owns its start instant,
    so the boundary belongs to the next phase.
    """
    index = min(bisect_right(ends, position), len(phases) - 1)
    start = ends[index - 1] if index else 0.0
    return phases[index], position - start, ends[index] - position


class Plan:
    """One session as a list of phases.

    Fixed-cycle methods (minutes set) repeat the list until the minutes are up.
    Round-based methods (minutes None) run the list once; each phase carries its round.
    """

    def __init__(self, method: str, phases, minutes: float | None = None):
        self.method = method                  # slug, used in CSV rows and file names
        self.phases = tuple(phases)
        self.ends = list(accumulate(phase.seconds for phase in self.phases))  # s from the list's start
        self.cycle_s = self.ends[-1]          # one pass through the list
        self.minutes = minutes
        self.rounds = max(phase.round for phase in self.phases)
        self.breaths = max(phase.breath for phase in self.phases)   # fast breaths per round
        self.open_ended = any(phase.user_ends for phase in self.phases)

    @property
    def repeats(self) -> bool:
        return self.minutes is not None

    @property
    def breaths_per_minute(self) -> float | None:
        return 60 / self.cycle_s if self.repeats else None

    @property
    def length_text(self) -> str:
        return f"{self.minutes:g} min session" if self.repeats else f"{self.rounds} rounds"

    def at(self, elapsed: float) -> tuple[Phase, float, float]:
        """Phase lookup that loops the list for ever: (phase, s into it, s left)."""
        return phase_at(self.phases, self.ends, max(0.0, elapsed) % self.cycle_s)

    def inhale_spans(self) -> list[tuple[float, float]]:
        """(start_s, end_s) inside one cycle while the ring grows; back-to-back phases merge."""
        spans = []
        for phase, start, end in zip(self.phases, [0.0, *self.ends], self.ends):
            if phase.end <= phase.start:
                continue
            if spans and spans[-1][1] == start:
                spans[-1] = (spans[-1][0], end)
            else:
                spans.append((start, end))
        return spans


def cycle_plan(method: str, minutes: float, *steps: tuple[str, float, float, float]) -> Plan:
    """Fixed-cycle plan from (name, seconds, ring start, ring end) steps."""
    return Plan(method, [Phase(*step) for step in steps], minutes)


# Power breathing (Wim Hof-style). The method's own page gives no tempo; these are the app's defaults.
FAST_BREATHS = 30            # per round
FAST_BREATH_S = 1.5          # s in and s out
RETENTION_CAP_S = 180.0      # hard cap on the hold the user ends
RECOVERY_BREATH_S = 2.0      # s for the big breath in, and again for letting go
RECOVERY_HOLD_S = 15.0


def power_plan(rounds: int, breaths: int = FAST_BREATHS, retention_cap_s: float = RETENTION_CAP_S) -> Plan:
    """Each round: fast breaths, a hold with empty lungs that the user ends, then a recovery hold."""
    phases = []
    for number in range(1, rounds + 1):
        for breath in range(1, breaths + 1):
            phases.append(Phase("Inhale", FAST_BREATH_S, 0, 1, round=number, breath=breath))
            phases.append(Phase("Exhale", FAST_BREATH_S, 1, 0, round=number, breath=breath))
        phases += [Phase("Retention", retention_cap_s, user_ends=True, round=number),
                   Phase("Breathe in", RECOVERY_BREATH_S, 0, 1, round=number),
                   Phase("Recovery hold", RECOVERY_HOLD_S, 1, 1, round=number),
                   Phase("Let go", RECOVERY_BREATH_S, 1, 0, round=number)]
    return Plan("power-breathing", phases)


# Breath-hold trainer (CO2 table): the hold stays fixed and the rest before it shrinks.
CO2_RESTS_S = (120, 105, 90, 75, 60, 45)   # rounds past the sixth keep the 45 s floor
CO2_BREATH_IN_S = 3.0        # the last seconds of each rest, paced: a comfortable breath in
CO2_HOLD_LEVEL = 0.8         # ring level for "about 80% full"


def co2_rests(rounds: int) -> list[int]:
    """Rest in s before each hold. 4 rounds use the first four; 8 rounds repeat the 45 s floor."""
    return [CO2_RESTS_S[min(index, len(CO2_RESTS_S) - 1)] for index in range(rounds)]


def co2_plan(rounds: int, hold_s: float) -> Plan:
    """Each round: rest with normal breathing (no pacer), one breath in, then hold for hold_s."""
    phases = []
    for number, rest in enumerate(co2_rests(rounds), 1):
        phases += [Phase("Rest", rest - CO2_BREATH_IN_S, .2, .2, paced=False, round=number),
                   Phase("Breathe in", CO2_BREATH_IN_S, .2, CO2_HOLD_LEVEL, round=number),
                   Phase("Hold", hold_s, CO2_HOLD_LEVEL, CO2_HOLD_LEVEL, round=number)]
    return Plan("breath-hold", phases)


def mmss(seconds: float) -> str:
    """Whole seconds as m:ss, rounded down."""
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def cue_text(plan: Plan, phase: Phase, into: float, left: float) -> tuple[str, str]:
    """Ring text while the guide runs: (large cue, small detail)."""
    if phase.user_ends:
        return mmss(into), phase.name   # the time counts up and is the large text: the user decides the end
    if not phase.paced:
        # Short on purpose: both lines must fit inside the ring. The app adds "Breathe normally" under it.
        return phase.name, f"{mmss(math.ceil(left))} left"
    if phase.breath:
        return phase.name, f"Breath {phase.breath} of {plan.breaths}"
    seconds = math.ceil(left)
    return phase.name, f"{seconds} second" if seconds == 1 else f"{seconds} seconds"


def session_filename(method: str, started) -> str:
    """CSV name for a session recording, e.g. box-breathing_20261204_183038.csv."""
    return f"{method}_{started:%Y%m%d_%H%M%S}.csv"


@dataclass(frozen=True)
class Settings:
    """Custom timing: inhale and exhale only, as typed in the timing editor."""

    inhale: float = 4.0
    exhale: float = 6.0
    minutes: float = 5.0

    def __post_init__(self):
        for name, low, high in (("inhale", 2, 10), ("exhale", 2, 10), ("minutes", 0.5, 30)):
            value = getattr(self, name)
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{name.capitalize()} must be between {low} and {high}.")

    @property
    def breaths_per_minute(self) -> float:
        return 60 / (self.inhale + self.exhale)

    def plan(self) -> Plan:
        return cycle_plan("custom", self.minutes, ("Inhale", self.inhale, 0, 1), ("Exhale", self.exhale, 1, 0))

    def phase(self, elapsed: float) -> tuple[str, float, float]:
        """Return phase, smooth circle expansion [0,1], seconds left in phase."""
        phase, into, left = self.plan().at(elapsed)
        return phase.name, phase.expansion(into), left


class Session:
    """Monotonic clock: paused time is excluded and completion is bounded."""

    def __init__(self, settings: "Settings | Plan"):
        # Custom timing arrives as Settings; the named methods arrive as a ready Plan.
        self.settings = settings
        self.plan = settings.plan() if isinstance(settings, Settings) else settings
        self.ends = list(self.plan.ends)  # own copy: breathe() moves the end of a user-timed hold
        self.accumulated = 0.0
        self.started_at: float | None = None

    @property
    def running(self) -> bool:
        return self.started_at is not None

    @property
    def total_s(self) -> float:
        """Session length. For power breathing this is the longest case until each hold ends."""
        return self.plan.minutes * 60 if self.plan.repeats else self.ends[-1]

    def elapsed(self, now: float) -> float:
        active = max(0.0, now - self.started_at) if self.running else 0.0
        return min(self.total_s, self.accumulated + active)

    def complete(self, now: float) -> bool:
        return self.elapsed(now) >= self.total_s

    def start(self, now: float):
        if not self.running and not self.complete(now):
            self.started_at = now

    def pause(self, now: float):
        self.accumulated = self.elapsed(now)
        self.started_at = None

    def phase(self, elapsed: float) -> tuple[Phase, float, float]:
        """Phase at `elapsed` session seconds: (phase, s into it, s left in it)."""
        plan = self.plan
        return phase_at(plan.phases, self.ends, elapsed % plan.cycle_s if plan.repeats else elapsed)

    def breathe(self, now: float) -> float | None:
        """End the running user-timed hold now. Returns its length in s, or None if there is none."""
        if not self.running:
            return None
        elapsed = self.elapsed(now)
        phase, into, left = self.phase(elapsed)
        if not phase.user_ends or left <= 0:
            return None
        index = self.plan.phases.index(phase)
        # Set this end to `elapsed` itself, not end - left, so the hold counts as finished right now.
        self.ends[index:] = [elapsed, *(end - left for end in self.ends[index + 1:])]
        return into

    def holds(self, elapsed: float) -> list[float]:
        """Length in s of every user-timed hold finished by `elapsed`, ended by the user or by the cap."""
        return [end - start for phase, start, end in zip(self.plan.phases, [0.0, *self.ends], self.ends)
                if phase.user_ends and end <= elapsed]


class PulseTracker:
    """Average eight recent accepted pulse intervals; clear on contact/data loss.

    Bounds remove impossible-for-this-prototype readings, not motion artifacts.
    This is a PPG pulse estimate, not an ECG/HRV or signal-quality classifier.
    """

    def __init__(self):
        self.intervals: deque[int] = deque(maxlen=8)
        self.last_beat: float | None = None

    def clear(self):
        self.intervals.clear()
        self.last_beat = None

    def update(self, sample: Sample, now: float):
        if not sample.finger:
            self.clear()
            return
        if self.last_beat is not None and now - self.last_beat > 3:
            self.clear()
        if sample.beat and sample.ibi_ms is not None:
            self.intervals.append(sample.ibi_ms)
            self.last_beat = now

    def bpm(self, now: float) -> float | None:
        if self.last_beat is None or now - self.last_beat > 3:
            self.clear()
        if len(self.intervals) < 3:
            return None
        return 60000 * len(self.intervals) / sum(self.intervals)


# Artifact beat rejection for the swing: drop a beat whose interval differs from the
# previous beat's by more than this fraction (the common 20% successive-difference rule
# for beat-interval cleaning). A missed beat doubles the interval, an extra beat splits it,
# so both are caught. ASSUMED: not yet checked on recorded beats from this sensor.
MAX_BEAT_CHANGE = 0.2


def clean_beats(beats):
    """Drop beats whose interval differs from the previous raw beat's by more than
    MAX_BEAT_CHANGE. beats: (time_s, bpm). A double-counted beat reads ~180 bpm,
    a missed one ~40 bpm; both fail here."""
    kept = []
    previous = None
    previous_failed = False
    for elapsed, bpm in beats:
        # Compare with the previous raw beat, not the last kept one, so one bad
        # first beat cannot lock out every good beat after it. Also drop the beat
        # after a failed one: an extra beat splits one interval in two (857 ms ->
        # 400 + 457 ms), and the second half passes when compared with the first.
        failed = previous is not None and abs(60 / bpm - 60 / previous) > MAX_BEAT_CHANGE * 60 / previous
        if not failed and not previous_failed:
            kept.append((elapsed, bpm))
        previous, previous_failed = bpm, failed
    return kept


def smooth_beats(beats, n=3):
    """Heart-rate trace for display: clean_beats, then a trailing median of n beats.
    n=3 (~2.5 s at 74 bpm) removes single spikes but keeps the ~10 s swing at 6 breaths/min."""
    kept = clean_beats(beats)[1:]  # the first beat has nothing to be checked against
    return [(t, statistics.median(v for _, v in kept[max(0, i - n + 1):i + 1])) for i, (t, _) in enumerate(kept)]


def moving_average(points, window_s=1.0):
    """Trailing mean over window_s seconds of (time_s, value) points. None stays None
    and restarts the window, so dropouts still show as gaps."""
    out, window, total = [], deque(), 0.0
    for t, v in points:
        if v is None:
            out.append((t, None))
            window.clear()
            total = 0.0
            continue
        window.append((t, v))
        total += v
        while t - window[0][0] > window_s:
            total -= window.popleft()[1]
        out.append((t, total / len(window)))
    return out


def hr_swing(beats: list[tuple[float, float]], period_s: float) -> float | None:
    """Heart-rate swing per guided breath (max − min bpm), the size of RSA.

    Respiratory sinus arrhythmia: heart rate rises on the inhale and falls on the
    exhale, most strongly near 6 breaths/min, so this is the number paced breathing
    can change. beats: (session_s, bpm) per beat. Beats failing MAX_BEAT_CHANGE are
    left out. Median over the last 5 completed guide cycles with at least 3 beats
    each; None until there are 2 such cycles.
    """
    swings = breath_swings(beats, period_s)
    return statistics.median(swings[-5:]) if len(swings) >= 2 else None


def breath_swings(beats: list[tuple[float, float]], period_s: float) -> list[float]:
    """Max − min bpm inside each completed guide cycle that has at least 3 clean beats, oldest first."""
    cycles: dict[int, list[float]] = {}
    for elapsed, bpm in clean_beats(beats):
        cycles.setdefault(int(elapsed // period_s), []).append(bpm)
    if not cycles:
        return []
    current = max(cycles)  # still in progress, so not a full breath yet
    return [max(v) - min(v) for k, v in sorted(cycles.items()) if k != current and len(v) >= 3]


def session_swing(beats: list[tuple[float, float]], period_s: float) -> tuple[float, int] | None:
    """Swing for the end-of-session summary: (median bpm, breaths used) over every guided breath.

    Computed from the same per-breath swings as hr_swing, but over the whole session
    instead of the last 5 breaths. The last breath that has beats is left out, as there.
    """
    swings = breath_swings(beats, period_s)
    return (statistics.median(swings), len(swings)) if len(swings) >= 2 else None


class RunningMean:
    """Mean of the values added so far. None values (no reading) are skipped."""

    def __init__(self):
        self.total, self.count = 0.0, 0

    def add(self, value: float | None):
        if value is not None:
            self.total += value
            self.count += 1

    @property
    def mean(self) -> float | None:
        return self.total / self.count if self.count else None


class BreathTracker:
    """Find each breath's own peak and trough in the belt signal, independently of pacing.

    A peak is confirmed once the smoothed signal falls back from its running maximum
    by a swing threshold (a trough likewise, rising from its minimum). The threshold
    is a fraction of the median recent peak-to-trough swing, so it follows the user's
    breath size, and slow baseline drift, which never reverses by a breath's size,
    is ignored. Rate = 60 / median of recent peak-to-peak and trough-to-trough intervals.
    Movement can still look like breathing: this is not an apnea detector.
    """

    # Tuned on the synthetic stress cases in tests/test_breathing_stress.py.
    SMOOTH_TAU_S = 0.25        # EMA time constant; removes ADC noise, keeps 40/min breaths
    WARMUP_S = 20              # no rate shown for the first 20 s of belt data
    MIN_SWING = 30             # ADC counts; smaller reversals are noise, not breaths
    SWING_FRACTION = 0.3       # of the median recent swing
    MIN_INTERVAL_S = 1.4       # 40/min with tolerance for 40 ms sampling
    MAX_INTERVAL_S = 15.3      # 4/min with tolerance
    VARIABLE_CV = 0.25         # interval spread above this is flagged, not hidden

    def __init__(self):
        self.clear()

    def clear(self):
        self.smoothed = None
        self.last_sample_time = None
        self.started = None
        self.direction = 0              # +1 rising toward a peak, -1 falling toward a trough
        self.high = self.low = None     # (time_s, value) running extremes since the last turn
        self.last_turn = None           # (time_s, value) of the last confirmed peak or trough
        self.peaks = deque(maxlen=6)    # times; 5 intervals each from peaks and troughs
        self.troughs = deque(maxlen=6)
        self.swings = deque(maxlen=6)   # recent peak-to-trough sizes, ADC counts
        self.status = "Waiting for breathing belt"

    def update(self, raw: int | None, now: float):
        if raw is None or raw < 100 or raw > 4000:
            self.clear()
            self.status = "Check belt wiring / fit"
            return
        if self.last_sample_time is not None and now - self.last_sample_time > 1:
            self.clear()
        dt = 0.04 if self.last_sample_time is None else max(0, now - self.last_sample_time)
        self.last_sample_time = now
        if self.started is None:
            self.started = now
        alpha = 1 - math.exp(-dt / self.SMOOTH_TAU_S)
        s = raw if self.smoothed is None else self.smoothed + alpha * (raw - self.smoothed)
        self.smoothed = s
        if self.high is None:
            self.high = self.low = (now, s)
        threshold = max(self.MIN_SWING, self.SWING_FRACTION * statistics.median(self.swings)) \
            if self.swings else self.MIN_SWING
        if self.direction >= 0 and s >= self.high[1]:
            self.high = (now, s)
        if self.direction <= 0 and s <= self.low[1]:
            self.low = (now, s)
        if self.direction >= 0 and self.high[1] - s > threshold:
            self._turn(self.peaks, self.high[1], now)
            self.direction, self.low = -1, (now, s)
        elif self.direction <= 0 and s - self.low[1] > threshold:
            self._turn(self.troughs, self.low[1], now)
            self.direction, self.high = 1, (now, s)
        self.status = self._status(now)

    def _turn(self, turns: deque, value: float, now: float):
        # Time the turn when it is confirmed, on the steep slope, not at the flat
        # extreme, where noise moves the peak by ~0.3 s on slow breaths.
        if self.last_turn is not None:
            self.swings.append(abs(value - self.last_turn[1]))
        self.last_turn = (now, value)
        if turns and now - turns[-1] > self.MAX_INTERVAL_S:
            turns.clear()  # too long to be one breath: start counting afresh
        turns.append(now)

    def _intervals(self) -> list[float]:
        intervals = [b - a for turns in (self.peaks, self.troughs)
                     for a, b in zip(turns, list(turns)[1:])]
        return [i for i in intervals if self.MIN_INTERVAL_S <= i <= self.MAX_INTERVAL_S]

    def _median_interval(self, now: float) -> float | None:
        """Median breath interval in s, or None while warming up or without recent breaths."""
        if self.started is None or now - self.started < self.WARMUP_S:
            return None
        intervals = self._intervals()
        if len(intervals) < 3:
            return None
        median = statistics.median(intervals)
        if now - self.last_turn[0] > min(15.5, 1.6 * median):
            return None
        return median

    def _status(self, now: float) -> str:
        if now - self.started < self.WARMUP_S:
            return f"Calibrating belt · {math.ceil(self.WARMUP_S - (now - self.started))} s"
        if self._median_interval(now) is None:
            return "No clear breathing movement" if self.last_turn is None else "Collecting breathing cycles"
        intervals = self._intervals()
        if statistics.pstdev(intervals) > self.VARIABLE_CV * statistics.median(intervals):
            return "Variable breathing · showing the median"
        return "Belt movement detected"

    def rate(self, now: float) -> float | None:
        """Breaths/min from recent cycles; None if stale, warming up or no clear breaths. No side effects."""
        if self.last_sample_time is None or now - self.last_sample_time > 1:
            return None
        median = self._median_interval(now)
        return None if median is None else 60 / median


def breath_level(belt, now: float, sign: int = 1, window_s: float = 20.0, flat_s: float = 6.0,
                 min_swing: float = BreathTracker.MIN_SWING) -> tuple[float | None, bool]:
    """Live breath position for the guide ring: 0 = fully out, 1 = fully in.

    belt holds (time_s, resp_raw). The level is scaled to the min..max of the last
    window_s of 5-sample means, so it follows the user's own breath size; sign = -1
    flips it for boards that read lower on the inhale. Returns (level, moving): level
    is None without fresh data or without movement to scale; moving is False when the
    last flat_s seconds changed less than min_swing counts (breath held or belt still).
    """
    recent = [(t, v) for t, v in belt if now - window_s <= t <= now and v is not None and 100 <= v <= 4000]
    if len(recent) < 5 or now - recent[-1][0] > 1:
        return None, False
    smooth = [(recent[i][0], sum(v for _, v in recent[i - 4:i + 1]) / 5) for i in range(4, len(recent))]
    values = [v for _, v in smooth]
    still = [v for t, v in smooth if now - t <= flat_s]
    moving = max(still) - min(still) >= min_swing
    low, high = min(values), max(values)
    if high - low < min_swing:
        return None, moving
    level = (values[-1] - low) / (high - low)
    return (level if sign > 0 else 1 - level), moving


def inhale_sign(pairs, min_pairs: int = 500, min_r: float = 0.3) -> int | None:
    """+1 if the belt reading rises on the guided inhale, -1 if it falls, None while unclear.

    pairs holds (resp_raw, guide expansion 0..1) taken while the guide runs; 500 pairs
    is 20 s at 25 Hz. min_r is an assumed floor, not tuned on recordings.
    """
    if len(pairs) < min_pairs:
        return None
    raw, guide = zip(*pairs)
    try:
        r = statistics.correlation(raw, guide)
    except statistics.StatisticsError:  # a constant series has no correlation
        return None
    return None if abs(r) < min_r else (1 if r > 0 else -1)
