import re
from datetime import date, timedelta

from app.schemas.interpretation import AccessProposal, Clarification, ExtractedRequest


MOCK_CATALOG = {
    "Finance Database": frozenset({"read"}),
    "Marketing Dashboard": frozenset({"read", "edit"}),
}
MOCK_REQUEST_PATTERN = re.compile(
    r"I need (?P<permission>[\w-]+) access to (?P<resource_name>.+?)"
    r" for (?P<purpose>.+?) until (?P<expiration>[0-9]{4}-[0-9]{2}-[0-9]{2})\.?",
    re.IGNORECASE,
)
MAX_DURATION_DAYS = 30


def extract_with_mock(text: str) -> dict[str, str] | None:
    """Recognize only the documented demo sentence; never invent missing fields."""
    match = MOCK_REQUEST_PATTERN.fullmatch(text)
    if match is None:
        return None
    return match.groupdict()


def interpret(text: str, *, today: date) -> AccessProposal | Clarification:
    raw_output = extract_with_mock(text)
    if raw_output is None:
        return Clarification(
            question="Can you use 'I need read access to Finance Database for an audit until YYYY-MM-DD'?"
        )

    request = ExtractedRequest.model_validate(raw_output)
    resource = next(
        (name for name in MOCK_CATALOG if name.casefold() == request.resource_name.casefold()),
        None,
    )
    if resource is None:
        return Clarification(question="Do you mean Finance Database or Marketing Dashboard?")

    permission = request.permission.casefold()
    if permission not in MOCK_CATALOG[resource]:
        supported = ", ".join(sorted(MOCK_CATALOG[resource]))
        return Clarification(question=f"Which permission do you need for {resource}: {supported}?")

    try:
        expires_on = date.fromisoformat(request.expiration)
    except ValueError:
        return Clarification(question="What is the expiration date in YYYY-MM-DD format?")

    if not today < expires_on <= today + timedelta(days=MAX_DURATION_DAYS):
        return Clarification(question=f"What future date within {MAX_DURATION_DAYS} days should access expire?")

    return AccessProposal(
        resource=resource,
        permission=permission,
        purpose=request.purpose,
        expires_on=expires_on,
    )
