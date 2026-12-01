from app.core.config import settings


def _preflight(client, origin, headers="content-type"):
    return client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": headers,
        },
    )


def test_cors_allows_configured_origin(client):
    origin = settings.ALLOWED_ORIGINS[0]
    response = _preflight(client, origin)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_cors_rejects_unknown_origin(client):
    response = _preflight(client, "https://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_rejects_unlisted_header(client):
    response = _preflight(client, settings.ALLOWED_ORIGINS[0], headers="x-evil")

    assert response.status_code == 400
