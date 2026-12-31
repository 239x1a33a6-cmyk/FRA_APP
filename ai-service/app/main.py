"""FRA Assistant AI service. Only the Express backend should call it."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request, status
from psycopg_pool import PoolTimeout
from pydantic import BaseModel, Field

from app.agent import CheckOutcome, check_claim
from app.answering import Answer, answer_question
from app.config import get_settings
from app.db import chunks_table_exists, create_pool
from app.llm import LLMError, LLMLimitError
from app.security import require_service_key

logger = logging.getLogger("uvicorn.error")


class HealthResponse(BaseModel):
    status: str


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class CheckClaimRequest(BaseModel):
    claim_id: str = Field(pattern=r"^[0-9a-f]{24}$")
    check_id: str = Field(pattern=r"^[0-9a-f]{24}$")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Runs once at startup (before yield) and once at shutdown (after yield)."""
    settings = get_settings()
    app.state.pool = create_pool(settings.database_url.get_secret_value())
    app.state.pool.open(wait=False)  # start even if the database is briefly down
    yield
    app.state.pool.close()


# The service URL is public on Render, so the API docs pages are turned off.
app = FastAPI(
    title="FRA Assistant", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
)


@app.get("/health")
def health() -> HealthResponse:
    """Is the process running? Public, because Render calls it."""
    return HealthResponse(status="ok")


@app.get("/health/ready", dependencies=[Depends(require_service_key)])
def ready(request: Request) -> HealthResponse:
    """Can we do real work? Checks the database and the chunks table."""
    try:
        table_exists = chunks_table_exists(request.app.state.pool)
    except (psycopg.Error, PoolTimeout) as error:
        logger.error("Database check failed: %s", type(error).__name__)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Database unavailable"
        ) from error
    if not table_exists:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Database is not set up: run scripts.setup_db"
        )
    return HealthResponse(status="ready")


@app.post("/ask", dependencies=[Depends(require_service_key)])
def ask(body: AskRequest, request: Request) -> Answer:
    """Answer a question about the Forest Rights Act, with sources."""
    try:
        return answer_question(request.app.state.pool, body.question)
    except LLMLimitError as error:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "The free AI limit has been reached. Try again later."
        ) from error
    except LLMError as error:
        logger.error("LLM failed: %s", error)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The AI model is unavailable. Try again soon."
        ) from error
    except (psycopg.Error, PoolTimeout) as error:
        logger.error("Search failed: %s", type(error).__name__)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Database unavailable"
        ) from error


@app.post("/check-claim", dependencies=[Depends(require_service_key)])
def check(body: CheckClaimRequest, request: Request) -> CheckOutcome:
    """Run the Claim Checker agent. It saves a draft and never changes the claim."""
    return check_claim(request.app.state.pool, body.claim_id, body.check_id)
