# To define shared pytest fixtures
# Fixtures can be used by many test files without importing manually
import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.resource import Resource


@pytest.fixture(scope="session") # test engine & tables are created once per test session
def test_engine():
    dev_url = make_url(settings.database_url)
    test_url = make_url(settings.test_database_url)

    if (
        test_url.get_backend_name() != "postgresql"
        or test_url.database != "askcess_test"
        or test_url.host not in {"localhost", "127.0.0.1", "::1"}
        or test_url.database == dev_url.database
    ):
        pytest.fail("Integration tests require the local askcess_test database.")

    engine = create_engine(test_url)
    try:
        expected_heads = set(
            ScriptDirectory.from_config(Config("alembic.ini")).get_heads()
        )
        with engine.connect() as connection:
            if connection.scalar(text("SELECT current_database()")) != "askcess_test":
                pytest.fail("Connected to an unexpected database.")
            current_heads = set(
                MigrationContext.configure(connection).get_current_heads()
            )
            if current_heads != expected_heads:
                pytest.fail("The test database is not at Alembic head.")
        yield engine
    finally:
        engine.dispose()

@pytest.fixture
def db_session(test_engine):
    with test_engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(
                bind=connection,
                autoflush=False,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            transaction.rollback()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)