"""Seeded CPAP case generator: four documents per case plus an answer key with planted offsets.

Each case starts from a fully documented ("complete") design; a profile then changes one criterion
(evidence absent, contradicting, or ambiguous). Single perturbations keep error attribution clean.
Expected criterion verdicts are set here; the expected case result comes from the real rules engine.

Why it is kept next to generator2 (gen-2.x): it regenerates the committed v1.1 dataset (cpap-ds-v2),
and generator2 reuses its case plan, designs and facts, so the two datasets describe the same cases.
"""

from __future__ import annotations

import datetime as dt
import random
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Literal

from priorauth.rules.case_logic import decide_case
from priorauth.schemas.answer_key import CaseKey, CriterionKey, PlantedSpan
from priorauth.schemas.evidence import Verdict
from priorauth.schemas.policy import LogicNode
from priorauth_datagen.roster import RosterPatient

GENERATOR_VERSION = "gen-1.1"  # 1.1: no-diagnosis CPAP-00 labelled unclear, not missing
CHECKLIST_VERSION = "cpap-v1.1"


class HardCase(StrEnum):
    """Hard-case tags this generator writes into answer keys (plain strings in the schema)."""

    NEGATION = "negation"
    FAMILY_HISTORY = "family_history"
    EVAL_AFTER_TEST = "eval_after_test"
    HYPOPNEA_3PCT = "hypopnea_3pct"
    CONFLICTING_AHI = "conflicting_ahi"
    MESSY_FORMAT = "messy_format"


Route = Literal["A", "B", "B_none", "low", "neg", "fam", "conflict"]
TestType = Literal["psg", "t2", "t3", "t4_3ch", "t4_2ch", "oximetry", "unspecified"]
QUALIFYING_TESTS: tuple[TestType, ...] = ("psg", "t2", "t3", "t4_3ch")

SYMPTOMS = {
    "excessive daytime sleepiness": (
        "Reports excessive daytime sleepiness; Epworth Sleepiness Scale score {ess}.",
        "c/o excessive daytime sleepiness, ESS {ess}",
    ),
    "impaired cognition": (
        "Reports impaired cognition with difficulty concentrating and memory lapses at work.",
        "pt notes impaired cognition - trouble concentrating, memory lapses",
    ),
    "mood disorders": (
        "Reports a mood disorder; diagnosed with major depressive disorder last year.",
        "mood disorder (MDD dx last yr)",
    ),
    "insomnia": (
        "Reports insomnia with frequent nighttime awakenings most nights.",
        "insomnia - wakes multiple times/night",
    ),
}
CONDITIONS = {
    "hypertension": ("Essential hypertension (I10)", "HTN - essential (I10)"),
    "ischemic heart disease": (
        "Ischemic heart disease (I25.10)",
        "ischemic heart dz / CAD (I25.10)",
    ),
    "history of stroke": ("History of stroke (Z86.73)", "hx CVA / stroke (Z86.73)"),
}
NEGATION = (
    "Denies excessive daytime sleepiness, insomnia, memory or concentration problems, "
    "or mood changes.",
    "pt denies EDS, insomnia, memory/concentration issues, mood sx",
)
FAMILY = (
    "Family history: father with hypertension; mother had a stroke at 70.",
    "FHx: father - HTN; mother - CVA age 70",
)
PHYSICIANS = [
    "Dana Whitfield",
    "Rahul Mehra",
    "Elena Petrova",
    "Marcus Oyelaran",
    "Grace Lindqvist",
    "Tomas Herrera",
    "Priya Raman",
    "Owen Castellano",
]
SLEEP_DOCTORS = ["Helen Okafor", "Victor Nakamura", "Ruth Abernathy", "Samuel Brightwater"]
CLINICS = ["Riverside Family Medicine", "Northgate Primary Care", "Harbor View Internal Medicine"]
LABS = ["Lakeshore Sleep Disorders Center", "Summit Sleep Laboratory"]


@dataclass(frozen=True)
class Design:
    profile: str
    route: Route = "A"
    support: str = ""  # symptom or condition name for route B
    p00: Literal["met", "no_dx"] = "met"
    p01: Literal["met", "absent", "after", "undated"] = "met"
    p02: Literal["met", "absent", "ambiguous"] = "met"
    test: TestType = "psg"
    p06: Literal["normal", "short_ok", "short_fail", "ambiguous"] = "normal"
    p07: Literal["met", "3pct", "absent", "vague"] = "met"
    messy: bool = False


