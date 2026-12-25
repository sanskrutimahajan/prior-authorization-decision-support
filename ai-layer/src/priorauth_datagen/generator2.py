"""gen-2.0: paged CPAP documents with field-level ground truth (dataset cpap-ds-v3).

Same cases as gen-1.1: the case plan, designs, per-case seeds and drawn facts (dates, AHI, hours,
physicians) are reused unchanged, so every case keeps its profile, criterion labels and split. Only
the documents change: three layouts per document type (form, table, narrative), varied headings,
date and unit spellings, values inside sentences, distractor values, multi-page notes, and an
optional results follow-up note. Every value written is recorded as a field mention with its page
and offsets. Rendering choices use a separate random stream, so gen-1.1's draws are untouched.
"""

from __future__ import annotations

import datetime as dt
import random
from collections import defaultdict
from dataclasses import dataclass, field

from priorauth.rules.case_logic import decide_case
from priorauth.schemas.answer_key import (
    CaseKey,
    CriterionKey,
    DocumentKey,
    FieldAnswer,
    FieldMention,
    GoldLocation,
    PlantedSpan,
)
from priorauth.schemas.fields import Assertion
from priorauth.schemas.policy import LogicNode
from priorauth_datagen.generator import (
    CONDITIONS,
    SYMPTOMS,
    Design,
    TestType,
    _Facts,
    _facts,
    _severity,
    criterion_labels,
)
from priorauth_datagen.paged import GEOMETRIES, Anchor, Ev, LaidOut, PagedDoc
from priorauth_datagen.roster import RosterPatient

GENERATOR_VERSION = (
    "gen-2.1"  # 2.1: records "mentioned without a usable value" as field gold (ADR 027)
)
CHECKLIST_VERSION = "cpap-v1.2"
FOLLOWUP_SHARE = 0.6
Value = str | int | float

# ---------------------------------------------------------------- formatting helpers


def fmt_date(d: dt.date, style: str) -> str:
    if style == "iso":
        return d.isoformat()
    if style == "us":
        return d.strftime("%m/%d/%Y")
    if style == "long":
        return f"{d:%B} {d.day}, {d.year}"
    if style == "dmy":
        return d.strftime("%d-%b-%Y")
    return f"{d.month}/{d.day}/{d:%y}"  # short


def fmt_hours(h: float, style: str) -> str:
    minutes = round(h * 60)
    return {
        "hours": f"{h} hours",
        "h": f"{h} h",
        "hrs": f"{h} hrs",
        "minutes": f"{minutes} minutes",
        "min": f"{minutes} min",
    }[style]


def fmt_index(v: float, style: str) -> str:
    return {
        "events/hour": f"{v} events/hour",
        "per hour": f"{v} events per hour",
        "/h": f"{v}/h",
        "/hr": f"{v} /hr",
        "ev/hr": f"{v} ev/hr",
    }[style]


INDEX_NAMES = {"AHI": "apnea-hypopnea index (AHI)", "RDI": "respiratory disturbance index (RDI)"}


def sub_anchor(a: Anchor, text: str, part: str) -> Anchor:
    """Anchor for `part`, which must occur inside the text that anchor `a` covers."""
    i = text.index(part)
    return Anchor(a.line, a.start + i, a.start + i + len(part))


# ---------------------------------------------------------------- ground-truth recorder


@dataclass
class _Mention:
    doc_id: str
    field_id: str
    value: Value | None
    anchors: list[Anchor]
    assertion: Assertion | None = None
    kind: str = "value"  # "value" or "unusable" (mentioned without a usable value, ADR 027)


@dataclass
class Recorder:
    marks: dict[str, list[tuple[str, Anchor]]] = field(default_factory=lambda: defaultdict(list))
    mentions: list[_Mention] = field(default_factory=list)

    def mark(self, criterion: str, doc: PagedDoc, anchor: Anchor) -> None:
        self.marks[criterion].append((doc.doc_id, anchor))

    def unusable(self, doc: PagedDoc, field_id: str, *anchors: Anchor) -> None:
        """The document refers to the field but gives no usable value (blank, deferred, vague)."""
        self.mentions.append(_Mention(doc.doc_id, field_id, None, list(anchors), None, "unusable"))

    def mention(
        self,
        doc: PagedDoc,
        field_id: str,
        value: Value,
        *anchors: Anchor,
        assertion: Assertion | None = None,
    ) -> None:
        for m in self.mentions:  # same value stated again in the same document: one more place
            if (m.doc_id, m.field_id, m.value, m.assertion) == (
                doc.doc_id,
                field_id,
                value,
                assertion,
            ):
                m.anchors += anchors
                return
        self.mentions.append(_Mention(doc.doc_id, field_id, value, list(anchors), assertion))


# ---------------------------------------------------------------- case context


@dataclass
class Ctx:
    patient: RosterPatient
    design: Design
    f: _Facts
    rng: random.Random
    rec: Recorder
    num: str
    mrn: str

    @property
    def messy(self) -> bool:
        return self.design.messy

    def date_style(self) -> str:
        return (
            self.rng.choice(("us", "short"))
            if self.messy
            else self.rng.choice(("iso", "us", "long", "dmy"))
        )

    def pick(self, clean: str, messy: str) -> str:
        return messy if self.messy else clean


