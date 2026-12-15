from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.resource import Resource
from app.schemas.resource import ResourceCreate, ResourceUpdate


def get_resources(db: Session) -> list[Resource]:
    statement = select(Resource).where(Resource.is_active.is_(True))
    return list(db.scalars(statement).all())


def get_resource(db: Session, resource_id: int) -> Resource | None:
    statement = select(Resource).where(
        Resource.id == resource_id,
        Resource.is_active.is_(True),
    )
    return db.scalar(statement)


def create_resource(db: Session, data: ResourceCreate) -> Resource:
    resource = Resource(**data.model_dump())

    db.add(resource)
    db.commit()
    db.refresh(resource)

    return resource


def update_resource(
        db: Session,
        resource: Resource,
        data: ResourceUpdate,
) -> Resource:
    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(resource, field, value)

    db.commit()
    db.refresh(resource)

    return resource


def deactivate_resource(db: Session, resource: Resource) -> None:
    resource.is_active = False
    db.commit()