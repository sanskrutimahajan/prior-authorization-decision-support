"""Policy snapshots: stored texts match their hashes, and every labelled citation is verbatim."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from app.policy_rag.cms_lcd import coverage_text, revision_effective_date
from app.policy_rag.corpus import POLICIES, check_corpus, load_json, sections


def test_committed_corpus_passes_the_contract() -> None:
    assert check_corpus() == []


def test_corpus_has_both_scenarios_and_the_cms_lcd() -> None:
    docs = load_json(POLICIES / "manifest.json")["documents"]
    synthetic = [d for d in docs if d["source"] == "synthetic"]
    assert {d["scenario"] for d in synthetic} == {"lumbar_esi", "knee_mri"}
    assert [d["doc_id"] for d in docs if d["source"] == "cms"] == ["cms-L39240"]
    assert all(d["version"] and d["effective_date"] for d in synthetic)


def test_criteria_have_a_valid_type_threshold_and_unit() -> None:
    for items in load_json(POLICIES / "criteria.json")["criteria"].values():
        for c in items:
            if c["type"] == "boolean":
                assert c["threshold"] is None and c["unit"] is None
            else:
                assert c["type"] == "min_number" and c["threshold"] > 0 and c["unit"]


@pytest.fixture
def corpus(tmp_path: Path) -> Path:
    root = tmp_path / "policies"
    shutil.copytree(POLICIES, root)
    return root


def test_an_edited_text_fails_its_hash(corpus: Path) -> None:
    path = corpus / "synthetic" / "demo-payer-a_lesi_v1.txt"
    path.write_text(path.read_text(encoding="utf-8").replace("6 weeks", "4 weeks"), "utf-8")
    problems = check_corpus(corpus)
    assert any("demo-payer-a_lesi_v1: text no longer matches" in p for p in problems)


def test_a_quote_outside_its_section_fails(corpus: Path) -> None:
    criteria = json.loads((corpus / "criteria.json").read_text(encoding="utf-8"))
    criteria["criteria"]["demo-payer-a_lesi_v1"][0]["section"] = "Exclusions"
    (corpus / "criteria.json").write_text(json.dumps(criteria), encoding="utf-8")
    assert any("quote not found in 'Exclusions'" in p for p in check_corpus(corpus))


def test_a_qualifier_outside_its_quote_and_a_misquoted_gap_fail(corpus: Path) -> None:
    labels = json.loads((corpus / "criteria.json").read_text(encoding="utf-8"))
    pt = labels["criteria"]["demo-payer-a_lesi_v1"][1]
    assert pt["qualifier"] == "for the current episode"
    pt["qualifier"] = "for the last episode"
    labels["known_gaps"]["demo-payer-a_knee-mri_v1"][0]["quote"] = "Trauma waives everything."
    (corpus / "criteria.json").write_text(json.dumps(labels), encoding="utf-8")
    problems = check_corpus(corpus)
    assert "demo-payer-a_lesi_v1/physicalTherapyWeeks: qualifier not found in its quote" in problems
    assert "demo-payer-a_knee-mri_v1/K3: gap quote not found in 'Exceptions'" in problems


def test_known_gaps_are_recorded() -> None:
    gaps = load_json(POLICIES / "criteria.json")["known_gaps"]
    assert {g["id"] for items in gaps.values() for g in items} == {"B3", "K3", "C-HZ", "C-SCALE"}


def test_an_unlisted_text_and_a_missing_marker_fail(corpus: Path) -> None:
    (corpus / "synthetic" / "extra.txt").write_text("# Extra\n", encoding="utf-8")
    problems = check_corpus(corpus)
    assert "synthetic/extra.txt is not in manifest.json" in problems
    manifest = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))
    doc = manifest["documents"][1]
    path = corpus / doc["path"]
    text = path.read_text(encoding="utf-8").replace("FICTIONAL DEMONSTRATION POLICY", "POLICY")
    path.write_text(text, encoding="utf-8")
    assert any("does not say it is fictional" in p for p in check_corpus(corpus))


def test_sections_split_on_level_two_headings() -> None:
    found = sections("# Title\nheader line\n## A\none\n## B\ntwo\nthree\n")
    assert found == {"": "# Title\nheader line", "A": "one", "B": "two\nthree"}


PAGE = """<html><body><span id="other">ignored</span>
<span id="lblRevisionEffectiveDate">For services performed on or after 04/16/2026</span>
<div id="lblCoverageIndication"><p>Intro text.</p>
<p><strong>Covered Indications </strong></p>
<ol><li>First rule.<sup>5</sup></li><li>Second rule.</li></ol>
<p><strong>AND</strong></p>
<ul><li style="list-style-type: none;"><ul><li>Nested bullet.</li></ul></li></ul>
<p><strong>Limitations</strong></p><p>Not &amp; never.</p></div>
<div id="billing">CPT 99999</div></body></html>"""


def test_lcd_coverage_text_keeps_headings_lists_and_references() -> None:
    assert coverage_text(PAGE) == (
        "Intro text.\n"
        "## Covered Indications\n"
        "1. First rule.[5]\n"
        "2. Second rule.\n"
        "AND\n"
        "  - Nested bullet.\n"
        "## Limitations\n"
        "Not & never.\n"
    )
    assert revision_effective_date(PAGE) == "For services performed on or after 04/16/2026"


def test_lcd_page_without_the_coverage_section_is_refused() -> None:
    with pytest.raises(ValueError, match="lblCoverageIndication"):
        coverage_text("<html><p>nothing</p></html>")
