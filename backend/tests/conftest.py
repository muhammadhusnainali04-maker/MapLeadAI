import os
import tempfile

# Tests use their own throwaway SQLite file. These must be set before the app is imported.
_TMP = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db".replace("\\", "/")
os.environ["SECRET_KEY"] = "test-only-secret-key-0123456789-abcdefghijklmnop"
os.environ["ENVIRONMENT"] = "development"
os.environ["ALLOW_REGISTRATION"] = "true"
for _name in ("GROQ_API_KEY", "GOOGLE_PLACES_API_KEY", "OUTSCRAPER_API_KEY"):
    os.environ[_name] = ""

from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core import rate_limit  # noqa: E402
from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas.business import BusinessRecord  # noqa: E402
from app.services.providers import registry  # noqa: E402
from app.services.providers.base import BusinessDataProvider, ProviderError  # noqa: E402

PASSWORD = "correct-horse-battery"


@pytest.fixture(scope="session", autouse=True)
def migrated():
    root = Path(__file__).resolve().parents[1]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean():
    rate_limit.reset()
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def make_client():
    """Factory: a signed-in client for the given email (each has its own cookie jar)."""
    def _make(email="a@example.com"):
        c = TestClient(app)
        r = c.post("/api/auth/register", json={"email": email, "password": PASSWORD})
        assert r.status_code == 201, r.text
        return c
    return _make


@pytest.fixture
def client(make_client):
    return make_client("a@example.com")


@pytest.fixture
def anon():
    return TestClient(app)


def rec(name, **kw) -> BusinessRecord:
    return BusinessRecord(provider=kw.pop("provider", "fake"), name=name,
                          collected_at=datetime.now(timezone.utc), **kw)


class FakeProvider(BusinessDataProvider):
    env_var = "FAKE_KEY"
    max_results_limit = 50
    policy_note = ""

    def __init__(self, name="fake", records=None, error=None, storage=True):
        super().__init__(api_key="x")
        self.name, self.label = name, name.title()
        self.allows_storage = self.allows_export = storage
        self.records, self.error = records or [], error

    def search(self, query):
        if self.error:
            raise ProviderError(self.error)
        return self.records[: query.max_results]


@pytest.fixture
def fake(monkeypatch):
    """Registers fake providers. These exist only inside tests."""
    providers = {"fake": FakeProvider("fake"), "nostore": FakeProvider("nostore", storage=False)}
    monkeypatch.setattr(registry, "_providers", lambda: providers)
    return providers