def _new_doc(ctx: Ctx, doc_type: str, org: str) -> tuple[PagedDoc, str]:
    """Document with a two-line header (organization, patient identifiers incl. DOB)."""
    doc = PagedDoc(f"{doc_type}_{ctx.num}", doc_type)
    style = ctx.date_style()
    p = ctx.patient
    dob_text = fmt_date(dt.date.fromisoformat(p.birth_date), style)
    variant = ctx.rng.randrange(3)
    if variant == 0:
        line2: tuple[str | Ev, ...] = (
            f"Patient: {p.given} {p.family}   DOB: ",
            Ev(dob_text),
            f"   MRN: {ctx.mrn}",
        )
    elif variant == 1:
        line2 = (f"Name: {p.family.upper()}, {p.given} | DOB ", Ev(dob_text), f" | MRN {ctx.mrn}")
    else:
        line2 = (f"{p.family}, {p.given}  (DOB ", Ev(dob_text), f")  Acct# {ctx.mrn}")
    (_, (dob,)) = doc.set_header((org,), line2)
    ctx.rec.mention(doc, "birth_date", p.birth_date, dob)
    if doc_type == "sleep_report":
        ctx.rec.mark("CPAP-00", doc, dob)
    doc.footer_style = ctx.rng.choice(("Page {i} of {n}", "{i}/{n}", "-- Page {i} --"))
    doc.geometry = ctx.rng.choice(sorted(GEOMETRIES))
    return doc, style


# ---------------------------------------------------------------- sleep study report

STUDY_PHRASES: dict[TestType, tuple[str, str, str | None, str | None]] = {
    # clean, messy, channel phrase in clean, channel phrase in messy
    "psg": (
        "Attended in-laboratory polysomnography (PSG)",
        "attended PSG, sleep lab",
        None,
        None,
    ),
    "t2": (
        "Unattended home sleep apnea test, Type II device (7 channels)",
        "HSAT - type II device, 7 ch",
        "7 channels",
        "7 ch",
    ),
    "t3": (
        "Unattended home sleep apnea test, Type III device (4 channels: nasal airflow, "
        "respiratory effort, heart rate, SpO2)",
        "HSAT type III (4 ch: airflow/effort/HR/SpO2)",
        "4 channels",
        "4 ch",
    ),
    "t4_3ch": (
        "Unattended home sleep apnea test, Type IV device recording 3 channels (airflow, SpO2, "
        "heart rate)",
        "HSAT type IV - 3 channels (airflow, SpO2, HR)",
        "3 channels",
        "3 channels",
    ),
    "t4_2ch": (
        "Unattended home sleep apnea test, Type IV device recording 2 channels (SpO2, heart rate)",
        "HSAT type IV - 2 channels (SpO2, HR)",
        "2 channels",
        "2 channels",
    ),
    "oximetry": ("Overnight home pulse oximetry", "overnight home oximetry", None, None),
    "unspecified": ("Home sleep test", "home sleep test", None, None),
}
TEST_CATEGORY: dict[TestType, str] = {
    "psg": "attended_psg_lab",
    "t2": "hst_type_ii",
    "t3": "hst_type_iii",
    "t4_3ch": "hst_type_iv",
    "t4_2ch": "hst_type_iv",
    "oximetry": "home_pulse_oximetry",
    "unspecified": "home_test_unspecified_type",
}
CHANNELS: dict[TestType, int] = {"t2": 7, "t3": 4, "t4_3ch": 3, "t4_2ch": 2}

# text, airflow-reduction part, duration part, desaturation part (None: no values stated)
SCORING_TEXTS: dict[str, list[tuple[str, str | None, str | None, str | None]]] = {
    "met": [
        (
            "Scoring: hypopneas were scored for a >=30% reduction in airflow or thoracoabdominal "
            "movement lasting >=10 seconds with >=4% oxygen desaturation.",
            ">=30% reduction",
            ">=10 seconds",
            ">=4% oxygen desaturation",
        ),
        (
            "Hypopnea rule: at least 30% drop in airflow or effort for at least 10 seconds, "
            "with an "
            "oxygen desaturation of 4% or more.",
            "at least 30% drop",
            "at least 10 seconds",
            "desaturation of 4% or more",
        ),
    ],
    "met_messy": [
        (
            "hypopneas scored w/ >=30% airflow drop >=10s + >=4% desat",
            ">=30% airflow drop",
            ">=10s",
            ">=4% desat",
        )
    ],
    "3pct": [
        (
            "Scoring: hypopneas were scored for a >=30% reduction in airflow lasting >=10 seconds "
            "with >=3% oxygen desaturation or an arousal (AASM recommended rule).",
            ">=30% reduction",
            ">=10 seconds",
            ">=3% oxygen desaturation",
        ),
        (
            "Hypopnea rule: 30% or greater airflow reduction for 10 seconds or longer, associated "
            "with a 3% desaturation or an arousal.",
            "30% or greater airflow reduction",
            "10 seconds or longer",
            "3% desaturation",
        ),
    ],
    "3pct_messy": [
        (
            "hypopneas scored w/ >=30% airflow drop >=10s + >=3% desat or arousal",
            ">=30% airflow drop",
            ">=10s",
            ">=3% desat",
        )
    ],
    "vague": [
        (
            "Scoring: events were scored according to the current AASM Scoring Manual.",
            None,
            None,
            None,
        )
    ],
    "vague_messy": [("scored per current AASM manual", None, None, None)],
}
DESAT = {"met": 4.0, "3pct": 3.0}


