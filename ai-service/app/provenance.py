"""Record a chart run and where each evidence value came from (PLAN.md Phase 3 Task 6).

A case's PDFs are ingested, extracted per document (redacted for the model) and merged
(`app/chart.py`). This writes one AI Run row and one Evidence Provenance row per supporting quote
(field, value, original quote, document, source file SHA-256, page, line, approximate, conflict)
to the tables created by `app/provenance_schema.py`. Confirmed By and Confirmed At are left empty:
a reviewer fills them when the app is connected to the service (Phase 5).

Quotes are the original document text, mapped back from the redacted text by position; a row
whose quote still looks like a placeholder is refused. In production these tables hold PHI
(names and identifiers can sit inside quotes); here all data is synthetic.

Signs in app-only as the service's application user (as `app/policy_rag/requirements.py`), whose
role may only create and read these rows: they are never updated or deleted. The run id is derived
from the documents and the prompt, so writing the same run twice is refused rather than
duplicated. Default: a dry run that prints the rows and writes nothing.

    uv run python -m app.provenance --case CA001 --doc progress_note=a.pdf --doc referral=b.pdf
    uv run python -m app.provenance --case CA001 --doc ... --write
"""

from __future__ import annotations

import argparse
import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx2

from app.chart import ChartEvidence, DocumentEvidence, extract_document, reconcile
from app.config import Settings, get_settings
from app.ingest.pdf import IngestedDocument, ingest_pdf_cached
from app.llm import ChatModel
from app.policy_rag.requirements import API_PATH, DataverseError, _message, _token

RUN_TABLE = "cr36f_airun"
PROVENANCE_TABLE = "cr36f_evidenceprovenance"
CASE_TABLE = "cr36f_priorauthorizationcase"
CASE_SET = "cr36f_priorauthorizationcases"
CASE_ID = "cr36f_priorauthorizationcaseid"
CASE_NUMBER = "cr36f_casenumber"
ENDPOINT = "chart"
RUN_COLUMNS = (
    "cr36f_runid", "cr36f_endpoint", "cr36f_promptversion", "cr36f_model", "cr36f_prompttokens",
    "cr36f_completiontokens", "cr36f_costusd", "cr36f_latencyms", "cr36f_runat", "cr36f_status",
)  # fmt: skip
PROVENANCE_COLUMNS = (
    "cr36f_provenancekey", "cr36f_field", "cr36f_value", "cr36f_quote", "cr36f_documentid",
    "cr36f_sourcefilehash", "cr36f_page", "cr36f_line", "cr36f_approximate", "cr36f_conflict",
)  # fmt: skip
STATUS_LABELS = {"ok": "OK", "needs_manual_entry": "Needs manual entry"}
PLACEHOLDER = re.compile(r"<[A-Z_]+_\d+>")


@dataclass(frozen=True)
class RunRow:
    values: dict[str, Any]  # columns, status as its label


@dataclass(frozen=True)
class ProvenanceRow:
    values: dict[str, Any]


def run_id(case_number: str, documents: Sequence[IngestedDocument], prompt_sha256: str) -> str:
    digest = hashlib.sha256(
        "|".join([prompt_sha256, *sorted(d.source_sha256 for d in documents)]).encode()
    ).hexdigest()[:16]
    return f"{case_number}-{ENDPOINT}-{digest}"


def build_rows(
    case_number: str,
    documents: Sequence[IngestedDocument],
    per_doc: Sequence[DocumentEvidence],
    chart: ChartEvidence,
    now: datetime,
) -> tuple[RunRow, list[ProvenanceRow]]:
    runs = [d.result.run for d in per_doc]
    rid = run_id(case_number, documents, runs[0].prompt_sha256)
    costs = [r.cost_usd for r in runs]
    run = RunRow(
        {
            "cr36f_runid": rid,
            "cr36f_endpoint": ENDPOINT,
            "cr36f_promptversion": runs[0].prompt_version,
            "cr36f_model": runs[-1].model,
            "cr36f_prompttokens": sum(r.prompt_tokens for r in runs),
            "cr36f_completiontokens": sum(r.completion_tokens for r in runs),
            "cr36f_costusd": round(sum(c for c in costs if c is not None), 6)
            if all(c is not None for c in costs)
            else None,
            "cr36f_latencyms": round(sum(r.latency_ms for r in runs), 1),
            "cr36f_runat": now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "cr36f_status": "Needs manual entry" if chart.needs_manual_entry else "OK",
        }
    )
    hashes = {d.doc_id: d.source_sha256 for d in documents}
    conflicts = {w.field for w in chart.warnings if w.code == "CONFLICT"}
    rows: list[ProvenanceRow] = []
    for name, f in chart.fields.items():
        for n, q in enumerate(f.quotes, start=1):
            if PLACEHOLDER.search(q.quote):
                raise DataverseError(f"refused: the {name} quote contains a placeholder")
            rows.append(
                ProvenanceRow(
                    {
                        "cr36f_provenancekey": f"{rid}:{name}:{n}",
                        "cr36f_field": name,
                        "cr36f_value": None if f.value is None else str(f.value),
                        "cr36f_quote": q.quote,
                        "cr36f_documentid": q.doc_id,
                        "cr36f_sourcefilehash": hashes[q.doc_id],
                        "cr36f_page": q.page,
                        "cr36f_line": q.line,
                        "cr36f_approximate": q.approximate,
                        "cr36f_conflict": name in conflicts,
                    }
                )
            )
    return run, rows


