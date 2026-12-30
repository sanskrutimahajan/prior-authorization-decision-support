"""Seeded generator of synthetic multi-page charts for PLAN.md Phase 3 (document ingestion).

Each chart is a lumbar ESI case split over several documents: a progress note, a physical therapy
note, an MRI report and a referral letter. Evidence sentences come from the lumbar generator's
banks (`evals/generators/extraction.py`), so labels follow the same rules (negation is false,
absence is unknown, conflicting statements are unknown with CONFLICT). Documents are laid out and
rendered by `evals/generators/paged.py`, which records the page and offsets of every planted
sentence; the labels keep them, so each expected value traces to a document, page and quote.

Fake PHI (patient name, date of birth, MRN, member ID, phone) is planted in headers and letters at
recorded positions for the redaction eval (Phase 3 Task 4). Evidence quotes never contain PHI.
No other dates or names appear, so anything else a redactor removes is a false positive.

The charts are fixed in `CHARTS` (variant, split, formats, scanned documents) so the split is
designed, not drawn: the held-out formats (`HELD_OUT`: a tabular PT log, a fax cover with a scanned
referral) appear only in the test split. Some documents are scanned: rendered to images with skew
and noise and saved without a text layer.

PDFs and labels are written to a git-ignored folder; only this script, the seed, the README and
the frozen split manifest (`evals/datasets/charts/charts.split.json`) are committed.

    uv run python -m evals.generators.charts build --out evals/datasets/charts/build
    uv run python -m evals.generators.charts freeze --frozen-on 2026-12-30
    uv run python -m evals.generators.charts verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, cast

from app.extraction.scope import LUMBAR_ESI
from app.schemas.evidence import EVIDENCE_FIELDS, EvidenceField, EvidenceWarning
from evals.charts import ChartCase, ChartDocument, ChartField, DocType, PhiEntity, PhiSpan, Span
from evals.generators.extraction import NEGATED, POSITIVE, PT_COMPLETED, SYMPTOMS, _fillers
from evals.generators.paged import (
    GEOMETRIES,
    Anchor,
    Ev,
    LaidOut,
    PagedDoc,
    layout,
    render_scanned_pdf,
    render_text_pdf,
)

DEFAULT_SEED = 11
SOURCE = "evals/generators/charts.py"
DATASET = Path(__file__).resolve().parents[1] / "datasets" / "charts"
MANIFEST = DATASET / "charts.split.json"
MIN_PAGES, MAX_PAGES = 3, 8
HELD_OUT = ("pt_log", "fax_referral")
FLAGS = ("medicationTrial", "functionalLimitation", "conservativeTreatmentFailed")


@dataclass(frozen=True)
class Plan:
    variant: str
    split: str
    pt: str = "pt_note"  # or "pt_log" (held out)
    referral: str = "letter"  # or "fax_referral" (held out), or "none"
    scanned: tuple[str, ...] = ()  # doc types rendered as scans


CHARTS: list[Plan] = [
    # dev: 12 charts, no held-out format
    Plan("complete", "dev"),
    Plan("complete", "dev", scanned=("imaging_report",)),
    Plan("negated", "dev"),
    Plan("negated", "dev", scanned=("progress_note",)),
    Plan("absent", "dev", referral="none"),
    Plan("conflict_pt", "dev"),
    Plan("agreement", "dev"),
    Plan("conflict_symptoms", "dev"),
    Plan("out_of_scope", "dev"),
    Plan("complete", "dev", scanned=("pt_note",)),
    Plan("agreement", "dev", scanned=("referral",)),
    Plan("negated", "dev"),
    # test: 8 charts, 4 of them with a held-out format
    Plan("complete", "test", pt="pt_log"),
    Plan("complete", "test", referral="fax_referral"),
    Plan("negated", "test"),
    Plan("conflict_pt", "test", pt="pt_log"),
    Plan("agreement", "test", referral="fax_referral"),
    Plan("absent", "test", referral="none"),
    Plan("out_of_scope", "test"),
    Plan("complete", "test", scanned=("progress_note",)),
]

FIRST = ["Avery", "Jordan", "Riley", "Morgan", "Casey", "Quinn", "Rowan", "Emerson", "Hayden"]
LAST = ["Calder", "Brookfield", "Ashdown", "Whitlow", "Penrose", "Marlowe", "Hollis", "Vance"]
CLINICS = ["Riverside Spine Center", "Lakeview Family Practice", "Northgate Medical Group"]
DIAGNOSES = ["Lumbar Radiculopathy", "Left L5 radiculopathy", "Right L5 radiculopathy (M54.16)"]
TREATMENTS = ["Lumbar Epidural Steroid Injection", "Left L5 TFESI", "lumbar ESI"]
OUT_OF_SCOPE_TREATMENT = "Lumbar facet joint injection"
PT_FILLER = [
    "Treatment included core stabilization and directional preference exercises.",
    "Home exercise program was reviewed and updated at each visit.",
    "Manual therapy and nerve glides were performed as tolerated.",
    "Attendance was regular and the patient followed the home program.",
]
MRI_FINDINGS = [
    "FINDINGS: Mild disc desiccation at L4-L5 without canal stenosis.",
    "FINDINGS: L5-S1 disc protrusion contacting the descending nerve root.",
    "Vertebral body heights are maintained. Conus terminates normally.",
    "IMPRESSION: Findings may correlate with the reported radicular symptoms.",
]
MRI_EXAM = [
    "EXAM: MRI of the lumbar spine without contrast.",
    "EXAM: Lumbar spine MRI, non-contrast.",
]


class _Chart:
    """Collects documents, anchors for each field's quotes, and PHI anchors."""

    def __init__(self, cid: str, rng: random.Random) -> None:
        self.cid = cid
        self.rng = rng
        self.docs: list[tuple[PagedDoc, str, bool]] = []  # doc, geometry, scanned
        self.quotes: dict[str, list[tuple[str, Anchor]]] = {}
        self.values: dict[str, Any] = {}
        self.conflicts: dict[str, list[tuple[str, Anchor]]] = {}
        self.phi: list[tuple[str, Anchor, PhiEntity]] = []
        self.warnings: list[EvidenceWarning] = []
        first, last = rng.choice(FIRST), rng.choice(LAST)
        self.name = f"{first} {last}"
        self.dob = f"{rng.randint(1, 12):02d}/{rng.randint(1, 28):02d}/{rng.randint(1950, 1990)}"
        self.mrn = f"A{rng.randint(1000000, 9999999)}"
        self.member = f"ZXK{rng.randint(100000000, 999999999)}"
        self.phone = f"555-01{rng.randint(0, 99):02d}"

    def doc(self, doc_type: DocType, scanned: bool) -> PagedDoc:
        d = PagedDoc(f"{self.cid}-{doc_type}", doc_type)
        ((name, dob, mrn),) = d.set_header(
            ("Patient: ", Ev(self.name), "   DOB: ", Ev(self.dob), "   MRN: ", Ev(self.mrn))
        )
        for anchor, entity in ((name, "PERSON"), (dob, "DATE_OF_BIRTH"), (mrn, "MRN")):
            self.phi.append((d.doc_id, anchor, cast(PhiEntity, entity)))
        self.docs.append((d, self.rng.choice(sorted(GEOMETRIES)), scanned))
        return d

    def plant_phi(self, d: PagedDoc, anchors: list[Anchor], entities: list[str]) -> None:
        for anchor, entity in zip(anchors, entities, strict=True):
            self.phi.append((d.doc_id, anchor, cast(PhiEntity, entity)))

    def fact(self, d: PagedDoc, field: str, value: Any, sentence: str, prefix: str = "") -> None:
        anchors = d.add(prefix, Ev(sentence)) if prefix else d.add(Ev(sentence))
        self.quotes.setdefault(field, []).append((d.doc_id, anchors[0]))
        self.values.setdefault(field, []).append(value)

    def stated(self, d: PagedDoc, field: str, sentence: str) -> tuple[str, Anchor]:
        """A sentence that is part of a conflict: recorded, but not a supporting quote."""
        (anchor,) = d.add(Ev(sentence))
        return d.doc_id, anchor