def _sleep_report(ctx: Ctx) -> tuple[PagedDoc, list[Anchor]]:
    d, f, rng, rec = ctx.design, ctx.f, ctx.rng, ctx.rec
    doc, ds = _new_doc(ctx, "sleep_report", f.lab)
    layout = rng.choice(("form", "table", "narrative"))
    doc.add(
        rng.choice(("SLEEP STUDY REPORT", "Sleep Diagnostic Report", "Sleep Study Results"))
        if not ctx.messy
        else "sleep study rpt",
        style="title",
    )
    hst = d.test != "psg"
    study_date = fmt_date(f.study_date, ds)
    (sd,) = doc.add(
        rng.choice(("Study date: ", "Date of study: ", "Recording date: ")), Ev(study_date)
    )
    rec.mention(doc, "sleep_test_date", f.study_date.isoformat(), sd)
    rec.mark("CPAP-01", doc, sd)
    doc.add(f"Referring physician: Dr. {f.treating}")

    clean, messy, ch_clean, ch_messy = STUDY_PHRASES[d.test]
    phrase = ctx.pick(clean, messy)
    (st,) = doc.add(rng.choice(("Study type: ", "Test performed: ", "Procedure: ")), Ev(phrase))
    rec.mention(doc, "sleep_test_type", TEST_CATEGORY[d.test], st)
    rec.mark("CPAP-03", doc, st)
    ch = ctx.pick(ch_clean or "", ch_messy or "")
    if d.test in CHANNELS and ch:
        rec.mention(doc, "sleep_test_channels", CHANNELS[d.test], sub_anchor(st, phrase, ch))
    doc.add("Setting: patient home" if hst else f"Setting: {f.lab}")
    sup_text = rng.choice(
        (
            f"Dr. {f.sleep_doc}, MD (board certified, sleep medicine)",
            f"Dr. {f.sleep_doc}, MD",
            f"{f.sleep_doc}, MD, Diplomate in Sleep Medicine",
        )
    )
    (sup,) = doc.add(
        rng.choice(("Interpreting and supervising physician: ", "Interpreted and supervised by: ")),
        Ev(sup_text),
    )
    name_part = f"Dr. {f.sleep_doc}" if sup_text.startswith("Dr.") else f.sleep_doc
    rec.mention(
        doc, "test_supervising_physician", f.sleep_doc, sub_anchor(sup, sup_text, name_part)
    )
    details = rng.random() < 0.55
    details_first = details and rng.random() < 0.6
    if details_first:
        _sleep_report_details(doc, ctx, hst)
    doc.blank()

    # results
    time_label = "Total recording time" if hst else "Total sleep time"
    hours = fmt_hours(
        f.tst,
        rng.choice(("hrs", "h", "min")) if ctx.messy else rng.choice(("hours", "h", "minutes")),
    )
    index = fmt_index(
        f.ahi,
        rng.choice(("ev/hr", "/h"))
        if ctx.messy
        else rng.choice(("events/hour", "per hour", "/h", "/hr")),
    )
    label = f.index_label
    long_label = INDEX_NAMES[label]
    events = str(f.events)
    nadir = rng.randint(78, 90)
    odi = round(f.ahi * rng.uniform(0.55, 0.95), 1)
    doc.add(rng.choice(("RESULTS", "Findings", "Summary of results")), style="heading")
    time_anchor: Anchor | None = None
    if layout == "table":
        doc.row("Parameter", "Value")
        if d.p06 == "ambiguous":
            (amb,) = doc.row(time_label, Ev("see technician log"))
        else:
            (time_anchor,) = doc.row(time_label, Ev(hours))
        (ev_a,) = doc.row("Apneas + hypopneas", Ev(events))
        (lab_a, idx_a) = doc.row(Ev(long_label), Ev(index.replace("events per hour", "/h")))
        index_written = index.replace("events per hour", "/h")
        doc.row("SpO2 nadir", f"{nadir}%")
        if rng.random() < 0.6:
            doc.row("Oxygen desaturation index (ODI)", f"{odi} /h")
        if d.p06 == "ambiguous":
            rec.mark("CPAP-06", doc, amb)
            rec.unusable(doc, "recording_hours", amb)
    elif layout == "narrative":
        if d.p06 == "ambiguous":
            (amb,) = doc.add(
                Ev(f"{time_label} is documented in the technician log (not in this summary).")
            )
            rec.mark("CPAP-06", doc, amb)
            rec.unusable(doc, "recording_hours", amb)
            parts: list[str | Ev] = [
                "A total of ",
                Ev(f"{events} apneas and hypopneas"),
                " were recorded",
            ]
        else:
            parts = [
                Ev(f"{time_label} was {hours}"),
                ", during which ",
                Ev(f"{events} apneas and hypopneas"),
                " were recorded",
            ]
        parts += [", giving an ", Ev(long_label), " of ", Ev(index), ". "]
        parts += [f"The oxygen saturation nadir was {nadir}%."]
        anchors = doc.add(*parts)
        if d.p06 == "ambiguous":
            ev_a, lab_a, idx_a = anchors
        else:
            time_anchor, ev_a, lab_a, idx_a = anchors
        index_written = index
        if rng.random() < 0.5:
            doc.add(
                f"Oxygen desaturation index: {odi} per hour. Central apnea index: "
                f"{round(rng.uniform(0.0, 1.5), 1)} per hour."
            )
    else:  # form
        if d.p06 == "ambiguous":
            (amb,) = doc.add(Ev(f"{time_label}: see technician log (not in this summary)"))
            rec.mark("CPAP-06", doc, amb)
            rec.unusable(doc, "recording_hours", amb)
        else:
            (time_anchor,) = doc.add(Ev(f"{time_label}: {hours}"))
        (ev_a,) = doc.add(Ev(f"Total apneas + hypopneas: {events}"))
        sep = "= " if ctx.messy else ": "
        (lab_a, idx_a) = doc.add(Ev(label), sep, Ev(index))
        index_written = index
        doc.add(f"Oxygen saturation nadir: {nadir}%")
        if rng.random() < 0.5:
            doc.add(f"ODI (4%): {odi}/h")
    if time_anchor is not None:
        rec.mention(doc, "recording_hours", f.tst, time_anchor)
        rec.mark("CPAP-06", doc, time_anchor)
    rec.mention(doc, "respiratory_event_count", f.events, ev_a)
    if d.p06 in ("short_ok", "short_fail"):
        rec.mark("CPAP-06", doc, ev_a)
    del index_written
    rec.mention(doc, "respiratory_event_index", f.ahi, idx_a)
    rec.mention(doc, "respiratory_event_index_type", label, lab_a)
    idx_line = Anchor(idx_a.line, min(lab_a.start, idx_a.start), max(lab_a.end, idx_a.end))
    for cid in ("CPAP-04", "CPAP-05"):
        rec.mark(cid, doc, idx_line)

    # scoring rule
    if d.p07 != "absent":
        options = SCORING_TEXTS[d.p07 + ("_messy" if ctx.messy else "")]
        text, red, dur, desat = rng.choice(options)
        (sc,) = doc.add(Ev(text))
        rec.mark("CPAP-07", doc, sc)
        if red and dur and desat:
            rec.mention(doc, "hypopnea_airflow_reduction_pct", 30.0, sub_anchor(sc, text, red))
            rec.mention(doc, "hypopnea_min_duration_seconds", 10.0, sub_anchor(sc, text, dur))
            rec.mention(doc, "hypopnea_desaturation_pct", DESAT[d.p07], sub_anchor(sc, text, desat))
        else:  # a scoring rule is named but states no values (p07_vague)
            for fid in (
                "hypopnea_airflow_reduction_pct",
                "hypopnea_min_duration_seconds",
                "hypopnea_desaturation_pct",
            ):
                rec.unusable(doc, fid, sc)
    if details and not details_first:
        _sleep_report_details(doc, ctx, hst)
    doc.blank()

    # impression
    if d.route == "low":
        text = f"No obstructive sleep apnea ({label} below 5)."
        (imp,) = doc.add("Impression: ", Ev(text))
        rec.mention(
            doc, "osa_diagnosis", "absent", sub_anchor(imp, text, "No obstructive sleep apnea")
        )
        rec.mark("CPAP-00", doc, imp)
    elif d.p00 == "no_dx":
        (imp,) = doc.add(
            "Impression: ", Ev("Results forwarded to the ordering physician for interpretation.")
        )
        rec.mark("CPAP-00", doc, imp)
        rec.unusable(doc, "osa_diagnosis", imp)
        rec.mark("CPAP-00", doc, idx_line)
    else:
        sev = _severity(f.ahi)
        text = (
            rng.choice(
                (
                    f"Obstructive sleep apnea, {sev} (G47.33).",
                    f"{sev.capitalize()} obstructive sleep apnea.",
                )
            )
            if not ctx.messy
            else f"OSA, {sev} (G47.33)"
        )
        (imp,) = doc.add(ctx.pick("Impression: ", "Imp: "), Ev(text))
        dx = (
            "OSA"
            if ctx.messy
            else (
                "Obstructive sleep apnea"
                if text.startswith("Obstructive")
                else "obstructive sleep apnea"
            )
        )
        rec.mention(doc, "osa_diagnosis", "present", sub_anchor(imp, text, dx))
        rec.mark("CPAP-00", doc, imp)
    (sig,) = doc.add("Electronically signed: ", Ev(f"Dr. {f.sleep_doc}"), ", MD")
    rec.mention(doc, "test_supervising_physician", f.sleep_doc, sig)
    return doc, [sup]


