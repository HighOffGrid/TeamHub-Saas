import uuid


def unique_email():
    return f"test_{uuid.uuid4().hex[:8]}@example.com"


DEFAULT_TEST_PASSWORD = "Str0ng-Pass-2026"


def make_user_payload(
    *,
    name="Test User",
    email=None,
    password=DEFAULT_TEST_PASSWORD,
):
    return {
        "name": name,
        "email": email or unique_email(),
        "password": password,
    }
