from datetime import UTC, datetime, time, timedelta
from functools import partial
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy import select, update

from app.config import settings
from app.models.access_request import AccessRequest
from app.models.interpretation import Interpretation
from app.models.resource import Resource
from app.models.resource_permission import ResourcePermission
from app.models.user import User
from app.routers.auth import Database, require_demo_origin, require_demo_user
from app.schemas.access_request import ConfirmAccessRequest, ConfirmedAccessRequest
from app.schemas.interpretation import (
    Clarification,
    InterpretationInput,
    ProposalPermission,
    ProposalResource,
    SavedProposal,
)
from app.services.interpretation_service import MAX_DURATION_DAYS, MOCK_VERSION, interpret
from app.services.resource_catalog import find_active_resources


router = APIRouter(prefix="/api/v1/requests", tags=["Request interpretation"])
CONFIRMATION_WINDOW = timedelta(minutes=15)
PENDING_POLICY = "PENDING_POLICY"


@router.post("/interpret", dependencies=[Depends(require_demo_origin)])
def save_interpretation(
    data: InterpretationInput, db: Database, user: Annotated[User, Depends(require_demo_user)]
) -> SavedProposal | Clarification:
    now = datetime.now(UTC)
    try:
        result = interpret(
            data.text,
            today=now.astimezone(settings.business_timezone).date(),
            find_resources=partial(find_active_resources, db),
        )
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


@router.post("", status_code=201, dependencies=[Depends(require_demo_origin)])
def confirm_request(
    data: ConfirmAccessRequest, db: Database, user: Annotated[User, Depends(require_demo_user)]
) -> ConfirmedAccessRequest:
    proposal = db.scalar(
        select(Interpretation).where(
            Interpretation.id == data.interpretation_id, Interpretation.requester_id == user.id
        )
    )
    if proposal is None:
        raise HTTPException(status_code=404, detail="Interpretation not found.")
    if proposal.consumed_at is not None:
        raise HTTPException(status_code=409, detail="Interpretation is already confirmed.")
    deadline = proposal.confirmation_expires_at
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=UTC)
    if datetime.now(UTC) >= deadline:
        raise HTTPException(status_code=410, detail="Interpretation has expired.")
    if (
        data.resource_id != proposal.resource_id
        or data.permission_id != proposal.permission_id
        or data.purpose != proposal.purpose
        or data.requested_expires_at != proposal.requested_expires_on
    ):
        raise HTTPException(status_code=409, detail="Confirmed details differ from the interpretation.")

    # Keep the matched catalog rows stable until the request and its consumption commit.
    permission_id = db.scalar(
        select(ResourcePermission.id)
        .join(Resource, ResourcePermission.resource_id == Resource.id)
        .where(
            Resource.id == proposal.resource_id,
            Resource.is_active.is_(True),
            ResourcePermission.id == proposal.permission_id,
        )
        .with_for_update(read=True, of=(Resource, ResourcePermission))
    )
    if permission_id is None:
        raise HTTPException(status_code=409, detail="Resource or permission is no longer available.")

    now = datetime.now(UTC)
    today = now.astimezone(settings.business_timezone).date()
    if not today < proposal.requested_expires_on <= today + timedelta(days=MAX_DURATION_DAYS):
        raise HTTPException(status_code=409, detail="Requested access expiration is no longer valid.")

    consumed = db.execute(
        update(Interpretation)
        .where(Interpretation.id == proposal.id, Interpretation.consumed_at.is_(None))
        .values(consumed_at=now)
        .returning(Interpretation.id)
    ).scalar_one_or_none()
    if consumed is None:
        raise HTTPException(status_code=409, detail="Interpretation is already confirmed.")
    if datetime.now(UTC) >= deadline:
        db.rollback()
        raise HTTPException(status_code=410, detail="Interpretation has expired.")

    expires_at = datetime.combine(
        proposal.requested_expires_on + timedelta(days=1), time.min, tzinfo=settings.business_timezone
    ).astimezone(UTC)
    request_id = uuid4()
    db.add(
        AccessRequest(
            id=request_id,
            interpretation_id=proposal.id,
            requester_id=user.id,
            resource_id=proposal.resource_id,
            permission_id=permission_id,
            purpose=proposal.purpose,
            requested_expires_at=expires_at,
            status=PENDING_POLICY,
        )
    )
    db.commit()
    return ConfirmedAccessRequest(id=request_id, requested_expires_at=expires_at)
