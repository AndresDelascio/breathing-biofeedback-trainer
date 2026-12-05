"""The breathing methods in the picker: timing, walkthrough text and evidence.

The text is copied from docs/breathing_methods.md, which holds the full study notes.
Change that file first, then copy the wording here. Do not add claims here.
"""

from dataclasses import dataclass
from typing import Callable

from core import Phase, Plan, co2_plan, cycle_plan, power_plan

SAFETY_CONFIRM = ("I am sitting or lying down, not in or near water, "
                  "and none of the listed conditions apply")
READING_NOTE = ("\"Summary only\" means the number was read from an abstract, not from the full paper. "
                "Grades are this project's own reading of the studies, not an official rating. "
                "Full notes: docs/breathing_methods.md.")

SOURCES = {
    "laborde": "Laborde S. et al. 2022, Neurosci Biobehav Rev 138:104711. "
               "https://doi.org/10.1016/j.neubiorev.2022.104711",
    "shao": "Shao R., Man I.S.C., Lee T.M.C. 2024, Mindfulness. https://doi.org/10.1007/s12671-023-02294-2",
    "lehrer": "Lehrer P. et al. 2020, Appl Psychophysiol Biofeedback 45:109–129. "
              "https://doi.org/10.1007/s10484-020-09466-z",
    "goessl": "Goessl V.C., Curtiss J.E., Hofmann S.G. 2017, Psychol Med 47:2578–2586. "
              "https://doi.org/10.1017/S0033291717001003",
    "suminska": "Sumińska et al. 2026, Sci Rep. https://doi.org/10.1038/s41598-026-53333-6",
    "hirsch": "Hirsch J.A., Bishop B. 1981, Am J Physiol 241:H620. "
              "https://doi.org/10.1152/ajpheart.1981.241.4.H620",
    "mahtani": "Mahtani K.R. et al. 2012, J Hypertens (RESPeRATE meta-analysis). "
               "https://pubmed.ncbi.nlm.nih.gov/22495126/",
    "bp2019": "Slow breathing and blood pressure meta-analysis 2019 (17 RCTs). "
              "https://pubmed.ncbi.nlm.nih.gov/31331557/",
    "ma": "Ma X. et al. 2017, Front Psychol. https://doi.org/10.3389/fpsyg.2017.00874",
    "presleep": "Presleep slow breathing pilot 2020, Sci Rep. https://pubmed.ncbi.nlm.nih.gov/32366866/",
    "balban": "Balban M.Y. et al. 2023, Cell Rep Med 4:100895. https://doi.org/10.1016/j.xcrm.2022.100895",
    "mcallister": "McAllister M.J. et al. 2026, Compr Psychoneuroendocrinol. "
                  "https://doi.org/10.1016/j.cpnec.2026.100360",
    "kox": "Kox M. et al. 2014, PNAS 111:7379–7384. https://doi.org/10.1073/pnas.1322174111",
    "almahayni": "Almahayni O., Hammond L. 2024, PLoS ONE 19:e0286933. "
                 "https://doi.org/10.1371/journal.pone.0286933",
    "citherlet": "Citherlet T. et al. 2021, Front Sports Act Living. https://doi.org/10.3389/fspor.2021.700757",
    "wimhof": "Wim Hof Method, breathing exercises and safety warnings. "
              "https://wimhofmethod.com/breathing-exercises, https://wimhofmethod.com/safety-warnings",
    "bourdas": "Bourdas D.I. et al. 2015, Aerosp Med Hum Perform 86(1):27.",
}

SLOW_BREATHING_SAFETY = (
    "Do not strain, and stop if dizzy.",
    "Talk to a doctor first if you have severe asthma or COPD, a heart-rhythm disorder, pregnancy "
    "complications, or take BP medication. Slow breathing lowers BP.")
HOLD_SAFETY = (
    "Never practise in or near water, in a bath, while driving, or standing.",
    "Do not practise if you are pregnant, or have epilepsy, heart disease, high blood pressure or panic "
    "disorder. See a doctor if you have any medical condition. Fainting means you went too far.")