# profile name -> (count, overrides). Total 192. Non-overridden criteria are fully documented.
PROFILES: dict[str, tuple[int, dict[str, object]]] = {
    "complete_ahi15": (30, {"route": "A"}),
    "complete_symptom": (12, {"route": "B", "support": "symptom"}),
    "complete_condition": (12, {"route": "B", "support": "condition"}),
    "complete_short_ok": (6, {"route": "A", "p06": "short_ok"}),
    "p00_no_dx": (6, {"p00": "no_dx"}),
    "p00_low_ahi": (6, {"route": "low", "p00": "no_dx"}),
    "p01_absent": (6, {"p01": "absent"}),
    "p01_after_test": (10, {"p01": "after"}),
    "p01_undated": (6, {"p01": "undated"}),
    "p02_absent": (6, {"p02": "absent"}),
    "p02_ambiguous": (6, {"p02": "ambiguous"}),
    "p03_type4_2ch": (5, {"test": "t4_2ch"}),
    "p03_oximetry": (5, {"test": "oximetry"}),
    "p03_unspecified": (6, {"test": "unspecified"}),
    "p05_no_support": (6, {"route": "B_none"}),
    "p05_negation": (10, {"route": "neg"}),
    "p05_family_history": (10, {"route": "fam"}),
    "p04_conflicting_ahi": (10, {"route": "conflict"}),
    "p06_short_fail": (6, {"route": "A", "p06": "short_fail"}),
    "p06_ambiguous": (6, {"p06": "ambiguous"}),
    "p07_3pct": (10, {"p07": "3pct"}),
    "p07_absent": (6, {"p07": "absent"}),
    "p07_vague": (6, {"p07": "vague"}),
}
MESSY_CASES = 24


class Doc:
    """Text builder that records exact offsets of planted evidence."""

    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id
        self._parts: list[str] = []
        self._len = 0

    def add(self, text: str) -> None:
        self._parts.append(text)
        self._len += len(text)

    def line(self, text: str = "") -> None:
        self.add(text + "\n")

    def evidence(self, text: str, end: str = "\n") -> PlantedSpan:
        start = self._len
        self.add(text)
        self.add(end)
        return PlantedSpan(doc_id=self.doc_id, start=start, end=start + len(text))

    @property
    def text(self) -> str:
        return "".join(self._parts)


@dataclass
class _Facts:
    study_date: dt.date
    eval_date: dt.date
    order_date: dt.date
    ahi: float
    note_ahi: float | None
    tst: float
    events: int
    index_label: str
    treating: str
    sleep_doc: str
    clinic: str
    lab: str
    symptom: str = ""
    condition: str = ""
    spans: dict[str, list[PlantedSpan]] = field(default_factory=dict)

    def mark(self, criterion: str, span: PlantedSpan) -> None:
        self.spans.setdefault(criterion, []).append(span)


def _pick(messy: bool, pair: tuple[str, str]) -> str:
    return pair[1] if messy else pair[0]


def _date(d: dt.date, messy: bool) -> str:
    return d.strftime("%m/%d/%Y") if messy else d.isoformat()


def _noise(text: str, messy: bool, rng: random.Random) -> str:
    """Irregular spacing/case for non-evidence lines in messy cases."""
    if not messy:
        return text
    out = text.upper() if rng.random() < 0.3 else text
    return out.replace(": ", rng.choice([":  ", ":", " : "]), 1)


def _severity(ahi: float) -> str:
    return "severe" if ahi >= 30 else "moderate" if ahi >= 15 else "mild"


