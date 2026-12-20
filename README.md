# LPB Next Best Offer — AI RM Copilot

Demo AI Agent phân tích chi tiêu thẻ & gợi ý Next Best Offer cho Retail Banking (LP Bank), dùng **OpenAI API thật** (không fallback) và dữ liệu thật đồng bộ từ **Google Sheet** vào SQLite.

## Tài liệu
- Hướng dẫn cho AI Agent: [AGENTS.md](./AGENTS.md)
- Kiến trúc hệ thống: [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)
- Báo cáo chuẩn ISO Vibe Coding: [docs/ISO_Bao_Cao_Tra_Loi_Vibe_Coding.md](./docs/ISO_Bao_Cao_Tra_Loi_Vibe_Coding.md)

## Cài đặt & chạy local

```bash
uv sync
cp .env.example .env
# Chọn LLM_PROVIDER=gemini + điền GEMINI_API_KEY (hoặc LLM_PROVIDER=openai + OPENAI_API_KEY)
```

Mở 2 terminal:

```bash
# Terminal 1 — FastAPI Backend (tự động sync Google Sheet lần đầu)
uv run uvicorn app.api.main:app --app-dir src --reload --port 8000

# Terminal 2 — Streamlit 4-Tab UI
uv run streamlit run src/app/ui/streamlit_app.py
```

- Swagger API docs: `http://127.0.0.1:8000/docs`
- Streamlit UI: `http://localhost:8501`

## Kiểm thử

```bash
uv run pytest -v
uv run ruff check src tests
```
