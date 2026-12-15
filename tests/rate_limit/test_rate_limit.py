from redis.exceptions import RedisError

from tests.auth.helpers import login, register
from tests.factories import make_user_payload


def test_register_rate_limit_blocks_after_limit(
    rate_limit_client,
    monkeypatch,
):
    import app.core.rate_limit as rate_limit_module

    monkeypatch.setattr(rate_limit_module.time, "time", lambda: 1_000_000_000.0)

    payload = make_user_payload()

    for _ in range(3):
        response = register(rate_limit_client, payload)
        assert response.status_code in (200, 201, 409), response.text

    blocked = register(rate_limit_client, payload)

    assert blocked.status_code == 429, blocked.text
    assert blocked.json()["detail"]["message"] == "Limite de taxa excedido"
    assert blocked.json()["detail"]["policy"] == "register"


def test_login_rate_limit_blocks_after_limit(
    rate_limit_client,
    monkeypatch,
):
    import app.core.rate_limit as rate_limit_module

    monkeypatch.setattr(rate_limit_module.time, "time", lambda: 1_000_000_000.0)

    payload = make_user_payload()

    register_response = register(rate_limit_client, payload)
    assert register_response.status_code in (200, 201), register_response.text

    for _ in range(5):
        response = login(
            rate_limit_client,
            payload["email"],
            payload["password"],
        )
        assert response.status_code == 200, response.text

    blocked = login(
        rate_limit_client,
        payload["email"],
        payload["password"],
    )

    assert blocked.status_code == 429, blocked.text
    assert blocked.json()["detail"]["message"] == "Limite de taxa excedido"
    assert blocked.json()["detail"]["policy"] == "login"


def test_rate_limit_fail_open_on_redis_error(
    rate_limit_client,
    monkeypatch,
):
    from app.routes import auth as auth_module

    class BrokenRedis:
        def incr(self, key):
            raise RedisError("Redis down")

        def expire(self, key, seconds):
            raise RedisError("Redis down")

        def ttl(self, key):
            raise RedisError("Redis down")

    monkeypatch.setattr(
        auth_module,
        "get_redis",
        lambda: BrokenRedis(),
    )

    payload = make_user_payload()

    response = register(rate_limit_client, payload)

    assert response.status_code in (200, 201), response.text
