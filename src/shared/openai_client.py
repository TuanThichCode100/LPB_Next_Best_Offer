import json
from typing import Any, Callable, TypeVar

from openai import OpenAI
from pydantic import BaseModel

from shared.config import Settings, get_settings

T = TypeVar("T", bound=BaseModel)


GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class OpenAIClientError(RuntimeError):
    """Raised when LLM API configuration or calls fail. Zero fallback is allowed."""


def get_openai_client(settings: Settings | None = None) -> OpenAI:
    cfg = settings if settings is not None else get_settings()
    provider = cfg.normalized_provider
    if provider == "openai":
        if not cfg.openai_api_key or not cfg.openai_api_key.strip():
            raise OpenAIClientError(
                "Thiếu OPENAI_API_KEY trong file .env. Hệ thống không dùng chế độ fallback."
            )
        return OpenAI(api_key=cfg.openai_api_key.strip())
    if provider == "gemini":
        if not cfg.gemini_api_key or not cfg.gemini_api_key.strip():
            raise OpenAIClientError(
                "Thiếu GEMINI_API_KEY trong file .env. Hệ thống không dùng chế độ fallback."
            )
        return OpenAI(api_key=cfg.gemini_api_key.strip(), base_url=GEMINI_OPENAI_BASE_URL)
    raise OpenAIClientError(
        f"LLM_PROVIDER không hợp lệ: '{cfg.llm_provider}'. Chỉ chấp nhận 'openai' hoặc 'gemini'."
    )


def parse_structured_completion(
    messages: list[dict[str, Any]],
    response_model: type[T],
    *,
    model: str | None = None,
    client: OpenAI | None = None,
    temperature: float = 0.2,
) -> T:
    """Call LLM Structured Outputs and strictly raise OpenAIClientError on any failure."""
    cfg = get_settings()
    chosen_model = model or cfg.active_model
    oai = client if client is not None else get_openai_client(cfg)
    try:
        completion = oai.beta.chat.completions.parse(
            model=chosen_model,
            messages=messages,
            response_format=response_model,
            temperature=temperature,
        )
    except Exception as exc:
        raise OpenAIClientError(
            f"Lỗi gọi {cfg.normalized_provider.upper()} API ({chosen_model}): {exc}"
        ) from exc

    message = completion.choices[0].message
    if getattr(message, "refusal", None):
        raise OpenAIClientError(f"OpenAI từ chối trả lời: {message.refusal}")
    parsed = getattr(message, "parsed", None)
    if parsed is None:
        raise OpenAIClientError("OpenAI không trả về dữ liệu đúng schema yêu cầu.")
    return parsed


def run_tool_chat_completion(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    tool_handlers: dict[str, Callable[..., Any]],
    *,
    model: str | None = None,
    client: OpenAI | None = None,
    max_rounds: int = 4,
    temperature: float = 0.2,
) -> tuple[str, list[str]]:
    """Run OpenAI chat completion with tool-calling loop. Strictly fails on API errors."""
    cfg = get_settings()
    chosen_model = model or cfg.active_model
    oai = client if client is not None else get_openai_client(cfg)

    conversation: list[dict[str, Any]] = list(messages)
    tools_used: list[str] = []

    for _ in range(max_rounds):
        try:
            kwargs: dict[str, Any] = {
                "model": chosen_model,
                "messages": conversation,
                "temperature": temperature,
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
            completion = oai.chat.completions.create(**kwargs)
        except Exception as exc:
            raise OpenAIClientError(
                f"Lỗi gọi {cfg.normalized_provider.upper()} Chat API ({chosen_model}): {exc}"
            ) from exc

        msg = completion.choices[0].message
        tool_calls = getattr(msg, "tool_calls", None)
        if not tool_calls:
            content = (getattr(msg, "content", None) or "").strip()
            if not content:
                raise OpenAIClientError("OpenAI trả về nội dung rỗng.")
            return content, tools_used

        conversation.append(
            {
                "role": "assistant",
                "content": getattr(msg, "content", None) or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in tool_calls
                ],
            }
        )

        for tc in tool_calls:
            name = tc.function.name
            handler = tool_handlers.get(name)
            if handler is None:
                raise OpenAIClientError(f"OpenAI gọi tool không tồn tại: {name}")
            try:
                args = json.loads(tc.function.arguments or "{}")
                output = handler(**args)
            except Exception as exc:
                raise OpenAIClientError(f"Lỗi thực thi tool '{name}': {exc}") from exc
            tools_used.append(name)
            conversation.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(output, ensure_ascii=False, default=str),
                }
            )

    raise OpenAIClientError("OpenAI vượt quá số vòng gọi tool cho phép.")
