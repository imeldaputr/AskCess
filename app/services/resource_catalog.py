from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.resource import Resource
from app.models.resource_permission import ResourcePermission


@dataclass
class CatalogResource:
    name: str
    permissions: set[str] = field(default_factory=set)


def find_active_resources(db: Session, name: str) -> list[CatalogResource]:
    # Keep resources with no permissions and detect duplicates before checking permission.
    matching_resources = (
        select(Resource.id, Resource.name)
        .where(Resource.is_active.is_(True), func.lower(Resource.name) == func.lower(name))
        .order_by(Resource.id)
        .limit(2)
        .subquery()
    )
    statement = select(
        matching_resources.c.id, matching_resources.c.name, ResourcePermission.name
    ).outerjoin(ResourcePermission, ResourcePermission.resource_id == matching_resources.c.id)

    resources: dict[int, CatalogResource] = {}
    for resource_id, resource_name, permission_name in db.execute(statement):
        resource = resources.setdefault(resource_id, CatalogResource(resource_name))
        if permission_name is not None:
            resource.permissions.add(permission_name)
    return list(resources.values())
