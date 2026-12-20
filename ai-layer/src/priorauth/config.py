"""Typed settings loaded from config/settings.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SETTINGS = PROJECT_ROOT / "config" / "settings.yaml"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LLMSettings(_Strict):
    provider: str
    model: str
    base_url: str
    temperature: float = Field(ge=0.0, le=2.0)
    seed: int
    timeout_s: float = Field(gt=0)
    max_retries: int = Field(ge=0)
    repair_attempts: int = Field(ge=0)
    num_ctx: int = Field(ge=2048)
    max_prompt_chars: int = Field(gt=0)


class PromptSettings(_Strict):
    dir: str
    extract_version: str


class RetrievalSettings(_Strict):
    top_k: int = Field(gt=0)


class IngestSettings(_Strict):
    min_text_chars: int = Field(ge=1)
    ocr_dpi: int = Field(ge=72, le=600)
    tesseract_cmd: str
    tesseract_psm: int = Field(ge=0, le=13)
    tesseract_lang: str
    ocr_timeout_s: float = Field(gt=0)


class ExtractionSettings(_Strict):
    two_digit_year_pivot: int = Field(ge=0, le=99)


class PackSettings(_Strict):
    root: str
    default: str  # pack path under root; harness-only until pack selection exists


class PathSettings(_Strict):
    cache_dir: str
    ingest_cache_dir: str
    runs_dir: str
    data_dir: str


class TracingSettings(_Strict):
    enabled: bool
    endpoint: str


class Settings(_Strict):
    llm: LLMSettings
    prompts: PromptSettings
    retrieval: RetrievalSettings
    ingest: IngestSettings
    extraction: ExtractionSettings
    packs: PackSettings
    paths: PathSettings
    tracing: TracingSettings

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
