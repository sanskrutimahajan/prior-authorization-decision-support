from __future__ import annotations

from pathlib import Path

import pytest

from priorauth.config import PROJECT_ROOT
from priorauth.policy.checklist import load_checklist
from priorauth.schemas.policy import Checklist

PACK_DIR = PROJECT_ROOT / "packs" / "medicare" / "dme-mac" / "cpap" / "v1.1"
CHECKLIST_PATH = PACK_DIR / "checklist.json"


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def cpap_pack_dir() -> Path:
    return PACK_DIR


@pytest.fixture(scope="session")
def cpap_v12_dir() -> Path:
    return PROJECT_ROOT / "packs" / "medicare" / "dme-mac" / "cpap" / "v1.2"


@pytest.fixture(scope="session")
def cpap_checklist() -> Checklist:
    return load_checklist(CHECKLIST_PATH)