def _progress_note(c: _Chart, plan: Plan, facts: dict[str, Any], filler: int) -> PagedDoc:
    rng = c.rng
    d = c.doc("progress_note", "progress_note" in plan.scanned)
    d.add(f"{rng.choice(CLINICS)} (fictional)", style="title")
    d.add("PROGRESS NOTE", style="heading")
    c.plant_phi(
        d, d.add(Ev(c.name), " is seen for follow-up of low back and leg pain."), ["PERSON"]
    )
    fill = _fillers(rng)
    d.add("History of present illness", style="heading")
    for field in ("symptomsDurationMonths", *FLAGS, "pt_in_note"):
        if field in facts:
            value, sentence = facts[field]
            if field == "pt_in_note":
                c.fact(d, "physicalTherapyWeeks", value, sentence)
            else:
                c.fact(d, field, value, sentence)
        if field == "symptomsDurationMonths" and "symptoms_conflict_note" in facts:
            c.conflicts.setdefault("symptomsDurationMonths", []).append(
                c.stated(d, field, facts["symptoms_conflict_note"])
            )
        if field == "pt_in_note" and "pt_conflict_note" in facts:
            c.conflicts.setdefault("physicalTherapyWeeks", []).append(
                c.stated(d, field, facts["pt_conflict_note"])
            )
    for line in fill["History of present illness"][:2]:
        d.add(line)
    if "imaging_negated" in facts:
        c.fact(d, "imagingAvailable", False, facts["imaging_negated"])
    d.add("Examination", style="heading")
    for line in fill["Examination"]:
        d.add(line)
    for k in range(1, filler):  # earlier visits: filler lines only, no evidence field
        earlier = _fillers(rng)
        d.add(f"Earlier visit {k}", style="heading")
        for line in [*earlier["History of present illness"][:2], *earlier["Examination"][:3]]:
            d.add(line)
    d.add("Social history", style="heading")
    for line in fill["Social history"]:
        d.add(line)
    d.add("Assessment and plan", style="heading")
    c.fact(d, "diagnosis", facts["diagnosis"], f"Diagnosis: {facts['diagnosis']}.")
    c.fact(d, "treatment", facts["treatment"], f"Request: {facts['treatment']}.")
    return d


