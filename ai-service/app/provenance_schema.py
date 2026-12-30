"""Create the two provenance tables in Dataverse (PLAN.md Phase 3 Task 6) inside the app's solution.

Tables: AI Run (`cr36f_airun`, one row per chart run) and Evidence Provenance
(`cr36f_evidenceprovenance`, one row per supporting quote), with their columns, alternate keys
and lookups to Prior Authorization Cases, AI Run and User. Run once by the owner, signed in with
their own account through the Azure CLI (`az account get-access-token`), because the service's
application user may not change the schema.

Every request carries `MSCRM.SolutionUniqueName`, and the tables (with their columns and keys)
and the relationships are then added to the solution with `AddSolutionComponent`, so a solution
export includes them. The script refuses a solution whose publisher prefix is not `cr36f`.
Anything that already exists is left alone, so it can be run again. Default: print the plan.

    az login --tenant <tenant-domain> --allow-no-subscriptions
    uv run python -m app.provenance_schema solutions
    uv run python -m app.provenance_schema plan --solution <unique name>
    uv run python -m app.provenance_schema create --solution <unique name>

Web API (v9.2) shapes from Microsoft Learn: create-update-entity-definitions-using-web-api,
create-update-column-definitions-using-web-api, create-update-entity-relationships-using-web-api.
"""

from __future__ import annotations

import argparse
import subprocess
from dataclasses import dataclass, field
from typing import Any

import httpx2

from app.config import get_settings

PREFIX = "cr36f"
API = "/api/data/v9.2/"
CASE_TABLE = "cr36f_priorauthorizationcase"
CASE_ID = "cr36f_priorauthorizationcaseid"


def label(text: str) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.Label",
        "LocalizedLabels": [
            {
                "@odata.type": "Microsoft.Dynamics.CRM.LocalizedLabel",
                "Label": text,
                "LanguageCode": 1033,
            }
        ],
    }


def _required(level: str = "None") -> dict[str, Any]:
    return {
        "Value": level,
        "CanBeChanged": True,
        "ManagedPropertyLogicalName": "canmodifyrequirementlevelsettings",
    }


def text(schema: str, display: str, length: int, *, primary: bool = False) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.StringAttributeMetadata",
        "AttributeType": "String",
        "AttributeTypeName": {"Value": "StringType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required("ApplicationRequired" if primary else "None"),
        "FormatName": {"Value": "Text"},
        "MaxLength": length,
        **({"IsPrimaryName": True} if primary else {}),
    }


def memo(schema: str, display: str, length: int) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.MemoAttributeMetadata",
        "AttributeType": "Memo",
        "AttributeTypeName": {"Value": "MemoType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required(),
        "Format": "TextArea",
        "MaxLength": length,
    }


def whole(schema: str, display: str, low: int, high: int) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.IntegerAttributeMetadata",
        "AttributeType": "Integer",
        "AttributeTypeName": {"Value": "IntegerType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required(),
        "Format": "None",
        "MinValue": low,
        "MaxValue": high,
    }


def decimal(schema: str, display: str, precision: int, high: float) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.DecimalAttributeMetadata",
        "AttributeType": "Decimal",
        "AttributeTypeName": {"Value": "DecimalType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required(),
        "Precision": precision,
        "MinValue": 0.0,
        "MaxValue": high,
    }


def yes_no(schema: str, display: str) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.BooleanAttributeMetadata",
        "AttributeType": "Boolean",
        "AttributeTypeName": {"Value": "BooleanType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required(),
        "DefaultValue": False,
        "OptionSet": {
            "TrueOption": {"Value": 1, "Label": label("Yes")},
            "FalseOption": {"Value": 0, "Label": label("No")},
            "OptionSetType": "Boolean",
        },
    }


def date_time(schema: str, display: str) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.DateTimeAttributeMetadata",
        "AttributeType": "DateTime",
        "AttributeTypeName": {"Value": "DateTimeType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required(),
        "Format": "DateAndTime",
    }


