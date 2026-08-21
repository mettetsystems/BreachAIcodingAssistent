from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from breach_domain import ComponentStatus, ModelRole

ChatRole = Literal["system", "user", "assistant"]


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: ChatRole
    content: str = Field(min_length=1)


class ModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[ChatMessage] = Field(min_length=1)
    max_tokens: int | None = Field(default=None, ge=1)
    temperature: float | None = Field(default=None, ge=0)


class ModelResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    model: str = Field(min_length=1)
    role: ModelRole | None = None
    finish_reason: str | None = None
    usage: dict[str, int] = Field(default_factory=dict)


class ModelEndpointStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    role: ModelRole
    base_url: str = Field(min_length=1)
    model: str = Field(min_length=1)
    status: ComponentStatus
    detail: str | None = None
