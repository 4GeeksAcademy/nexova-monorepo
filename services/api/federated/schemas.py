"""Contratos HTTP de la autenticación federada."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class StartRequest(BaseModel):
    redirect_uri: str = Field(min_length=1, max_length=500)

    model_config = ConfigDict(extra="forbid")


class StartResponse(BaseModel):
    authorization_url: str
    state: str
    # Para la cookie HttpOnly que pone el proxy del portal; no debe llegar a JavaScript.
    browser_token: str


class CallbackRequest(BaseModel):
    code: str = Field(min_length=1, max_length=2000)
    state: str = Field(min_length=1, max_length=200)
    redirect_uri: str = Field(min_length=1, max_length=500)
    browser_token: str = Field(min_length=1, max_length=200)

    model_config = ConfigDict(extra="forbid")


class LinkedProvider(BaseModel):
    provider: str
    email_at_link_time: str
    linked_at: datetime


class FederatedStatus(BaseModel):
    has_password: bool
    providers: list[LinkedProvider]


class AuditEntry(BaseModel):
    timestamp: datetime
    event: str
    user_id: str | None
    provider: str
    provider_user_id: str
    reason: str | None = None
