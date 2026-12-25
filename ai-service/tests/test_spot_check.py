"""The committed spot-check sheet is the seeded choice of 20 dev cases."""

from __future__ import annotations

import csv
from pathlib import Path

from evals.dataset import load_cases
from evals.spot_check import COLUMNS, choose, write

ROOT = Path(__file__).parents[1]
DATA = ROOT / "evals" / "datasets" / "extraction" / "generated.jsonl"
SHEET = DATA.parent / "review" / "spot_check.csv"


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_committed_sheet_lists_the_seeded_choice_of_dev_cases() -> None:
    rows = _rows(SHEET)
    chosen = choose(load_cases(DATA))
    assert [r["case_id"] for r in rows] == [c.id for c in chosen]
    assert len(rows) == 20 and all(c.split == "dev" for c in chosen)
    assert tuple(rows[0]) == COLUMNS


def test_an_existing_sheet_is_never_overwritten(tmp_path: Path) -> None:
    review = tmp_path / "review"
    review.mkdir()
    (review / "spot_check.csv").write_text("filled by the owner\n", encoding="utf-8")
    write(DATA, review)
    assert (review / "spot_check.csv").read_text(encoding="utf-8") == "filled by the owner\n"
    assert "## S20 (" in (review / "work" / "spot_check_notes.md").read_text(encoding="utf-8")
