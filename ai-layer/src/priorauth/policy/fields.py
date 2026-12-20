"""Load a pack's extraction field definitions and check them against its checklist."""

from __future__ import annotations

from pathlib import Path

import yaml

from priorauth.schemas.fields import FieldSet
from priorauth.schemas.policy import Checklist


def load_fieldset(path: Path) -> FieldSet:
    with path.open(encoding="utf-8") as fh:
        return FieldSet.model_validate(yaml.safe_load(fh))


def binding_errors(checklist: Checklist, fieldset: FieldSet) -> list[str]:
    """Every criterion field must be defined, and every defined field must serve a criterion."""
    defined = {f.id for f in fieldset.fields}
    used = {fid for c in checklist.criteria for fid in c.fields}
    errors = [
        f"{c.id}: field {fid!r} is not defined"
        for c in checklist.criteria
        for fid in c.fields
        if fid not in defined
    ]
    errors += [f"field {fid!r} is not used by any criterion" for fid in sorted(defined - used)]
    return errors
