from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints


class InterpretationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class ExtractedRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    resource_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    permission: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    purpose: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    expiration: Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]


class AccessProposal(BaseModel):
    status: Literal["proposal"] = "proposal"
    mode: Literal["mock"] = "mock"
    resource: str
    permission: str
    purpose: str
    expires_on: date


class Clarification(BaseModel):
    status: Literal["clarification"] = "clarification"
    mode: Literal["mock"] = "mock"
    question: str
