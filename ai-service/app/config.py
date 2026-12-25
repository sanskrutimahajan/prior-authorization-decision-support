"""Settings read from the environment (a local `.env` file is read too; it is git-ignored).

Nothing here has a secret default. The model is not configured until AZURE_OPENAI_BASE_URL,
AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT are set; /extract answers 503 until then.
Prices are optional: without them cost is reported as null, never guessed.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # empty values (as in a freshly copied .env.example) count as unset
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    # Azure OpenAI, v1 API: https://<resource>.openai.azure.com/openai/v1/
    azure_openai_base_url: str | None = None
    azure_openai_api_key: SecretStr | None = None
    azure_openai_deployment: str | None = None
    llm_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    llm_seed: int | None = 42
    llm_timeout_s: float = Field(default=60.0, gt=0)
    llm_transport_retries: int = Field(default=2, ge=0)  # connection errors, 429, 5xx (SDK)
    # USD per 1 million tokens, from the Azure price list for the deployed model
    price_input_per_mtok: float | None = Field(default=None, ge=0)
    price_output_per_mtok: float | None = Field(default=None, ge=0)

    prompts_dir: Path = SERVICE_ROOT / "prompts"
    extract_prompt_version: str = "extract_v2"
    max_document_chars: int = Field(default=20_000, gt=0)

    @property
    def model_configured(self) -> bool:
        return bool(
            self.azure_openai_base_url
            and self.azure_openai_api_key
            and self.azure_openai_deployment
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
