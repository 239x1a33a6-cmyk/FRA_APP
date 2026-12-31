"""The only file that talks to the LLM provider."""

from dataclasses import dataclass
from functools import lru_cache
from typing import TypeVar

from openai import BadRequestError, OpenAI, OpenAIError, RateLimitError
from pydantic import BaseModel, ValidationError

from app.config import get_settings

MAX_OUTPUT_TOKENS = 1500  # includes the tokens the model spends on reasoning

# Groq's codes for "the model wrote a tool call that cannot be used".
INVALID_CALL_CODES = {"tool_use_failed", "output_parse_failed"}

Reply = TypeVar("Reply", bound=BaseModel)


class LLMError(Exception):
    """The model could not be reached, or its reply was not usable."""


class LLMLimitError(LLMError):
    """The free request or token limit is used up."""


class BadToolCall(Exception):
    """The provider refused the model's tool call, for example for a made-up tool name."""


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int


@lru_cache
def _client() -> OpenAI:
    settings = get_settings()
    return OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key.get_secret_value(),
        timeout=settings.llm_timeout_seconds,
        max_retries=1,
    )


def ask_for_json(
    system: str, user: str, reply_type: type[Reply]
) -> tuple[Reply, Usage]:
    """Ask the model for a reply that matches a Pydantic model."""
    settings = get_settings()
    try:
        completion = _client().chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": reply_type.__name__,
                    "strict": True,
                    "schema": reply_type.model_json_schema(),
                },
            },
            reasoning_effort=settings.llm_reasoning_effort,
            max_completion_tokens=MAX_OUTPUT_TOKENS,
            temperature=0,  # the most repeatable answers the model can give
        )
    except RateLimitError as error:
        raise LLMLimitError("RateLimitError") from error
    except OpenAIError as error:
        raise LLMError(type(error).__name__) from error

    try:
        reply = reply_type.model_validate_json(completion.choices[0].message.content or "")
    except (ValidationError, IndexError) as error:
        raise LLMError("The reply did not match the expected format") from error
    usage = completion.usage
    return reply, Usage(usage.prompt_tokens if usage else 0, usage.completion_tokens if usage else 0)


def choose_tools(
    messages: list[dict], tools: list[dict], timeout: float, must_call: str | None = None
) -> tuple[dict, Usage]:
    """Let the model pick its next tool calls. Returns its message, ready to send back.

    must_call names the only tool allowed. Without it, the model may choose any tool.
    """
    settings = get_settings()
    try:
        completion = _client().chat.completions.create(
            model=settings.llm_agent_model,
            messages=messages,
            tools=tools,
            # "required" means it must use a tool, not chat.
            tool_choice={"type": "function", "function": {"name": must_call}} if must_call else "required",
            reasoning_effort=settings.llm_reasoning_effort,
            max_completion_tokens=MAX_OUTPUT_TOKENS,
            temperature=0,
            timeout=min(timeout, settings.llm_timeout_seconds),
        )
    except BadRequestError as error:
        if error.code in INVALID_CALL_CODES:
            raise BadToolCall from error
        raise LLMError(type(error).__name__) from error
    except RateLimitError as error:
        raise LLMLimitError("RateLimitError") from error
    except OpenAIError as error:
        raise LLMError(type(error).__name__) from error

    calls = completion.choices[0].message.tool_calls if completion.choices else None
    if not calls:
        raise LLMError("The model did not choose a tool")
    message = {
        "role": "assistant",
        "tool_calls": [
            {"id": call.id, "type": "function",
             "function": {"name": call.function.name, "arguments": call.function.arguments}}
            for call in calls
        ],
    }
    usage = completion.usage
    return message, Usage(usage.prompt_tokens if usage else 0, usage.completion_tokens if usage else 0)