class ProvenanceDataverse:
    """The Web API calls the writer needs: read metadata and cases, create rows."""

    def __init__(self, client: httpx2.Client) -> None:
        self._http = client
        self.sets: dict[str, str] = {}  # table -> entity set name
        self.nav: dict[tuple[str, str], str] = {}  # (table, target) -> lookup navigation property
        self.status: dict[str, int] = {}  # status label -> choice value

    @classmethod
    def connect(cls, settings: Settings) -> ProvenanceDataverse:
        if not settings.dataverse_configured:
            raise DataverseError("Dataverse is not configured (DATAVERSE_* in ai-service/.env)")
        assert settings.dataverse_url is not None
        headers = {
            "Authorization": f"Bearer {_token(settings)}",
            "Accept": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
        }
        base = settings.dataverse_url.rstrip("/") + API_PATH
        return cls(httpx2.Client(base_url=base, headers=headers, timeout=30))

    def close(self) -> None:
        self._http.close()

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        r = self._http.get(path, params=params)
        if r.status_code != 200:
            raise DataverseError(f"GET {path} answered {r.status_code}: {_message(r)}")
        body: dict[str, Any] = r.json()
        return body

    def check_schema(self) -> None:
        """Fail unless both tables exist with their columns; read set names, lookups, choices."""
        problems: list[str] = []
        for table, columns in ((RUN_TABLE, RUN_COLUMNS), (PROVENANCE_TABLE, PROVENANCE_COLUMNS)):
            entity = f"EntityDefinitions(LogicalName='{table}')"
            r = self._http.get(entity, params={"$select": "EntitySetName"})
            if r.status_code == 404:
                problems.append(f"table {table} is missing")
                continue
            if r.status_code != 200:
                raise DataverseError(f"GET {entity} answered {r.status_code}: {_message(r)}")
            self.sets[table] = r.json()["EntitySetName"]
            found = {
                a["LogicalName"]
                for a in self._get(f"{entity}/Attributes", {"$select": "LogicalName"})["value"]
            }
            problems += [f"{table}.{c} is missing" for c in columns if c not in found]
            for rel in self._get(
                f"{entity}/ManyToOneRelationships",
                {"$select": "ReferencedEntity,ReferencingEntityNavigationPropertyName"},
            )["value"]:
                self.nav[(table, rel["ReferencedEntity"])] = rel[
                    "ReferencingEntityNavigationPropertyName"
                ]
        if problems:
            raise DataverseError("the provenance tables are not ready: " + "; ".join(problems))
        needed = [
            (RUN_TABLE, CASE_TABLE),
            (PROVENANCE_TABLE, CASE_TABLE),
            (PROVENANCE_TABLE, RUN_TABLE),
        ]
        missing = [f"{t} -> {target}" for t, target in needed if (t, target) not in self.nav]
        if missing:
            raise DataverseError("lookups are missing: " + ", ".join(missing))
        meta = self._get(
            f"EntityDefinitions(LogicalName='{RUN_TABLE}')/Attributes(LogicalName='cr36f_status')"
            "/Microsoft.Dynamics.CRM.PicklistAttributeMetadata",
            {"$select": "LogicalName", "$expand": "OptionSet"},
        )
        self.status = {
            o["Label"]["UserLocalizedLabel"]["Label"].strip(): o["Value"]
            for o in meta["OptionSet"]["Options"]
        }
        absent = set(STATUS_LABELS.values()) - set(self.status)
        if absent:
            raise DataverseError(f"cr36f_status has no choice labelled {sorted(absent)}")

    def case_id(self, case_number: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9-]+", case_number):
            raise DataverseError(f"not a case number: {case_number!r}")
        rows = self._get(
            CASE_SET, {"$select": CASE_ID, "$filter": f"{CASE_NUMBER} eq '{case_number}'"}
        )["value"]
        if len(rows) != 1:
            raise DataverseError(f"{len(rows)} cases have number {case_number}")
        return str(rows[0][CASE_ID])

    def run_exists(self, rid: str) -> bool:
        rows = self._get(
            self.sets[RUN_TABLE], {"$select": "cr36f_runid", "$filter": f"cr36f_runid eq '{rid}'"}
        )["value"]
        return bool(rows)

    def _create(self, table: str, body: dict[str, Any]) -> str:
        r = self._http.post(self.sets[table], json=body)
        if r.status_code != 204:
            raise DataverseError(f"create in {table} answered {r.status_code}: {_message(r)}")
        entity_id = r.headers.get("OData-EntityId", "")
        found = re.search(r"\(([0-9a-fA-F-]{36})\)$", entity_id)
        if not found:
            raise DataverseError(f"create in {table} returned no id")
        return found.group(1)

    def write(self, case: str, run: RunRow, rows: Sequence[ProvenanceRow]) -> int:
        """Create the run and its provenance rows; refuses a run id that already exists."""
        rid = run.values["cr36f_runid"]
        if self.run_exists(rid):
            raise DataverseError(f"run {rid} is already recorded; rows are never rewritten")
        case_ref = f"/{CASE_SET}({case})"
        body = {k: v for k, v in run.values.items() if v is not None}
        body["cr36f_status"] = self.status[run.values["cr36f_status"]]
        body[f"{self.nav[(RUN_TABLE, CASE_TABLE)]}@odata.bind"] = case_ref
        run_ref = f"/{self.sets[RUN_TABLE]}({self._create(RUN_TABLE, body)})"
        for row in rows:
            body = {k: v for k, v in row.values.items() if v is not None}
            body[f"{self.nav[(PROVENANCE_TABLE, CASE_TABLE)]}@odata.bind"] = case_ref
            body[f"{self.nav[(PROVENANCE_TABLE, RUN_TABLE)]}@odata.bind"] = run_ref
            self._create(PROVENANCE_TABLE, body)
        return len(rows)


