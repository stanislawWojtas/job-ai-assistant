import uuid
from collections.abc import Callable, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine
from app.main import app
from app.models.user import User

# Every test user gets this prefix so cleanup never touches real data
TEST_EMAIL_PREFIX = "pytest_"
TEST_PASSWORD = "secret123"

engine.echo = False


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(autouse=True)
def cleanup_test_users() -> Generator[None, None, None]:
    yield
    # ORM delete (not bulk DELETE) so relationship cascades remove job offers etc.
    with SessionLocal() as session:
        for user in session.scalars(select(User).where(User.email.like(f"{TEST_EMAIL_PREFIX}%"))):
            session.delete(user)
        session.commit()


@pytest.fixture
def make_email() -> Callable[[], str]:
    return lambda: f"{TEST_EMAIL_PREFIX}{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture
def registered_user(client: TestClient, make_email: Callable[[], str]) -> dict:
    email = make_email()
    response = client.post("/auth/register", json={"email": email, "password": TEST_PASSWORD})
    assert response.status_code == 201
    return {"email": email, "password": TEST_PASSWORD, "id": response.json()["id"]}


@pytest.fixture
def auth_headers(client: TestClient, registered_user: dict) -> dict:
    response = client.post(
        "/auth/login",
        data={"username": registered_user["email"], "password": registered_user["password"]},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