def _sleep_report_details(doc: PagedDoc, ctx: Ctx, hst: bool) -> None:
    """Optional detail sections: realistic length and distractor numbers (positional AHI etc.)."""
    rng, f = ctx.rng, ctx.f
    doc.blank()
    doc.add("Recording montage", style="heading")
    channels = (
        [
            "nasal pressure",
            "oronasal thermistor",
            "thoracic effort belt",
            "abdominal effort belt",
            "pulse oximetry (SpO2)",
            "heart rate",
            "body position",
            "snore microphone",
        ]
        if hst
        else [
            "EEG (F4-M1, C4-M1, O2-M1)",
            "left and right EOG",
            "chin EMG",
            "ECG",
            "nasal pressure and oronasal thermistor",
            "thoracic and abdominal RIP belts",
            "pulse oximetry (SpO2)",
            "leg EMG",
            "body position",
            "snore sensor",
        ]
    )
    for ch in channels[: rng.randint(5, len(channels))]:
        doc.add(f"- {ch}")
    if not hst:
        doc.blank()
        doc.add("Sleep architecture", style="heading")
        doc.row("Stage", "Percent of sleep")
        n1, n3, rem = rng.randint(5, 15), rng.randint(5, 20), rng.randint(12, 24)
        for stage, pct in (("N1", n1), ("N2", 100 - n1 - n3 - rem), ("N3", n3), ("REM", rem)):
            doc.row(stage, f"{pct}%")
        doc.add(
            f"Sleep efficiency {rng.randint(70, 92)}%; sleep latency {rng.randint(5, 40)} minutes; "
            f"REM latency {rng.randint(60, 140)} minutes."
        )
    doc.blank()
    doc.add("Positional analysis", style="heading")
    doc.row("Position", "Time (min)", "Events/h")
    supine = round(f.ahi * rng.uniform(1.2, 1.8), 1)
    nonsup = round(f.ahi * rng.uniform(0.3, 0.8), 1)
    doc.row("Supine", str(rng.randint(80, 200)), str(supine))
    doc.row("Non-supine", str(rng.randint(100, 260)), str(nonsup))
    doc.blank()
    doc.add("Technician notes", style="heading")
    doc.add(
        rng.choice(
            (
                "Study started and ended without interruption. Signal quality adequate on all "
                "channels. Patient reported a typical night of sleep.",
                "Brief nasal cannula displacement corrected by the patient; remainder of the "
                "recording technically adequate.",
                "Patient slept mostly supine. Loud snoring noted throughout. No arrhythmias seen.",
            )
        )
    )
    doc.add(
        "Heart rate ranged from "
        f"{rng.randint(48, 60)} to {rng.randint(85, 110)} beats per minute; no sustained "
        "arrhythmia. Periodic limb movement index "
        f"{round(rng.uniform(0.0, 12.0), 1)} per hour."
    )