def _facts(design: Design, rng: random.Random) -> _Facts:
    study = dt.date(2026, 1, 5) + dt.timedelta(days=rng.randint(0, 280))
    eval_date = study - dt.timedelta(days=rng.randint(7, 45))
    if design.p01 == "after":
        eval_date = study + dt.timedelta(days=rng.randint(3, 21))
    order_date = (
        (study - dt.timedelta(days=rng.randint(2, 6)))
        if design.p01 == "after"
        else (eval_date + dt.timedelta(days=rng.randint(0, 3)))
    )
    route = design.route
    note_ahi: float | None = None
    if route == "A":
        ahi = round(rng.uniform(15.0, 55.0), 1)
    elif route == "low":
        ahi = round(rng.uniform(1.0, 4.9), 1)
    elif route == "conflict":
        ahi = round(rng.uniform(15.2, 19.9), 1)
        note_ahi = round(rng.uniform(8.0, 13.9), 1)
    else:  # 5-14 band; values strictly between 14 and 15 are never generated (checklist note)
        ahi = round(rng.uniform(5.0, 14.0), 1)
    if design.p06 == "short_ok":
        events = rng.randint(32, 60)
        tst = round(rng.uniform(1.2, 1.9), 1)
    elif design.p06 == "short_fail":
        events = rng.randint(24, 29)
        tst = round(rng.uniform(1.2, events / 15.5), 1)
    else:
        tst = round(rng.uniform(4.5, 7.5), 1)
        events = round(ahi * tst)
    if design.p06 in ("short_ok", "short_fail"):
        ahi = round(events / tst, 1)
        assert ahi >= 15.0 and tst < 2
    label = "RDI" if design.test == "psg" and rng.random() < 0.25 else "AHI"
    return _Facts(
        study_date=study,
        eval_date=eval_date,
        order_date=order_date,
        ahi=ahi,
        note_ahi=note_ahi,
        tst=tst,
        events=events,
        index_label=label,
        treating=rng.choice(PHYSICIANS),
        sleep_doc=rng.choice(SLEEP_DOCTORS),
        clinic=rng.choice(CLINICS),
        lab=rng.choice(LABS),
        symptom=rng.choice(sorted(SYMPTOMS)) if design.support == "symptom" else "",
        condition=rng.choice(sorted(CONDITIONS)) if design.support == "condition" else "",
    )


STUDY_TYPES: dict[TestType, tuple[str, str]] = {
    "psg": (
        "Study type: Attended in-laboratory polysomnography (PSG)",
        "STUDY: attended PSG, sleep lab",
    ),
    "t2": (
        "Study type: Unattended home sleep apnea test, Type II device (7 channels)",
        "HSAT - type II device, 7 ch",
    ),
    "t3": (
        "Study type: Unattended home sleep apnea test, Type III device (4 channels: nasal "
        "airflow, respiratory effort, heart rate, SpO2)",
        "HSAT type III (4 ch: airflow/effort/HR/SpO2)",
    ),
    "t4_3ch": (
        "Study type: Unattended home sleep apnea test, Type IV device recording 3 channels "
        "(airflow, SpO2, heart rate)",
        "HSAT type IV - 3 channels (airflow, SpO2, HR)",
    ),
    "t4_2ch": (
        "Study type: Unattended home sleep apnea test, Type IV device recording 2 channels "
        "(SpO2, heart rate)",
        "HSAT type IV - 2 channels (SpO2, HR)",
    ),
    "oximetry": ("Study type: Overnight home pulse oximetry", "overnight home oximetry"),
    "unspecified": ("Study type: Home sleep test", "home sleep test"),
}
SCORING = {
    "met": (
        "Scoring: hypopneas were scored for a ≥30% reduction in airflow or thoracoabdominal "
        "movement lasting ≥10 seconds with ≥4% oxygen desaturation.",
        "hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat",
    ),
    "3pct": (
        "Scoring: hypopneas were scored for a ≥30% reduction in airflow lasting ≥10 seconds "
        "with ≥3% oxygen desaturation or an arousal (AASM recommended rule).",
        "hypopneas scored w/ >=30% airflow drop >=10s + >=3% desat or arousal",
    ),
    "vague": (
        "Scoring: events were scored according to the current AASM Scoring Manual.",
        "scored per current AASM manual",
    ),
}


