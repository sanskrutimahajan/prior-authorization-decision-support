"""Build a patient roster from Synthea FHIR R4 bundles.

Conditions that could satisfy or confuse a CPAP criterion (OSA itself, hypertension, ischemic heart
disease, stroke, mood disorders, insomnia, cognitive impairment) are removed from the background
list: the case generator plants them deliberately so the answer key stays correct.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from priorauth_datagen.paths import ROSTER_PATH

CONFOUNDERS = re.compile(
    r"sleep apnea|apnea|hypertens|blood pressure|ischemic|ischaemic|coronary|myocardial|infarction|"
    r"angina|heart disease|heart failure|stroke|cerebrovascular|transient ischemic|depress|bipolar|"
    r"mood|anxiety|insomnia|sleep|cognitive|intellectual|dementia|alzheimer|somnolence|fatigue|snor",
    re.IGNORECASE,
)
ACUTE = re.compile(
    r"acute|sepsis|septic|fracture|injury|laceration|sprain|concussion|burn|poisoning|overdose|"
    r"bullet|wound|pregnan|abortion|miscarriage|blighted|viral|gingivitis|contact dermatitis|"
    r"infection|pneumonia|bronchitis|pharyngitis|otitis",
    re.IGNORECASE,
)
KEEP_SUFFIX = re.compile(r"\((disorder|morphologic abnormality)\)$")


class RosterPatient(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    patient_id: str
    given: str
    family: str
    gender: str
    birth_date: str
    background_conditions: list[str]
    source_bundle: str


def _strip_digits(name: str) -> str:
    return re.sub(r"\d+", "", name).strip()


def patient_from_bundle(bundle: dict[str, Any], source: str) -> RosterPatient | None:
    patient: dict[str, Any] | None = None
    conditions: list[str] = []
    for entry in bundle.get("entry", []):
        res = entry.get("resource", {})
        if res.get("resourceType") == "Patient":
            patient = res
        elif res.get("resourceType") == "Condition":
            status = res.get("clinicalStatus", {}).get("coding", [{}])[0].get("code")
            text = res.get("code", {}).get("text") or res.get("code", {}).get("coding", [{}])[
                0
            ].get("display", "")
            if (
                status == "active"
                and KEEP_SUFFIX.search(text)
                and not CONFOUNDERS.search(text)
                and not ACUTE.search(text)
            ):
                label = KEEP_SUFFIX.sub("", text).strip()
                if label not in conditions:
                    conditions.append(label)
    if patient is None or "deceasedDateTime" in patient:
        return None
    name = patient["name"][0]
    return RosterPatient(
        patient_id=patient["id"],
        given=_strip_digits(name["given"][0]),
        family=_strip_digits(name["family"]),
        gender=patient["gender"],
        birth_date=patient["birthDate"],
        background_conditions=sorted(conditions)[:8],
        source_bundle=source,
    )


def build_roster(fhir_dir: Path) -> list[RosterPatient]:
    roster: list[RosterPatient] = []
    for path in sorted(fhir_dir.glob("*.json")):
        if path.name.startswith(("hospital", "practitioner")):
            continue
        p = patient_from_bundle(json.loads(path.read_text(encoding="utf-8")), path.name)
        if p is not None:
            roster.append(p)
    return roster


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fhir-dir", type=Path, default=Path("data/generated/synthea/fhir"))
    ap.add_argument("--out", type=Path, default=ROSTER_PATH)
    args = ap.parse_args()
    roster = build_roster(args.fhir_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps([p.model_dump() for p in roster], indent=1) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(roster)} patients to {args.out}")


if __name__ == "__main__":
    main()
