import re
from collections.abc import Callable
from datetime import date, timedelta
from uuid import UUID

from pydantic import Field

from app.schemas.interpretation import AccessProposal, Clarification, ExtractedRequest
from app.services.resource_catalog import CatalogResource


MOCK_CATALOG = {
    "Finance Database": {"read"},
    "Marketing Dashboard": {"read", "edit"},
}
MOCK_REQUEST_PATTERN = re.compile(
    r"I need (?P<permission>[\w-]+) access to (?P<resource_name>.+?)"
    r" for (?P<purpose>.+?) until (?P<expiration>[0-9]{4}-[0-9]{2}-[0-9]{2})\.?",
    re.IGNORECASE,
)
MAX_DURATION_DAYS = 30
MOCK_VERSION = "sentence-template-v1"


class ResolvedProposal(AccessProposal):
    resource_id: int | None = Field(exclude=True)
    permission_id: UUID | None = Field(exclude=True)


def extract_with_mock(text: str) -> dict[str, str] | None:
    """Recognize only the documented demo sentence; never invent missing fields."""
    match = MOCK_REQUEST_PATTERN.fullmatch(text)
    if match is None:
        return None
    return match.groupdict()


def find_mock_resources(name: str) -> list[CatalogResource]:
    return [
        CatalogResource(resource, dict.fromkeys(permissions))
        for resource, permissions in MOCK_CATALOG.items()
        if resource.casefold() == name.casefold()
    ]


def interpret(
    text: str,
    *,
    today: date,
    find_resources: Callable[[str], list[CatalogResource]] = find_mock_resources,
) -> ResolvedProposal | Clarification:
    raw_output = extract_with_mock(text)
    if raw_output is None:
        return Clarification(
            question="Can you use 'I need read access to Finance Database for an audit until YYYY-MM-DD'?"
        )

    request = ExtractedRequest.model_validate(raw_output)
    resources = find_resources(request.resource_name)
    if not resources:
        return Clarification(question="What is the exact name of the active resource you need?")
    if len(resources) > 1:
        return Clarification(
            question="More than one active resource matches. Can you provide a distinct catalog name?"
        )

    resource = resources[0]
    if not resource.permissions:
        return Clarification(question="This resource has no catalog permissions. Which resource do you need?")
    permission = next(
        (name for name in resource.permissions if name.lower() == request.permission.lower()),
        None,
    )
    if permission is None:
        supported = ", ".join(sorted(resource.permissions))
        return Clarification(question=f"Which permission do you need for {resource.name}: {supported}?")

    try:
        expires_on = date.fromisoformat(request.expiration)
    except ValueError:
        return Clarification(question="What is the expiration date in YYYY-MM-DD format?")

    if not today < expires_on <= today + timedelta(days=MAX_DURATION_DAYS):
        return Clarification(question=f"What future date within {MAX_DURATION_DAYS} days should access expire?")

    return ResolvedProposal(
        resource=resource.name,
        resource_id=resource.id,
        permission=permission,
        permission_id=resource.permissions[permission],
        purpose=request.purpose,
        expires_on=expires_on,
    )
