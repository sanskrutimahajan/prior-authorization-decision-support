"""Load and validate a versioned checklist file."""

from __future__ import annotations

import json
from pathlib import Path

from priorauth.schemas.policy import Checklist


def load_checklist(path: Path) -> Checklist:
    return Checklist.model_validate(json.loads(path.read_text(encoding="utf-8")))
