"""The AI Builder outputs recorded in ai-builder/evaluation, as the service's schema can read them.

AI Builder returned warnings as free text. The schema now uses warning codes, and free text cannot
be mapped to a code without guessing, so these outputs are replayed with no warnings. Every value
and quote is kept exactly as recorded.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

EVAL = Path(__file__).parents[2] / "ai-builder" / "evaluation"


def recorded(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((EVAL / name).read_text(encoding="utf-8"))
    return data | {"warnings": []}


def recorded_json(name: str) -> str:
    return json.dumps(recorded(name))
