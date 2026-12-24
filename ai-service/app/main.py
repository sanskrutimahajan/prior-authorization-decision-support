"""FastAPI application. Routers are added here as each PLAN.md task lands."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel

from app import __version__
from app.config import Settings, get_settings
from app.extraction.service import extract_evidence
from app.llm import AzureOpenAIChat, ChatModel, LLMUnavailable
from app.schemas.extraction import ExtractRequest, ExtractResult


class Health(BaseModel):
    status: Literal["ok"]
    version: str


app = FastAPI(title="Prior Authorization AI Service", version=__version__)

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_model(settings: SettingsDep) -> ChatModel:
    if not settings.model_configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "model is not configured")
    return AzureOpenAIChat(settings)


@app.get("/health")
def health() -> Health:
    """Liveness check: the process is up. It makes no calls to other services."""
    return Health(status="ok", version=__version__)


@app.post(
    "/extract",
    responses={
        413: {"description": "Document longer than the configured limit"},
        502: {"description": "The model could not be reached"},
        503: {"description": "The model is not configured"},
    },
)
def extract(
    body: ExtractRequest,
    settings: SettingsDep,
    model: Annotated[ChatModel, Depends(get_model)],
) -> ExtractResult:
    """Suggest evidence values with verbatim quotes for a reviewer to confirm. Never decides."""
    if len(body.document_text) > settings.max_document_chars:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"document has {len(body.document_text)} characters; the limit is "
            f"{settings.max_document_chars}",
        )
    try:
        return extract_evidence(body.document_text, model, settings)
    except LLMUnavailable as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e
