"""The Draft-rule writer against the real Dataverse environment, read-only.

Skipped when DATAVERSE_* is not set. Run with `uv run pytest -m integration`. Signs in as the
priorauth-ai-service application user, checks the Requirements table's metadata and plans the
dev run's rows. Nothing is written. No cost.
"""

from __future__ import annotations

import pytest

from app.config import Settings
from app.policy_rag.requirements import Dataverse, plan, rows_from_run
from tests.test_policy_requirements import RUN

SETTINGS = Settings()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SETTINGS.dataverse_configured, reason="Dataverse is not configured"),
]


def test_schema_is_ready_and_plan_covers_every_row() -> None:
    dataverse = Dataverse.connect(SETTINGS)
    try:
        options = dataverse.check_schema()
        rows = rows_from_run(RUN)
        the_plan = plan(rows, dataverse.keyed_rows(), options)
    finally:
        dataverse.close()
    assert len(the_plan.rows) == len(rows) == 22
    assert sum(the_plan.counts().values()) == 22
