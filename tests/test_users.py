import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from aibi.main import app
from aibi.repo import user_repo
from aibi.setting import Settings
from aibi.util.security import hash_password, verify_password

client = TestClient(app)


def login(user, password, role):
    return client.post("/login", json={"username": user, "password": password, "role": role})


def bearer(user, password, role):
    return {"Authorization": f"Bearer {login(user, password, role).json()['token']}"}


@pytest.fixture
def accounts(monkeypatch):
    monkeypatch.setattr(Settings, "AUTH_REQUIRED", True)
    user_repo.create("boss", "admin-pass-1", "admin")
    user_repo.create("east", "viewer-pass-1", "viewer", "East")


def test_passwords_are_hashed_and_salted():
    first, second = hash_password("same-password"), hash_password("same-password")
    assert first != second and first.startswith("scrypt$") and "same-password" not in first
    assert verify_password("same-password", first) and not verify_password("other", first)


def test_database_never_holds_the_plain_password(accounts):
    with user_repo.engine().connect() as conn:
        stored = conn.execute(text("SELECT password_hash FROM users")).scalars().all()
    assert stored and all(h.startswith("scrypt$") for h in stored)
    assert not any("pass-1" in h for h in stored)


def test_role_must_match_the_account(accounts):
    assert login("east", "viewer-pass-1", "admin").status_code == 403  # a viewer cannot log in as admin
    assert login("boss", "admin-pass-1", "viewer").status_code == 403
    assert login("east", "viewer-pass-1", "viewer").status_code == 200
    assert login("nobody", "whatever-1", "viewer").status_code == 401


def test_only_admins_manage_accounts(accounts):
    new = {"username": "west", "password": "west-pass-1", "role": "viewer", "region": "West"}
    assert client.post("/users", json=new, headers=bearer("east", "viewer-pass-1", "viewer")).status_code == 403
    assert client.get("/users", headers=bearer("east", "viewer-pass-1", "viewer")).status_code == 403
    admin = bearer("boss", "admin-pass-1", "admin")
    assert client.post("/users", json=new, headers=admin).status_code == 201
    listing = client.get("/users", headers=admin).json()
    assert {u["username"] for u in listing} == {"boss", "east", "west"}
    assert not any("password" in key for u in listing for key in u)
    assert login("west", "west-pass-1", "viewer").status_code == 200


def test_account_rules(accounts):
    admin = bearer("boss", "admin-pass-1", "admin")
    base = {"username": "newuser", "password": "good-pass-1", "role": "viewer", "region": "West"}
    for change in ({"password": "short"}, {"region": None}, {"username": "East"}, {"username": "a b"}):
        assert client.post("/users", json={**base, **change}, headers=admin).status_code == 400
