"""Checks that a request really comes from our Express backend."""

import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.config import Settings, get_settings


def require_service_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_service_key: Annotated[str, Header()] = "",
) -> None:
    expected = settings.ai_service_key.get_secret_value()
    # compare_digest takes the same time wherever the first wrong character is,
    # so an attacker cannot guess the key by measuring response times.
    if not secrets.compare_digest(x_service_key.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid service key")
