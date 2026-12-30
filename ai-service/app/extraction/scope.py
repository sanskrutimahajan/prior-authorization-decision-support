"""The diagnosis and treatment a prompt is written for, and how names are matched to them.

Scopes are read from `config/scopes.toml`. The lumbar scope's canonical names are copied from
`ai-builder/prompt-definition.json` (a test keeps them equal); its synonyms and the words ignored
when matching are a reviewed list kept in that file.

A name matches when its canonical form equals the canonical form of the scope's name or of one of
its synonyms. The canonical form (`Scope.canonical`):

1. drops an ICD-10 code in parentheses ("(M54.16)");
2. drops spinal levels L1-L5 and S1, alone or as a range ("L5", "L4-L5", "L5-S1"), remembering
   whether a lumbar level (L1-L5) was given;
3. lower-cases, turns every run of punctuation or whitespace into one space ("L-ESI" -> "l esi");
4. for a diagnosis, cuts everything from a trailing qualifier ("secondary to", "due to", "with") to
   the end and drops qualifier words (chronic, acute); for a treatment, drops procedural phrases
   ("under fluoroscopy", "with imaging guidance");
5. drops the scope's ignored words (side: left, right, bilateral) and, for a treatment, its approach
   words (transforaminal, interlaminar, caudal), then expands its abbreviations ("tfesi" -> "esi");
6. if a lumbar level was given and no region word (cervical, thoracic, lumbar, lumbosacral, sacral)
   is left, puts the scope's region first: "Left L5 TFESI" -> "lumbar esi".

So "Left L5 TFESI" matches "lumbar ESI", while bare "ESI", "S1 radiculopathy" (no lumbar level) and
anything naming another region or procedure (cervical ESI, facet injection) do not. Words that
change what is meant ("suspected", "ruled out", "history of", "no", "repeat", "second", "#2") are
not dropped, so such names never match.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

SCOPES_FILE = Path(__file__).resolve().parents[2] / "config" / "scopes.toml"
REGION_WORDS = frozenset({"cervical", "thoracic", "lumbar", "lumbosacral", "sacral"})
_ICD10 = re.compile(r"\(\s*[A-Z]\d{2}(?:\.[0-9A-Z]{1,4})?\s*\)", re.IGNORECASE)
_LEVEL = re.compile(r"\b([LS])[1-5](?:\s*-\s*[LS]?[1-5])?\b", re.IGNORECASE)


def normalize_name(name: str) -> str:
    """Lower case; every run of punctuation or whitespace becomes one space."""
    return " ".join(re.sub(r"[\W_]+", " ", name.casefold()).split())


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    diagnosis: str
    treatment: str
    diagnosis_synonyms: tuple[str, ...] = ()
    treatment_synonyms: tuple[str, ...] = ()
    region: str | None = None  # put first when a lumbar level is given without a region word
    ignore_words: tuple[str, ...] = ()
    treatment_ignore_words: tuple[str, ...] = ()
    treatment_abbreviations: dict[str, str] = {}
    diagnosis_qualifier_words: tuple[str, ...] = ()  # dropped wherever they appear
    diagnosis_trailing_qualifiers: tuple[str, ...] = ()  # cut from the first one to the end
    treatment_procedural_phrases: tuple[str, ...] = ()  # dropped
    # names a reviewer may decide to accept; listed for review, never matched
    policy_decisions: tuple[str, ...] = ()

    def canonical(self, name: str, *, treatment: bool = False) -> str:
        """The form names are compared in (steps in the module docstring)."""
        text = _ICD10.sub(" ", name)
        lumbar_level = any(m.group(1).upper() == "L" for m in _LEVEL.finditer(text))
        text = f" {normalize_name(_LEVEL.sub(' ', text))} "
        if treatment:
            # longest first: "with and without contrast" before "without contrast"
            for phrase in sorted(self.treatment_procedural_phrases, key=len, reverse=True):
                text = text.replace(f" {normalize_name(phrase)} ", " ")
        else:
            cuts = [text.find(f" {normalize_name(q)} ") for q in self.diagnosis_trailing_qualifiers]
            if any(c >= 0 for c in cuts):
                text = text[: min(c for c in cuts if c >= 0)]
        ignored = set(self.ignore_words)
        if treatment:
            ignored |= set(self.treatment_ignore_words)
        else:
            ignored |= set(self.diagnosis_qualifier_words)
        words = [w for w in text.split() if w not in ignored]
        if treatment:
            text = " ".join(words)
            for short, full in self.treatment_abbreviations.items():
                text = re.sub(rf"\b{re.escape(normalize_name(short))}\b", full, text)
            words = text.split()
        if self.region and lumbar_level and not REGION_WORDS & set(words):
            words.insert(0, self.region)
        return " ".join(words)

    def matches_diagnosis(self, name: str) -> bool:
        accepted = {self.canonical(n) for n in (self.diagnosis, *self.diagnosis_synonyms)}
        return self.canonical(name) in accepted

    def matches_treatment(self, name: str) -> bool:
        accepted = {
            self.canonical(n, treatment=True) for n in (self.treatment, *self.treatment_synonyms)
        }
        return self.canonical(name, treatment=True) in accepted


def load_scope(key: str, path: Path = SCOPES_FILE) -> Scope:
    with path.open("rb") as f:
        return Scope.model_validate(tomllib.load(f)[key])


LUMBAR_ESI = load_scope("lumbar_esi")
KNEE_MRI = load_scope("knee_mri")
