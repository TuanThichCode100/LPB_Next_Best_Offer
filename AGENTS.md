# AGENTS.md — LP Bank Next Best Offer (AI RM Copilot)

## Nguyên tắc cứng
- **Cấm tuyệt đối fallback:** Thiếu `OPENAI_API_KEY` hoặc lỗi OpenAI API phải báo lỗi thẳng (`OpenAIClientError`), không trả dữ liệu giả lập hay rule-based thay thế.
- **Ranh giới module:** `src/modules/<ten>/` chỉ được import module khác qua cổng `__init__.py` theo đúng chiều DAG. `src/shared/` chỉ chứa hạ tầng kỹ thuật thuần túy (0% nghiệp vụ). `src/app/` chỉ lắp ráp mỏng.
- **Ngôn ngữ:** Toàn bộ UI và output AI bằng tiếng Việt. Model mặc định: `gpt-4o-mini` (qua `OPENAI_MODEL` trong `.env`).

## Bản đồ Repo
- Kiến trúc chi tiết: `docs/ARCHITECTURE.md`
- Spec Use Case: `docs/Use Case_ AI Agent Phân Tích Chi Tiêu Thẻ & Gợi Ý Next Best Offer (cho LP Bank).md`
- Chuẩn ISO: `docs/ISO_Bao_Cao_Tra_Loi_Vibe_Coding.md`
- Hạ tầng dùng chung: `src/shared/` (`config.py`, `db.py`, `openai_client.py`)
- Modules (mỗi module có `MODULE.md`, `__init__.py`, `tests/`):
  - `src/modules/data_sync/` — đồng bộ Google Sheet (.xlsx) vào SQLite
  - `src/modules/customer/` — hồ sơ 360°, chi tiêu, digital activity
  - `src/modules/nbo_agent/` — AI Insight & Next Best Offer (OpenAI Structured Output)
  - `src/modules/rm_copilot/` — RM Copilot Chat (OpenAI Tool Calling)
- Lớp lắp ráp: `src/app/api/main.py` (FastAPI), `src/app/ui/streamlit_app.py` (Streamlit 4 tab)

## Trình tự đọc context
1. Đọc `AGENTS.md` (file này).
2. Đọc `MODULE.md` và `__init__.py` của module cần sửa.
3. Chỉ đọc `__init__.py` của module liên quan trực tiếp.
4. Mở đúng file `service.py` / `schemas.py` / `tests/` cần chạm.

## Lệnh chạy & kiểm tra
- Cài đặt: `uv sync`
- Chạy API: `uv run uvicorn app.api.main:app --app-dir src --reload --port 8000`
- Chạy UI: `uv run streamlit run src/app/ui/streamlit_app.py`
- Level 1 (Module): `uv run pytest src/modules/<name>/tests -v`
- Level 2 (Shared & Boundaries): `uv run pytest tests/test_shared.py tests/test_architecture_boundaries.py -v`
- Level 3 (API Integration): `uv run pytest tests/test_api_integration.py -v`
- Level 4 (Full + Lint): `uv run pytest -v` và `uv run ruff check src tests`
