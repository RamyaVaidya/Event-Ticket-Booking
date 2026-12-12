BODY = {"email": "a@example.com", "password": "password123"}


def test_register_then_login(client):
    assert client.post("/api/auth/register", json=BODY).status_code == 201
    assert "token" in client.post("/api/auth/login", json=BODY).json()


def test_duplicate_email_and_wrong_password_rejected(client):
    client.post("/api/auth/register", json=BODY)
    assert client.post("/api/auth/register", json=BODY).status_code == 409
    bad = {**BODY, "password": "wrongpassword"}
    assert client.post("/api/auth/login", json=bad).status_code == 401