def _pt_document(c: _Chart, plan: Plan, facts: dict[str, Any]) -> None:
    rng = c.rng
    weeks = facts.get("pt_doc")
    if plan.pt == "pt_log":
        d = c.doc("pt_log", "pt_log" in plan.scanned)
        d.add("Physical Therapy Visit Log (fictional clinic)", style="title")
        d.row("Week", "Visits", "Focus")
        n = int(weeks[0]) if weeks else 4
        for w in range(1, n + 1):
            d.row(
                f"Week {w}", f"{rng.randint(1, 3)} visits", rng.choice(["core", "mobility", "gait"])
            )
        if weeks:
            value, sentence = weeks
            (anchor,) = d.row("Total", Ev(sentence))
            target = "physicalTherapyWeeks"
            if "pt_conflict_doc" in facts:
                c.conflicts.setdefault(target, []).append((d.doc_id, anchor))
            else:
                c.quotes.setdefault(target, []).append((d.doc_id, anchor))
                c.values.setdefault(target, []).append(value)
        return
    d = c.doc("pt_note", "pt_note" in plan.scanned)
    d.add("PHYSICAL THERAPY DISCHARGE SUMMARY", style="title")
    d.add("Referred for lumbar radicular pain.")
    for line in rng.sample(PT_FILLER, 3):
        d.add(line)
    if weeks:
        value, sentence = weeks
        if "pt_conflict_doc" in facts:
            c.conflicts.setdefault("physicalTherapyWeeks", []).append(
                c.stated(d, "physicalTherapyWeeks", sentence)
            )
        else:
            c.fact(d, "physicalTherapyWeeks", value, sentence)
    d.add("Discharged to a home exercise program.")


