import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pydantic import BaseModel

from shared.config import Settings, get_settings
from shared.db import get_connection
from shared.openai_client import (
    OpenAIClientError,
    get_openai_client,
    parse_structured_completion,
    run_tool_chat_completion,
)


class _DummyOutput(BaseModel):
    answer: str


def test_get_connection_creates_parent_and_uses_row_factory(tmp_path: Path):
    db_file = tmp_path / "nested" / "test.db"
    conn = get_connection(db_file)
    try:
        assert db_file.exists()
        assert conn.row_factory is sqlite3.Row
        conn.execute("CREATE TABLE t (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO t VALUES (1, 'LPB')")
        row = conn.execute("SELECT id, name FROM t").fetchone()
        assert row["name"] == "LPB"
    finally:
        conn.close()


def test_get_openai_client_raises_when_api_key_missing(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(OpenAIClientError, match="OPENAI_API_KEY"):
        get_openai_client(Settings(llm_provider="openai", openai_api_key=""))


def test_get_openai_client_raises_when_gemini_key_missing():
    with pytest.raises(OpenAIClientError, match="GEMINI_API_KEY"):
        get_openai_client(Settings(llm_provider="gemini", gemini_api_key=""))


def test_get_openai_client_uses_gemini_openai_compatible_endpoint():
    settings = Settings(
        llm_provider="gemini",
        gemini_api_key="AIza-test-key",
        gemini_model="gemini-2.5-flash",
    )
    client = get_openai_client(settings)
    assert "generativelanguage.googleapis.com" in str(client.base_url)
    assert settings.active_model == "gemini-2.5-flash"
    assert settings.has_active_api_key is True


def test_get_openai_client_rejects_unknown_provider():
    with pytest.raises(OpenAIClientError, match="LLM_PROVIDER"):
        get_openai_client(Settings(llm_provider="unknown"))


def test_parse_structured_completion_returns_parsed_model():
    parsed_obj = _DummyOutput(answer="OK")
    fake_client = MagicMock()
    fake_client.beta.chat.completions.parse.return_value = MagicMock(
        choices=[MagicMock(message=MagicMock(parsed=parsed_obj, refusal=None))]
    )

    result = parse_structured_completion(
        messages=[{"role": "user", "content": "hi"}],
        response_model=_DummyOutput,
        client=fake_client,
        model="gpt-4o-mini",
    )
    assert result == parsed_obj


def test_parse_structured_completion_propagates_api_error_without_fallback():
    fake_client = MagicMock()
    fake_client.beta.chat.completions.parse.side_effect = RuntimeError("quota exceeded")

    with pytest.raises(OpenAIClientError, match="quota exceeded"):
        parse_structured_completion(
            messages=[{"role": "user", "content": "hi"}],
            response_model=_DummyOutput,
            client=fake_client,
            model="gpt-4o-mini",
        )


def test_run_tool_chat_completion_executes_tool_and_returns_reply():
    tool_call = MagicMock()
    tool_call.id = "call_1"
    tool_call.function.name = "get_balance"
    tool_call.function.arguments = '{"customer_id": "CIF1"}'

    first_msg = MagicMock(role="assistant", content=None, tool_calls=[tool_call])
    second_msg = MagicMock(role="assistant", content="Số dư là 10 triệu", tool_calls=None)

    fake_client = MagicMock()
    fake_client.chat.completions.create.side_effect = [
        MagicMock(choices=[MagicMock(message=first_msg)]),
        MagicMock(choices=[MagicMock(message=second_msg)]),
    ]

    reply, tools_used = run_tool_chat_completion(
        messages=[{"role": "user", "content": "Xem số dư"}],
        tools=[{"type": "function", "function": {"name": "get_balance", "parameters": {}}}],
        tool_handlers={
            "get_balance": lambda customer_id: {"balance": 10_000_000, "id": customer_id}
        },
        client=fake_client,
        model="gpt-4o-mini",
    )

    assert reply == "Số dư là 10 triệu"
    assert tools_used == ["get_balance"]


def test_run_tool_chat_completion_raises_on_api_error():
    fake_client = MagicMock()
    fake_client.chat.completions.create.side_effect = RuntimeError("network down")

    with pytest.raises(OpenAIClientError, match="network down"):
        run_tool_chat_completion(
            messages=[{"role": "user", "content": "hi"}],
            tools=[],
            tool_handlers={},
            client=fake_client,
            model="gpt-4o-mini",
        )