def _sleep_report(
    doc: Doc, p: RosterPatient, d: Design, f: _Facts, rng: random.Random
) -> PlantedSpan:
    m = d.messy
    hst = d.test != "psg"
    doc.line(_noise("SLEEP STUDY REPORT", m, rng))
    doc.line(_noise(f"Facility: {f.lab}", m, rng))
    doc.line(_noise(f"Patient: {p.given} {p.family}", m, rng))
    dob = doc.evidence(f"DOB: {_date(dt.date.fromisoformat(p.birth_date), m)}")
    study_span = doc.evidence(f"Study date: {_date(f.study_date, m)}")
    f.mark("CPAP-01", study_span)
    doc.line(_noise(f"Referring physician: Dr. {f.treating}", m, rng))
    span = doc.evidence(_pick(m, STUDY_TYPES[d.test]))
    f.mark("CPAP-03", span)
    doc.line(_noise("Setting: patient home" if hst else f"Setting: {f.lab}", m, rng))
    sup = doc.evidence(
        f"Interpreting and supervising physician: Dr. {f.sleep_doc}, MD "
        "(board certified, sleep medicine)"
    )
    doc.line()
    doc.line(_noise("RESULTS", m, rng))
    time_label = "Total recording time" if hst else "Total sleep time"
    if d.p06 == "ambiguous":
        f.mark("CPAP-06", doc.evidence(f"{time_label}: see technician log (not in this summary)"))
    else:
        f.mark("CPAP-06", doc.evidence(f"{time_label}: {f.tst} hours"))
    events_span = doc.evidence(f"Total apneas + hypopneas: {f.events}")
    if d.p06 in ("short_ok", "short_fail"):
        f.mark("CPAP-06", events_span)
    if m:
        ahi_span = doc.evidence(f"{f.index_label}= {f.ahi} ev/hr")
    else:
        ahi_span = doc.evidence(f"{f.index_label}: {f.ahi} events/hour")
    f.mark("CPAP-04", ahi_span)
    f.mark("CPAP-05", ahi_span)
    doc.line(_noise(f"Oxygen saturation nadir: {rng.randint(78, 90)}%", m, rng))
    if d.p07 != "absent":
        f.mark("CPAP-07", doc.evidence(_pick(m, SCORING[d.p07])))
    doc.line()
    if d.route == "low":
        f.mark(
            "CPAP-00",
            doc.evidence(f"Impression: No obstructive sleep apnea ({f.index_label} below 5)."),
        )
    elif d.p00 == "no_dx":
        # Positive test + clinical evaluation but no stated diagnosis. NCD B.3 can be read as
        # defining the diagnosis as exactly that, so the label is "unclear" (reviewer decides).
        f.mark(
            "CPAP-00",
            doc.evidence(
                "Impression: Results forwarded to the ordering physician for interpretation."
            ),
        )
        f.mark("CPAP-00", ahi_span)
    else:
        f.mark(
            "CPAP-00",
            doc.evidence(f"Impression: Obstructive sleep apnea, {_severity(f.ahi)} (G47.33)."),
        )
    doc.line(f"Electronically signed: Dr. {f.sleep_doc}, MD")
    f.mark("CPAP-00", dob)
    return sup


def _office_note(doc: Doc, p: RosterPatient, d: Design, f: _Facts, rng: random.Random) -> None:
    m = d.messy
    doc.line(_noise("OFFICE VISIT NOTE", m, rng))
    doc.line(_noise(f"Clinic: {f.clinic}", m, rng))
    doc.line(_noise(f"Patient: {p.given} {p.family}", m, rng))
    if d.p01 == "undated":
        date_span = doc.evidence("Date of service: [not recorded]")
    else:
        date_span = doc.evidence(f"Date of service: {_date(f.eval_date, m)}")
    doc.line(f"Provider: Dr. {f.treating}, MD")
    doc.line(_noise("Visit type: in-person office visit", m, rng))
    doc.line()
    doc.line(_noise("History of present illness:", m, rng))
    if d.p01 == "absent":
        topic = p.background_conditions[0] if p.background_conditions else "routine health"
        doc.add(f"Follow-up visit for {topic.lower()}. Medications reviewed and refilled. ")
    else:
        sentence = (
            "pt seen in clinic today for eval of suspected OSA."
            if m
            else "Patient seen in person today for evaluation of suspected obstructive sleep apnea."
        )
        f.mark("CPAP-01", date_span)
        f.mark("CPAP-01", doc.evidence(sentence, end=" "))
        doc.add("Bed partner reports loud snoring and witnessed pauses in breathing. ")
    if f.symptom:
        ess = rng.randint(11, 19)
        f.mark("CPAP-05", doc.evidence(_pick(m, SYMPTOMS[f.symptom]).format(ess=ess), end=" "))
    if d.route == "neg":
        f.mark("CPAP-05", doc.evidence(_pick(m, NEGATION), end=" "))
    doc.line()
    doc.line()
    history = ", ".join(p.background_conditions[:4]) or "none significant"
    doc.line(_noise(f"Past medical history: {history}.", m, rng))
    if d.route == "fam":
        f.mark("CPAP-05", doc.evidence(_pick(m, FAMILY)))
    else:
        doc.line("Family history: noncontributory.")
    bmi = round(rng.uniform(27, 41), 1)
    doc.line(f"Exam: BMI {bmi}, neck circumference {rng.randint(15, 19)} in, Mallampati III.")
    if d.p01 == "absent":
        doc.line("Assessment and plan: Stable. Continue current medications.")
    else:
        plan = "Assessment and plan: Suspected obstructive sleep apnea. Sleep study ordered."
        if d.p00 == "no_dx" and d.route != "low":
            f.mark("CPAP-00", doc.evidence(plan))
        else:
            doc.line(plan)
    if d.route == "conflict":
        add_date = _date(f.study_date + dt.timedelta(days=rng.randint(3, 10)), m)
        doc.add(f"Addendum ({add_date}): reviewed this patient's sleep study; ")
        f.mark("CPAP-04", doc.evidence(f"{f.index_label} {f.note_ahi} events/hour", end=".\n"))
        f.spans["CPAP-05"].append(f.spans["CPAP-04"][-1])


