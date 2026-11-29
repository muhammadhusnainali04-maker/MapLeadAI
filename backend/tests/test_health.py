from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.database.session import get_db
from app.main import app

client = TestClient(app)


def test_root_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_api_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "MapLead AI"


def test_database_health_with_real_database():
    r = client.get("/api/health/db")
    assert r.status_code == 200
    assert r.json()["database"] == "sqlite"


class _BrokenSession:
    def execute(self, *_args, **_kwargs):
        raise OperationalError("SELECT", {}, Exception("secret-host-details"))


def test_database_health_when_database_is_down():
    app.dependency_overrides[get_db] = lambda: _BrokenSession()
    try:
        r = client.get("/api/health/db")
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 503
    assert r.json() == {"detail": "Database unavailable"}
    assert "secret" not in r.text