# ---------------------------------------------------------------- office (face-to-face) note

MEDS = [
    "fluticasone nasal spray daily",
    "atorvastatin 20 mg daily",
    "metformin 500 mg twice daily",
    "omeprazole 20 mg daily",
    "sertraline 50 mg daily",
    "levothyroxine 75 mcg daily",
    "albuterol inhaler as needed",
    "vitamin D3 2000 IU daily",
    "cetirizine 10 mg daily",
]
SYMPTOM_ALT = {
    "excessive daytime sleepiness": "Notes falling asleep while reading and watching TV (excessive "
    "daytime sleepiness), ESS {ess}.",
    "impaired cognition": "Describes impaired cognition: forgetting appointments and losing focus "
    "in meetings.",
    "mood disorders": "History of a mood disorder (major depressive disorder), followed by "
    "behavioral health.",
    "insomnia": "Has insomnia, waking three to four times a night.",
}
SYMPTOM_KEYWORD = {
    "excessive daytime sleepiness": "excessive daytime sleepiness",
    "impaired cognition": "impaired cognition",
    "mood disorders": "mood disorder",
    "insomnia": "insomnia",
}
NEGATIONS = [
    (
        "Denies excessive daytime sleepiness, insomnia, memory or concentration problems, or mood "
        "changes."
    ),
    "Specifically denies daytime sleepiness, insomnia, cognitive complaints or depressed mood.",
]
NEGATION_MESSY = "pt denies EDS, insomnia, memory/concentration issues, mood sx"
FAMILY_TEXTS = [
    (
        "Family history: father with hypertension; mother had a stroke at 70.",
        "father with hypertension",
        "mother had a stroke",
    ),
    (
        "Family history is notable for hypertension in the father and a stroke in the mother "
        "at 70.",
        "hypertension in the father",
        "a stroke in the mother",
    ),
]
FAMILY_MESSY = ("FHx: father - HTN; mother - CVA age 70", "father - HTN", "mother - CVA")


ROS = [
    ("Constitutional", "no fever, chills or unintended weight change"),
    ("Eyes", "no vision changes"),
    ("ENT", "nasal congestion at night; no sore throat"),
    ("Cardiovascular", "no chest pain, palpitations or leg swelling"),
    ("Respiratory", "no cough or wheezing; snoring as above"),
    ("Gastrointestinal", "occasional heartburn; no abdominal pain"),
    ("Genitourinary", "nocturia once or twice nightly"),
    ("Musculoskeletal", "mild low back stiffness"),
    ("Skin", "no rashes"),
    ("Neurological", "morning headaches some days; no weakness"),
    ("Endocrine", "no heat or cold intolerance"),
]


def _office_note_details(doc: PagedDoc, ctx: Ctx) -> None:
    """Optional long sections: a review of systems by system and a medication table."""
    rng = ctx.rng
    doc.blank()
    doc.add("Review of systems", style="heading")
    for system, finding in ROS:
        doc.add(f"{system}: {finding}.")
    doc.blank()
    doc.add("Medication reconciliation", style="heading")
    doc.row("Medication", "Dose", "Status")
    for med in rng.sample(MEDS, rng.randint(3, 6)):
        name, _, dose = med.partition(" ")
        doc.row(name.capitalize(), dose, rng.choice(("continue", "continue", "reviewed")))
    doc.add(
        "Counseled on weight management, positional therapy and avoiding alcohol and sedatives "
        "near bedtime. Drowsy-driving precautions reviewed. Questions answered."
    )


def _office_note(ctx: Ctx) -> PagedDoc:
    d, f, rng, rec, p = ctx.design, ctx.f, ctx.rng, ctx.rec, ctx.patient
    doc, ds = _new_doc(ctx, "office_note", f.clinic)
    soap = rng.random() < 0.4
    doc.add(
        rng.choice(("OFFICE VISIT NOTE", "Progress Note", "Outpatient Clinic Visit"))
        if not ctx.messy
        else "office visit",
        style="title",
    )
    label = rng.choice(("Date of service: ", "Visit date: ", "DOS: "))
    if d.p01 == "undated":
        (date_a,) = doc.add(label, Ev(rng.choice(("[not recorded]", "__________"))))
        rec.unusable(doc, "evaluation_visit_date", Anchor(date_a.line, 0, date_a.end))
    else:
        (date_a,) = doc.add(label, Ev(fmt_date(f.eval_date, ds)))
        if d.p01 != "absent":
            rec.mention(doc, "evaluation_visit_date", f.eval_date.isoformat(), date_a)
    doc.add(f"Provider: Dr. {f.treating}, MD")
    doc.add(rng.choice(("Visit type: in-person office visit", "Encounter: face-to-face, clinic")))
    doc.blank()
    doc.add("SUBJECTIVE" if soap else "History of present illness:", style="heading")
    parts: list[str | Ev] = []
    if d.p01 == "absent":
        topic = p.background_conditions[0] if p.background_conditions else "routine health"
        parts.append(f"Follow-up visit for {topic.lower()}. Medications reviewed and refilled. ")
    else:
        sentence = ctx.pick(
            rng.choice(
                (
                    "Patient seen in person today for evaluation of suspected obstructive "
                    "sleep apnea.",
                    "Face-to-face visit to evaluate possible obstructive sleep apnea.",
                )
            ),
            "pt seen in clinic today for eval of suspected OSA.",
        )
        parts += [
            Ev(sentence),
            " Bed partner reports loud snoring and witnessed pauses in breathing. ",
        ]
    sym_text = None
    if f.symptom:
        ess = rng.randint(11, 19)
        if ctx.messy:
            sym_text = SYMPTOMS[f.symptom][1].format(ess=ess)
        else:
            sym_text = rng.choice((SYMPTOMS[f.symptom][0], SYMPTOM_ALT[f.symptom])).format(ess=ess)
        parts += [Ev(sym_text), " "]
    neg_text = None
    if d.route == "neg":
        neg_text = NEGATION_MESSY if ctx.messy else rng.choice(NEGATIONS)
        parts += [Ev(neg_text), " "]
    anchors = doc.add(*parts)
    k = 0
    if d.p01 != "absent":
        rec.mark("CPAP-01", doc, date_a)
        rec.mark("CPAP-01", doc, anchors[k])
        k += 1
    if sym_text:
        rec.mention(doc, "sleep_symptoms", f.symptom, anchors[k], assertion=Assertion.PRESENT)
        rec.mark("CPAP-05", doc, anchors[k])
        k += 1
    if neg_text:
        for item in SYMPTOMS:
            rec.mention(doc, "sleep_symptoms", item, anchors[k], assertion=Assertion.NEGATED)
        rec.mark("CPAP-05", doc, anchors[k])
    long_note = rng.random() < 0.55
    details_first = long_note and rng.random() < 0.5
    if details_first:
        _office_note_details(doc, ctx)
    meds = rng.sample(MEDS, rng.randint(2, 5))
    doc.add("Medications: " + "; ".join(meds) + ".")
    history = ", ".join(p.background_conditions[:4]) or "none significant"
    doc.add(f"Past medical history: {history}.")
    if d.route == "fam":
        text, hyp, stroke = FAMILY_MESSY if ctx.messy else rng.choice(FAMILY_TEXTS)
        (fam,) = doc.add(Ev(text))
        rec.mention(
            doc,
            "comorbid_conditions",
            "hypertension",
            sub_anchor(fam, text, hyp),
            assertion=Assertion.FAMILY,
        )
        rec.mention(
            doc,
            "comorbid_conditions",
            "history of stroke",
            sub_anchor(fam, text, stroke),
            assertion=Assertion.FAMILY,
        )
        rec.mark("CPAP-05", doc, fam)
    else:
        doc.add("Family history: noncontributory.")
    doc.add(
        "Social history: "
        + rng.choice(("never smoker", "former smoker, quit 2015", "occasional alcohol, no tobacco"))
        + "; works as "
        + rng.choice(("a teacher", "a truck driver", "an accountant", "a nurse", "a contractor"))
        + "."
    )
    if long_note and not details_first:
        _office_note_details(doc, ctx)
    elif not long_note:
        doc.add(
            "Review of systems: negative for chest pain, palpitations, fever, weight loss, "
            "dysphagia and leg swelling, except as noted in the history of present illness."
        )
    doc.blank()
    doc.add("OBJECTIVE" if soap else "Exam:", style="heading")
    doc.add(
        f"BP {rng.randint(112, 128)}/{rng.randint(70, 82)}, HR {rng.randint(62, 88)}, "
        f"SpO2 {rng.randint(95, 99)}% on room air. BMI {round(rng.uniform(27, 41), 1)}, "
        f"neck circumference {rng.randint(15, 19)} in, Mallampati III."
    )
    doc.add("Lungs clear bilaterally. Heart regular rate and rhythm. No peripheral edema.")
    doc.blank()
    doc.add("ASSESSMENT AND PLAN" if soap else "Assessment and plan:", style="heading")
    if d.p01 == "absent":
        doc.add("Stable. Continue current medications. Return in 6 months.")
    else:
        order = (
            "Sleep study recommended; order to follow."
            if d.p02 == "absent"
            else "Sleep study ordered."
        )
        (plan,) = doc.add(Ev(f"Suspected obstructive sleep apnea. {order}"))
        if d.p00 == "no_dx" and d.route != "low":
            rec.mark("CPAP-00", doc, plan)
    if d.route == "conflict":
        add_date = fmt_date(f.study_date + dt.timedelta(days=rng.randint(3, 10)), ds)
        note_index = fmt_index(f.note_ahi or 0.0, "events/hour")
        (lab_a, idx_a) = doc.add(
            f"Addendum ({add_date}): reviewed this patient's sleep study; ",
            Ev(f.index_label),
            " ",
            Ev(note_index),
            ".",
        )
        rec.mention(doc, "respiratory_event_index", f.note_ahi or 0.0, idx_a)
        rec.mention(doc, "respiratory_event_index_type", f.index_label, lab_a)
        line = Anchor(idx_a.line, lab_a.start, idx_a.end)
        rec.mark("CPAP-04", doc, line)
        rec.mark("CPAP-05", doc, line)
    doc.add(f"Electronically signed by Dr. {f.treating}, MD")
    return doc


# ---------------------------------------------------------------- problem list


def _problem_list(ctx: Ctx) -> PagedDoc:
    d, f, rng, rec, p = ctx.design, ctx.f, ctx.rng, ctx.rec, ctx.patient
    doc, ds = _new_doc(ctx, "problem_list", f.clinic)
    table = rng.random() < 0.5
    doc.add(
        rng.choice(("PROBLEM LIST", "Active Problems", "Problem List (EHR export)")), style="title"
    )
    if table:
        doc.row("Problem", "Onset", "Status")
    for cond in p.background_conditions[:5]:
        year = str(rng.randint(2010, 2025))
        if table:
            doc.row(cond, year, "Active")
        else:
            doc.add(f"- {cond} (onset {year})")
    if f.condition:
        text = ctx.pick(*CONDITIONS[f.condition])
        (c,) = (
            doc.row(Ev(text), str(rng.randint(2012, 2024)), "Active")
            if table
            else doc.add("- ", Ev(text))
        )
        rec.mention(doc, "comorbid_conditions", f.condition, c, assertion=Assertion.PRESENT)
        rec.mark("CPAP-05", doc, c)
    if d.p00 == "met" and d.route != "low":
        added = fmt_date(f.study_date, ds)
        if table:
            (c, _) = doc.row(Ev("Obstructive sleep apnea (G47.33)"), Ev(added), "Active")
        else:
            (c, _) = doc.add("- ", Ev("Obstructive sleep apnea (G47.33)"), ", added ", Ev(added))
        rec.mention(doc, "osa_diagnosis", "present", c)
        rec.mark("CPAP-00", doc, c)
    return doc


# ---------------------------------------------------------------- order


def _order(ctx: Ctx) -> tuple[PagedDoc, Anchor]:
    d, f, rng, rec = ctx.design, ctx.f, ctx.rng, ctx.rec
    doc, ds = _new_doc(ctx, "order", f.clinic)
    doc.add(
        rng.choice(
            ("SLEEP STUDY ORDER", "Diagnostic Sleep Study Requisition", "Order: Sleep Testing")
        ),
        style="title",
    )
    doc.add(f"Order date: {fmt_date(f.order_date, ds)}")
    if d.p02 == "ambiguous":
        (by,) = doc.add(
            rng.choice(("Ordered by: ", "Ordering provider: ")),
            Ev("________ (signature missing; requested via sleep clinic)"),
        )
        rec.unusable(doc, "test_ordering_physician", Anchor(by.line, 0, by.end))
    else:
        name_text = f"Dr. {f.treating}"
        (by,) = doc.add(
            rng.choice(("Ordered by: ", "Ordering provider: ")),
            Ev(name_text),
            ", MD (treating physician)",
        )
        rec.mention(doc, "test_ordering_physician", f.treating, by)
    doc.add("Indication: suspected obstructive sleep apnea (G47.30)")
    doc.add(
        rng.choice(
            (
                "Test requested: diagnostic sleep study",
                "Test requested: home sleep apnea test or in-lab polysomnography per "
                "sleep medicine",
            )
        )
    )
    doc.add(rng.choice(("Priority: routine", "Priority: routine; schedule within 30 days")))
    if d.p02 != "ambiguous" and rng.random() < 0.5:
        (sig,) = doc.add("Signature: /s/ ", Ev(f"Dr. {f.treating}"), ", MD")
        rec.mention(doc, "test_ordering_physician", f.treating, sig)
    return doc, by


# ---------------------------------------------------------------- results follow-up note


def _followup_note(ctx: Ctx) -> PagedDoc:
    d, f, rng, rec = ctx.design, ctx.f, ctx.rng, ctx.rec
    doc, ds = _new_doc(ctx, "followup_note", f.clinic)
    phone = rng.random() < 0.35
    doc.add(
        "Telephone Encounter"
        if phone
        else rng.choice(("Sleep Medicine Follow-up", "Results Review Visit")),
        style="title",
    )
    visit = f.study_date + dt.timedelta(days=rng.randint(7, 30))
    doc.add(f"Date: {fmt_date(visit, ds)}")
    doc.add(f"Clinician: Dr. {rng.choice((f.treating, f.sleep_doc))}")
    doc.blank()
    study_word = "home sleep test" if d.test != "psg" else "sleep study"
    label, index = f.index_label, fmt_index(f.ahi, rng.choice(("events/hour", "per hour", "/h")))
    (sd, lab_a, idx_a) = doc.add(
        f"{'Called patient to review' if phone else 'Reviewed'} the {study_word} from ",
        Ev(fmt_date(f.study_date, ds)),
        ": ",
        Ev(label),
        " ",
        Ev(index),
        ".",
    )
    rec.mention(doc, "sleep_test_date", f.study_date.isoformat(), sd)
    rec.mention(doc, "respiratory_event_index", f.ahi, idx_a)
    rec.mention(doc, "respiratory_event_index_type", label, lab_a)
    line = Anchor(idx_a.line, lab_a.start, idx_a.end)
    rec.mark("CPAP-01", doc, sd)
    rec.mark("CPAP-04", doc, line)
    rec.mark("CPAP-05", doc, line)
    if f.symptom:
        kw = SYMPTOM_KEYWORD[f.symptom]
        (s,) = doc.add("Continues to report ", Ev(kw), ".")
        rec.mention(doc, "sleep_symptoms", f.symptom, s, assertion=Assertion.PRESENT)
    if d.route == "neg":
        (s,) = doc.add(Ev("Again denies daytime sleepiness."))
        rec.mention(
            doc, "sleep_symptoms", "excessive daytime sleepiness", s, assertion=Assertion.NEGATED
        )
    if d.route == "low":
        text = "Sleep study did not show obstructive sleep apnea."
        (a,) = doc.add("Assessment: ", Ev(text))
        rec.mention(
            doc,
            "osa_diagnosis",
            "absent",
            sub_anchor(a, text, "did not show obstructive sleep apnea"),
        )
        rec.mark("CPAP-00", doc, a)
        doc.add("Plan: no positive airway pressure therapy indicated; sleep hygiene reviewed.")
    elif d.p00 == "no_dx":
        (pend,) = doc.add(
            "Assessment: ", Ev("sleep study reviewed; formal interpretation pending.")
        )
        rec.unusable(doc, "osa_diagnosis", pend)
        doc.add("Plan: follow up after the interpreting physician's report.")
    else:
        (a,) = doc.add("Assessment: ", Ev("obstructive sleep apnea"), ".")
        rec.mention(doc, "osa_diagnosis", "present", a)
        rec.mark("CPAP-00", doc, a)
        doc.add(
            "Plan: discussed positive airway pressure therapy; patient agrees to proceed. "
            "Equipment referral to follow."
        )
    return doc


