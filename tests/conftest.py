# To define shared pytest fixtures
# Fixtures can be used by many test files without importing manually
import pytest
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

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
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