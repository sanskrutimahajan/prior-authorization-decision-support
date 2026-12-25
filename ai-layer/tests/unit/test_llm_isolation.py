"""Model independence: only `priorauth/llm/` (and the settings schema) may name a model server.

Everything else talks to the generic LLMProvider interface and gets a provider from the factory, so
a different local model or server is a configuration change plus, at most, one adapter (ADR 035).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from priorauth.config import PROJECT_ROOT

SRC = PROJECT_ROOT / "src"
ALLOWED = {SRC / "priorauth" / "config.py"}
CONCRETE = ("priorauth.llm.ollama", "priorauth.llm.openai_compatible")
NAMES = re.compile(r"(?<![a-z])(ollama|qwen|llama|mistral|gemma|openai)(?![a-z])", re.IGNORECASE)


def _files() -> list[Path]:
    llm_dir = SRC / "priorauth" / "llm"
    return [p for p in sorted(SRC.rglob("*.py")) if llm_dir not in p.parents and p not in ALLOWED]


def test_no_concrete_provider_imports_outside_llm() -> None:
    for path in _files():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            mods = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else ([node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            )
            for m in mods:
                assert not m.startswith(CONCRETE), f"{path}: imports {m}; use priorauth.llm.factory"


def test_no_model_server_names_outside_llm() -> None:
    hits = []
    for path in _files():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if NAMES.search(line):
                hits.append(f"{path.relative_to(PROJECT_ROOT)}:{n}: {line.strip()}")
    assert not hits, "model-server names outside priorauth/llm/:\n" + "\n".join(hits)
