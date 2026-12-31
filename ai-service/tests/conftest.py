"""Shared test setup. Tests never read your real .env or Supabase database."""

import os

TEST_KEY = "test-key-that-is-at-least-32-characters"

# Environment variables win over .env. Port 1 has no database, so by default
# the tests run in "database is down" mode.
os.environ["AI_SERVICE_KEY"] = TEST_KEY
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["DATABASE_URL"] = "postgresql://nobody@127.0.0.1:1/none"

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers():
    return {"X-Service-Key": TEST_KEY}