# ---------------------------------------------------------------- case assembly


@dataclass
class DraftCase:
    """Documents before layout, plus everything needed to write the answer key after layout."""

    case_id: str
    patient_id: str
    design: Design
    seed: int
    docs: list[PagedDoc]
    rec: Recorder
    fax_from: dict[str, str]  # doc_id -> sending organization (used if the document is scanned)
    fax_date: dict[str, dt.date]


def draft_case(
    case_id: str, num: int, patient: RosterPatient, design: Design, seed: int
) -> DraftCase:
    f = _facts(design, random.Random(seed))  # identical to gen-1.1's draws
    rng = random.Random(f"gen-2.0:{seed}")
    mrn = str(random.Random(patient.patient_id).randint(1_000_000, 9_999_999))
    ctx = Ctx(patient, design, f, rng, Recorder(), f"{num:03d}", mrn)
    report, (sup,) = _sleep_report(ctx)
    docs = [report, _office_note(ctx), _problem_list(ctx)]
    if design.p02 != "absent":
        order, by = _order(ctx)
        ctx.rec.mark("CPAP-02", order, by)
        ctx.rec.mark("CPAP-02", report, sup)
        docs.append(order)
    if rng.random() < FOLLOWUP_SHARE:
        docs.append(_followup_note(ctx))
    fax_from = {doc.doc_id: (f.lab if doc.doc_type == "sleep_report" else f.clinic) for doc in docs}
    fax_date = {doc.doc_id: f.study_date + dt.timedelta(days=rng.randint(10, 40)) for doc in docs}
    return DraftCase(case_id, patient.patient_id, design, seed, docs, ctx.rec, fax_from, fax_date)


def _answers(mentions: list[FieldMention]) -> list[FieldAnswer]:
    by_field: dict[str, set[Value]] = defaultdict(set)
    unusable = {m.field_id for m in mentions if m.kind == "unusable"}
    for m in mentions:
        if m.kind == "value" and m.value is not None:
            by_field[m.field_id].add(f"{m.value}|{m.assertion}" if m.assertion else m.value)
    out = [
        FieldAnswer(field_id=fid, status="unusable")
        for fid in sorted(unusable - set(by_field))  # referred to, but no usable value anywhere
    ]
    for fid in sorted(by_field):
        values = sorted(by_field[fid], key=str)
        status = (
            "found" if len(values) == 1 or any("|" in str(v) for v in values) else "conflicting"
        )
        out.append(FieldAnswer(field_id=fid, status=status, values=values))
    return out


def finish_case(
    draft: DraftCase,
    laid: dict[str, LaidOut],
    rendering: dict[str, str],
    case_logic: LogicNode,
    field_ids: list[str],
) -> CaseKey:
    """Resolve anchors to pages and offsets and build the answer key."""

    def spans(doc_id: str, a: Anchor, first_only: bool) -> list[tuple[int, int, int]]:
        pos = laid[doc_id].locate(a)
        return pos[:1] if first_only else pos

    mentions = []
    for m in draft.rec.mentions:
        locs = []
        for a in m.anchors:
            for page, s, e in spans(m.doc_id, a, first_only=False):
                quote = laid[m.doc_id].page_texts[page - 1][s:e]
                locs.append(GoldLocation(page=page, start=s, end=e, quote=quote))
        mentions.append(
            FieldMention(
                field_id=m.field_id,
                doc_id=m.doc_id,
                kind=m.kind,
                value=m.value,
                assertion=m.assertion,
                raw=locs[0].quote,
                locations=locs,
            )
        )
    criteria = []
    for cid, verdict, planting, hard in criterion_labels(draft.design):
        planted = [] if planting == "absent" else draft.rec.marks.get(cid, [])
        span_list = [
            PlantedSpan(doc_id=doc_id, page=page, start=s, end=e)
            for doc_id, a in planted
            for page, s, e in spans(doc_id, a, first_only=True)
        ]
        criteria.append(
            CriterionKey(
                criterion_id=cid,
                expected=verdict,
                planting=planting,
                spans=span_list,
                hard_cases=list(hard),
            )
        )
    result, _ = decide_case(case_logic, {c.criterion_id: c.expected for c in criteria})
    answers = {a.field_id: a for a in _answers(mentions)}
    documents = [
        DocumentKey(
            doc_id=doc.doc_id,
            doc_type=doc.doc_type,
            rendering=rendering[doc.doc_id],
            pages=laid[doc.doc_id].page_texts,
        )
        for doc in draft.docs
    ]
    return CaseKey(
        case_id=draft.case_id,
        checklist_version=CHECKLIST_VERSION,
        generator_version=GENERATOR_VERSION,
        seed=draft.seed,
        profile=draft.design.profile,
        expected_result=result,
        criteria=criteria,
        documents=documents,
        field_mentions=mentions,
        field_answers=[
            answers.get(fid, FieldAnswer(field_id=fid, status="not_found")) for fid in field_ids
        ],
    )


__all__ = ["DraftCase", "draft_case", "finish_case", "fmt_date"]