def choice(schema: str, display: str, options: list[str]) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.PicklistAttributeMetadata",
        "AttributeType": "Picklist",
        "AttributeTypeName": {"Value": "PicklistType"},
        "SchemaName": schema,
        "DisplayName": label(display),
        "RequiredLevel": _required(),
        "OptionSet": {
            "@odata.type": "Microsoft.Dynamics.CRM.OptionSetMetadata",
            "IsGlobal": False,
            "OptionSetType": "Picklist",
            # no Value: Dataverse numbers them from the publisher's option value prefix
            "Options": [{"Label": label(o)} for o in options],
        },
    }


@dataclass(frozen=True)
class Lookup:
    schema: str  # lookup column, e.g. cr36f_Case
    display: str
    target: str  # referenced table
    target_id: str  # its primary key column

    def relationship_name(self, table: str) -> str:
        column = self.schema.removeprefix(PREFIX + "_").lower()
        return f"{PREFIX}_{table.removeprefix(PREFIX + '_')}_{column}"


@dataclass(frozen=True)
class Table:
    schema: str
    display: str
    plural: str
    description: str
    primary: dict[str, Any]
    columns: list[dict[str, Any]]
    key_column: str  # alternate key on the primary name
    lookups: list[Lookup] = field(default_factory=list)

    @property
    def logical(self) -> str:
        return self.schema.lower()


AI_RUN = Table(
    schema="cr36f_AIRun",
    display="AI Run",
    plural="AI Runs",
    description="One AI service run on a case's documents (PLAN.md Phase 3).",
    primary=text("cr36f_RunId", "Run Id", 100, primary=True),
    columns=[
        text("cr36f_Endpoint", "Endpoint", 100),
        text("cr36f_PromptVersion", "Prompt Version", 100),
        text("cr36f_Model", "Model", 100),
        whole("cr36f_PromptTokens", "Prompt Tokens", 0, 2_000_000_000),
        whole("cr36f_CompletionTokens", "Completion Tokens", 0, 2_000_000_000),
        decimal("cr36f_CostUsd", "Cost USD", 6, 1000.0),
        decimal("cr36f_LatencyMs", "Latency ms", 1, 100_000_000.0),
        date_time("cr36f_RunAt", "Run At"),
        choice("cr36f_Status", "Status", ["OK", "Needs manual entry", "Failed"]),
    ],
    key_column="cr36f_runid",
    lookups=[Lookup("cr36f_Case", "Case", CASE_TABLE, CASE_ID)],
)

PROVENANCE = Table(
    schema="cr36f_EvidenceProvenance",
    display="Evidence Provenance",
    plural="Evidence Provenance Records",
    description=(
        "Where each AI-suggested evidence value came from: document, page, line and the original "
        "quote. In production these rows hold PHI."
    ),
    primary=text("cr36f_ProvenanceKey", "Provenance Key", 200, primary=True),
    columns=[
        text("cr36f_Field", "Field", 100),
        text("cr36f_Value", "Value", 200),
        memo("cr36f_Quote", "Quote", 4000),
        text("cr36f_DocumentId", "Document Id", 200),
        text("cr36f_SourceFileHash", "Source File Hash", 64),
        whole("cr36f_Page", "Page", 1, 100_000),
        whole("cr36f_Line", "Line", 1, 10_000_000),
        yes_no("cr36f_Approximate", "Approximate"),
        yes_no("cr36f_Conflict", "Conflict"),
        date_time("cr36f_ConfirmedAt", "Confirmed At"),
    ],
    key_column="cr36f_provenancekey",
    lookups=[
        Lookup("cr36f_Case", "Case", CASE_TABLE, CASE_ID),
        Lookup("cr36f_AIRun", "AI Run", "cr36f_airun", "cr36f_airunid"),
        Lookup("cr36f_ConfirmedBy", "Confirmed By", "systemuser", "systemuserid"),
    ],
)

TABLES = (AI_RUN, PROVENANCE)


def entity_body(t: Table) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.EntityMetadata",
        "SchemaName": t.schema,
        "DisplayName": label(t.display),
        "DisplayCollectionName": label(t.plural),
        "Description": label(t.description),
        "OwnershipType": "UserOwned",
        "IsActivity": False,
        "HasActivities": False,
        "HasNotes": False,
        "Attributes": [t.primary],
    }


