def register(client, payload):
    return client.post("/api/v1/auth/register", json=payload)


def login(client, email, password):
    return client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )


def refresh(client, refresh_token):
    return client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )


def logout(client, refresh_token):
    return client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )


def me(client, token):
    return client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
