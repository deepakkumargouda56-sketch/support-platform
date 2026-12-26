import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models, ratelimit  # models registers the tables
from app.database import Base, get_db, settings
from app.main import app

test_url = settings.database_url.rsplit("/", 1)[0] + "/support_test"
engine = create_engine(test_url)
TestSession = sessionmaker(bind=engine)


def override_get_db():
    with TestSession() as db:
        yield db


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)  # test database only
    Base.metadata.create_all(engine)
    ratelimit.hits.clear()
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def login(client, email, password="test12345"):
    res = client.post("/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def register(client, name, email):
    data = {"company_name": name, "email": email, "password": "test12345"}
    assert client.post("/auth/register", json=data).status_code == 201
    return login(client, email)


def test_company_cannot_see_another_companys_users(client):
    register(client, "Company A", "a@example.com")
    b = register(client, "Company B", "b@example.com")

    res = client.get("/users", headers=b)

    assert [u["email"] for u in res.json()] == ["b@example.com"]


def test_duplicate_email_is_rejected(client):
    register(client, "Company A", "a@example.com")
    data = {"company_name": "Again", "email": "a@example.com", "password": "test12345"}

    assert client.post("/auth/register", json=data).status_code == 409


def test_agent_cannot_add_agents(client):
    admin = register(client, "Company A", "a@example.com")
    agent_data = {"email": "agent@example.com", "password": "test12345"}
    client.post("/users/agents", json=agent_data, headers=admin)
    agent = login(client, "agent@example.com")

    res = client.post(
        "/users/agents",
        json={"email": "other@example.com", "password": "test12345"},
        headers=agent,
    )

    assert res.status_code == 403


def test_protected_route_needs_a_token(client):
    assert client.get("/tickets").status_code in (401, 403)


def test_login_is_rate_limited(client):
    wrong = {"email": "nobody@example.com", "password": "wrongpass"}
    for _ in range(5):
        assert client.post("/auth/login", json=wrong).status_code == 401

    assert client.post("/auth/login", json=wrong).status_code == 429