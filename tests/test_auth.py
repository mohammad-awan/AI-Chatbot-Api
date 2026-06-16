def test_register_user(client):
    response = client.post(
        "/auth/register",
        json={
            "first_name": "Ali",
            "last_name": "Khan",
            "email": "test@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["first_name"] == "Ali"
    assert data["last_name"] == "Khan"
    assert data["email"] == "test@example.com"
    assert "id" in data
    assert "created_at" in data


def test_register_duplicate_email(client):
    payload = {
        "first_name": "Ali",
        "last_name": "Khan",
        "email": "test@example.com",
        "password": "password123",
    }

    client.post("/auth/register", json=payload)

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 400
    assert response.json()["detail"] == "Email is already registered."


def test_login_user(client):
    register_payload = {
        "first_name": "Ali",
        "last_name": "Khan",
        "email": "test@example.com",
        "password": "password123",
    }

    client.post("/auth/register", json=register_payload)

    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_password(client):
    client.post(
        "/auth/register",
        json={
            "first_name": "Ali",
            "last_name": "Khan",
            "email": "test@example.com",
            "password": "password123",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_get_me(client):
    client.post(
        "/auth/register",
        json={
            "first_name": "Ali",
            "last_name": "Khan",
            "email": "test@example.com",
            "password": "password123",
        },
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "password123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["first_name"] == "Ali"
    assert data["last_name"] == "Khan"
    assert data["email"] == "test@example.com"


def test_get_me_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401