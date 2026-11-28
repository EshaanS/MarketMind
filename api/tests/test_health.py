import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db import engine, get_db
from app.main import app

client = TestClient(app)


def _db_reachable() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.fixture
def db_down():
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = lambda: BrokenSession()
    yield
    app.dependency_overrides.clear()


@pytest.mark.skipif(not _db_reachable(), reason="Postgres not running (docker compose up -d)")
def test_health_ok_with_real_db():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "db": "ok"}


def test_health_reports_db_down(db_down):
    res = client.get("/health")
    assert res.status_code == 503
    assert res.json() == {"status": "degraded", "db": "down"}


def test_cors_allows_web_origin():
    res = client.options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert res.headers["access-control-allow-origin"] == "http://localhost:3000"
