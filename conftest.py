import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    from app.main import create_app
    return TestClient(create_app())


@pytest.fixture
def login(client):
    def _login(email):
        body = {"email": email, "password": "password123"}
        client.post("/api/auth/register", json=body)
        token = client.post("/api/auth/login", json=body).json()["token"]
        return {"Authorization": f"Bearer {token}"}
    return _login