def key_body(t: Table) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.EntityKeyMetadata",
        "SchemaName": f"{t.schema}Key",
        "DisplayName": label(f"{t.primary['DisplayName']['LocalizedLabels'][0]['Label']} Key"),
        "KeyAttributes": [t.key_column],
    }


def relationship_body(t: Table, lk: Lookup) -> dict[str, Any]:
    return {
        "@odata.type": "Microsoft.Dynamics.CRM.OneToManyRelationshipMetadata",
        "SchemaName": lk.relationship_name(t.logical),
        "ReferencedEntity": lk.target,
        "ReferencedAttribute": lk.target_id,
        "ReferencingEntity": t.logical,
        # provenance is a record: deleting a case or run unlinks it, never deletes it
        "CascadeConfiguration": {
            "Assign": "NoCascade",
            "Delete": "RemoveLink",
            "Merge": "NoCascade",
            "Reparent": "NoCascade",
            "Share": "NoCascade",
            "Unshare": "NoCascade",
        },
        "Lookup": {
            "@odata.type": "Microsoft.Dynamics.CRM.LookupAttributeMetadata",
            "AttributeType": "Lookup",
            "AttributeTypeName": {"Value": "LookupType"},
            "SchemaName": lk.schema,
            "DisplayName": label(lk.display),
            "RequiredLevel": _required(),
        },
    }


class SchemaError(RuntimeError):
    pass


TOKEN_ONLY = ("--query", "accessToken", "-o", "tsv")


