"""Calls the protected internal routes of the Express backend."""

import httpx

from app.config import get_settings

TIMEOUT_SECONDS = 15


class BackendError(Exception):
    """Express could not be reached, or refused the request."""


def _request(method: str, path: str, body: dict | None = None) -> dict:
    settings = get_settings()
    try:
        response = httpx.request(
            method,
            f"{settings.backend_url}/api/internal{path}",
            headers={"X-Service-Key": settings.ai_service_key.get_secret_value()},
            json=body,
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise BackendError(f"{method} {path.split('/')[1]}: {type(error).__name__}") from error


def fetch_claim(claim_id: str) -> dict:
    return _request("GET", f"/claims/{claim_id}")


def save_draft(check_id: str, draft: dict) -> None:
    _request("POST", f"/claim-checks/{check_id}/draft", draft)
