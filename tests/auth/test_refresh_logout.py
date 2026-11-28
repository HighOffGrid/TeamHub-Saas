from tests.auth.helpers import login, logout, me, refresh, register
from tests.factories import make_user_payload


def test_login_returns_refresh_token(
    client,
    user_payload,
):
    register_response = register(client, user_payload)
    assert register_response.status_code in (200, 201), register_response.text

    login_response = login(
        client,
        user_payload["email"],
        user_payload["password"],
    )

    assert login_response.status_code == 200, login_response.text
    data = login_response.json()

    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"


def test_refresh_rotates_token(
    client,
    user_payload,
):
    register_response = register(client, user_payload)
    assert register_response.status_code in (200, 201), register_response.text

    login_response = login(
        client,
        user_payload["email"],
        user_payload["password"],
    )
    assert login_response.status_code == 200, login_response.text

    old_refresh_token = login_response.json()["refresh_token"]

    refresh_response = refresh(client, old_refresh_token)
    assert refresh_response.status_code == 200, refresh_response.text

    new_tokens = refresh_response.json()

    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]
    assert new_tokens["refresh_token"] != old_refresh_token

    reused = refresh(client, old_refresh_token)
    assert reused.status_code == 401, reused.text


def test_logout_revokes_refresh_token(
    client,
    user_payload,
):
    register_response = register(client, user_payload)
    assert register_response.status_code in (200, 201), register_response.text

    login_response = login(
        client,
        user_payload["email"],
        user_payload["password"],
    )
    assert login_response.status_code == 200, login_response.text

    refresh_token = login_response.json()["refresh_token"]

    logout_response = logout(client, refresh_token)
    assert logout_response.status_code == 204, logout_response.text

    refresh_after_logout = refresh(client, refresh_token)
    assert refresh_after_logout.status_code == 401, refresh_after_logout.text


def test_access_token_still_works_after_refresh(
    client,
    user_payload,
):
    register_response = register(client, user_payload)
    assert register_response.status_code in (200, 201), register_response.text

    login_response = login(
        client,
        user_payload["email"],
        user_payload["password"],
    )
    assert login_response.status_code == 200, login_response.text

    old_access_token = login_response.json()["access_token"]
    old_refresh_token = login_response.json()["refresh_token"]

    refresh_response = refresh(client, old_refresh_token)
    assert refresh_response.status_code == 200, refresh_response.text

    me_response = me(client, old_access_token)
    assert me_response.status_code == 200, me_response.text