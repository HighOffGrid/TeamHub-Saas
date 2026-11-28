import os

os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["RATE_LIMIT_FAIL_OPEN"] = "true"

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.models.membership import Membership
from app.core.database import get_session
from app.main import app
from tests.auth.helpers import login, register
from tests.factories import make_user_payload


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@pytest.fixture(name="session")
def session_fixture():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def user_payload():
    return make_user_payload()


@pytest.fixture
def created_user(client, user_payload):
    response = register(client, user_payload)
    assert response.status_code in (200, 201), response.text
    return response.json()


@pytest.fixture
def access_token(client, user_payload, created_user):
    response = login(client, user_payload["email"], user_payload["password"])
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(access_token):
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
def other_user_payload():
    return make_user_payload(
        name="Other User",
        email=f"other_{uuid.uuid4().hex[:8]}@example.com",
        password="12345678",
    )


@pytest.fixture
def other_created_user(client, other_user_payload):
    response = register(client, other_user_payload)
    assert response.status_code in (200, 201), response.text
    return response.json()


@pytest.fixture
def other_access_token(client, other_user_payload, other_created_user):
    response = login(
        client,
        other_user_payload["email"],
        other_user_payload["password"],
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def other_user_headers(other_access_token):
    return {"Authorization": f"Bearer {other_access_token}"}


@pytest.fixture
def membership_factory(session):
    def create_membership(*, user_id: str, organization_id: str, role: str):
        membership = Membership(
            user_id=user_id,
            organization_id=organization_id,
            role=role,
        )
        session.add(membership)
        session.commit()
        session.refresh(membership)
        return membership

    return create_membership


@pytest.fixture
def fake_redis():
    class FakePipeline:
        def __init__(self, redis):
            self._redis = redis
            self._ops = []

        def __getattr__(self, name):
            method = getattr(self._redis, name)

            def queue(*args, **kwargs):
                self._ops.append((method, args, kwargs))
                return self

            return queue

        def execute(self):
            results = [method(*args, **kwargs) for method, args, kwargs in self._ops]
            self._ops = []
            return results

    class FakeRedis:
        def __init__(self):
            self.strings = {}
            self.sets = {}

        def pipeline(self, transaction=True):
            return FakePipeline(self)

        def incr(self, key):
            self.strings[key] = self.strings.get(key, 0) + 1
            return self.strings[key]

        def expire(self, key, seconds):
            return True

        def ttl(self, key):
            return 60

        def set(self, key, value, ex=None):
            self.strings[key] = value
            return True

        def get(self, key):
            return self.strings.get(key)

        def delete(self, *keys):
            removed = 0

            for key in keys:
                if key in self.strings:
                    del self.strings[key]
                    removed += 1

                if key in self.sets:
                    del self.sets[key]
                    removed += 1

            return removed

        def sadd(self, key, value):
            self.sets.setdefault(key, set()).add(value)
            return 1

        def srem(self, key, value):
            members = self.sets.get(key)

            if not members or value not in members:
                return 0

            members.remove(value)
            return 1

        def smembers(self, key):
            return set(self.sets.get(key, set()))

    return FakeRedis()


@pytest.fixture
def rate_limit_client(client, fake_redis, monkeypatch):
    from app.core.config import settings
    from app.routes import auth as auth_module

    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "RATE_LIMIT_FAIL_OPEN", True)

    monkeypatch.setattr(
        auth_module,
        "get_redis",
        lambda: fake_redis,
    )

    yield client

    monkeypatch.undo()