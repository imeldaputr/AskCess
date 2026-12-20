from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from app.schemas.interpretation import AccessProposal, Clarification, InterpretationInput
from app.services.interpretation_service import interpret


router = APIRouter(prefix="/demo/requests", tags=["Interpretation demo"])


@router.post("/interpret")
def interpret_request(data: InterpretationInput) -> AccessProposal | Clarification:
    """Preview a synthetic proposal. This does not create an access request."""
    try:
        return interpret(data.text, today=datetime.now(UTC).date())
    except ValidationError:
        raise HTTPException(status_code=502, detail="Invalid interpretation output.") from None
