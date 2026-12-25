"""The diagnosis and treatment a prompt is written for, and how names are matched to them.

Scopes are read from `config/scopes.toml`. The lumbar scope's canonical names are copied from
`ai/prompt-definition.json` (a test keeps them equal); its synonyms are a reviewed list.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

SCOPES_FILE = Path(__file__).resolve().parents[2] / "config" / "scopes.toml"


def normalize_name(name: str) -> str:
    """Lower case; every run of punctuation or whitespace becomes one space."""
    return " ".join(re.sub(r"[\W_]+", " ", name.casefold()).split())


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    diagnosis: str
    treatment: str
    diagnosis_synonyms: tuple[str, ...] = ()
    treatment_synonyms: tuple[str, ...] = ()

    def matches_diagnosis(self, name: str) -> bool:
        return _matches(name, (self.diagnosis, *self.diagnosis_synonyms))

    def matches_treatment(self, name: str) -> bool:
        return _matches(name, (self.treatment, *self.treatment_synonyms))


def _matches(name: str, accepted: tuple[str, ...]) -> bool:
    return normalize_name(name) in {normalize_name(a) for a in accepted}


def load_scope(key: str, path: Path = SCOPES_FILE) -> Scope:
    with path.open("rb") as f:
        return Scope.model_validate(tomllib.load(f)[key])


LUMBAR_ESI = load_scope("lumbar_esi")