class Api:
    def __init__(self, client: httpx2.Client, solution: str | None) -> None:
        self._http = client
        self.solution = solution

    @classmethod
    def connect(cls, solution: str | None) -> Api:
        settings = get_settings()
        url = settings.dataverse_url
        tenant = settings.dataverse_tenant_id
        if not url or not tenant:
            raise SchemaError(
                "DATAVERSE_URL and DATAVERSE_TENANT_ID must be set in ai-service/.env"
            )
        url = url.rstrip("/")
        # `--tenant` alone still uses the CLI's default account, which may be a
        # different (personal) sign-in. Pick the signed-in account in the
        # Dataverse tenant by its subscription instead.
        account = subprocess.run(
            ["az", "account", "list", "--query", f"[?tenantId=='{tenant}'] | [0].id", "-o", "tsv"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        scope = ["--subscription", account] if account else ["--tenant", tenant]
        token = subprocess.run(
            ["az", "account", "get-access-token", "--resource", url, *scope, *TOKEN_ONLY],
            capture_output=True,
            text=True,
            check=False,
        )
        if token.returncode != 0 or not token.stdout.strip():
            raise SchemaError(
                "no token: run `az login --tenant <tenant-domain> --allow-no-subscriptions`"
            )
        headers = {
            "Authorization": f"Bearer {token.stdout.strip()}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
        }
        if solution:
            headers["MSCRM.SolutionUniqueName"] = solution
        return cls(httpx2.Client(base_url=url + API, headers=headers, timeout=120), solution)

    def get(self, path: str) -> dict[str, Any] | None:
        r = self._http.get(path)
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            raise SchemaError(f"GET {path} answered {r.status_code}: {r.text[:300]}")
        body: dict[str, Any] = r.json()
        return body

    def post(self, path: str, body: dict[str, Any]) -> None:
        r = self._http.post(path, json=body)
        if r.status_code not in (200, 204):
            raise SchemaError(f"POST {path} answered {r.status_code}: {r.text[:500]}")


def solutions(api: Api) -> list[tuple[str, str, str]]:
    body = api.get(
        "solutions?$filter=ismanaged eq false and isvisible eq true"
        "&$select=uniquename,friendlyname&$expand=publisherid($select=customizationprefix)"
    )
    return [
        (s["uniquename"], s["friendlyname"], s["publisherid"]["customizationprefix"])
        for s in (body or {}).get("value", [])
    ]


@dataclass
class Step:
    what: str
    path: str
    body: dict[str, Any]
    done: bool  # already exists


def plan(api: Api) -> list[Step]:
    """Every create step, each marked done if it already exists."""
    if api.solution:
        prefixes = {u: p for u, _, p in solutions(api)}
        if api.solution not in prefixes:
            raise SchemaError(f"no unmanaged solution named {api.solution!r}")
        if prefixes[api.solution] != PREFIX:
            raise SchemaError(
                f"{api.solution} uses prefix {prefixes[api.solution]!r}, not {PREFIX!r}"
            )
    steps: list[Step] = []
    for t in TABLES:
        entity = f"EntityDefinitions(LogicalName='{t.logical}')"
        exists = api.get(f"{entity}?$select=LogicalName") is not None
        steps.append(Step(f"table {t.logical}", "EntityDefinitions", entity_body(t), exists))
        found = (
            {
                a["LogicalName"]
                for a in (api.get(f"{entity}/Attributes?$select=LogicalName") or {})["value"]
            }
            if exists
            else set()
        )
        for col in t.columns:
            name = col["SchemaName"].lower()
            steps.append(
                Step(f"column {t.logical}.{name}", f"{entity}/Attributes", col, name in found)
            )
        keys = (
            {k["SchemaName"] for k in (api.get(f"{entity}/Keys?$select=SchemaName") or {})["value"]}
            if exists
            else set()
        )
        kb = key_body(t)
        steps.append(
            Step(f"key {kb['SchemaName']}", f"{entity}/Keys", kb, kb["SchemaName"] in keys)
        )
    for t in TABLES:
        for lk in t.lookups:
            rb = relationship_body(t, lk)
            exists = (
                api.get(
                    f"RelationshipDefinitions(SchemaName='{rb['SchemaName']}')?$select=SchemaName"
                )
                is not None
            )
            steps.append(
                Step(
                    f"lookup {t.logical}.{lk.schema.lower()} -> {lk.target}",
                    "RelationshipDefinitions",
                    rb,
                    exists,
                )
            )
    return steps


def _metadata_id(api: Api, path: str) -> str:
    body = api.get(path)
    if body is None:
        raise SchemaError(f"{path} not found after creating it")
    return str(body["MetadataId"])


def add_to_solution(api: Api) -> list[str]:
    """Tables (with their columns and keys, component type 1) and relationships (10)."""
    assert api.solution
    added = []
    for t in TABLES:
        components = [(1, f"EntityDefinitions(LogicalName='{t.logical}')?$select=MetadataId")]
        components += [
            (
                10,
                f"RelationshipDefinitions(SchemaName='{lk.relationship_name(t.logical)}')?$select=MetadataId",
            )
            for lk in t.lookups
        ]
        for kind, path in components:
            api.post(
                "AddSolutionComponent",
                {
                    "ComponentId": _metadata_id(api, path),
                    "ComponentType": kind,
                    "SolutionUniqueName": api.solution,
                    "AddRequiredComponents": False,
                    "DoNotIncludeSubcomponents": False,
                },
            )
            added.append(path.split("?")[0])
    return added


def publish(api: Api) -> None:
    entities = "".join(f"<entity>{t.logical}</entity>" for t in TABLES)
    api.post(
        "PublishXml",
        {"ParameterXml": f"<importexportxml><entities>{entities}</entities></importexportxml>"},
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Create the Phase 3 provenance tables.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("solutions", help="list unmanaged solutions and their prefixes")
    for name in ("plan", "create"):
        p = sub.add_parser(name)
        p.add_argument("--solution", required=True, help="unique name of the app's solution")
    args = parser.parse_args(argv)
    api = Api.connect(getattr(args, "solution", None))
    if args.command == "solutions":
        for unique, friendly, prefix in solutions(api):
            print(f"{unique:40} {friendly:40} prefix {prefix}")
        return
    steps = plan(api)
    for s in steps:
        print(f"{'exists ' if s.done else 'create '} {s.what}")
    if args.command == "plan":
        print(f"\n{sum(not s.done for s in steps)} to create; nothing changed (run `create`).")
        return
    for s in steps:
        if not s.done:
            print(f"creating {s.what} ...", flush=True)
            api.post(s.path, s.body)
    for path in add_to_solution(api):
        print(f"in solution {api.solution}: {path}")
    publish(api)
    print("published")


if __name__ == "__main__":
    main()