def process(
    case_number: str,
    docs: Sequence[tuple[str, Path]],
    model: ChatModel,
    settings: Settings,
    ocr: Any,
    now: datetime,
) -> tuple[RunRow, list[ProvenanceRow], ChartEvidence]:
    documents = [
        ingest_pdf_cached(path.stem, doc_type, path.read_bytes(), settings, ocr)
        for doc_type, path in docs
    ]
    per_doc = [extract_document(d, model, settings) for d in documents]
    chart = reconcile(per_doc)
    run, rows = build_rows(case_number, documents, per_doc, chart, now)
    return run, rows, chart


def render(run: RunRow, rows: Sequence[ProvenanceRow]) -> list[str]:
    v = run.values
    lines = [
        f"AI Run {v['cr36f_runid']}: {v['cr36f_status']}, {v['cr36f_promptversion']} x "
        f"{v['cr36f_model']}, tokens {v['cr36f_prompttokens']}+{v['cr36f_completiontokens']}, "
        f"cost {v['cr36f_costusd']}",
        f"{len(rows)} Evidence Provenance rows:",
    ]
    for r in rows:
        p = r.values
        flags = [n for n in ("approximate", "conflict") if p[f"cr36f_{n}"]]
        where = f"{p['cr36f_documentid']} p.{p['cr36f_page']} line {p['cr36f_line']}"
        where += "".join(f", {f}" for f in flags)
        quote = p["cr36f_quote"][:70]
        lines.append(f'  {p["cr36f_field"]} = {p["cr36f_value"]}  [{where}]  "{quote}"')
    return lines


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Record a chart run and its evidence provenance.")
    parser.add_argument("--case", required=True, help="Case Number in the app")
    parser.add_argument("--doc", action="append", required=True, help="TYPE=PATH of a PDF")
    parser.add_argument("--write", action="store_true", help="create the rows (default: dry run)")
    parser.add_argument("--max-calls", type=int, default=0, help="new model calls allowed")
    args = parser.parse_args(argv)
    docs = [(d.split("=", 1)[0], Path(d.split("=", 1)[1])) for d in args.doc]
    settings = get_settings()
    # model replies go through the eval cache with a call cap, so a repeat run costs nothing
    from app.ingest import make_ocr
    from app.llm import make_model
    from evals.run_eval import CACHE, GuardedCachedModel, model_identity

    inner = make_model(settings)
    from app.extraction.prompts import load_prompt
    from app.extraction.service import RETRY_PROMPT_VERSION

    prompt = load_prompt(settings.prompts_dir, settings.extract_prompt_version)
    retry = load_prompt(settings.prompts_dir, RETRY_PROMPT_VERSION)
    model = GuardedCachedModel(
        inner,
        {
            **model_identity(settings, inner),
            "prompt_version": prompt.version,
            "prompt_sha256": prompt.sha256,
            "retry_sha256": retry.sha256,
        },
        CACHE,
        args.max_calls,
        500_000,
    )
    run, rows, _ = process(args.case, docs, model, settings, make_ocr(settings), datetime.now(UTC))
    print("\n".join(render(run, rows)))
    print(f"new model calls: {model.calls}, cached replies: {sum(hit for _, hit in model.replies)}")
    dataverse = ProvenanceDataverse.connect(settings)
    try:
        dataverse.check_schema()
        case = dataverse.case_id(args.case)
        if dataverse.run_exists(run.values["cr36f_runid"]):
            print("this run is already recorded; nothing to write")
            return
        if not args.write:
            print(f"dry run: tables ready, case {args.case} found; nothing written (add --write)")
            return
        print(f"wrote 1 AI Run and {dataverse.write(case, run, rows)} Evidence Provenance rows")
    finally:
        dataverse.close()


if __name__ == "__main__":
    main()
