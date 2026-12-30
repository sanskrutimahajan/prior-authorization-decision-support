"""Settings read from the environment (a local `.env` file is read too; it is git-ignored).

Nothing here has a secret default. LLM_PROVIDER picks the model:
- `azure` (default, the deployed service): configured once AZURE_OPENAI_BASE_URL,
  AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT are set.
- `local`: an OpenAI-compatible server on this machine (Ollama), for day-to-day eval work at no
  token cost. Configured once LOCAL_LLM_MODEL is set. Synthetic data only, like everything here.
/extract answers 503 until the chosen provider is configured. Prices are optional and apply to
Azure only: without them cost is reported as null, never guessed.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # empty values (as in a freshly copied .env.example) count as unset
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    llm_provider: Literal["azure", "local"] = "azure"

    # Azure OpenAI, v1 API: https://<resource>.openai.azure.com/openai/v1/
    azure_openai_base_url: str | None = None
    azure_openai_api_key: SecretStr | None = None
    azure_openai_deployment: str | None = None
    # Local OpenAI-compatible server; Ollama documents this base URL
    local_llm_base_url: str = "http://localhost:11434/v1/"
    local_llm_model: str | None = None  # e.g. qwen2.5:7b-instruct
    llm_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    llm_seed: int | None = 42
    llm_timeout_s: float = Field(default=60.0, gt=0)  # local CPU/GPU runs may need 300
    llm_transport_retries: int = Field(default=2, ge=0)  # connection errors, 429, 5xx (SDK)
    # USD per 1 million tokens, from the Azure price list for the deployed model (Azure only)
    price_input_per_mtok: float | None = Field(default=None, ge=0)
    price_output_per_mtok: float | None = Field(default=None, ge=0)

    # Policy RAG (Phase 2): Azure AI Search and the Azure OpenAI embedding deployment
    azure_search_endpoint: str | None = None  # https://<service>.search.windows.net
    azure_search_api_key: SecretStr | None = None
    azure_search_index: str = "policy-chunks"
    azure_search_semantic: bool = True  # False when the semantic ranker is not enabled
    azure_openai_embedding_deployment: str | None = None
    # USD per 1 million embedding tokens (Azure only); without it cost is reported as null
    price_embedding_per_mtok: float | None = Field(default=None, ge=0)

    # Dataverse (Phase 2 Task 5): app-only sign-in of the priorauth-ai-service app registration,
    # which has only the "AI Criteria Writer" role (docs/azure-setup.md)
    dataverse_url: str | None = None  # https://<org>.crm.dynamics.com
    dataverse_tenant_id: str | None = None
    dataverse_client_id: str | None = None
    dataverse_client_secret: SecretStr | None = None

    # Document ingestion (Phase 3 Task 2): text layer first, local Tesseract OCR for pages without
    # one. Defaults from ai-layer (config/settings.yaml; psm 4 was chosen there on dev scans).
    ingest_min_text_chars: int = Field(default=20, ge=1)  # fewer non-space characters: OCR
    ocr_dpi: int = Field(default=300, ge=72, le=600)
    tesseract_cmd: str = "tesseract"
    tesseract_psm: int = Field(default=4, ge=0, le=13)
    tesseract_lang: str = "eng"
    ocr_timeout_s: float = Field(default=120.0, gt=0)
    ingest_cache_dir: Path = SERVICE_ROOT / ".cache" / "ingest"
    # /ingest: which OCR reads pages without a text layer, and limits per request
    ocr_backend: Literal["document_intelligence", "tesseract"] = "document_intelligence"
    ingest_max_bytes: int = Field(default=4_000_000, gt=0)  # the free tier's 4 MB file limit
    ingest_max_pages: int = Field(default=20, gt=0)
    # Azure AI Document Intelligence (layout model), the deployed OCR
    azure_document_intelligence_endpoint: str | None = (
        None  # https://<resource>.cognitiveservices.azure.com/
    )
    azure_document_intelligence_key: SecretStr | None = None
    docintel_min_interval_s: float = Field(default=1.0, ge=0)  # free tier: 1 request per second
    # On OCR pages only, a quote may differ from the page text by up to this share of its length
    # (edits) if the closest place is unique. 0 = exact only. Text-layer pages are always exact.
    ocr_quote_max_error_rate: float = Field(default=0.10, ge=0.0, le=0.5)

    # Replace PHI with placeholders before any LLM call (app/redaction.py); restored in the answer
    redact_phi: bool = True

    prompts_dir: Path = SERVICE_ROOT / "prompts"
    extract_prompt_version: str = "extract_v3"
    max_document_chars: int = Field(default=20_000, gt=0)

    @property
    def ocr_configured(self) -> bool:
        if self.ocr_backend == "tesseract":
            return True
        return bool(
            self.azure_document_intelligence_endpoint and self.azure_document_intelligence_key
        )

    @property
    def search_configured(self) -> bool:
        return bool(
            self.azure_search_endpoint
            and self.azure_search_api_key
            and self.azure_openai_base_url
            and self.azure_openai_api_key
            and self.azure_openai_embedding_deployment
        )

    @property
    def dataverse_configured(self) -> bool:
        return bool(
            self.dataverse_url
            and self.dataverse_tenant_id
            and self.dataverse_client_id
            and self.dataverse_client_secret
        )

    @property
    def model_configured(self) -> bool:
        if self.llm_provider == "local":
            return bool(self.local_llm_base_url and self.local_llm_model)
        return bool(
            self.azure_openai_base_url
            and self.azure_openai_api_key
            and self.azure_openai_deployment
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
