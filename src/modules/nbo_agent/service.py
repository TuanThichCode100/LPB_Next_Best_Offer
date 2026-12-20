import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from modules.customer import get_customer_dashboard
from modules.nbo_agent.schemas import AIAnalysisPayload, CustomerAnalysisResult
from shared.config import get_settings
from shared.db import get_connection
from shared.openai_client import parse_structured_completion

_SYSTEM_PROMPT = (
    "Bạn là AI RM Copilot cấp cao của LP Bank (Khối Ngân hàng Bán lẻ - Retail Banking). "
    "Hãy phân tích dữ liệu khách hàng một cách khách quan, bám sát số liệu giao dịch, "
    "chỉ số CUSTOMER_FEATURE, tín hiệu CUSTOMER_SIGNAL, và đối chiếu với danh mục sản phẩm/"
    "campaign cùng matching rules được cung cấp. "
    "Trả lời hoàn toàn bằng tiếng Việt chuyên nghiệp, súc tích, có số liệu dẫn chứng rõ ràng."
)


def _table_exists(conn, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _rows_as_dicts(conn, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_customer_nbo_context(
    customer_id: str,
    *,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Build hybrid context combining customer 360 dashboard, signals, offers, and catalog."""
    dashboard = get_customer_dashboard(customer_id, recent_limit=25, db_path=db_path)

    conn = get_connection(db_path)
    try:
        signals = (
            _rows_as_dicts(
                conn,
                "SELECT * FROM CUSTOMER_SIGNAL WHERE CUSTOMER_ID = ? ORDER BY PRIORITY_SCORE DESC",
                (customer_id,),
            )
            if _table_exists(conn, "CUSTOMER_SIGNAL")
            else []
        )
        existing_offers = (
            _rows_as_dicts(
                conn,
                "SELECT * FROM NEXT_BEST_OFFER WHERE CUSTOMER_ID = ? ORDER BY NBO_SCORE DESC",
                (customer_id,),
            )
            if _table_exists(conn, "NEXT_BEST_OFFER")
            else []
        )
        product_catalog = (
            _rows_as_dicts(conn, "SELECT * FROM PRODUCT_MASTER")
            if _table_exists(conn, "PRODUCT_MASTER")
            else []
        )
        campaign_catalog = (
            _rows_as_dicts(conn, "SELECT * FROM CAMPAIGN_MASTER")
            if _table_exists(conn, "CAMPAIGN_MASTER")
            else []
        )
        product_rules = (
            _rows_as_dicts(conn, "SELECT * FROM PRODUCT_MATCHING_RULE")
            if _table_exists(conn, "PRODUCT_MATCHING_RULE")
            else []
        )
        campaign_rules = (
            _rows_as_dicts(conn, "SELECT * FROM CAMPAIGN_MATCHING_RULE")
            if _table_exists(conn, "CAMPAIGN_MATCHING_RULE")
            else []
        )
    finally:
        conn.close()

    return {
        "profile": dashboard.profile.model_dump(),
        "total_debit_spend": dashboard.total_debit_spend,
        "total_credit_inflow": dashboard.total_credit_inflow,
        "tx_count": dashboard.tx_count,
        "features": dashboard.features,
        "spend_by_category": [c.model_dump() for c in dashboard.spend_by_category],
        "monthly_trend": [m.model_dump() for m in dashboard.monthly_trend],
        "digital_activity": dashboard.digital_activity,
        "holdings": dashboard.holdings,
        "cards": dashboard.cards,
        "loans": dashboard.loans,
        "recent_transactions": dashboard.recent_transactions[:20],
        "signals": signals,
        "existing_offers": existing_offers,
        "product_catalog": product_catalog,
        "campaign_catalog": campaign_catalog,
        "product_rules": product_rules,
        "campaign_rules": campaign_rules,
    }


def get_latest_analysis(
    customer_id: str,
    *,
    db_path: Path | str | None = None,
) -> CustomerAnalysisResult | None:
    conn = get_connection(db_path)
    try:
        if not _table_exists(conn, "ai_analyses"):
            return None
        row = conn.execute(
            "SELECT customer_id, model, analysis_json, analyzed_at "
            "FROM ai_analyses WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        if not row:
            return None
        return CustomerAnalysisResult(
            customer_id=str(row["customer_id"]),
            model=str(row["model"]),
            analyzed_at=str(row["analyzed_at"]),
            analysis=AIAnalysisPayload.model_validate_json(row["analysis_json"]),
        )
    finally:
        conn.close()


def analyze_customer(
    customer_id: str,
    *,
    db_path: Path | str | None = None,
) -> CustomerAnalysisResult:
    """Always call real OpenAI Structured Outputs (0% fallback) and persist latest analysis."""
    ctx = get_customer_nbo_context(customer_id, db_path=db_path)
    model = get_settings().active_model

    user_prompt = (
        "Hãy phân tích khách hàng dưới đây và đề xuất Next Best Offer (gồm sản phẩm, "
        "loyalty/campaign, gói bảo hiểm/trả góp và gợi ý tư vấn cho RM).\n"
        "Ưu tiên chọn `product_code` và `campaign_code` từ danh mục `product_catalog` và "
        "`campaign_catalog` nếu phù hợp. Hãy chỉ rõ số liệu/hành vi dẫn tới từng gợi ý.\n\n"
        f"DỮ LIỆU KHÁCH HÀNG:\n{json.dumps(ctx, ensure_ascii=False, default=str)}"
    )

    payload = parse_structured_completion(
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        response_model=AIAnalysisPayload,
        model=model,
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ai_analyses (
                    customer_id TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    analyzed_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                INSERT INTO ai_analyses (customer_id, model, analysis_json, analyzed_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(customer_id) DO UPDATE SET
                    model = excluded.model,
                    analysis_json = excluded.analysis_json,
                    analyzed_at = excluded.analyzed_at
                """,
                (customer_id, model, payload.model_dump_json(), now_iso),
            )
    finally:
        conn.close()

    return CustomerAnalysisResult(
        customer_id=customer_id,
        model=model,
        analyzed_at=now_iso,
        analysis=payload,
    )
