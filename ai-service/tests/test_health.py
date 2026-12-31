import pytest
from pydantic import ValidationError

from app import main
from app.config import Settings


def test_health_is_public_and_works_without_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("headers", [{}, {"X-Service-Key": "wrong"}])
def test_ready_rejects_missing_or_wrong_key(client, headers):
    assert client.get("/health/ready", headers=headers).status_code == 401


def test_ready_reports_database_down_without_details(client, auth_headers):
    response = client.get("/health/ready", headers=auth_headers)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


@pytest.mark.parametrize("table_exists, expected", [(True, 200), (False, 503)])
def test_ready_depends_on_chunks_table(client, auth_headers, monkeypatch, table_exists, expected):
    monkeypatch.setattr(main, "chunks_table_exists", lambda pool: table_exists)
    assert client.get("/health/ready", headers=auth_headers).status_code == expected


def test_api_docs_are_not_public(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_short_service_key_is_rejected_and_not_printed():
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, ai_service_key="short-secret")
    assert "short-secret" not in str(error.value)
