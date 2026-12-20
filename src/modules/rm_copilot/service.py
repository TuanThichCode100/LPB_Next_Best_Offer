from pathlib import Path
from typing import Any

from modules.customer import get_customer_dashboard
from modules.nbo_agent import get_customer_nbo_context, get_latest_analysis
from modules.rm_copilot.schemas import ChatMessage, ChatResponse
from shared.config import get_settings
from shared.openai_client import run_tool_chat_completion

_SYSTEM_PROMPT = (
    "Bạn là RM Copilot của LP Bank, hỗ trợ chuyên viên quan hệ khách hàng (RM) "
    "tư vấn Next Best Offer cho khách hàng bán lẻ. "
    "Hãy chủ động gọi các tool được cung cấp để tra cứu số liệu giao dịch, tín hiệu hành vi, "
    "danh mục sản phẩm/campaign và kết quả phân tích AI trước khi trả lời. "
    "Luôn trả lời bằng tiếng Việt rõ ràng, thực tế, nêu dẫn chứng số liệu cụ thể và không bịa đặt."
)

_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_customer_spending_profile",
            "description": (
                "Lấy hồ sơ 360°, tổng chi tiêu, chi tiêu theo danh mục, xu hướng theo tháng, "
                "hoạt động digital, thẻ/tài khoản/khoản vay và giao dịch gần nhất của khách hàng."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Mã khách hàng / CIF"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer_signals_and_catalog",
            "description": (
                "Lấy tín hiệu hành vi (CUSTOMER_SIGNAL), gợi ý rule-based (NEXT_BEST_OFFER), "
                "danh mục sản phẩm/campaign và matching rules để giải thích recommendation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Mã khách hàng / CIF"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_latest_ai_analysis",
            "description": (
                "Lấy kết quả phân tích AI Insight và Next Best Offer gần nhất đã lưu "
                "cho khách hàng (nếu RM đã từng bấm Phân tích khách hàng)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Mã khách hàng / CIF"}
                },
                "required": ["customer_id"],
            },
        },
    },
]


def chat_with_copilot(
    customer_id: str,
    message: str,
    history: list[ChatMessage],
    *,
    db_path: Path | str | None = None,
) -> ChatResponse:
    """Run conversational RM Copilot backed by real OpenAI Tool Calling (0% fallback)."""
    # Validate customer exists upfront (raises CustomerNotFoundError -> HTTP 404).
    dash = get_customer_dashboard(customer_id, recent_limit=1, db_path=db_path)
    model = get_settings().openai_model

    system_msg = (
        f"{_SYSTEM_PROMPT}\n"
        f"Khách hàng hiện đang tư vấn: {dash.profile.customer_name} "
        f"(CIF: {customer_id}, phân khúc: {dash.profile.customer_segment})."
    )
    messages: list[dict[str, Any]] = [{"role": "system", "content": system_msg}]
    for item in history[-10:]:
        messages.append({"role": item.role, "content": item.content})
    messages.append({"role": "user", "content": message})

    tool_handlers = {
        "get_customer_spending_profile": lambda customer_id=customer_id: get_customer_dashboard(
            customer_id, recent_limit=20, db_path=db_path
        ).model_dump(),
        "get_customer_signals_and_catalog": lambda customer_id=customer_id: (
            get_customer_nbo_context(customer_id, db_path=db_path)
        ),
        "get_latest_ai_analysis": lambda customer_id=customer_id: (
            res.model_dump()
            if (res := get_latest_analysis(customer_id, db_path=db_path)) is not None
            else {"status": "Chưa chạy phân tích AI cho khách hàng này."}
        ),
    }

    reply, tools_used = run_tool_chat_completion(
        messages=messages,
        tools=_TOOLS,
        tool_handlers=tool_handlers,
        model=model,
    )
    return ChatResponse(
        customer_id=customer_id,
        reply=reply,
        tools_used=tools_used,
        model=model,
    )
