from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.main import app
from tests.conftest import PASSWORD, rec

SEARCH = {"provider": "fake", "country": "Pakistan", "city": "Lahore", "category": "Cafe", "max_results": 10}


def test_register_sets_secure_cookie_and_hides_password(anon):
    r = anon.post("/api/auth/register", json={"email": "  New@Example.COM ", "password": PASSWORD, "full_name": "New User"})
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "new@example.com" and "password" not in r.text and "hashed" not in r.text
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert anon.get("/api/auth/me").json()["full_name"] == "New User"


@pytest.mark.parametrize("payload", [
    {"email": "not-an-email", "password": PASSWORD},
    {"email": "a@example.com", "password": "short"},
    {"email": "a@example.com", "password": "x" * 200},
])
def test_register_validation(anon, payload):
    assert anon.post("/api/auth/register", json=payload).status_code == 422


def test_duplicate_email_rejected(client, anon):
    r = anon.post("/api/auth/register", json={"email": "A@example.com", "password": PASSWORD})
    assert r.status_code == 409


def test_registration_can_be_closed(anon, monkeypatch):
    monkeypatch.setattr(get_settings(), "allow_registration", False)
    assert anon.get("/api/auth/config").json() == {"registration_open": False}
    assert anon.post("/api/auth/register", json={"email": "z@example.com", "password": PASSWORD}).status_code == 403


def test_login_and_logout(client, anon):
    wrong = anon.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    unknown = anon.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "Incorrect email or password."}  # no account hints

    assert anon.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD}).status_code == 200
    assert anon.get("/api/auth/me").status_code == 200
    assert anon.post("/api/auth/logout").status_code == 204
    assert anon.get("/api/auth/me").status_code == 401


PROTECTED = ["/api/leads", "/api/stats", "/api/searches", "/api/exports", "/api/providers",
             "/api/ai/status", "/api/leads/1/notes", "/api/auth/me"]


@pytest.mark.parametrize("path", PROTECTED)
def test_protected_routes_require_sign_in(anon, path):
    assert anon.get(path).status_code == 401


def test_protected_writes_require_sign_in(anon):
    assert anon.post("/api/searches", json=SEARCH).status_code == 401
    assert anon.post("/api/exports", json={"format": "csv", "scope": "all"}).status_code == 401
    assert anon.patch("/api/leads/1", json={"verified": True}).status_code == 401
    assert anon.delete("/api/leads/1").status_code == 401
    assert anon.post("/api/leads/1/analyze").status_code == 401
    assert anon.get("/api/health").status_code == 200  # health stays public


def test_bad_and_expired_tokens_are_rejected(anon):
    secret = "test-only-secret-key-0123456789-abcdefghijklmnop"
    anon.cookies.set("maplead_session", "garbage")
    assert anon.get("/api/auth/me").status_code == 401
    expired = jwt.encode({"sub": "1", "tv": 0, "exp": datetime.now(timezone.utc) - timedelta(hours=1)}, secret, algorithm="HS256")
    forged = jwt.encode({"sub": "1", "tv": 0, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}, "wrong-key-wrong-key-wrong-key-wrong!!", algorithm="HS256")
    for token in (expired, forged):
        anon.cookies.set("maplead_session", token)
        assert anon.get("/api/auth/me").status_code == 401


def test_change_password_signs_out_other_sessions(client, anon):
    anon.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD})
    assert anon.get("/api/auth/me").status_code == 200

    assert client.post("/api/auth/change-password",
                       json={"current_password": "wrong-password", "new_password": "a-brand-new-password"}).status_code == 400
    assert client.post("/api/auth/change-password",
                       json={"current_password": PASSWORD, "new_password": "a-brand-new-password"}).status_code == 204

    assert client.get("/api/auth/me").status_code == 200  # this device stays signed in
    assert anon.get("/api/auth/me").status_code == 401  # the other one is signed out
    fresh = TestClient(app)
    assert fresh.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD}).status_code == 401
    assert fresh.post("/api/auth/login", json={"email": "a@example.com", "password": "a-brand-new-password"}).status_code == 200


def test_profile_update(client):
    assert client.patch("/api/auth/me", json={"full_name": "  Ali  "}).json()["full_name"] == "Ali"


def test_login_is_rate_limited(client, anon):
    codes = [anon.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-password"}).status_code
             for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429
    blocked = anon.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD})
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0


def test_costly_actions_are_rate_limited(client, fake):
    fake["fake"].records = [rec("Zq A", provider_place_id="a")]
    codes = [client.post("/api/searches", json=SEARCH).status_code for _ in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429


def test_users_cannot_see_each_others_data(client, make_client, fake):
    fake["fake"].records = [rec("Zq Private", provider_place_id="p1")]
    client.post("/api/searches", json=SEARCH)
    lead = client.get("/api/leads").json()["items"][0]

    other = make_client("b@example.com")
    assert other.get("/api/leads").json()["total"] == 0
    assert other.get("/api/stats").json()["total_leads"] == 0
    assert other.get("/api/searches").json() == []
    assert other.patch(f"/api/leads/{lead['id']}", json={"verified": True}).status_code == 404
    assert other.delete(f"/api/leads/{lead['id']}").status_code == 404
    assert other.get(f"/api/leads/{lead['id']}/notes").status_code == 404
    assert other.post(f"/api/leads/{lead['id']}/analyze").status_code in (400, 404)
    exported = other.post("/api/exports", json={"format": "csv", "scope": "selected", "lead_ids": [lead["id"]]})
    assert exported.status_code == 400  # nothing of theirs matches
    assert client.get("/api/leads").json()["total"] == 1  # untouched


def test_password_hashing():
    stored = hash_password("some-long-password")
    assert stored.startswith("scrypt$") and "some-long-password" not in stored
    assert verify_password("some-long-password", stored) and not verify_password("other", stored)
    assert hash_password("some-long-password") != stored  # random salt
    assert not verify_password("x", "not-a-hash")


def test_security_headers_and_cors(anon):
    r = anon.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["access-control-allow-credentials"] == "true"
    other = anon.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers
