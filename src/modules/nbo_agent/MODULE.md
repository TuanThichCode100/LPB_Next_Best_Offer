# Module: `nbo_agent`

- **Vai trò:** Xây dựng Hybrid Context (hồ sơ, feature 180 ngày, tín hiệu `CUSTOMER_SIGNAL`, gợi ý rule-based `NEXT_BEST_OFFER`, catalog sản phẩm/campaign & matching rules) và gọi **OpenAI Structured Output** sinh AI Insight + Next Best Offer tiếng Việt, lưu kết quả mới nhất vào bảng `ai_analyses`.
- **Public API (`__init__.py`):** `analyze_customer`, `get_latest_analysis`, `get_customer_nbo_context`, `CustomerAnalysisResult`, `AIAnalysisPayload`.
- **Phụ thuộc:** `modules.customer` (qua `__init__.py`), `shared.db`, `shared.openai_client`, `shared.config`.
- **Nguyên tắc cứng:** Cấm tuyệt đối fallback — mọi lỗi OpenAI API đều raise `OpenAIClientError` và không ghi dữ liệu giả vào DB.
- **Test:** `uv run pytest src/modules/nbo_agent/tests -v`
