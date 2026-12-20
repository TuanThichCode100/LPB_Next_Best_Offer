# Module: `rm_copilot`

- **Vai trò:** Trợ lý hội thoại AI cho RM dùng **OpenAI Tool Calling**, tự gọi Internal API của `customer` và `nbo_agent` để trả lời câu hỏi bám sát dữ liệu khách hàng.
- **Public API (`__init__.py`):** `chat_with_copilot`, `ChatMessage`, `ChatRequest`, `ChatResponse`.
- **Phụ thuộc:** `modules.customer` (qua `__init__.py`), `modules.nbo_agent` (qua `__init__.py`), `shared.openai_client`, `shared.config`.
- **Nguyên tắc cứng:** Cấm tuyệt đối fallback — lỗi OpenAI API luôn raise `OpenAIClientError`.
- **Test:** `uv run pytest src/modules/rm_copilot/tests -v`
