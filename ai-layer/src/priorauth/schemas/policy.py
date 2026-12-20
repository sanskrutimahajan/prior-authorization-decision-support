"""Checklist schema: criteria traced to exact policy sentences, plus the case logic."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CRITERION_ID = r"^[A-Z]+-\d{2}$"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PolicyRef(_Strict):
    doc: str = Field(min_length=1)
    section: str = Field(min_length=1)


class PolicyDocument(_Strict):
    doc: str = Field(min_length=1)
    title: str
    revision: str | None = None
    effective_date: dt.date | None = None
    snapshot: str | None = None  # path relative to the pack directory once saved


class PolicySource(_Strict):
    doc: str = Field(min_length=1)
    section: str = Field(min_length=1)
    sentence: str | None = None  # exact policy text; None only while pending confirmation
    status: Literal["confirmed", "pending_confirmation"]

    @model_validator(mode="after")
    def _confirmed_needs_sentence(self) -> PolicySource:
        if self.status == "confirmed" and not self.sentence:
            raise ValueError(f"{self.doc} {self.section}: confirmed source needs its sentence")
        return self


class Criterion(_Strict):
    id: str = Field(pattern=CRITERION_ID)
    title: str = Field(min_length=1)
    requirement: str = Field(min_length=1)
    satisfying_evidence: str = Field(min_length=1)
    sources: list[PolicySource] = Field(min_length=1)
    params: dict[str, float | int | str | list[str]] = Field(default_factory=dict)
    fields: list[str] = Field(default_factory=list)  # extraction fields its checks read
    notes: str | None = None

    @property
    def confirmed(self) -> bool:
        return all(s.status == "confirmed" for s in self.sources)


class LogicNode(_Strict):
    op: Literal["and", "or"]
    args: list[str | LogicNode] = Field(min_length=1)

    def criterion_ids(self) -> list[str]:
        ids: list[str] = []
        for arg in self.args:
            ids.extend([arg] if isinstance(arg, str) else arg.criterion_ids())
        return ids


class Exclusion(_Strict):
    policy_ref: PolicyRef
    reason: str


class Checklist(_Strict):
    checklist_version: str = Field(min_length=1)
    service: str
    scope: str
    created: dt.date
    policy_documents: list[PolicyDocument] = Field(min_length=1)
    criteria: list[Criterion] = Field(min_length=1)
    case_logic: LogicNode
    exclusions: list[Exclusion] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> Checklist:
        ids = [c.id for c in self.criteria]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate criterion id")
        used = self.case_logic.criterion_ids()
        if unknown := set(used) - set(ids):
            raise ValueError(f"case_logic references unknown criteria: {sorted(unknown)}")
        if unused := set(ids) - set(used):
            raise ValueError(f"criteria missing from case_logic: {sorted(unused)}")
        if len(used) != len(set(used)):
            raise ValueError("criterion used more than once in case_logic")
        docs = {d.doc for d in self.policy_documents}
        cited = {s.doc for c in self.criteria for s in c.sources}
        cited |= {e.policy_ref.doc for e in self.exclusions}
        if missing := cited - docs:
            raise ValueError(f"sources cite undeclared documents: {sorted(missing)}")
        return self

    def criterion(self, criterion_id: str) -> Criterion:
        for c in self.criteria:
            if c.id == criterion_id:
                return c
        raise KeyError(criterion_id)
