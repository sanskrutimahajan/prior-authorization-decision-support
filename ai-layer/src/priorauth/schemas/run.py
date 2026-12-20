"""Metadata recorded for every pipeline or eval run."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class RunMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str = Field(min_length=1)
    started_at: dt.datetime
    git_commit: str
    model_name: str
    model_digest: str
    prompt_version: str
    temperature: float
    seed: int
    checklist_version: str
    dataset_version: str