def _imaging_report(c: _Chart, plan: Plan) -> None:
    d = c.doc("imaging_report", "imaging_report" in plan.scanned)
    d.add("MRI REPORT (fictional imaging center)", style="title")
    c.fact(d, "imagingAvailable", True, c.rng.choice(MRI_EXAM))
    d.add("TECHNIQUE: Sagittal and axial T1 and T2 weighted images.")
    for line in MRI_FINDINGS:
        d.add(line)


def _referral(c: _Chart, plan: Plan, facts: dict[str, Any]) -> None:
    rng = c.rng
    if plan.referral == "none":
        return
    fax = plan.referral == "fax_referral"
    if fax:
        cover = c.doc("fax_cover", True)
        cover.add("FAX COVER SHEET", style="title")
        cover.add("To: Pain Management Clinic (fictional)")
        c.plant_phi(cover, cover.add("Callback number: ", Ev(c.phone)), ["PHONE_NUMBER"])
        cover.add("Pages to follow: 1")
        cover.add("This fax contains confidential health information.")
    d = c.doc("referral", fax or "referral" in plan.scanned)
    d.add("REFERRAL LETTER", style="title")
    d.add("To: Pain Management Clinic (fictional)")
    c.plant_phi(
        d, d.add("Re: ", Ev(c.name), "   Member ID: ", Ev(c.member)), ["PERSON", "MEMBER_ID"]
    )
    d.add("Referred for further management of lumbar radicular pain.")
    if "specialist" in facts:
        value, sentence = facts["specialist"]
        c.fact(d, "specialistEvaluation", value, sentence)
    if "symptoms_conflict_doc" in facts:
        c.conflicts.setdefault("symptomsDurationMonths", []).append(
            c.stated(d, "symptomsDurationMonths", facts["symptoms_conflict_doc"])
        )
    if not fax:
        c.plant_phi(d, d.add("Questions: call ", Ev(c.phone), "."), ["PHONE_NUMBER"])
    d.add("Thank you for seeing this patient.")
    if rng.random() < 0.5:
        d.add("Completed 6 weeks of physical therapy for a shoulder injury several years ago.")


def _facts(plan: Plan, rng: random.Random) -> dict[str, Any]:
    """The evidence a chart states, by variant (the sentence and its label value)."""
    pt = rng.choice([4, 6, 8, 10, 12])
    months = rng.choice([2, 3, 4, 6, 9])
    f: dict[str, Any] = {
        "diagnosis": rng.choice(DIAGNOSES),
        "treatment": OUT_OF_SCOPE_TREATMENT
        if plan.variant == "out_of_scope"
        else rng.choice(TREATMENTS),
        "symptomsDurationMonths": (float(months), rng.choice(SYMPTOMS).format(n=months)),
        "pt_doc": (float(pt), rng.choice(PT_COMPLETED).format(n=pt)),
        "specialist": (True, rng.choice(POSITIVE["specialistEvaluation"])),
        "imaging": True,
    }
    for flag in FLAGS:
        f[flag] = (True, rng.choice(POSITIVE[flag]))
    if plan.pt == "pt_log":
        f["pt_doc"] = (float(pt), f"{pt} weeks completed")
    if plan.variant == "negated":
        negated = rng.sample([*FLAGS, "specialistEvaluation", "imagingAvailable"], 3)
        for field in negated:
            sentence = rng.choice(NEGATED[field])
            if field == "specialistEvaluation":
                f["specialist"] = (False, sentence)
            elif field == "imagingAvailable":
                f["imaging"] = False
                f["imaging_negated"] = sentence
            else:
                f[field] = (False, sentence)
    elif plan.variant == "absent":
        f["imaging"] = False  # no MRI report, and nothing says so
        f.pop("specialist")
        f.pop(FLAGS[rng.randrange(len(FLAGS))])
    elif plan.variant == "conflict_pt":
        other = pt + rng.choice([2, 4])
        f["pt_conflict_note"] = PT_COMPLETED[0].format(n=other)
        f["pt_conflict_doc"] = True
        if plan.pt == "pt_log":
            f["pt_doc"] = (float(pt), f"{pt} weeks completed")
    elif plan.variant == "conflict_symptoms":
        f.pop("symptomsDurationMonths")
        f["symptoms_conflict_note"] = SYMPTOMS[0].format(n=months)
        f["symptoms_conflict_doc"] = SYMPTOMS[1].format(n=months + 3)
    elif plan.variant == "agreement":
        f["pt_in_note"] = (float(pt), PT_COMPLETED[1].format(n=pt))
    return f


