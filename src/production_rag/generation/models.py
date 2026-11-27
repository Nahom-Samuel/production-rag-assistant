from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    quote: str
    statement: str


class StructuredAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["answered", "abstained"]
    abstention_reason: str | None
    claims: list[Claim]
