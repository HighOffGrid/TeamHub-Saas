def test_register_missing_name_returns_portuguese_message(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "12345678"},
    )

    assert response.status_code == 422, response.text
    messages = [e["msg"] for e in response.json()["detail"]]
    assert "Campo obrigatório" in messages
