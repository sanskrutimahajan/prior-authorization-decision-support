"""Versioned prompt files. A prompt is never a string in code; its version is its file name."""

from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

# The input name AI Builder substitutes; extract_v1.txt is the AI Builder prompt, unchanged.
DOCUMENT_PLACEHOLDER = "DocumentText"


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str
    text: str
    sha256: str


def load_prompt(prompts_dir: Path, version: str) -> Prompt:
    text = (prompts_dir / f"{version}.txt").read_text(encoding="utf-8")
    return Prompt(version=version, text=text, sha256=hashlib.sha256(text.encode()).hexdigest())


def render_extraction(prompt: Prompt, document: str) -> str:
    if prompt.text.count(DOCUMENT_PLACEHOLDER) != 1:
        raise ValueError(f"{prompt.version} must contain {DOCUMENT_PLACEHOLDER} exactly once")
    return prompt.text.replace(DOCUMENT_PLACEHOLDER, document)


def render_retry(prompt: Prompt, error: str) -> str:
    return prompt.text.replace("{error}", error)
