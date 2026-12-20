# Module: `customer`

- **Vai trò:** Truy vấn hồ sơ khách hàng 360°, lọc theo phân khúc/chi nhánh/tìm kiếm, thống kê chi tiêu theo danh mục & tháng, hoạt động digital và sample prompts.
- **Public API (`__init__.py`):** `CustomerNotFoundError`, `get_filter_options`, `list_customers`, `get_customer_dashboard`, `get_sample_prompts`.
- **Phụ thuộc:** `shared.db` (không import `nbo_agent` hay `rm_copilot`).
- **Bảng DB đọc:** `CUSTOMER_MASTER`, `BRANCH_MASTER`, `SEGMENT_MASTER`, `ACCOUNT_MASTER`, `CARD_MASTER`, `LOAN_MASTER`, `CUSTOMER_PRODUCT_HOLDING`, `TRANSACTION_DATA`, `DIGITAL_ACTIVITY`, `CUSTOMER_FEATURE`, `SAMPLE_PROMPTS`.
- **Test:** `uv run pytest src/modules/customer/tests -v`
