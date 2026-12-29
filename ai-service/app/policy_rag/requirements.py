"""Write extracted criteria to the Dataverse Requirements table as Draft rules.

PLAN.md Phase 2, Task 5. Input is a saved criteria run (`evals/run_criteria.py` output); no model
is called. Each criterion becomes one row of `cr36f_priorauthorizationrequirement`:
- Always `Active = false` and `Status = Draft`. A person activates a rule in the app; the app
  matches only Active rules, so a Draft changes nothing the app shows. The code refuses any
  payload that sets Active to true or Status to anything but Draft.
- `Criterion Key` (`<doc_id>.<criterion name>`, an alternate key) makes re-runs idempotent:
  a row is created with POST only when its key is missing (the alternate key makes Dataverse
  reject a second row with the same key, so it never overwrites), updated only while it is still an
  inactive Draft and only with its etag (`If-Match`), and left alone once a person has activated
  it or changed its Status ("person-owned"). Rows of the same policies that the run no longer
  produces are reported as stale, never deleted (the role has no Delete privilege anyway).
- Before planning, the table's metadata is checked: every column exists with the expected type
  and length, Effective Date is date-only, the alternate key is active, and the Rule Type and
  Status choices have the labels used here.

Default is a dry run: read-only, prints every row and the action it would take. `--write` is
needed to write.

    uv run python -m app.policy_rag.requirements evals/results/criteria/<run>.json
    uv run python -m app.policy_rag.requirements evals/results/criteria/<run>.json --write

Web API: https://learn.microsoft.com/power-apps/developer/data-platform/webapi/overview
Create and update: .../webapi/create-entity-web-api, .../webapi/update-delete-entities-using-web-api
Sign-in (app-only, client credentials, msal): .../authenticate-oauth
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

import httpx2
import msal  # type: ignore[import-untyped]  # msal ships no type hints

from app.config import Settings, get_settings
from app.policy_rag.corpus import POLICIES, load_json

API_PATH = "/api/data/v9.2/"
TABLE = "cr36f_priorauthorizationrequirement"
ENTITY_SET = "cr36f_priorauthorizationrequirements"
ID_COLUMN = "cr36f_priorauthorizationrequirementid"
KEY_COLUMN = "cr36f_criterionkey"
ACTIVE_COLUMN = "cr36f_active"
STATUS_COLUMN = "cr36f_status"
RULE_TYPE_COLUMN = "cr36f_ruletype"
DRAFT = "Draft"
STATUS_LABELS = ("Draft", "Active", "Retired")

# The app's readiness formula matches rules by these exact Requirement Names
# (power-apps/canvas/scrCaseDetails.pa.yaml). Knee MRI names are new: no app formula reads them.
REQUIREMENT_NAMES: dict[str, str] = {
    "imagingAvailable": "Imaging Available",
    "physicalTherapyWeeks": "Physical Therapy",
    "symptomsDurationMonths": "Symptoms Duration",
    "medicationTrial": "Medication Trial",
    "functionalLimitation": "Functional Limitation",
    "specialistEvaluation": "Specialist Evaluation",
    "conservativeTreatmentFailed": "Conservative Treatment Failed",
    "kneeXrayCompleted": "Knee X-ray Completed",
    "kneePainDuration": "Knee Pain Duration",
    "internalDerangementExamFinding": "Internal Derangement Exam Finding",
    "mechanicalSymptoms": "Mechanical Symptoms",
}
# Treatment and Diagnosis as the app's case records spell them
SCENARIOS: dict[str, tuple[str, str]] = {
    "lumbar_esi": ("Lumbar Epidural Steroid Injection", "Lumbar Radiculopathy"),
    "knee_mri": ("Knee MRI", "Knee Pain"),
}
# Rule Type labels already used by the table's rows
RULE_TYPES: dict[str, str] = {"boolean": "Mandatory", "min_number": "Minimum Duration"}

# column -> (metadata type, max length or None); checked against the live table
COLUMNS: dict[str, tuple[str, int | None]] = {
    "cr36f_requirementname": ("String", 850),
    "cr36f_payer": ("String", 100),
    "cr36f_treatment": ("String", 100),
    "cr36f_diagnosis": ("String", 100),
    "cr36f_requirementdescription": ("Memo", 100),
    RULE_TYPE_COLUMN: ("Picklist", None),
    "cr36f_isrequired": ("Boolean", None),
    "cr36f_minimumduration": ("Integer", None),
    ACTIVE_COLUMN: ("Boolean", None),
    KEY_COLUMN: ("String", 100),
    "cr36f_policyversion": ("String", 20),
    "cr36f_effectivedate": ("DateTime", None),
    "cr36f_sourcecitation": ("String", 4000),  # single line of text, text area format
    STATUS_COLUMN: ("Picklist", None),
    "cr36f_durationunit": ("String", 20),
    "cr36f_qualifier": ("String", 100),
    "cr36f_anyofgroup": ("String", 20),
    "cr36f_sourcerun": ("String", 100),
}
# the columns this writer owns and compares; Active is set on create only
MANAGED = [c for c in COLUMNS if c != ACTIVE_COLUMN]

_KEY_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")  # no / < > * % & : \ ? + # (alternate key rule)

Action = Literal["create", "update", "unchanged", "person-owned"]


class DataverseError(RuntimeError):
    """Dataverse is not configured, refused a request, or its table is not as expected."""


@dataclass(frozen=True)
class DraftRow:
    """One criterion as a Requirements row, with labels instead of choice values."""

    criterion_key: str
    values: dict[str, Any]  # column -> value; RULE_TYPE_COLUMN and STATUS_COLUMN hold labels

    def payload(self, options: Mapping[str, Mapping[str, int]]) -> dict[str, Any]:
        body = dict(self.values)
        body[RULE_TYPE_COLUMN] = options[RULE_TYPE_COLUMN][body[RULE_TYPE_COLUMN]]
        body[STATUS_COLUMN] = options[STATUS_COLUMN][body[STATUS_COLUMN]]
        return body


@dataclass(frozen=True)
class Planned:
    action: Action
    row: DraftRow
    row_id: str | None = None
    etag: str | None = None
    changed: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    rows: list[Planned]
    stale: list[str]  # criterion keys in Dataverse for these policies that the run no longer has

    def counts(self) -> dict[str, int]:
        out = {a: 0 for a in ("create", "update", "unchanged", "person-owned")}
        for p in self.rows:
            out[p.action] += 1
        return out


# --- rows from a saved criteria run -------------------------------------------------------------


def _manifest(root: Path) -> dict[str, dict[str, Any]]:
    return {d["doc_id"]: d for d in load_json(root / "manifest.json")["documents"]}


def _fit(column: str, value: str) -> str:
    limit = COLUMNS[column][1]
    if limit is not None and len(value) > limit:
        raise DataverseError(f"{column} is longer than {limit} characters: {value[:60]}...")
    return value


def rows_from_run(run_path: Path, root: Path = POLICIES) -> list[DraftRow]:
    """One DraftRow per criterion of every synthetic policy in the run file."""
    run = json.loads(run_path.read_text(encoding="utf-8"))
    manifest = _manifest(root)
    source_run = f"{run_path.stem} @ {run['git']['sha'][:7]}"
    rows: list[DraftRow] = []
    for doc_id, result in run["policies"].items():
        doc = manifest[doc_id]
        if doc.get("source") != "synthetic" or not doc.get("payer"):
            raise DataverseError(f"{doc_id}: only synthetic payer policies are written")
        treatment, diagnosis = SCENARIOS[doc["scenario"]]
        for c in result["criteria"]:
            key = f"{doc_id}.{c['name']}"
            if not _KEY_PATTERN.match(key):
                raise DataverseError(f"criterion key has a character Dataverse keys reject: {key}")
            threshold = c["threshold"]
            minimum: int | None = None
            if c["type"] == "min_number":
                if threshold is None or threshold != int(threshold):
                    raise DataverseError(f"{key}: Minimum Duration must be a whole number")
                minimum = int(threshold)
            cite = c["citation"]
            version = c["policy_version"] or doc.get("version") or ""
            values: dict[str, Any] = {
                "cr36f_requirementname": REQUIREMENT_NAMES[c["name"]],
                "cr36f_payer": _fit("cr36f_payer", doc["payer"]),
                "cr36f_treatment": treatment,
                "cr36f_diagnosis": diagnosis,
                "cr36f_requirementdescription": _fit(
                    "cr36f_requirementdescription",
                    f"AI draft from {doc_id} v{version}. Check the Source Citation.",
                ),
                RULE_TYPE_COLUMN: RULE_TYPES[c["type"]],
                "cr36f_isrequired": c["any_of_group"] is None,  # one of an OR group is enough
                "cr36f_minimumduration": minimum,
                KEY_COLUMN: _fit(KEY_COLUMN, key),
                "cr36f_policyversion": _fit("cr36f_policyversion", version),
                "cr36f_effectivedate": date.fromisoformat(c["effective_date"]).isoformat(),
                "cr36f_sourcecitation": _fit(
                    "cr36f_sourcecitation",
                    f'{cite["doc_id"]} | {cite["section"]} | {cite["chunk_id"]}\n"{cite["quote"]}"',
                ),
                STATUS_COLUMN: DRAFT,
                "cr36f_durationunit": c["unit"] if c["type"] == "min_number" else None,
                "cr36f_qualifier": _fit("cr36f_qualifier", c["qualifier"])
                if c["qualifier"]
                else None,
                "cr36f_anyofgroup": _fit("cr36f_anyofgroup", c["any_of_group"])
                if c["any_of_group"]
                else None,
                "cr36f_sourcerun": _fit("cr36f_sourcerun", source_run),
            }
            rows.append(DraftRow(key, values))
    keys = [r.criterion_key for r in rows]
    if len(keys) != len(set(keys)):
        raise DataverseError("two criteria of one policy have the same name")
    return rows


# --- Dataverse client ---------------------------------------------------------------------------


def _token(settings: Settings) -> str:
    assert settings.dataverse_client_secret is not None
    app = msal.ConfidentialClientApplication(
        settings.dataverse_client_id,
        authority=f"https://login.microsoftonline.com/{settings.dataverse_tenant_id}",
        client_credential=settings.dataverse_client_secret.get_secret_value(),
    )
    try:
        result = app.acquire_token_for_client(scopes=[f"{settings.dataverse_url}/.default"])
    finally:
        app.http_client.close()  # msal's own HTTP session
    if "access_token" not in result:
        raise DataverseError(f"sign-in failed: {result.get('error')}")
    return str(result["access_token"])


class Dataverse:
    """The few Web API calls this writer needs."""

    def __init__(self, client: httpx2.Client) -> None:
        self._http = client
        self.draft_value: int | None = None  # set by check_schema; writes refuse without it

    @classmethod
    def connect(cls, settings: Settings) -> Dataverse:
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

    def _attribute(self, column: str, kind: str, select: str, **extra: str) -> dict[str, Any]:
        path = (
            f"EntityDefinitions(LogicalName='{TABLE}')/Attributes(LogicalName='{column}')"
            f"/Microsoft.Dynamics.CRM.{kind}AttributeMetadata"
        )
        return self._get(path, {"$select": select, **extra})

    def check_schema(self) -> dict[str, dict[str, int]]:
        """Fail unless the table is as expected; return choice label -> value per choice column."""
        found = {
            a["LogicalName"]: a["AttributeType"]
            for a in self._get(
                f"EntityDefinitions(LogicalName='{TABLE}')/Attributes",
                {"$select": "LogicalName,AttributeType"},
            )["value"]
        }
        problems: list[str] = []
        options: dict[str, dict[str, int]] = {}
        for column, (kind, limit) in COLUMNS.items():
            if column not in found:
                problems.append(f"{column} is missing")
                continue
            if found[column] != kind:
                problems.append(f"{column} is {found[column]}, expected {kind}")
                continue
            if limit is not None:
                length = self._attribute(column, kind, "MaxLength")["MaxLength"]
                if length < limit:
                    problems.append(f"{column} holds {length} characters, expected {limit}")
            if kind == "Picklist":
                meta = self._attribute(column, kind, "LogicalName", **{"$expand": "OptionSet"})
                options[column] = {
                    o["Label"]["UserLocalizedLabel"]["Label"].strip(): o["Value"]
                    for o in meta["OptionSet"]["Options"]
                }
        # date only, stored without time-zone conversion (behavior DateOnly or TimeZoneIndependent)
        date_meta = self._attribute("cr36f_effectivedate", "DateTime", "Format,DateTimeBehavior")
        behavior = date_meta["DateTimeBehavior"]["Value"]
        if date_meta["Format"] != "DateOnly" or behavior not in ("DateOnly", "TimeZoneIndependent"):
            problems.append("cr36f_effectivedate is not a date-only column")
        needed = {RULE_TYPE_COLUMN: set(RULE_TYPES.values()), STATUS_COLUMN: set(STATUS_LABELS)}
        for column, labels in needed.items():
            missing = labels - set(options.get(column, {}))
            if column in options and missing:
                problems.append(f"{column} has no choice labelled {sorted(missing)}")
        keys = self._get(
            f"EntityDefinitions(LogicalName='{TABLE}')/Keys",
            {"$select": "KeyAttributes,EntityKeyIndexStatus"},
        )["value"]
        if not any(
            k["KeyAttributes"] == [KEY_COLUMN] and k["EntityKeyIndexStatus"] == "Active"
            for k in keys
        ):
            problems.append(f"no active alternate key on {KEY_COLUMN}")
        if problems:
            raise DataverseError("the Requirements table is not ready: " + "; ".join(problems))
        self.draft_value = options[STATUS_COLUMN][DRAFT]
        return options

    def keyed_rows(self) -> list[dict[str, Any]]:
        """Every row that has a Criterion Key (rows written by this tool), all pages."""
        select = ",".join([ID_COLUMN, *COLUMNS])
        page = self._get(ENTITY_SET, {"$select": select, "$filter": f"{KEY_COLUMN} ne null"})
        rows: list[dict[str, Any]] = list(page["value"])
        while "@odata.nextLink" in page:
            page = self._get(page["@odata.nextLink"])
            rows.extend(page["value"])
        return rows

    def _guard(self, body: Mapping[str, Any], *, creating: bool) -> None:
        """Refuse anything but an inactive Draft: activating a rule is a person's decision."""
        if creating and body.get(ACTIVE_COLUMN) is not False:
            raise DataverseError("refused: a new row must have Active = false")
        if not creating and ACTIVE_COLUMN in body:
            raise DataverseError("refused: this tool never changes Active (a person does)")
        if self.draft_value is None or body.get(STATUS_COLUMN) != self.draft_value:
            raise DataverseError("refused: this tool only writes Status = Draft")

    def create(self, key: str, body: dict[str, Any]) -> None:
        self._guard(body, creating=True)
        if body.get(KEY_COLUMN) != key:
            raise DataverseError(f"refused: the row's Criterion Key is not {key}")
        r = self._http.post(ENTITY_SET, json=body)
        if r.status_code != 204:
            raise DataverseError(f"create {key} answered {r.status_code}: {_message(r)}")

    def update(self, row_id: str, etag: str, body: dict[str, Any]) -> None:
        self._guard(body, creating=False)
        r = self._http.patch(f"{ENTITY_SET}({row_id})", json=body, headers={"If-Match": etag})
        if r.status_code != 204:
            raise DataverseError(f"update {row_id} answered {r.status_code}: {_message(r)}")


