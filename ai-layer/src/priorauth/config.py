"""Typed settings loaded from config/settings.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SETTINGS = PROJECT_ROOT / "config" / "settings.yaml"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class OllamaSettings(_Strict):
    num_ctx: int = Field(ge=2048)


class OpenAICompatibleSettings(_Strict):
    structured_output: Literal["json_schema", "json_object", "prompt_only"]
    model_version: str  # required when this provider is selected (checked by the factory)
    api_key_env: str = ""


class LLMSettings(_Strict):
    provider: Literal["ollama", "openai_compatible"]
    model: str
    base_url: str
    temperature: float = Field(ge=0.0, le=2.0)
    seed: int
    timeout_s: float = Field(gt=0)
    max_retries: int = Field(ge=0)
    retry_backoff_s: float = Field(default=1.0, ge=0)  # wait before retry n: backoff * 2**(n-1)
    repair_attempts: int = Field(ge=0)
    max_prompt_chars: int = Field(gt=0)
    allowed_hosts: list[str] = Field(default_factory=list)
    ollama: OllamaSettings
    openai_compatible: OpenAICompatibleSettings


class PromptSettings(_Strict):
    extract_version: str


class IngestSettings(_Strict):
    min_text_chars: int = Field(ge=1)
    ocr_dpi: int = Field(ge=72, le=600)
    tesseract_cmd: str
    tesseract_psm: int = Field(ge=0, le=13)
    tesseract_lang: str
    ocr_timeout_s: float = Field(gt=0)


class ExtractionSettings(_Strict):
    two_digit_year_pivot: int = Field(ge=0, le=99)
    # 1: scalar fields answer {found, value, page, quote}. 2: {status, value, page, quote} with
    # status found | mentioned_without_value | not_found (ADR 027). 1 stays the default so runs made
    # with prompt extract-v1 replay from the cache unchanged.
    output_schema_version: Literal[1, 2] = 1
    # ADR 036: on OCR-read pages a quote may differ from the page text by up to this share of its
    # length (edits), if the closest place is unique. 0 = exact grounding only.
    ocr_quote_max_error_rate: float = Field(default=0.0, ge=0.0, le=0.5)


class PackSettings(_Strict):
    root: str
    default: str  # pack path under root; harness-only until pack selection exists


class PathSettings(_Strict):
    cache_dir: str
    ingest_cache_dir: str
    runs_dir: str


class Settings(_Strict):
    llm: LLMSettings
    prompts: PromptSettings
    ingest: IngestSettings
    extraction: ExtractionSettings
    packs: PackSettings
    paths: PathSettings

    def resolve(self, relative: str) -> Path:
        """Resolve a config path relative to the project root."""
        return PROJECT_ROOT / relative

    def pack_dir(self, pack: str | None = None) -> Path:
        """Directory of a policy pack (default: the configured default pack)."""
        return PROJECT_ROOT / self.packs.root / (pack or self.packs.default)

    def checklist_path(self, pack: str | None = None) -> Path:
        return self.pack_dir(pack) / "checklist.json"


def load_settings(path: Path | None = None) -> Settings:
    with (path or DEFAULT_SETTINGS).open(encoding="utf-8") as fh:
        return Settings.model_validate(yaml.safe_load(fh))
