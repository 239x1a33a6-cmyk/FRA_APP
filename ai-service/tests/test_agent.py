"""Runs the agent loop with a scripted model, so every limit can be tested."""

import json

import pytest

from app import agent, backend_client, tools
from app.llm import BadToolCall, LLMError, LLMLimitError, Usage
from app.retrieval import SearchResult
from tests.test_checklist import claim, documents

CLAIM_ID, OTHER_ID, CHECK_ID = "a" * 24, "b" * 24, "c" * 24
RULE = SearchResult(5, "Forest Rights Act, 2006", 8, 8, "Section 4: Recognition", "text")
DRAFT = {
    "claim_id": CLAIM_ID, "summary": "One document is missing.", "missing_items": ["st_certificate"],
    "next_step": "Ask the claimant for the certificate.", "citations": [5],
}


@pytest.fixture
def saved(monkeypatch):
    """Replaces Express and the database. Returns the list of saved drafts."""
    drafts = []
    incomplete = claim(documents=documents("GOVERNMENT_ID", "ELDER_STATEMENT"))
    monkeypatch.setattr(backend_client, "fetch_claim", lambda claim_id: incomplete)
    monkeypatch.setattr(backend_client, "save_draft", lambda check_id, draft: drafts.append(draft))
    monkeypatch.setattr(tools, "find_rule_chunk", lambda pool, source: RULE)
    monkeypatch.setattr(tools, "search", lambda pool, query, top_k: [RULE])
    return drafts


def play(monkeypatch, *calls):
    """Make the fake model call these tools in order, then repeat the last one."""
    script = list(calls)

    def fake_model(messages, definitions, timeout, must_call):
        name, arguments = script.pop(0) if len(script) > 1 else script[0]
        if name == "invalid":
            raise BadToolCall
        call = {"id": "1", "function": {"name": name, "arguments": json.dumps(arguments)}}
        return {"role": "assistant", "tool_calls": [call]}, Usage(100, 10)

    monkeypatch.setattr(agent, "choose_tools", fake_model)
    return agent.check_claim(None, CLAIM_ID, CHECK_ID)


GET = ("get_claim", {"claim_id": CLAIM_ID})
CHECK = ("check_required_documents", {"claim_id": CLAIM_ID})


def test_normal_run_saves_one_draft_and_logs_every_step(monkeypatch, saved):
    outcome = play(monkeypatch, GET, CHECK, ("search_law", {"query": "certificate"}), ("save_draft", DRAFT))
    assert outcome.draft_saved and outcome.error == ""
    assert [step.tool for step in outcome.steps] == [
        "get_claim", "check_required_documents", "search_law", "save_draft"
    ]
    assert outcome.steps[0].tokens == 110
    assert saved[0]["missingItems"][0]["key"] == "st_certificate"
    assert saved[0]["citations"][0]["page"] == 8


def test_agent_stops_after_six_tool_calls(monkeypatch, saved):
    outcome = play(monkeypatch, GET)
    assert len(outcome.steps) == 6
    assert not outcome.draft_saved and "limits" in outcome.error


def test_agent_stops_when_time_is_up(monkeypatch, saved):
    monkeypatch.setattr(agent, "MAX_SECONDS", 0)
    assert play(monkeypatch, GET).steps == []


@pytest.mark.parametrize(
    "change, message",
    [
        ({"missing_items": []}, "missing_items must be exactly"),  # hiding a missing document
        ({"missing_items": ["st_certificate", "land_area"]}, "missing_items must be exactly"),
        ({"citations": [999]}, "Unknown citations"),
        ({"claim_id": OTHER_ID}, "only use claim_id"),
        ({"approve": True}, "Invalid input"),
    ],
)
def test_bad_drafts_are_refused(monkeypatch, saved, change, message):
    outcome = play(monkeypatch, CHECK, ("save_draft", DRAFT | change))
    assert saved == [] and not outcome.draft_saved
    assert message in outcome.steps[1].result


def test_agent_can_correct_a_mistake(monkeypatch, saved):
    outcome = play(monkeypatch, CHECK, ("save_draft", DRAFT | {"citations": [999]}), ("save_draft", DRAFT))
    assert [step.ok for step in outcome.steps] == [True, False, True]
    assert len(saved) == 1


def test_agent_recovers_from_a_made_up_tool_name(monkeypatch, saved):
    outcome = play(monkeypatch, CHECK, ("invalid", {}), ("save_draft", DRAFT))
    assert outcome.draft_saved and [step.ok for step in outcome.steps] == [True, False, True]


def test_repeated_invalid_calls_still_reach_the_limit(monkeypatch, saved):
    outcome = play(monkeypatch, ("invalid", {}))
    assert len(outcome.steps) == 6 and not outcome.draft_saved


def test_another_claim_cannot_be_read(monkeypatch, saved):
    outcome = play(monkeypatch, ("get_claim", {"claim_id": OTHER_ID}))
    assert not outcome.steps[0].ok


def test_there_is_no_tool_that_changes_a_claim():
    assert set(tools.TOOLS) == {"get_claim", "search_law", "check_required_documents", "save_draft"}


def test_llm_failure_is_reported_simply(monkeypatch, saved):
    def fail(*args, **kwargs):
        raise LLMError("InternalServerError")

    monkeypatch.setattr(agent, "choose_tools", fail)
    outcome = agent.check_claim(None, CLAIM_ID, CHECK_ID)
    assert "unavailable" in outcome.error and "InternalServerError" not in outcome.error


def test_endpoint_needs_the_service_key(client):
    body = {"claim_id": CLAIM_ID, "check_id": CHECK_ID}
    assert client.post("/check-claim", json=body).status_code == 401


def test_used_up_limit_has_its_own_message(monkeypatch, saved):
    def fail(*args, **kwargs):
        raise LLMLimitError("RateLimitError")

    monkeypatch.setattr(agent, "choose_tools", fail)
    assert "limit" in agent.check_claim(None, CLAIM_ID, CHECK_ID).error
