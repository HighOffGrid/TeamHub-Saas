import pytest

from tests.auth.helpers import register
from tests.factories import make_user_payload


@pytest.mark.parametrize(
    "password",
    [
        "short1",
        "aaaaaaaa",
        "12345678",
        "password",
    ],
)
def test_register_rejects_weak_passwords(client, password):
    response = register(client, make_user_payload(password=password))

    assert response.status_code == 422, response.text


def test_register_rejects_password_containing_email_name(client):
    payload = make_user_payload(email="iagosena@example.com", password="iagosena-2026")

    response = register(client, payload)

    assert response.status_code == 422, response.text


def test_register_accepts_strong_password(client):
    response = register(client, make_user_payload())

    assert response.status_code in (200, 201), response.text