def _span(laid: dict[str, LaidOut], doc_id: str, anchor: Anchor) -> list[tuple[int, int, int]]:
    return laid[doc_id].locate(anchor)


def _build(cid: str, plan: Plan, seed: int) -> tuple[_Chart, dict[str, LaidOut]]:
    """The chart's documents and layouts, with the smallest exam filler that gives enough pages."""
    for filler in range(1, 10):
        rng = random.Random(f"{seed}-{cid}")
        c = _Chart(cid, rng)
        facts = _facts(plan, rng)
        _progress_note(c, plan, facts, filler)
        _pt_document(c, plan, facts)
        if facts["imaging"]:
            _imaging_report(c, plan)
        _referral(c, plan, facts)
        laid = {}
        for d, g, _ in c.docs:
            fax = d.doc_type == "referral" and plan.referral == "fax_referral"
            laid[d.doc_id] = layout(d, GEOMETRIES[g], "FAX  P.{i}/{n}" if fax else None)
        pages = sum(len(x.page_texts) for x in laid.values())
        if pages >= MIN_PAGES:
            break
    if not MIN_PAGES <= pages <= MAX_PAGES:
        raise AssertionError(f"{cid}: {pages} pages")
    return c, laid


def build_chart(index: int, plan: Plan, seed: int) -> ChartCase:
    c, laid = _build(f"chart-{index:02d}", plan, seed)
    return _case(c, plan, laid)


def _spans(c: _Chart, laid: dict[str, LaidOut], items: list[tuple[str, Anchor]]) -> list[Span]:
    out = []
    for doc_id, anchor in items:
        for page, start, end in _span(laid, doc_id, anchor):
            text = laid[doc_id].page_texts[page - 1][start:end]
            out.append(Span(doc_id=doc_id, page=page, start=start, end=end, text=text))
    return out


def _case(c: _Chart, plan: Plan, laid: dict[str, LaidOut]) -> ChartCase:
    expected: dict[str, ChartField] = {}
    conflicts = {k: _spans(c, laid, v) for k, v in c.conflicts.items()}
    for field in EVIDENCE_FIELDS:
        if field in conflicts:
            # every statement about the field is part of the conflict
            conflicts[field] = [*_spans(c, laid, c.quotes.get(field, [])), *conflicts[field]]
            expected[field] = ChartField(value=None, quotes=[])
            c.warnings.append(
                EvidenceWarning(
                    code="CONFLICT",
                    field=cast(EvidenceField, field),
                    message="documents disagree",
                )
            )
            continue
        values = c.values.get(field, [])
        if len(set(values)) > 1:
            raise AssertionError(f"{c.cid}: {field} has disagreeing values without a conflict")
        expected[field] = ChartField(
            value=values[0] if values else None, quotes=_spans(c, laid, c.quotes.get(field, []))
        )
    diagnosis, treatment = expected["diagnosis"].value, expected["treatment"].value
    scope = LUMBAR_ESI.matches_diagnosis(str(diagnosis)) and LUMBAR_ESI.matches_treatment(
        str(treatment)
    )
    expected["scopeMatch"] = ChartField(value=scope, quotes=[])
    if not scope:
        c.warnings.append(
            EvidenceWarning(code="UNSUPPORTED_SCOPE", field="scopeMatch", message="out of scope")
        )
    if (plan.variant == "out_of_scope") == scope:
        raise AssertionError(f"{c.cid}: scope does not match the variant")
    phi = [
        PhiSpan(
            doc_id=doc_id,
            page=p,
            start=s,
            end=e,
            text=laid[doc_id].page_texts[p - 1][s:e],
            entity=entity,
        )
        for doc_id, anchor, entity in c.phi
        for p, s, e in _span(laid, doc_id, anchor)
    ]
    documents = [
        ChartDocument(
            doc_id=d.doc_id,
            doc_type=cast(DocType, d.doc_type),
            scanned=scanned,
            geometry=g,
            page_texts=laid[d.doc_id].page_texts,
        )
        for d, g, scanned in c.docs
    ]
    held_out = [f for f in HELD_OUT if f in (plan.pt, plan.referral)]
    return ChartCase(
        id=c.cid,
        split=cast(Any, plan.split),
        variant=plan.variant,
        held_out_formats=held_out,
        documents=documents,
        expected={k: expected[k] for k in EVIDENCE_FIELDS},
        conflicts=conflicts,
        expected_warnings=c.warnings,
        phi=phi,
    )