def _message(response: httpx2.Response) -> str:
    try:
        return str(response.json()["error"]["message"])[:300]
    except (ValueError, KeyError, TypeError):
        return response.text[:300]


# --- plan and apply -----------------------------------------------------------------------------


def _same(column: str, current: Any, wanted: Any) -> bool:
    if column == "cr36f_effectivedate" and isinstance(current, str):
        current = current[:10]
    if isinstance(current, str) and current == "":
        current = None
    return bool(current == wanted)


def plan(
    rows: list[DraftRow], existing: list[dict[str, Any]], options: Mapping[str, Mapping[str, int]]
) -> Plan:
    by_key = {e[KEY_COLUMN]: e for e in existing}
    draft = options[STATUS_COLUMN][DRAFT]
    planned: list[Planned] = []
    for row in rows:
        current = by_key.get(row.criterion_key)
        if current is None:
            planned.append(Planned("create", row))
            continue
        row_id, etag = current[ID_COLUMN], current["@odata.etag"]
        if current.get(ACTIVE_COLUMN) is True or current.get(STATUS_COLUMN) != draft:
            planned.append(Planned("person-owned", row, row_id, etag))
            continue
        wanted = row.payload(options)
        changed = tuple(c for c in MANAGED if not _same(c, current.get(c), wanted[c]))
        planned.append(Planned("update" if changed else "unchanged", row, row_id, etag, changed))
    doc_ids = {r.criterion_key.rsplit(".", 1)[0] for r in rows}
    wanted_keys = {r.criterion_key for r in rows}
    stale = sorted(k for k in by_key if k.rsplit(".", 1)[0] in doc_ids and k not in wanted_keys)
    return Plan(planned, stale)


