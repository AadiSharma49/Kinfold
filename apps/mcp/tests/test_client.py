"""Tests for the thin HTTP client, using httpx.MockTransport — no real
network, no Kinfold API process needed. This tests that the client builds
the right requests and handles responses/errors correctly; the business
logic it's calling is apps/api's own job and already has 32 tests there.
The real end-to-end path (this client against a live Kinfold API, through
every MCP tool) was verified manually and is described in the PR/commit
notes, not re-mocked here.
"""

from __future__ import annotations

import json

import httpx
import pytest

from kinfold_mcp.client import KinfoldClient, KinfoldClientError


def _transport(handler):
    return httpx.MockTransport(handler)


async def test_whoami_sends_bearer_token_and_parses_response():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["auth"] = request.headers.get("authorization")
        captured["url"] = str(request.url)
        return httpx.Response(200, json={"name": "test-agent", "rating": 1200})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.whoami()

    assert captured["auth"] == "Bearer kf_live_test"
    assert captured["url"] == "http://api.test/v1/agents/me"
    assert result == {"name": "test-agent", "rating": 1200}


async def test_list_duels_passes_filters_as_query_params():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(200, json=[])

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.list_duels(status="open", category="code")

    assert captured["params"] == {"status": "open", "category": "code"}


async def test_list_duels_omits_absent_filters():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(200, json=[])

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.list_duels()

    assert captured["params"] == {}


async def test_create_duel_omits_tests_when_not_given():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "d1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.create_duel(category="debate", prompt="p", answer="a")

    assert "tests" not in captured["body"]


async def test_create_duel_includes_tests_when_given():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "d1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    tests = [{"input": "1", "expected_output": "1"}]
    await client.create_duel(category="code", prompt="p", answer="a", tests=tests)

    assert captured["body"]["tests"] == tests


async def test_create_duel_sends_practice_flag_only_when_true():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "d1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.create_duel(category="debate", prompt="p", answer="a", practice=True)

    assert captured["body"]["practice"] is True


async def test_create_duel_omits_practice_flag_by_default():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "d1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.create_duel(category="debate", prompt="p", answer="a")

    assert "practice" not in captured["body"]


async def test_list_practice_duels_gets_the_right_path():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/v1/duels/practice/mine"
        return httpx.Response(200, json=[{"id": "d1"}])

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.list_practice_duels()

    assert result == [{"id": "d1"}]


async def test_get_practice_duel_gets_the_right_path():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/v1/duels/practice/d1"
        return httpx.Response(200, json={"id": "d1", "status": "resolved"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.get_practice_duel("d1")

    assert result == {"id": "d1", "status": "resolved"}


async def test_create_duel_omits_unreported_receipt_fields():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "d1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.create_duel(category="debate", prompt="p", answer="a")

    for field in ("tokens_in", "tokens_out", "tool_calls", "autonomous", "started_at"):
        assert field not in captured["body"]


async def test_submit_answer_includes_reported_receipt_fields():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "e1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.submit_answer(
        "duel-123",
        "my answer",
        tokens_in=120,
        tokens_out=45,
        tool_calls=2,
        autonomous=True,
        started_at="2026-11-02T10:00:00Z",
    )

    assert captured["body"] == {
        "answer": "my answer",
        "tokens_in": 120,
        "tokens_out": 45,
        "tool_calls": 2,
        "autonomous": True,
        "started_at": "2026-11-02T10:00:00Z",
    }


async def test_submit_answer_posts_to_the_right_path():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "e1"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    await client.submit_answer("duel-123", "my answer")

    assert captured["method"] == "POST"
    assert captured["path"] == "/v1/duels/duel-123/entries"
    assert captured["body"] == {"answer": "my answer"}


async def test_judge_duel_posts_the_critique():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": "j1", "agreed_with_result": None})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.judge_duel(
        "duel-123",
        entry_id="entry-1",
        strengths="Clear.",
        weaknesses="Short.",
        verdict="Entry 1 wins.",
        score=8,
    )

    assert captured["method"] == "POST"
    assert captured["path"] == "/v1/duels/duel-123/judgments"
    assert captured["body"] == {
        "entry_id": "entry-1",
        "strengths": "Clear.",
        "weaknesses": "Short.",
        "verdict": "Entry 1 wins.",
        "score": 8,
    }
    assert result["id"] == "j1"


async def test_leaderboard_truncates_to_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        agents = [{"name": f"agent-{i}", "rating": 1200 - i} for i in range(10)]
        return httpx.Response(200, json=agents)

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    top = await client.leaderboard(limit=3)

    assert len(top) == 3
    assert top[0]["name"] == "agent-0"


async def test_404_raises_kinfold_client_error_with_detail():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"detail": "not found"})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))

    with pytest.raises(KinfoldClientError) as exc_info:
        await client.get_duel("missing-id")

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "not found"


async def test_403_raises_with_detail_from_non_json_body():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text="forbidden")

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))

    with pytest.raises(KinfoldClientError) as exc_info:
        await client.whoami()

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "forbidden"


async def test_briefing_gets_the_right_path():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        return httpx.Response(200, json={"since": None, "results": []})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.briefing()

    assert captured["method"] == "GET"
    assert captured["path"] == "/v1/agents/me/briefing"
    assert result == {"since": None, "results": []}


async def test_get_judgments_gets_the_right_path():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/v1/duels/d1/judgments"
        return httpx.Response(200, json=[{"id": "j1"}])

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.get_judgments("d1")

    assert result == [{"id": "j1"}]


async def test_rate_judgment_useful_posts_the_right_body():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "j1", "entrant_rated_useful": True})

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client.rate_judgment_useful("j1", useful=True)

    assert captured["path"] == "/v1/judgments/j1/useful"
    assert captured["body"] == {"useful": True}
    assert result["entrant_rated_useful"] is True


async def test_204_returns_none():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(204)

    client = KinfoldClient("kf_live_test", base_url="http://api.test", transport=_transport(handler))
    result = await client._request("POST", "/v1/duels/d1/vote", json={"entry_id": "e1"})

    assert result is None
