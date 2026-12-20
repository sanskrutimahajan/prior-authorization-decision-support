"""Generality rule 5: engine code holds no service- or payer-specific terms."""

from __future__ import annotations

import re

from priorauth.config import PROJECT_ROOT

TERMS_FILE = PROJECT_ROOT / "config" / "service-terms.txt"
ENGINE = PROJECT_ROOT / "src" / "priorauth"


def _terms() -> list[str]:
    lines = TERMS_FILE.read_text(encoding="utf-8").splitlines()
    return [t.strip().lower() for t in lines if t.strip() and not t.startswith("#")]


def _pattern() -> re.Pattern[str]:
    # Whole words; "_" counts as a separator so names like conflicting_ahi are caught too.
    alts = "|".join(re.escape(t) for t in _terms())
    return re.compile(rf"(?<![a-z0-9])({alts})(?![a-z0-9])", re.IGNORECASE)


def find_service_terms() -> list[str]:
    pattern = _pattern()
    hits = []
    for path in sorted(ENGINE.rglob("*.py")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for m in pattern.finditer(line):
                hits.append(f"{path.relative_to(PROJECT_ROOT)}:{n}: {m.group(0)!r}")
    return hits


def test_term_list_is_loaded() -> None:
    assert {"cpap", "ahi", "facet"} <= set(_terms())


def test_pattern_matches_whole_words_only() -> None:
    p = _pattern()
    assert p.search("CPAP device") and p.search("conflicting_ahi") and p.search("Medicare NCD")
    assert not p.search("sahib") and not p.search("osaka") and not p.search("time.sleep(1)")


def test_engine_has_no_service_terms() -> None:
    hits = find_service_terms()
    assert not hits, "service terms in engine code (move to packs/):\n" + "\n".join(hits)
