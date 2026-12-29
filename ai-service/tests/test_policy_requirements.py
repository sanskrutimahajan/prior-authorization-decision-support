"""Draft rules to Dataverse (PLAN.md Phase 2, Task 5), offline against a fake Web API."""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import httpx2
import pytest

from app.config import Settings
from app.policy_rag import requirements as rq
from app.policy_rag.requirements import (
    COLUMNS,
    KEY_COLUMN,
    Dataverse,
    DataverseError,
    plan,
    rows_from_run,
)

RUN = (
    Path(__file__).resolve().parents[1]
    / "evals/results/criteria/2026-12-29_criteria_v2_gpt-4.1-mini_dev.json"
)
RULE_TYPES = {"Mandatory": 974150000, "Required": 974150003, "Minimum Duration": 974150004}
STATUSES = {"Draft": 974150000, "Active": 974150001, "Retired": 974150002}


class FakeDataverse:
    """The Requirements table's metadata and rows, behind the Web API paths the writer uses."""

    def __init__(self) -> None:
        self.columns: dict[str, tuple[str, int | None]] = dict(COLUMNS)
        self.date_format = "DateOnly"
        self.key_status = "Active"
        self.rows: dict[str, dict[str, Any]] = {}  # row id -> row
        self.requests: list[httpx2.Request] = []

    def client(self) -> Dataverse:
        transport = httpx2.MockTransport(self.handle)
        return Dataverse(
            httpx2.Client(base_url="https://org.example/api/data/v9.2/", transport=transport)
        )

    def _json(self, body: Any, status: int = 200) -> httpx2.Response:
        return httpx2.Response(status, json=body)

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        path = unquote(request.url.path).removeprefix("/api/data/v9.2/")
        if request.method == "GET":
            return self._get(path, request)
        if request.method == "POST" and path == rq.ENTITY_SET:
            return self._create(request)
        if request.method == "PATCH":
            return self._patch(path, request)
        return self._json({"error": {"message": "method not allowed"}}, 405)

    def _get(self, path: str, request: httpx2.Request) -> httpx2.Response:
        attr = re.fullmatch(
            r"EntityDefinitions\(LogicalName='\w+'\)/Attributes\(LogicalName='(\w+)'\)"
            r"/Microsoft\.Dynamics\.CRM\.(\w+)AttributeMetadata",
            path,
        )
        if path.endswith("/Attributes"):
            return self._json(
                {
                    "value": [
                        {"LogicalName": c, "AttributeType": k} for c, (k, _) in self.columns.items()
                    ]
                }
            )
        if attr:
            column, kind = attr.groups()
            if kind == "Picklist":
                labels = RULE_TYPES if column == rq.RULE_TYPE_COLUMN else STATUSES
                options = [
                    {"Value": v, "Label": {"UserLocalizedLabel": {"Label": k + " "}}}
                    for k, v in labels.items()
                ]
                return self._json({"OptionSet": {"Options": options}})
            if kind == "DateTime":
                behavior = "TimeZoneIndependent" if self.date_format == "DateOnly" else "UserLocal"
                return self._json(
                    {"Format": self.date_format, "DateTimeBehavior": {"Value": behavior}}
                )
            return self._json({"MaxLength": self.columns[column][1]})
        if path.endswith("/Keys"):
            return self._json(
                {
                    "value": [
                        {"KeyAttributes": [KEY_COLUMN], "EntityKeyIndexStatus": self.key_status}
                    ]
                }
            )
        if path == rq.ENTITY_SET:
            return self._json({"value": [dict(r) for r in self.rows.values()]})
        return self._json({"error": {"message": f"no route {path}"}}, 404)

    def _create(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if any(r[KEY_COLUMN] == body[KEY_COLUMN] for r in self.rows.values()):
            return self._json({"error": {"message": "duplicate alternate key"}}, 412)
        row_id = str(uuid.uuid4())
        self.rows[row_id] = {rq.ID_COLUMN: row_id, "@odata.etag": 'W/"1"', **body}
        return httpx2.Response(204)

    def _patch(self, path: str, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        by_id = re.fullmatch(rf"{rq.ENTITY_SET}\((.+)\)", path)
        assert by_id, path
        row = self.rows[by_id.group(1)]
        if request.headers.get("If-Match") != row["@odata.etag"]:
            return self._json({"error": {"message": "etag mismatch"}}, 412)
        row.update(body)
        row["@odata.etag"] = f'W/"{int(row["@odata.etag"][3:-1]) + 1}"'
        return httpx2.Response(204)

    def writes(self) -> list[httpx2.Request]:
        return [r for r in self.requests if r.method != "GET"]


def _run(fake: FakeDataverse, *args: str) -> None:
    rq.main([str(RUN), *args], connect=lambda _s: fake.client())


# --- rows ---------------------------------------------------------------------------------------


def test_rows_from_the_dev_run() -> None:
    rows = rows_from_run(RUN)
    assert len(rows) == 22
    assert len({r.criterion_key for r in rows}) == 22
    assert all(r.values[rq.STATUS_COLUMN] == "Draft" for r in rows)
    assert all(rq.ACTIVE_COLUMN not in r.values for r in rows)
    by_key = {r.criterion_key: r.values for r in rows}
    pt = by_key["demo-payer-c_lesi_v1.physicalTherapyWeeks"]
    assert pt["cr36f_requirementname"] == "Physical Therapy"  # the app's formula name
    assert pt["cr36f_minimumduration"] == 6 and pt["cr36f_durationunit"] == "weeks"
    assert pt["cr36f_anyofgroup"] == "4" and pt["cr36f_isrequired"] is False
    assert pt["cr36f_ruletype"] == "Minimum Duration"
    assert by_key["demo-payer-a_lesi_v1.imagingAvailable"]["cr36f_isrequired"] is True
    knee = by_key["demo-payer-a_knee-mri_v1.kneeXrayCompleted"]
    assert knee["cr36f_treatment"] == "Knee MRI" and knee["cr36f_payer"] == "Demo Payer A"
    assert knee["cr36f_qualifier"] == "within the last 6 months"
    assert knee["cr36f_effectivedate"] == "2026-01-01"
    assert '"' in knee["cr36f_sourcecitation"] and "Medical Necessity" not in knee[KEY_COLUMN]


def test_cms_and_fractional_thresholds_are_refused(tmp_path: Path) -> None:
    run = json.loads(RUN.read_text())
    cms = {**run, "policies": {"cms-L39240": run["policies"]["demo-payer-a_lesi_v1"]}}
    (tmp_path / "cms.json").write_text(json.dumps(cms))
    with pytest.raises(DataverseError, match="only synthetic"):
        rows_from_run(tmp_path / "cms.json")
    policy = run["policies"]["demo-payer-a_lesi_v1"]
    crit = [{**c, "threshold": 2.5} if c["type"] == "min_number" else c for c in policy["criteria"]]
    half = {**run, "policies": {"demo-payer-a_lesi_v1": {**policy, "criteria": crit}}}
    (tmp_path / "half.json").write_text(json.dumps(half))
    with pytest.raises(DataverseError, match="whole number"):
        rows_from_run(tmp_path / "half.json")


# --- schema check -------------------------------------------------------------------------------


def test_schema_check_returns_choice_values() -> None:
    options = FakeDataverse().client().check_schema()
    assert options[rq.STATUS_COLUMN]["Draft"] == 974150000
    assert options[rq.RULE_TYPE_COLUMN]["Minimum Duration"] == 974150004


def test_schema_check_names_every_problem() -> None:
    fake = FakeDataverse()
    del fake.columns["cr36f_qualifier"]
    fake.columns[rq.STATUS_COLUMN] = ("String", 100)
    fake.columns["cr36f_sourcecitation"] = ("String", 100)
    fake.date_format = "DateAndTime"
    fake.key_status = "Pending"
    with pytest.raises(DataverseError) as err:
        fake.client().check_schema()
    message = str(err.value)
    for part in (
        "cr36f_qualifier is missing",
        "cr36f_status is String",
        "holds 100 characters",
        "not a date-only column",
        "no active alternate key",
    ):
        assert part in message
    assert not fake.writes()


# --- dry run, write, re-run ---------------------------------------------------------------------


def test_dry_run_writes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeDataverse()
    _run(fake)
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "create 22" in out
    assert not fake.writes()


def test_write_creates_drafts_and_rerun_changes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeDataverse()
    _run(fake, "--write")
    creates = fake.writes()
    assert len(creates) == 22 and len(fake.rows) == 22
    assert all(r.method == "POST" for r in creates)
    for row in fake.rows.values():
        assert row[rq.ACTIVE_COLUMN] is False and row[rq.STATUS_COLUMN] == STATUSES["Draft"]
    fake.requests.clear()
    _run(fake, "--write")
    assert "unchanged 22" in capsys.readouterr().out
    assert not fake.writes() and len(fake.rows) == 22


def test_changed_draft_is_updated_with_its_etag() -> None:
    fake = FakeDataverse()
    _run(fake, "--write")
    row = next(
        r for r in fake.rows.values() if r[KEY_COLUMN].endswith("a_lesi_v1.physicalTherapyWeeks")
    )
    row["cr36f_minimumduration"] = 4
    row["@odata.etag"] = 'W/"7"'
    fake.requests.clear()
    _run(fake, "--write")
    (update,) = fake.writes()
    assert update.headers["If-Match"] == 'W/"7"'
    assert json.loads(update.content) == {
        "cr36f_minimumduration": 6,
        rq.STATUS_COLUMN: STATUSES["Draft"],
    }
    assert row["cr36f_minimumduration"] == 6


def test_person_owned_rows_are_never_touched(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeDataverse()
    _run(fake, "--write")
    rows = list(fake.rows.values())
    rows[0][rq.ACTIVE_COLUMN] = True  # a person activated it
    rows[1][rq.STATUS_COLUMN] = STATUSES["Retired"]
    rows[0]["cr36f_minimumduration"] = rows[1]["cr36f_minimumduration"] = 99
    fake.requests.clear()
    _run(fake, "--write")
    assert "person-owned 2" in capsys.readouterr().out
    assert not fake.writes()
    assert rows[0]["cr36f_minimumduration"] == rows[1]["cr36f_minimumduration"] == 99


def test_stale_rows_are_reported_not_deleted(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeDataverse()
    _run(fake, "--write")
    old = next(iter(fake.rows.values()))
    old[KEY_COLUMN] = "demo-payer-a_lesi_v1.retiredCriterion"
    fake.requests.clear()
    _run(fake)
    out = capsys.readouterr().out
    assert "stale" in out and "demo-payer-a_lesi_v1.retiredCriterion" in out
    assert all(r.method == "GET" for r in fake.requests)


def test_plan_ignores_rows_of_other_policies() -> None:
    options = {rq.RULE_TYPE_COLUMN: RULE_TYPES, rq.STATUS_COLUMN: STATUSES}
    other = {KEY_COLUMN: "someone-else.rule", rq.ID_COLUMN: "x", "@odata.etag": 'W/"1"'}
    assert plan(rows_from_run(RUN), [other], options).stale == []


# --- the Draft-only guard -----------------------------------------------------------------------


def test_writes_refuse_anything_but_an_inactive_draft() -> None:
    fake = FakeDataverse()
    client = fake.client()
    with pytest.raises(DataverseError, match="only writes Status = Draft"):
        client.create("k", {rq.ACTIVE_COLUMN: False, rq.STATUS_COLUMN: STATUSES["Draft"]})
    client.check_schema()
    draft = STATUSES["Draft"]
    with pytest.raises(DataverseError, match="Active = false"):
        client.create("k", {rq.ACTIVE_COLUMN: True, rq.STATUS_COLUMN: draft})
    with pytest.raises(DataverseError, match="Active = false"):
        client.create("k", {rq.STATUS_COLUMN: draft})
    with pytest.raises(DataverseError, match="never changes Active"):
        client.update("id", 'W/"1"', {rq.ACTIVE_COLUMN: False, rq.STATUS_COLUMN: draft})
    with pytest.raises(DataverseError, match="only writes Status = Draft"):
        client.create("k", {rq.ACTIVE_COLUMN: False, rq.STATUS_COLUMN: STATUSES["Active"]})
    with pytest.raises(DataverseError, match="Criterion Key is not k"):
        client.create("k", {rq.ACTIVE_COLUMN: False, rq.STATUS_COLUMN: draft, KEY_COLUMN: "j"})
    assert not fake.writes()


def test_create_never_duplicates_a_key() -> None:
    fake = FakeDataverse()
    client = fake.client()
    client.check_schema()
    body = {rq.ACTIVE_COLUMN: False, rq.STATUS_COLUMN: STATUSES["Draft"], KEY_COLUMN: "k"}
    client.create("k", body)
    with pytest.raises(DataverseError, match="answered 412"):
        client.create("k", body)
    assert len(fake.rows) == 1


def test_not_configured() -> None:
    with pytest.raises(DataverseError, match="not configured"):
        Dataverse.connect(Settings(_env_file=None))
