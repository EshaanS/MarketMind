import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db import get_db
from app.main import app

# For tests that don't touch the database.
plain_client = TestClient(app)


@pytest.fixture
def db_down():
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = lambda: BrokenSession()
    yield
    app.dependency_overrides.clear()


def test_health_ok_with_real_db(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "db": "ok"}


def test_health_reports_db_down(db_down):
    res = plain_client.get("/health")
    assert res.status_code == 503
    assert res.json() == {"status": "degraded", "db": "down"}


def test_cors_allows_web_origin():
    res = plain_client.options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert res.headers["access-control-allow-origin"] == "http://localhost:3000"
