from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConfirmAccessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    interpretation_id: UUID
    resource_id: Annotated[int, Field(strict=True, gt=0)]
    permission_id: UUID
    purpose: Annotated[str, Field(min_length=1, max_length=500)]
    requested_expires_at: date


class ConfirmedAccessRequest(BaseModel):
    id: UUID
    status: Literal["PENDING_POLICY"] = "PENDING_POLICY"
    requested_expires_at: datetime
