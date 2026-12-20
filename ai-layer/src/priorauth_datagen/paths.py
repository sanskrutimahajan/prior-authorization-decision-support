"""Harness paths for the default policy pack (config/settings.yaml `packs.default`).

Offline harness only. The engine will choose packs by lookup once pack selection (ADR 018) exists.
"""

from __future__ import annotations

from priorauth.config import PROJECT_ROOT, load_settings

_SETTINGS = load_settings()
PACK = _SETTINGS.packs.default
PACK_DIR = _SETTINGS.pack_dir()
CHECKLIST_PATH = _SETTINGS.checklist_path()
DATASET = PACK_DIR / "dataset"
SPLIT_PATH = DATASET / "split-v2.json"
ROSTER_PATH = DATASET / "roster-v1.json"
PACK_SLUG = PACK.replace("/", "-")  # e.g. per-pack eval folders under evals/
EVAL_RESULTS = PROJECT_ROOT / "evals" / "results" / PACK_SLUG
