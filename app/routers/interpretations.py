from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.models.interpretation import Interpretation
from app.models.user import User
from app.routers.auth import Database, require_demo_origin, require_demo_user
from app.schemas.interpretation import (
    Clarification,
    InterpretationInput,
    ProposalPermission,
    ProposalResource,
    SavedProposal,
)
from app.services.interpretation_service import MOCK_VERSION, interpret
from app.services.resource_catalog import find_active_resources


router = APIRouter(prefix="/api/v1/requests", tags=["Request interpretation"])
CONFIRMATION_WINDOW = timedelta(minutes=15)


@router.post("/interpret", dependencies=[Depends(require_demo_origin)])
def save_interpretation(
    data: InterpretationInput, db: Database, user: Annotated[User, Depends(require_demo_user)]
) -> SavedProposal | Clarification:
    now = datetime.now(UTC)
    try:
        result = interpret(data.text, today=now.date(), find_resources=partial(find_active_resources, db))
    except ValidationError:
        raise HTTPException(status_code=502, detail="Invalid interpretation output.") from None
    if isinstance(result, Clarification):
        return result
    if result.resource_id is None or result.permission_id is None:
        raise HTTPException(status_code=500, detail="Interpretation did not resolve catalog IDs.")

    interpretation_id = uuid4()
    confirmation_expires_at = now + CONFIRMATION_WINDOW
    db.add(
        Interpretation(
            id=interpretation_id,
            requester_id=user.id,
            resource_id=result.resource_id,
            permission_id=result.permission_id,
            purpose=result.purpose,
            requested_expires_on=result.expires_on,
            provider=result.mode,
            prompt_version=MOCK_VERSION,
            created_at=now,
            confirmation_expires_at=confirmation_expires_at,
        )
    )
    db.commit()
    return SavedProposal(
        interpretation_id=interpretation_id,
        resource=ProposalResource(id=result.resource_id, name=result.resource),
        permission=ProposalPermission(id=result.permission_id, name=result.permission),
        purpose=result.purpose,
        requested_expires_at=result.expires_on,
        confirmation_expires_at=confirmation_expires_at,
    )
