from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.interpretation import AccessProposal, Clarification, InterpretationInput
from app.services.interpretation_service import find_mock_resources, interpret
from app.services.resource_catalog import CatalogResource, find_active_resources


router = APIRouter(prefix="/demo/requests", tags=["Interpretation demo"])


@router.post("/interpret")
def interpret_request(data: InterpretationInput) -> AccessProposal | Clarification:
    """Preview a synthetic proposal. This does not create an access request."""
    return _preview(data, find_mock_resources)


@router.post("/interpret/catalog")
def interpret_catalog_request(
    data: InterpretationInput, db: Session = Depends(get_db)
) -> AccessProposal | Clarification:
    """Preview a proposal using the local resource and permission catalog."""
    return _preview(data, partial(find_active_resources, db))


def _preview(
    data: InterpretationInput, find_resources: Callable[[str], list[CatalogResource]]
) -> AccessProposal | Clarification:
    try:
        return interpret(data.text, today=datetime.now(UTC).date(), find_resources=find_resources)
    except ValidationError:
        raise HTTPException(status_code=502, detail="Invalid interpretation output.") from None
