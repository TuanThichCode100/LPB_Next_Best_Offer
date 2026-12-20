from unittest.mock import patch

import pytest

from modules.customer import CustomerNotFoundError
from modules.rm_copilot import ChatMessage, chat_with_copilot
from shared.openai_client import OpenAIClientError


def test_chat_with_copilot_wires_internal_tools_and_returns_reply():
    def fake_tool_runner(messages, tools, tool_handlers, **kwargs):
        assert set(tool_handlers.keys()) == {
            "get_customer_spending_profile",
            "get_customer_signals_and_catalog",
            "get_latest_ai_analysis",
        }
        return "Khách hàng phù hợp thẻ Cashback vì chi tiêu TMĐT cao.", [
            "get_customer_signals_and_catalog"
        ]

    with (
        patch("modules.rm_copilot.service.get_customer_dashboard") as mock_dash,
        patch(
            "modules.rm_copilot.service.run_tool_chat_completion",
            side_effect=fake_tool_runner,
        ),
    ):
        mock_dash.return_value.profile.customer_name = "Nguyễn Văn A"
        mock_dash.return_value.profile.customer_segment = "AFFLUENT"
        resp = chat_with_copilot(
            customer_id="CIF1",
            message="Vì sao khách hàng phù hợp với travel card?",
            history=[ChatMessage(role="user", content="Chào bạn")],
        )

    assert "Cashback" in resp.reply
    assert resp.tools_used == ["get_customer_signals_and_catalog"]


def test_chat_with_copilot_raises_not_found_for_missing_customer():
    with patch(
        "modules.rm_copilot.service.get_customer_dashboard",
        side_effect=CustomerNotFoundError("not found"),
    ):
        with pytest.raises(CustomerNotFoundError):
            chat_with_copilot("CIF_404", "Xin chào", [])


def test_chat_with_copilot_propagates_openai_error_without_fallback():
    with (
        patch("modules.rm_copilot.service.get_customer_dashboard") as mock_dash,
        patch(
            "modules.rm_copilot.service.run_tool_chat_completion",
            side_effect=OpenAIClientError("OpenAI timeout"),
        ),
    ):
        mock_dash.return_value.profile.customer_name = "Nguyễn Văn A"
        mock_dash.return_value.profile.customer_segment = "MASS"
        with pytest.raises(OpenAIClientError, match="OpenAI timeout"):
            chat_with_copilot("CIF1", "Tư vấn gì?", [])
