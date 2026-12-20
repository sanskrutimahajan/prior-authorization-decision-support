"""The pipeline package must not import the harness (generator, evals) or read answer keys."""

from __future__ import annotations

import ast
from pathlib import Path

from priorauth.config import PROJECT_ROOT

FORBIDDEN = ("priorauth_datagen", "priorauth_evals")


def _pipeline_files() -> list[Path]:
    return sorted((PROJECT_ROOT / "src" / "priorauth").rglob("*.py"))


def test_pipeline_does_not_import_harness() -> None:
    for path in _pipeline_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            for name in names:
                assert not name.startswith(FORBIDDEN), f"{path}: imports {name}"


def test_pipeline_does_not_reference_answer_keys_or_splits() -> None:
    for path in _pipeline_files():
        if path.name == "answer_key.py":  # the schema itself
            continue
        text = path.read_text(encoding="utf-8")
        for needle in ("answer_keys", "splits/", "split-v", "schemas.answer_key"):
            assert needle not in text, f"{path} references {needle}"
