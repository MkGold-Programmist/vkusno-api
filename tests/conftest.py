"""Тесты идут на отдельной временной базе, твоя база не меняется."""

import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DB_PATH"] = os.path.join(_tmp, "test.db")
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "")  # можно прогнать и на PostgreSQL
os.environ["POSTGRES_URL"] = ""
os.environ["SECRET_KEY"] = "test-secret-key-only-for-tests-0123456789"

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def api():
    with TestClient(app) as client:
        yield client


def _headers(api, email, password):
    r = api.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def alina(api):
    return _headers(api, "alina@example.com", "alina12345")


@pytest.fixture(scope="session")
def timur(api):
    return _headers(api, "timur@example.com", "timur12345")