@dataclass(frozen=True)
class Method:
    slug: str                          # CSV `method` value and recording file name
    label: str                         # picker text
    purpose: str
    pattern: tuple[str, ...]
    steps: tuple[str, ...]
    cues: str
    evidence: tuple[str, ...]          # study, design, n, effect
    grade: str
    unsupported: tuple[str, ...]       # what the app must not claim
    safety: tuple[str, ...]
    sources: tuple[str, ...] = ()      # keys of SOURCES
    lengths: tuple[float, ...] = ()    # choices in `unit`; empty for Custom, which has its own editor
    default_length: float = 0
    unit: str = "min"                  # "min" or "rounds"
    option_caption: str = ""
    options: tuple[tuple[str, float], ...] = ()   # (label, value); the first is the default
    build: Callable[[float, float | None], Plan] | None = None   # (length, option value) -> Plan
    example: Callable[[], Plan] | None = None     # shortened plan for the Example tab
    example_note: str = ""
    safety_line: str = ""              # set for hold methods: shown under the ring, and Start asks to confirm


def _box(minutes, side_s):
    return cycle_plan("box-breathing", minutes, ("Inhale", side_s, 0, 1), ("Hold", side_s, 1, 1),
                      ("Exhale", side_s, 1, 0), ("Hold empty", side_s, 0, 0))


