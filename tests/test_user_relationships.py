import pytest
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from app.models.resource import Resource
from app.models.user import User


def test_manager_and_owner_relationships(db_session):
    manager = User(email="manager@example.test", full_name="Test Manager")
    employee = User(
        email="employee@example.test", full_name="Test Employee", manager=manager
    )
    resource = Resource(
        name="Owned Resource", description="A test resource.", owner=manager
    )
    db_session.add_all([employee, resource])
    db_session.flush()
    manager_id, employee_id, resource_id = manager.id, employee.id, resource.id
    db_session.expire_all()

    assert db_session.get(User, employee_id).manager.id == manager_id
    assert db_session.get(Resource, resource_id).owner.id == manager_id
    assert [user.id for user in manager.direct_reports] == [employee_id]
    assert [item.id for item in manager.owned_resources] == [resource_id]

    db_session.execute(delete(User.__table__).where(User.id == manager_id))
    db_session.expire_all()

    assert db_session.get(User, employee_id).manager_id is None
    assert db_session.get(Resource, resource_id).owner_user_id is None


def test_user_email_is_unique_ignoring_case(db_session):
    db_session.add(User(email="employee@example.test", full_name="First Employee"))
    db_session.flush()
    db_session.add(User(email="Employee@example.test", full_name="Second Employee"))

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert error.value.orig.diag.constraint_name == "uq_users_email_lower"


def test_user_cannot_manage_themselves(db_session):
    user = User(email="employee@example.test", full_name="Test Employee")
    db_session.add(user)
    db_session.flush()
    user.manager_id = user.id

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert error.value.orig.diag.constraint_name == "ck_users_no_self_manager"
