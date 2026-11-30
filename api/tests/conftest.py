"""Test setup: point the app at a separate database before anything imports app.db.

Tests that need Postgres use the `db` or `client` fixtures; they are skipped with a hint
when Postgres is not running. Pure unit tests (e.g. the checks) need neither.
"""

import os

from sqlalchemy.engine import make_url

from app.config import get_settings

# Must run before app.db is imported (it builds the engine at import time).
_dev_url = make_url(get_settings().database_url)
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    _dev_url.set(database=f"{_dev_url.database}_test").render_as_string(hide_password=False),
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("GEMINI_API_KEY", "test-key")
get_settings.cache_clear()

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

TABLES = "check_results, runs, briefs, prompt_versions"
API_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _create_database_if_missing(url_str: str) -> None:
    url = make_url(url_str)
    admin = create_engine(
        url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        connect_args={"connect_timeout": 3},
    )
    try:
        with admin.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    finally:
        admin.dispose()


@pytest.fixture(scope="session")
def test_database() -> None:
    try:
        _create_database_if_missing(TEST_DATABASE_URL)
    except OperationalError:
        pytest.skip("Postgres not running (docker compose up -d)")
    config = Config(os.path.join(API_DIR, "alembic.ini"))
    config.set_main_option("script_location", os.path.join(API_DIR, "migrations"))
    command.upgrade(config, "head")


def _truncate() -> None:
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} CASCADE"))


@pytest.fixture
def db(test_database):
    with SessionLocal() as session:
        yield session
    _truncate()


@pytest.fixture
def client(test_database):
    with TestClient(app) as c:  # the context manager runs the lifespan
        yield c
    _truncate()