def apply(the_plan: Plan, dataverse: Dataverse, options: Mapping[str, Mapping[str, int]]) -> None:
    for p in the_plan.rows:
        body = p.row.payload(options)
        if p.action == "create":
            dataverse.create(p.row.criterion_key, {**body, ACTIVE_COLUMN: False})
        elif p.action == "update":
            assert p.row_id is not None and p.etag is not None
            changed = {c: body[c] for c in p.changed}
            dataverse.update(p.row_id, p.etag, {**changed, STATUS_COLUMN: body[STATUS_COLUMN]})


def render(the_plan: Plan) -> Iterator[str]:
    yield f"{'action':<13} {'criterion key':<49} name / min / unit / group"
    for p in the_plan.rows:
        v = p.row.values
        detail = " / ".join(
            str(x) if x is not None else "-"
            for x in (
                v["cr36f_requirementname"],
                v["cr36f_minimumduration"],
                v["cr36f_durationunit"],
                v["cr36f_anyofgroup"],
            )
        )
        changed = f"  (changed: {', '.join(p.changed)})" if p.changed else ""
        yield f"{p.action:<13} {p.row.criterion_key:<49} {detail}{changed}"
    for key in the_plan.stale:
        yield f"{'stale':<13} {key:<49} in Dataverse, not in this run; left as it is"
    yield "counts: " + ", ".join(f"{k} {n}" for k, n in the_plan.counts().items())


def main(
    argv: list[str] | None = None,
    connect: Callable[[Settings], Dataverse] = Dataverse.connect,
) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    parser.add_argument("run", type=Path, help="a saved criteria run (evals/results/criteria/)")
    parser.add_argument("--write", action="store_true", help="write; default is a dry run")
    args = parser.parse_args(argv)

    rows = rows_from_run(args.run)
    dataverse = connect(get_settings())
    try:
        options = dataverse.check_schema()
        the_plan = plan(rows, dataverse.keyed_rows(), options)
        print(("WRITE" if args.write else "DRY RUN (nothing is written)") + f": {len(rows)} rows")
        for line in render(the_plan):
            print(line, flush=True)
        if args.write:
            apply(the_plan, dataverse, options)
            print("written")
    finally:
        dataverse.close()


if __name__ == "__main__":
    main()
