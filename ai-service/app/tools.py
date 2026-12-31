"""The four tools the agent may use. It has no tool that can change a claim."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from psycopg_pool import ConnectionPool
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app import backend_client
from app.answering import to_citation
from app.checklist import CHECKS, CheckResult, run_checks
from app.retrieval import SearchResult, find_rule_chunk, search

SEARCH_RESULTS = 3
SEARCH_TEXT_LENGTH = 600  # short texts keep us under the free token limit


CheckKey = Literal[tuple(check.key for check in CHECKS)]  # the only values allowed


class ToolError(Exception):
    """A mistake the model can correct. The message is sent back to it."""


class ToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ClaimInput(ToolInput):
    claim_id: str


class SearchInput(ToolInput):
    query: str = Field(min_length=3, max_length=300)


class DraftInput(ToolInput):
    claim_id: str
    summary: str = Field(min_length=10, max_length=1200)
    missing_items: list[CheckKey]
    next_step: str = Field(min_length=10, max_length=600)
    citations: list[int] = Field(min_length=1)


@dataclass
class Run:
    """Everything one agent run knows. Each run can touch only its own claim."""

    pool: ConnectionPool
    claim_id: str
    check_id: str
    claim: dict | None = None
    results: list[CheckResult] | None = None
    seen_chunks: dict[int, SearchResult] = field(default_factory=dict)
    searched: bool = False
    draft_saved: bool = False

    def must_call(self) -> str | None:
        """After the checklist and one search, the only step left is saving."""
        return "save_draft" if self.results is not None and self.searched else None

    def require_own_claim(self, claim_id: str) -> None:
        if claim_id != self.claim_id:
            raise ToolError(f"You may only use claim_id {self.claim_id}")

    def load_claim(self) -> dict:
        if self.claim is None:
            self.claim = backend_client.fetch_claim(self.claim_id)
        return self.claim


# Every tool returns (data for the model, short text for the officer's step list).
ToolResult = tuple[dict, str]


def get_claim(run: Run, args: ClaimInput) -> ToolResult:
    run.require_own_claim(args.claim_id)
    claim = run.load_claim()
    return claim, f"{claim['claim_type']} claim at {claim['stage']}, {len(claim['documents'])} documents"


def check_required_documents(run: Run, args: ClaimInput) -> ToolResult:
    run.require_own_claim(args.claim_id)
    run.results = run_checks(run.load_claim())
    items = []
    for result in run.results:
        if result.status == "not_applicable":
            continue
        item = {"key": result.check.key, "label": result.check.label, "status": result.status,
                "detail": result.detail, "rule": result.check.rule}
        if result.status == "missing":
            chunk = find_rule_chunk(run.pool, result.check.source)
            run.seen_chunks[chunk.id] = chunk
            item["citation_id"] = chunk.id
        items.append(item)
    missing = [item["key"] for item in items if item["status"] == "missing"]
    return {"checks": items}, f"Missing: {', '.join(missing) or 'nothing'}"


def search_law(run: Run, args: SearchInput) -> ToolResult:
    chunks = search(run.pool, args.query, top_k=SEARCH_RESULTS)
    run.searched = True
    run.seen_chunks.update({chunk.id: chunk for chunk in chunks})
    sources = [
        {"citation_id": c.id, "section": c.section, "text": c.content[:SEARCH_TEXT_LENGTH]}
        for c in chunks
    ]
    return {"sources": sources}, "Found " + "; ".join(c.section.split(":")[0] for c in chunks)


def save_draft(run: Run, args: DraftInput) -> ToolResult:
    run.require_own_claim(args.claim_id)
    if run.results is None:
        raise ToolError("Call check_required_documents first")

    # The model may explain what is missing, but code decides what is missing.
    missing = [result for result in run.results if result.status == "missing"]
    expected = {result.check.key for result in missing}
    if set(args.missing_items) != expected:
        raise ToolError(f"missing_items must be exactly {sorted(expected)}")

    unknown = [number for number in args.citations if number not in run.seen_chunks]
    if unknown:
        raise ToolError(f"Unknown citations {unknown}. Use citation_id values from tool results")

    backend_client.save_draft(run.check_id, {
        "claimId": run.claim_id,
        "summary": args.summary,
        "nextStep": args.next_step,
        "missingItems": [
            {"key": r.check.key, "label": r.check.label, "detail": r.detail, "rule": r.check.rule}
            for r in missing
        ],
        "citations": [
            to_citation(run.seen_chunks[number]).model_dump()
            for number in dict.fromkeys(args.citations)
        ],
    })
    run.draft_saved = True
    return {"saved": True}, "Draft saved for the officer"


@dataclass(frozen=True)
class Tool:
    description: str
    input_type: type[ToolInput]
    function: Callable[..., ToolResult]


TOOLS = {
    "get_claim": Tool("Read the claim. Names, phone numbers and ID numbers are removed.",
                      ClaimInput, get_claim),
    "check_required_documents": Tool(
        "Check the claim against the approved checklist. Its result is always right.",
        ClaimInput, check_required_documents),
    "search_law": Tool("Search the Forest Rights Act, Rules and guidelines.", SearchInput, search_law),
    "save_draft": Tool(
        "Save your draft for the officer. This ends your work. missing_items: the keys with status "
        "'missing'. citations: citation_id numbers from tool results.",
        DraftInput, save_draft),
}


def tool_definitions() -> list[dict]:
    """The tool list in the format the LLM API expects."""
    return [
        {"type": "function", "function": {
            "name": name, "description": tool.description,
            "parameters": tool.input_type.model_json_schema(),
        }}
        for name, tool in TOOLS.items()
    ]


def run_tool(run: Run, name: str, arguments: str) -> ToolResult:
    """Validate the model's input, then run the tool."""
    tool = TOOLS.get(name)
    if tool is None:
        raise ToolError(f"There is no tool called {name}")
    try:
        args = tool.input_type.model_validate_json(arguments)
    except ValidationError as error:
        problems = "; ".join(f"{e['loc'][0] if e['loc'] else 'input'}: {e['msg']}" for e in error.errors())
        raise ToolError(f"Invalid input. {problems}") from error
    return tool.function(run, args)
