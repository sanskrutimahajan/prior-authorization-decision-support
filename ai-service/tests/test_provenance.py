"""Provenance tables (PLAN.md Phase 3 Task 6): the schema script's plan, the rows the writer builds,
and its Dataverse calls against a mock. No network."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import httpx2
import pytest

from app import provenance_schema as schema
from app.chart import ChartEvidence, ChartField, ChartWarning, DocumentEvidence, SourcedQuote
from app.ingest.pdf import IngestedDocument, PageText
from app.policy_rag.requirements import DataverseError
from app.provenance import ProvenanceDataverse, build_rows
from app.schemas.evidence import EVIDENCE_FIELDS
from app.schemas.extraction import ExtractResult, RunInfo

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
RUN = RunInfo(
    provider="azure", prompt_version="extract_v3", prompt_sha256="a" * 64, model="gpt-4.1-mini",
    deployment="gpt-4.1-mini", attempts=1, prompt_tokens=1000, completion_tokens=200,
    latency_ms=900.0, cost_usd=0.0008,
)  # fmt: skip


def _docs() -> tuple[list[IngestedDocument], list[DocumentEvidence]]:
    page = [PageText(page=1, text="x", method="text_layer")]
    docs = [
        IngestedDocument(doc_id=i, doc_type="note", source_sha256=h * 64, pages=page)
        for i, h in (("pn", "1"), ("pt", "2"))
    ]
    result = ExtractResult(status="ok", evidence=None, issues=[], errors=[], run=RUN)
    per = [
        DocumentEvidence(doc_id=d.doc_id, doc_type="note", result=result, quotes={}) for d in docs
    ]
    return docs, per


def _chart(quote: str = "Completed 6 weeks of PT.") -> ChartEvidence:
    fields = {k: ChartField(value=None, quotes=[]) for k in EVIDENCE_FIELDS}
    fields["physicalTherapyWeeks"] = ChartField(
        value=None,
        quotes=[
            SourcedQuote(doc_id="pn", page=1, line=4, quote=quote),
            SourcedQuote(doc_id="pt", page=2, line=1, quote="Completed 8 weeks.", approximate=True),
        ],
    )
    fields["imagingAvailable"] = ChartField(
        value=True, quotes=[SourcedQuote(doc_id="pt", page=1, line=2, quote="MRI on file.")]
    )
    warnings = [
        ChartWarning(
            code="CONFLICT", field="physicalTherapyWeeks", doc_ids=["pn", "pt"], message="m"
        )
    ]
    return ChartEvidence(fields=fields, warnings=warnings, needs_manual_entry=[])


def test_rows_carry_original_quotes_pages_lines_and_flags() -> None:
    docs, per = _docs()
    run, rows = build_rows("CA001", docs, per, _chart(), NOW)
    rid = run.values["cr36f_runid"]
    assert rid.startswith("CA001-chart-") and run.values["cr36f_status"] == "OK"
    assert run.values["cr36f_prompttokens"] == 2000 and run.values["cr36f_costusd"] == 0.0016
    assert run.values["cr36f_runat"] == "2026-12-30T12:00:00Z"
    by_key = {r.values["cr36f_provenancekey"]: r.values for r in rows}
    fields = ["imagingAvailable:1", "physicalTherapyWeeks:1", "physicalTherapyWeeks:2"]
    assert set(by_key) == {f"{rid}:{f}" for f in fields}
    pt2 = by_key[f"{rid}:physicalTherapyWeeks:2"]
    assert (pt2["cr36f_value"], pt2["cr36f_conflict"], pt2["cr36f_approximate"]) == (
        None,
        True,
        True,
    )
    assert (pt2["cr36f_page"], pt2["cr36f_line"], pt2["cr36f_sourcefilehash"]) == (2, 1, "2" * 64)
    assert by_key[f"{rid}:imagingAvailable:1"]["cr36f_value"] == "True"
    # same documents and prompt: same run id, so a second write is refused, not duplicated
    assert build_rows("CA001", docs, per, _chart(), NOW)[0].values["cr36f_runid"] == rid


def test_a_placeholder_in_a_quote_is_refused() -> None:
    docs, per = _docs()
    with pytest.raises(DataverseError, match="placeholder"):
        build_rows("CA001", docs, per, _chart("<PERSON_1> completed 6 weeks of PT."), NOW)


class FakeDataverse:
    def __init__(self, existing_run: bool = False) -> None:
        self.existing_run = existing_run
        self.created: list[tuple[str, dict[str, Any]]] = []

    def client(self) -> ProvenanceDataverse:
        transport = httpx2.MockTransport(self.handle)
        return ProvenanceDataverse(
            httpx2.Client(base_url="https://org.example/api/data/v9.2/", transport=transport)
        )

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/api/data/v9.2/")
        if request.method == "POST":
            self.created.append((path, json.loads(request.content)))
            entity_id = f"https://org.example/api/data/v9.2/{path}(00000000-0000-0000-0000-00000000000{len(self.created)})"
            return httpx2.Response(204, headers={"OData-EntityId": entity_id})
        table = "cr36f_airun" if "cr36f_airun'" in path else "cr36f_evidenceprovenance"
        if path.endswith("/Attributes"):
            cols = schema.AI_RUN.columns if table == "cr36f_airun" else schema.PROVENANCE.columns
            names = [c["SchemaName"].lower() for c in cols] + [
                table.replace("cr36f_", "cr36f_") + "x"
            ]
            names += ["cr36f_runid", "cr36f_provenancekey"]
            return httpx2.Response(200, json={"value": [{"LogicalName": n} for n in names]})
        if path.endswith("/ManyToOneRelationships"):
            targets = ["cr36f_priorauthorizationcase"] + (
                ["cr36f_airun"] if table != "cr36f_airun" else []
            )
            rels = [
                {"ReferencedEntity": t, "ReferencingEntityNavigationPropertyName": f"nav_{t}"}
                for t in targets
            ]
            return httpx2.Response(200, json={"value": rels})
        if "PicklistAttributeMetadata" in path:
            options = [
                {"Value": v, "Label": {"UserLocalizedLabel": {"Label": label}}}
                for v, label in ((1, "OK"), (2, "Needs manual entry"), (3, "Failed"))
            ]
            return httpx2.Response(200, json={"OptionSet": {"Options": options}})
        if path.startswith("EntityDefinitions"):
            return httpx2.Response(200, json={"EntitySetName": table + "s"})
        if path == "cr36f_priorauthorizationcases":
            return httpx2.Response(200, json={"value": [{"cr36f_priorauthorizationcaseid": "c1"}]})
        if path == "cr36f_airuns":
            return httpx2.Response(
                200, json={"value": [{"cr36f_runid": "x"}] if self.existing_run else []}
            )
        return httpx2.Response(404, json={"error": {"message": path}})


def test_writer_creates_the_run_then_rows_bound_to_case_and_run() -> None:
    fake = FakeDataverse()
    dv = fake.client()
    dv.check_schema()
    assert dv.case_id("CA001") == "c1"
    docs, per = _docs()
    run, rows = build_rows("CA001", docs, per, _chart(), NOW)
    assert dv.write("c1", run, rows) == 3
    (run_set, run_body), *prov = fake.created
    assert run_set == "cr36f_airuns" and run_body["cr36f_status"] == 1
    assert (
        run_body["nav_cr36f_priorauthorizationcase@odata.bind"]
        == "/cr36f_priorauthorizationcases(c1)"
    )
    assert all(s == "cr36f_evidenceprovenances" for s, _ in prov)
    assert prov[0][1]["nav_cr36f_airun@odata.bind"].startswith("/cr36f_airuns(00000000-")
    assert "cr36f_value" not in prov[1][1]  # null values are left out


def test_writer_refuses_a_run_already_recorded_and_bad_case_numbers() -> None:
    dv = FakeDataverse(existing_run=True).client()
    dv.check_schema()
    docs, per = _docs()
    run, rows = build_rows("CA001", docs, per, _chart(), NOW)
    with pytest.raises(DataverseError, match="already recorded"):
        dv.write("c1", run, rows)
    with pytest.raises(DataverseError, match="not a case number"):
        dv.case_id("CA001' or 1 eq 1")


# --- schema script --------------------------------------------------------------------------


class FakeMetadata:
    def __init__(self, prefix: str = "cr36f", existing: bool = False) -> None:
        self.prefix = prefix
        self.existing = existing

    def api(self) -> schema.Api:
        transport = httpx2.MockTransport(self.handle)
        client = httpx2.Client(base_url="https://org.example/api/data/v9.2/", transport=transport)
        return schema.Api(client, "PriorAuth")

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/api/data/v9.2/")
        if path == "solutions":
            sol = {
                "uniquename": "PriorAuth",
                "friendlyname": "Prior Auth",
                "publisherid": {"customizationprefix": self.prefix},
            }
            return httpx2.Response(200, json={"value": [sol]})
        if not self.existing:
            return httpx2.Response(404, json={})
        if path.endswith("/Attributes"):
            return httpx2.Response(200, json={"value": [{"LogicalName": "cr36f_endpoint"}]})
        if path.endswith("/Keys"):
            return httpx2.Response(200, json={"value": []})
        return httpx2.Response(200, json={"LogicalName": "x", "SchemaName": "x"})


def test_schema_plan_creates_everything_once_and_in_the_right_order() -> None:
    steps = schema.plan(FakeMetadata().api())
    assert not any(s.done for s in steps)
    whats = [s.what for s in steps]
    assert whats[0] == "table cr36f_airun" and whats.index("table cr36f_evidenceprovenance") > 0
    assert sum(w.startswith("lookup") for w in whats) == 4
    assert whats.index("lookup cr36f_evidenceprovenance.cr36f_airun -> cr36f_airun") > whats.index(
        "table cr36f_airun"
    )
    table = steps[0].body
    assert table["Attributes"][0]["IsPrimaryName"] and table["OwnershipType"] == "UserOwned"
    rel = next(
        s.body for s in steps if s.what.startswith("lookup cr36f_evidenceprovenance.cr36f_case")
    )
    assert rel["CascadeConfiguration"]["Delete"] == "RemoveLink"


def test_schema_plan_skips_what_exists_and_refuses_another_prefix() -> None:
    steps = schema.plan(FakeMetadata(existing=True).api())
    done = {s.what for s in steps if s.done}
    assert "table cr36f_airun" in done and "column cr36f_airun.cr36f_endpoint" in done
    assert "column cr36f_airun.cr36f_model" not in done
    with pytest.raises(schema.SchemaError, match="prefix"):
        schema.plan(FakeMetadata(prefix="new").api())
