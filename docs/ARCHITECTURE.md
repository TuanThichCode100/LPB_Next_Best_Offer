# Architecture — LP Bank Next Best Offer (AI RM Copilot)

Áp dụng kiến trúc **Modular Monolith** gọn nhẹ từ [ISO_Bao_Cao_Tra_Loi_Vibe_Coding.md](./ISO_Bao_Cao_Tra_Loi_Vibe_Coding.md): bỏ Vector DB và PostgreSQL để dùng SQLite đồng bộ trực tiếp từ Google Sheet (19 sheet, 100 khách hàng, 9.777 giao dịch) và gọi OpenAI API thật (0% fallback).

## Sơ đồ phụ thuộc một chiều (DAG)

```mermaid
flowchart TD
    UI["src/app/ui/streamlit_app.py"] -->|HTTP JSON| API["src/app/api/main.py"]
    API --> SYNC["modules.data_sync"]
    API --> CUST["modules.customer"]
    API --> NBO["modules.nbo_agent"]
    API --> COP["modules.rm_copilot"]

    COP --> NBO
    COP --> CUST
    NBO --> CUST

    SYNC --> DB["shared.db (SQLite)"]
    CUST --> DB
    NBO --> DB
    NBO --> OAI["shared.openai_client"]
    COP --> OAI
    SYNC -->|HTTPS .xlsx| GS["Google Sheet"]
```

## Ranh giới Module

| Vùng | Vai trò | Không được phép |
|---|---|---|
| `src/shared/` | Config (`.env`), kết nối SQLite, wrapper OpenAI fail-fast | Chứa business logic, import `src/modules/` |
| `src/modules/data_sync/` | Tải `.xlsx` từ Google Sheet, nạp 19 bảng vào SQLite nguyên tử | Import module nghiệp vụ khác |
| `src/modules/customer/` | Hồ sơ 360°, chi tiêu theo category/tháng, digital activity, sample prompts | Import `nbo_agent` hay `rm_copilot` |
| `src/modules/nbo_agent/` | Hybrid context (feature + signals + rules) + OpenAI Structured Output + lưu `ai_analyses` | Import `rm_copilot`, có fallback |
| `src/modules/rm_copilot/` | OpenAI Tool Calling gọi Internal API của `customer` & `nbo_agent` | Truy cập trực tiếp file nội bộ (`service.py`/`schemas.py`) của module khác |
| `src/app/` | FastAPI routes mỏng & Streamlit 4-tab UI | Chứa business logic hay query SQL trực tiếp |

## Chiến lược kiểm thử 4 Level
1. **Level 1 (Module Unit):** `uv run pytest src/modules/<name>/tests -v`
2. **Level 2 (Shared & Architecture Guard):** `uv run pytest tests/test_shared.py tests/test_architecture_boundaries.py -v`
3. **Level 3 (API Integration):** `uv run pytest tests/test_api_integration.py -v`
4. **Level 4 (Full Suite + Lint):** `uv run pytest -v` và `uv run ruff check src tests`