METHODS = (
    Method(
        slug="resonance", label="Relax · Resonance breathing",
        purpose="Relax. The heart-rate swing per breath (RSA) is largest at about "
                "6 breaths/min.",
        pattern=("Inhale 5.5 s, exhale 5.5 s, through the nose, with no holds (5.5 breaths/min).",
                 "A personal resonance rate falls between about 4.5 and 6.5 breaths/min. A fixed pace of "
                 "about 6 breaths/min worked as well as a personal one in Sumińska 2026."),
        steps=("Sit upright with one hand on your belly.",
               "Breathe out gently.",
               "Breathe in through your nose as the ring grows, letting your belly rise.",
               "Breathe out through your nose as the ring shrinks, without forcing it.",
               "Keep the breath smooth with no pause, and let the ring set the pace.",
               "If you feel dizzy, go back to normal breathing."),
        cues="\"Belly out, slow\" / \"Let it fall, soft\".",
        evidence=(
            "Laborde 2022. Meta-analysis of 223 studies: vagal HRV rises during slow breathing, right after "
            "one session, and after weeks of practice. Summary only.",
            "Shao 2024. Meta-analysis of 31 studies, n = 1133: immediate RMSSD SMD 0.37 (95% CI 0.16–0.58), "
            "systolic BP SMD −0.45. Summary only.",
            "Lehrer 2020. HRV-biofeedback meta-analysis of 58 RCTs: small-to-moderate effects, largest for "
            "anxiety, depression, anger and performance, smallest for sleep and PTSD.",
            "Goessl 2017. 24 studies, n = 484: self-reported stress and anxiety, biofeedback vs control "
            "g = 0.83.",
            "Sumińska 2026. RCT, n = 88, 4 weeks: stress, anxiety and depression (DASS-21) improved vs "
            "control; resting HRV did not change.",
            "Hirsch & Bishop 1981. Seated adults reached a heart-rate swing of about 20 ± 5 bpm below "
            "6 breaths/min. Above about 7 breaths/min the swing fell steeply.",
            "Blood pressure, 2019 meta-analysis of 17 RCTs. Slow breathing for at least 4 weeks lowered BP "
            "by −5.6 / −3.0 mmHg in people with high or borderline BP. Quality is low, with high "
            "heterogeneity.",
            "Mahtani 2012. Device-guided breathing meta-analysis: about −3.7 mmHg systolic, and no effect "
            "once manufacturer-linked trials were removed."),
        grade="Strong for acute HRV; moderate for stress and anxiety; weak and slow (weeks) for BP.",
        unsupported=(
            "The 20 ± 5 bpm swing is a ceiling for young adults breathing deeply, not a resting norm. "
            "Compare yourself with your own baseline.",
            "Resting HRV did not change after 4 weeks in Sumińska 2026.",
            "The app does not measure blood pressure."),
        safety=SLOW_BREATHING_SAFETY,
        sources=("laborde", "shao", "lehrer", "goessl", "suminska", "hirsch", "bp2019", "mahtani"),
        lengths=(5, 10, 15, 20), default_length=10,
        build=lambda minutes, option: cycle_plan("resonance", minutes,
                                                 ("Inhale", 5.5, 0, 1), ("Exhale", 5.5, 1, 0))),
    Method(
        slug="long-exhale", label="Sleep · Long exhale wind-down",
        purpose="A calming wind-down before bed.",
        pattern=("Inhale 4 s through the nose, then exhale 6 s through the nose or pursed lips. No holds "
                 "(6 breaths/min).",
                 "Deeper option: exhale 8 s (5 breaths/min)."),
        steps=("Lie down or sit back, with one hand on your belly.",
               "Breathe in through your nose for 4 s, letting the belly rise.",
               "Breathe out slowly for 6 s, as if fogging a mirror.",
               "Keep your shoulders and jaw loose.",
               "Once 6 s feels easy, try the 8 s exhale. Stop short of air hunger."),
        cues="\"Fill the belly\" / \"Long and slow, let go\".",
        evidence=(
            "Ma 2017. RCT, n = 40, 20 sessions over 8 weeks of slow diaphragmatic breathing: lower salivary "
            "cortisol, better sustained attention and lower negative affect than controls. Summary only.",
            "Presleep slow breathing, 2020 crossover pilot, n = 20, polysomnography. HRV rose, but there "
            "was \"no robust effect on sleep quality\".",
            "Lehrer 2020. Meta-analysis of 58 RCTs: sleep was among the smallest effects."),
        grade="Moderate for calming down; weak for sleep itself.",
        unsupported=(
            "\"Better sleep\": the one sleep-lab pilot found no robust effect on sleep quality.",
            "No trial has tested a 4:6 exhale ratio against equal inhale and exhale."),
        safety=(*SLOW_BREATHING_SAFETY, "Never force the long exhale."),
        sources=("ma", "presleep", "lehrer"),
        lengths=(5, 10, 15), default_length=10,
        option_caption="Exhale", options=(("6 s exhale", 6), ("8 s exhale", 8)),
        build=lambda minutes, exhale_s: cycle_plan("long-exhale", minutes,
                                                   ("Inhale", 4, 0, 1), ("Exhale", exhale_s, 1, 0))),
    Method(
        slug="cyclic-sighing", label="Reset · Cyclic sighing",
        purpose="Mood reset and calm focus.",
        pattern=("Inhale 2 s through the nose, then a 1 s top-up sniff, then a slow exhale of about 6 s "
                 "through the mouth. No holds (about 6.7 breaths/min).",
                 "The paper verifies the double inhale and the long exhale. The seconds are this app's "
                 "pacing choice."),
        steps=("Sit or stand tall and drop your shoulders.",
               "Breathe in through your nose until nearly full.",
               "Without breathing out, take a second short sniff to top up.",
               "Sigh out slowly through your mouth until empty.",
               "Repeat for 5 min. If you feel dizzy, breathe normally."),
        cues="\"In\" / \"Top up\" / \"Slow sigh out\".",
        evidence=(
            "Balban 2023 (Cell Reports Medicine). Remote RCT, 108 randomised: cyclic sighing 30 (27 "
            "analysed), box breathing 21, cyclic hyperventilation 33, mindfulness 24.",
            "Dose: 5 min/day for 28 days. Measured adherence was about 5.8 min/day.",
            "Positive affect (PANAS), mean daily change: cyclic sighing +1.89 (p = 0.025), box breathing "
            "+1.84, hyperventilation +1.97, mindfulness +1.22 (p = 0.06).",
            "Cyclic sighing beat mindfulness on positive affect and on lowering respiratory rate "
            "(p < 0.05).",
            "State anxiety fell in all groups, with no difference between them."),
        grade="Moderate for mood. The trial was small, unblinded and self-reported.",
        unsupported=(
            "\"Reduces anxiety more than meditation\": anxiety fell equally in all groups.",
            "An HRV benefit: resting heart rate and RMSSD did not change."),
        safety=("Low risk. Stop if you feel dizzy or tingly, and never force the top-up.",),
        sources=("balban",),
        lengths=(3, 5, 10), default_length=5,
        build=lambda minutes, option: cycle_plan(
            "cyclic-sighing", minutes,
            ("Inhale", 2, 0, .85), ("Top-up", 1, .85, 1), ("Exhale", 6, 1, 0))),
    Method(
        slug="box-breathing", label="Focus · Box breathing",
        purpose="A steady, even pattern to use under pressure.",
        pattern=("Inhale 4 s, hold 4 s, exhale 4 s, hold empty 4 s, through the nose (3.75 breaths/min).",
                 "Easier option: 3 s per side."),
        steps=("Sit upright and breathe out fully once.",
               "Breathe in for 4 s.",
               "Hold gently for 4 s.",
               "Breathe out slowly for 4 s.",
               "Hold empty for 4 s.",
               "Repeat. If the holds feel like a struggle, switch to 3 s per side."),
        cues="\"In\" / \"Hold\" / \"Out\" / \"Rest empty\".",
        evidence=(
            "Balban 2023. Remote RCT, box breathing group, 19 analysed: positive affect +1.84 (p = 0.026); "
            "state anxiety fell about −3.75 points, no better than mindfulness.",
            "McAllister 2026. RCT, n = 66, before a virtual stress test. Box breathing and a 3:6 "
            "long-exhale pattern both blunted the rise in heart rate, anxiety and salivary amylase seen "
            "in controls. Summary only, with no numbers."),
        grade="Weak–moderate.",
        unsupported=(
            "\"Improves focus\": McAllister 2026 found no difference on cognitive tests.",
            "An HRV or heart-rate benefit: Balban 2023 found none.",
            "Its military and first-responder use is anecdote, not trial evidence."),
        safety=("Skip the holds if you have uncontrolled high BP, are pregnant, have heart or lung "
                "disease, or if air hunger triggers panic.",
                "Never practise while driving or in water."),
        sources=("balban", "mcallister"),
        lengths=(3, 5, 10), default_length=5,
        option_caption="Sides", options=(("4 s sides", 4), ("3 s sides", 3)),
        build=_box),
    Method(
        slug="power-breathing", label="Power · Wim Hof-style breathing",
        purpose="Energy and hold practice. The app times each hold instead of the heart-rate swing.",
        pattern=("30 deep breaths: belly in, relaxed exhale through the mouth, about 1.5 s in and 1.5 s "
                 "out. The official page gives no tempo; 1.5 s each way is this app's default.",
                 "After the last exhale, hold with empty lungs until you first clearly need to breathe. "
                 "You press Breathe to end the hold. The app times it, with a hard cap at 3:00.",
                 "Recovery: one big breath in, hold 15 s, then let go.",
                 "Repeat for 3 rounds (4 for experienced users)."),
        steps=("Sit or lie down, on an empty stomach, belly free. Never stand.",
               "Follow the ring: belly out on the breath in, let go on the breath out.",
               "Tingling fingers and light-headedness are expected and pass.",
               "After breath 30, let the air out and relax. No struggle. Press Breathe (or the space bar) "
               "at the first clear urge.",
               "Take a big breath in and hold for 15 s, then let go.",
               "The app shows each round's hold time."),
        cues="\"Belly out\" / \"Let go\" / \"Relax, no struggle\" / \"Big breath in\".",
        evidence=(
            "Kox 2014 (PNAS). RCT, n = 24 healthy men. After a 10-day program of meditation, this "
            "breathing and cold exposure, injected endotoxin gave higher epinephrine, more IL-10, lower "
            "TNF-α, IL-6 and IL-8, and fewer flu-like symptoms.",
            "Almahayni & Hammond 2024 (PLoS ONE). Systematic review of 8 trials: promising but limited. "
            "Exercise-performance results were mixed.",
            "Citherlet 2021. Crossover, n = 15 runners: SpO₂ fell to about 60 ± 12% at the end of holds, "
            "end-tidal CO₂ was 17–19 mmHg after the fast breaths, and repeated-sprint performance did not "
            "improve. Summary only."),
        grade="Weak for health claims.",
        unsupported=(
            "Lung capacity: no evidence shows this method raises vital capacity.",
            "Breathing alone: the Kox 2014 program also had meditation and cold exposure.",
            "Heart-rate swing per breath is not meaningful for this method."),
        safety=("Fast breathing lowers CO₂, which delays the urge to breathe while oxygen keeps falling. "
                "You can black out without warning.",
                *HOLD_SAFETY,
                "The Wim Hof Method's own safety page gives the same water, driving, pregnancy and "
                "epilepsy warnings."),
        sources=("kox", "almahayni", "citherlet", "wimhof"),
        lengths=(3, 4), default_length=3, unit="rounds",
        build=lambda rounds, option: power_plan(int(rounds)),
        example=lambda: power_plan(1, breaths=3, retention_cap_s=6),
        example_note="Shortened preview: 3 of the 30 breaths, and a hold cut off at 6 s.",
        safety_line="Sit or lie down. Never in or near water, driving or standing. "
                    "You can black out without warning."),
    Method(
        slug="breath-hold", label="Train · Breath-hold (CO₂ table)",
        purpose="Trains breath-hold time and CO₂ tolerance.",
        pattern=("Breathe normally (the app shows no pacer). Then take a comfortable breath in, about 80% "
                 "full, and hold for the target time.",
                 "Rests shrink each round: 2:00, 1:45, 1:30, 1:15, 1:00, 0:45. Rests never go below 0:45.",
                 "The target hold is about half your comfortable maximum: 20, 30, 45 or 60 s. This "
                 "\"50% of max\" rule is a freediving custom, not a tested protocol.",
                 "Never do fast breathing before a hold."),
        steps=("Sit or lie down, away from water.",
               "Breathe normally during the rest.",
               "At \"Breathe in\", take a comfortable breath in. Then hold, relaxed, while the ring says "
               "\"Hold\".",
               "Breathe out when the hold ends, or earlier if it becomes a struggle. Ending early is fine.",
               "Do at most one table a day."),
        cues="\"Breathe normally\" / \"Breathe in\" / \"Hold\".",
        evidence=(
            "Bourdas 2015. Hold time rose with training, but CO₂ sensitivity at rest did not change. "
            "There was no control group.",
            "A 2024 crossover, n = 28 novices, found CO₂ and O₂ tables no better than plain maximal "
            "holds. Summary only.",
            "An 8-week dry apnea RCT reported a larger spleen (a store of red blood cells). Summary only.",
            "Hold-time gains may be partly practice and getting used to the urge to breathe."),
        grade="Low.",
        unsupported=(
            "\"Increases lung capacity\": one 8-week static apnea study reported FVC +12.4%, but it was "
            "not verified and its design is unknown.",
            "Tables were no better than plain maximal holds in the 2024 crossover."),
        safety=("Never do fast breathing before a hold. It delays the urge to breathe while oxygen keeps "
                "falling, and you can black out without warning.",
                *HOLD_SAFETY,
                "Stop if you feel dizzy or have chest pain."),
        sources=("bourdas",),
        lengths=(4, 6, 8), default_length=6, unit="rounds",
        option_caption="Target hold",
        options=(("20 s hold", 20), ("30 s hold", 30), ("45 s hold", 45), ("60 s hold", 60)),
        build=lambda rounds, hold_s: co2_plan(int(rounds), hold_s),
        example=lambda: Plan("breath-hold", [Phase("Rest", 5, .2, .2, paced=False, round=1),
                                             Phase("Breathe in", 3, .2, .8, round=1),
                                             Phase("Hold", 8, .8, .8, round=1)]),
        example_note="Shortened preview: a 5 s rest and an 8 s hold.",
        safety_line="Sit or lie down, away from water. No fast breathing before a hold. "
                    "Stop if you feel dizzy or have chest pain."),
    Method(
        slug="custom", label="Custom",
        purpose="Your own inhale and exhale times, set with Edit timing below.",
        pattern=("Inhale 2–10 s, exhale 2–10 s, with no holds. Sessions last 0.5–30 min.",),
        steps=("Press Edit timing and set the inhale, the exhale and the session length.",
               "Breathe in as the ring grows and out as it shrinks."),
        cues="\"In\" / \"Out\".",
        evidence=("No study is tied to a custom timing. Relax · Resonance breathing lists the evidence for "
                  "slow breathing near 6 breaths/min.",),
        grade="Not graded.",
        unsupported=(),
        safety=("Breathe comfortably and stop if you feel dizzy.",)),
)
