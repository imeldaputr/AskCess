# To define shared pytest fixtures
# Fixtures can be used by many test files without importing manually
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.resource import Resource


@pytest.fixture(scope="session") # test engine & tables are created once per test session
def test_engine():
    engine = create_engine(settings.test_database_url)

    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option(
        "sqlalchemy.url",
        settings.test_database_url.replace("%", "%%"),
    )

    # Schema is created from migration history, not from models
    command.upgrade(alembic_cfg, "head") # apply migrations to the test database

    yield engine

    command.downgrade(alembic_cfg, "base") # revert migrations after tests are done
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    db = TestingSessionLocal()

    yield db

    db.rollback()
    db.execute(delete(Resource))
    db.commit()
    db.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db # replace app's normal db dependency with the test db session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()