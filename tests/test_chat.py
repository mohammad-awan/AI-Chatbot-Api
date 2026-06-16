def register_and_login(client):
    register_payload = {
        "first_name": "Ali",
        "last_name": "Khan",
        "email": "chat@example.com",
        "password": "password123",
    }

    client.post("/auth/register", json=register_payload)

    login_response = client.post(
        "/auth/login",
        json={
            "email": "chat@example.com",
            "password": "password123",
        },
    )

    return login_response.json()["access_token"]


def test_create_chat(client, monkeypatch):
    def fake_generate_ai_response(message: str) -> str:
        return f"Mock AI response to: {message}"

    monkeypatch.setattr(
        "app.routes.chat.generate_ai_response",
        fake_generate_ai_response,
    )

    token = register_and_login(client)

    response = client.post(
        "/chat",
        json={
            "message": "Hello AI",
        },
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["user_message"] == "Hello AI"
    assert data["ai_response"] == "Mock AI response to: Hello AI"
    assert "chat_id" in data


def test_get_chat_history(client, monkeypatch):
    def fake_generate_ai_response(message: str) -> str:
        return "Mock response"

    monkeypatch.setattr(
        "app.routes.chat.generate_ai_response",
        fake_generate_ai_response,
    )

    token = register_and_login(client)

    client.post(
        "/chat",
        json={
            "message": "First message",
        },
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    response = client.get(
        "/chat/history",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_message"] == "First message"
    assert data[0]["ai_response"] == "Mock response"


def test_delete_chat(client, monkeypatch):
    def fake_generate_ai_response(message: str) -> str:
        return "Mock response"

    monkeypatch.setattr(
        "app.routes.chat.generate_ai_response",
        fake_generate_ai_response,
    )

    token = register_and_login(client)

    create_response = client.post(
        "/chat",
        json={
            "message": "Delete me",
        },
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    chat_id = create_response.json()["chat_id"]

    delete_response = client.delete(
        f"/chat/{chat_id}",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert delete_response.status_code == 204

    history_response = client.get(
        "/chat/history",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert history_response.status_code == 200
    assert history_response.json() == []


def test_chat_requires_auth(client):
    response = client.post(
        "/chat",
        json={
            "message": "Hello",
        },
    )

    assert response.status_code == 401


def test_history_requires_auth(client):
    response = client.get("/chat/history")

    assert response.status_code == 401


def test_delete_chat_requires_auth(client):
    response = client.delete("/chat/1")

    assert response.status_code == 401