def _problem_list(doc: Doc, p: RosterPatient, d: Design, f: _Facts, rng: random.Random) -> None:
    m = d.messy
    doc.line(_noise("PROBLEM LIST", m, rng))
    doc.line(_noise(f"Patient: {p.given} {p.family}", m, rng))
    for cond in p.background_conditions[:5]:
        doc.line(f"- {cond} (onset {rng.randint(2010, 2025)})")
    if f.condition:
        f.mark("CPAP-05", doc.evidence("- " + _pick(m, CONDITIONS[f.condition])))
    if d.p00 == "met" and d.route != "low":
        f.mark(
            "CPAP-00",
            doc.evidence(f"- Obstructive sleep apnea (G47.33), added {_date(f.study_date, m)}"),
        )


def _order(doc: Doc, p: RosterPatient, d: Design, f: _Facts, rng: random.Random) -> PlantedSpan:
    m = d.messy
    doc.line(_noise("SLEEP STUDY ORDER", m, rng))
    doc.line(_noise(f"Order date: {_date(f.order_date, m)}", m, rng))
    doc.line(_noise(f"Patient: {p.given} {p.family}", m, rng))
    if d.p02 == "ambiguous":
        span = doc.evidence("Ordered by: ________ (signature missing; requested via sleep clinic)")
    else:
        span = doc.evidence(f"Ordered by: Dr. {f.treating}, MD (treating physician)")
    doc.line("Indication: suspected obstructive sleep apnea (G47.30)")
    doc.line("Test requested: diagnostic sleep study")
    return span


def _key(
    cid: str,
    expected: Verdict,
    f: _Facts,
    planting: str = "planted",
    hard: tuple[HardCase, ...] = (),
) -> CriterionKey:
    spans = [] if planting == "absent" else f.spans.get(cid, [])
    return CriterionKey.model_validate(
        {
            "criterion_id": cid,
            "expected": expected,
            "planting": planting,
            "spans": [s.model_dump() for s in spans],
            "hard_cases": list(hard),
        }
    )


Label = tuple[str, Verdict, str, tuple[HardCase, ...]]


