# Module: `data_sync`

- **Vai trò:** Tải file `.xlsx` từ Google Sheet (19 sheet) và đồng bộ nguyên tử vào SQLite (`_sync_meta`, giữ nguyên bảng `ai_analyses`).
- **Public API (`__init__.py`):** `extract_sheet_id`, `sync_from_xlsx_bytes`, `sync_google_sheet`, `ensure_synced`, `get_sync_status`, `DataSyncError`.
- **Phụ thuộc:** `shared.config`, `shared.db` (không import module nghiệp vụ khác).
- **Bảng DB quản lý:** toàn bộ 19 bảng dữ liệu gốc từ Google Sheet + `_sync_meta` + khởi tạo `ai_analyses`.
- **Test:** `uv run pytest src/modules/data_sync/tests -v`