def generate(seed: int = DEFAULT_SEED) -> list[ChartCase]:
    return [build_chart(i, plan, seed) for i, plan in enumerate(CHARTS, start=1)]


def render(cases: list[ChartCase], seed: int, out: Path) -> None:
    """Write each document's PDF (text layer, or a scan) from its page texts."""
    for case in cases:
        _, laid = _build(case.id, CHARTS[int(case.id.split("-")[1]) - 1], seed)
        folder = out / case.id
        folder.mkdir(parents=True, exist_ok=True)
        for doc in case.documents:
            path = folder / f"{doc.doc_id}.pdf"
            if laid[doc.doc_id].page_texts != doc.page_texts:
                raise AssertionError(f"{doc.doc_id}: layout differs from the labels")
            if doc.scanned:
                render_scanned_pdf(laid[doc.doc_id], path, random.Random(f"{seed}-{doc.doc_id}"))
            else:
                render_text_pdf(laid[doc.doc_id], path)


# --- frozen split -------------------------------------------------------------------------------


def _sha(payload: Any) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def manifest(cases: list[ChartCase], seed: int, frozen_on: date) -> dict[str, Any]:
    splits: dict[str, Any] = {}
    for split in ("dev", "test"):
        group = [c for c in cases if c.split == split]
        splits[split] = {
            "count": len(group),
            "ids": [c.id for c in group],
            "pages": sum(c.pages for c in group),
            "labels_sha256": _sha(
                [c.model_dump(mode="json", exclude={"documents"}) for c in group]
            ),
            "texts_sha256": _sha([[d.page_texts for d in c.documents] for c in group]),
        }
    return {
        "frozen_on": frozen_on.isoformat(),
        "generator": SOURCE,
        "seed": seed,
        "held_out_formats": list(HELD_OUT),
        "splits": splits,
    }


def verify(path: Path = MANIFEST) -> dict[str, Any]:
    frozen: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    now = manifest(
        generate(frozen["seed"]), frozen["seed"], date.fromisoformat(frozen["frozen_on"])
    )
    if now != frozen:
        raise AssertionError(f"charts differ from their frozen split ({path.name})")
    return frozen


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Synthetic multi-page charts (Phase 3).")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="write labels and PDFs")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--seed", type=int, default=DEFAULT_SEED)
    b.add_argument("--labels-only", action="store_true")
    f = sub.add_parser("freeze", help="write the split manifest (refuses to overwrite)")
    f.add_argument("--frozen-on", type=date.fromisoformat, required=True)
    f.add_argument("--seed", type=int, default=DEFAULT_SEED)
    sub.add_parser("verify", help="regenerate and compare with the manifest")
    args = parser.parse_args(argv)
    if args.command == "build":
        cases = generate(args.seed)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "charts.jsonl").write_text(
            "".join(c.model_dump_json() + "\n" for c in cases), encoding="utf-8"
        )
        if not args.labels_only:
            render(cases, args.seed, args.out)
        print(f"wrote {len(cases)} charts, {sum(c.pages for c in cases)} pages to {args.out}")
    elif args.command == "freeze":
        if MANIFEST.exists():
            raise SystemExit(f"{MANIFEST.name} exists; the split is frozen")
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        m = manifest(generate(args.seed), args.seed, args.frozen_on)
        MANIFEST.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
        print(f"froze {MANIFEST.name}: dev {m['splits']['dev']['count']}, test "
              f"{m['splits']['test']['count']}")  # fmt: skip
    else:
        verify()
        print("charts match their frozen split")


if __name__ == "__main__":
    main()