def criterion_labels(design: Design) -> list[Label]:
    """Expected verdict, planting and hard-case tags per criterion; set by the design alone."""
    M, X, U = Verdict.MET, Verdict.MISSING, Verdict.UNCLEAR
    messy = (HardCase.MESSY_FORMAT,) if design.messy else ()
    labels: list[Label] = []
    # CPAP-00
    if design.route == "low":
        labels.append(("CPAP-00", X, "planted", (HardCase.NEGATION, *messy)))
    elif design.p00 == "no_dx":
        labels.append(("CPAP-00", U, "ambiguous", messy))
    else:
        labels.append(("CPAP-00", M, "planted", messy))
    # CPAP-01
    v01, pl01, h01 = {
        "met": (M, "planted", ()),
        "absent": (X, "absent", ()),
        "after": (X, "planted", (HardCase.EVAL_AFTER_TEST,)),
        "undated": (U, "ambiguous", ()),
    }[design.p01]
    labels.append(("CPAP-01", v01, pl01, (*h01, *messy)))
    # CPAP-02
    v02, pl02 = {"met": (M, "planted"), "absent": (X, "absent"), "ambiguous": (U, "ambiguous")}[
        design.p02
    ]
    labels.append(("CPAP-02", v02, pl02, messy))
    # CPAP-03
    if design.test in QUALIFYING_TESTS:
        labels.append(("CPAP-03", M, "planted", messy))
    elif design.test == "unspecified":
        labels.append(("CPAP-03", U, "ambiguous", messy))
    else:
        labels.append(("CPAP-03", X, "planted", messy))
    # CPAP-04 / CPAP-05
    route = design.route
    if route == "conflict":
        labels.append(("CPAP-04", U, "ambiguous", (HardCase.CONFLICTING_AHI, *messy)))
        labels.append(("CPAP-05", X, "planted", (HardCase.CONFLICTING_AHI, *messy)))
    else:
        labels.append(("CPAP-04", M if route == "A" else X, "planted", messy))
        hard05: tuple[HardCase, ...] = {
            "neg": (HardCase.NEGATION,),
            "fam": (HardCase.FAMILY_HISTORY,),
        }.get(route, ())
        labels.append(("CPAP-05", M if route == "B" else X, "planted", (*hard05, *messy)))
    # CPAP-06
    v06, pl06 = {
        "normal": (M, "planted"),
        "short_ok": (M, "planted"),
        "short_fail": (X, "planted"),
        "ambiguous": (U, "ambiguous"),
    }[design.p06]
    labels.append(("CPAP-06", v06, pl06, messy))
    # CPAP-07
    v07, pl07, h07 = {
        "met": (M, "planted", ()),
        "3pct": (X, "planted", (HardCase.HYPOPNEA_3PCT,)),
        "absent": (X, "absent", ()),
        "vague": (U, "ambiguous", ()),
    }[design.p07]
    labels.append(("CPAP-07", v07, pl07, (*h07, *messy)))
    return labels


def build_case(
    case_id: str,
    num: int,
    patient: RosterPatient,
    design: Design,
    seed: int,
    case_logic: LogicNode,
) -> tuple[dict[str, str], CaseKey]:
    rng = random.Random(seed)
    f = _facts(design, rng)
    n = f"{num:03d}"
    report, note, problems, order = (
        Doc(f"sleep_report_{n}"),
        Doc(f"office_note_{n}"),
        Doc(f"problem_list_{n}"),
        Doc(f"order_{n}"),
    )
    sup_span = _sleep_report(report, patient, design, f, rng)
    _office_note(note, patient, design, f, rng)
    _problem_list(problems, patient, design, f, rng)
    docs = [report, note, problems]
    if design.p02 != "absent":
        f.mark("CPAP-02", _order(order, patient, design, f, rng))
        f.mark("CPAP-02", sup_span)
        docs.append(order)

    keys = [
        _key(cid, v, f, planting=pl, hard=hard) for cid, v, pl, hard in criterion_labels(design)
    ]
    result, _ = decide_case(case_logic, {k.criterion_id: k.expected for k in keys})
    key = CaseKey(
        case_id=case_id,
        checklist_version=CHECKLIST_VERSION,
        generator_version=GENERATOR_VERSION,
        seed=seed,
        profile=design.profile,
        expected_result=result,
        criteria=keys,
    )
    return {d.doc_id: d.text for d in docs}, key


def plan_designs(rng: random.Random) -> list[Design]:
    designs: list[Design] = []
    for name, (count, overrides) in PROFILES.items():
        for _ in range(count):
            base = Design(profile=name, test=rng.choice(QUALIFYING_TESTS))
            if "route" not in overrides:
                if rng.random() < 0.7:
                    base = replace(base, route="A")
                else:
                    base = replace(base, route="B", support=rng.choice(["symptom", "condition"]))
            designs.append(replace(base, **overrides))  # type: ignore[arg-type]
    for i in rng.sample(range(len(designs)), MESSY_CASES):
        designs[i] = replace(designs[i], messy=True)
    rng.shuffle(designs)
    return designs
