import uuid

import pytest

from app.core.rate_limit import LOGIN_ACCOUNT_LIMIT


@pytest.fixture
def account_limit_client(rate_limit_client, monkeypatch):
    from app.routes import auth as auth_module

    monkeypatch.setattr(
        auth_module,
        "enforce_rate_limit",
        lambda *args, **kwargs: None,
    )

    yield rate_limit_client

    monkeypatch.undo()


def _register(client, email):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Limit User",
            "email": email,
            "password": "StrongPass123!",
        },
    )
    assert response.status_code in (200, 201), response.text
    return response.json()


def _login(client, email, password="WrongPassword123!"):
    return client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )


def test_blocks_after_limit_failed_attempts(account_limit_client):
    email = f"limit_{uuid.uuid4().hex[:8]}@example.com"
    _register(account_limit_client, email)

    for _ in range(LOGIN_ACCOUNT_LIMIT.limit):
        response = _login(account_limit_client, email)
        assert response.status_code == 401, response.text

    blocked = _login(account_limit_client, email)
    assert blocked.status_code == 429, blocked.text
    assert blocked.json()["detail"] == "Muitas tentativas de login com falha"
    assert blocked.headers["Retry-After"] == str(LOGIN_ACCOUNT_LIMIT.window_seconds)


def test_reset_after_successful_login(account_limit_client):
    email = f"reset_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPass123!"

    _register(account_limit_client, email)

    for _ in range(LOGIN_ACCOUNT_LIMIT.limit - 1):
        assert _login(account_limit_client, email).status_code == 401

    success = _login(account_limit_client, email, password)
    assert success.status_code == 200, success.text

    for _ in range(LOGIN_ACCOUNT_LIMIT.limit - 1):
        assert _login(account_limit_client, email).status_code == 401


def test_counts_are_per_email(account_limit_client):
    first = f"first_{uuid.uuid4().hex[:8]}@example.com"
    second = f"second_{uuid.uuid4().hex[:8]}@example.com"

    _register(account_limit_client, first)
    _register(account_limit_client, second)

    for _ in range(LOGIN_ACCOUNT_LIMIT.limit):
        assert _login(account_limit_client, first).status_code == 401

    assert _login(account_limit_client, first).status_code == 429
    assert _login(account_limit_client, second).status_code == 401


def test_successful_login_does_not_count_as_failure(account_limit_client):
    email = f"clean_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPass123!"

    _register(account_limit_client, email)

    for _ in range(LOGIN_ACCOUNT_LIMIT.limit):
        response = _login(account_limit_client, email, password)
        assert response.status_code == 200, response.text


def test_disabled_limit_does_not_block(client):
    email = f"disabled_{uuid.uuid4().hex[:8]}@example.com"
    _register(client, email)

    for _ in range(LOGIN_ACCOUNT_LIMIT.limit + 1):
        response = _login(client, email)
        assert response.status_code == 401, response.text
