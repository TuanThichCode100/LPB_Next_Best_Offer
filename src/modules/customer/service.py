from pathlib import Path
from typing import Any

from modules.customer.schemas import (
    CategorySpend,
    CustomerDashboard,
    CustomerProfile,
    CustomerSummary,
    FilterOption,
    FilterOptions,
    MonthlySpend,
)
from shared.db import get_connection

_UNCATEGORIZED_LABEL = "Khác / Rút tiền & Chuyển khoản"


class CustomerNotFoundError(LookupError):
    """Raised when a customer_id does not exist in CUSTOMER_MASTER."""


def _to_float(val: Any) -> float:
    if val is None or str(val).strip() == "":
        return 0.0
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def _table_exists(conn, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _rows_as_dicts(conn, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_filter_options(db_path: Path | str | None = None) -> FilterOptions:
    conn = get_connection(db_path)
    try:
        segments: list[FilterOption] = []
        if _table_exists(conn, "SEGMENT_MASTER"):
            for r in conn.execute(
                "SELECT SEGMENT_CODE, SEGMENT_NAME FROM SEGMENT_MASTER ORDER BY SEGMENT_CODE"
            ):
                segments.append(
                    FilterOption(code=str(r["SEGMENT_CODE"]), label=str(r["SEGMENT_NAME"]))
                )
        branches: list[FilterOption] = []
        if _table_exists(conn, "BRANCH_MASTER"):
            for r in conn.execute(
                "SELECT BRANCH_CODE, BRANCH_NAME FROM BRANCH_MASTER ORDER BY BRANCH_CODE"
            ):
                branches.append(
                    FilterOption(
                        code=str(r["BRANCH_CODE"]),
                        label=f"{r['BRANCH_CODE']} - {r['BRANCH_NAME']}",
                    )
                )
        return FilterOptions(segments=segments, branches=branches)
    finally:
        conn.close()


def list_customers(
    segment: str | None = None,
    branch_code: str | None = None,
    search: str | None = None,
    *,
    db_path: Path | str | None = None,
) -> list[CustomerSummary]:
    conn = get_connection(db_path)
    try:
        has_branch = _table_exists(conn, "BRANCH_MASTER")
        if has_branch:
            sql = (
                "SELECT c.CUSTOMER_ID, c.CUSTOMER_NAME, c.CUSTOMER_SEGMENT, "
                "c.PROVINCE, c.BRANCH_CODE, COALESCE(b.BRANCH_NAME, '') AS BRANCH_NAME, "
                "c.CUSTOMER_STATUS "
                "FROM CUSTOMER_MASTER c "
                "LEFT JOIN BRANCH_MASTER b ON c.BRANCH_CODE = b.BRANCH_CODE "
                "WHERE 1=1"
            )
        else:
            sql = (
                "SELECT c.CUSTOMER_ID, c.CUSTOMER_NAME, c.CUSTOMER_SEGMENT, "
                "c.PROVINCE, c.BRANCH_CODE, '' AS BRANCH_NAME, c.CUSTOMER_STATUS "
                "FROM CUSTOMER_MASTER c WHERE 1=1"
            )
        params: list[Any] = []
        if segment:
            sql += " AND c.CUSTOMER_SEGMENT = ?"
            params.append(segment)
        if branch_code:
            sql += " AND c.BRANCH_CODE = ?"
            params.append(branch_code)
        if search and search.strip():
            like = f"%{search.strip()}%"
            sql += " AND (c.CUSTOMER_ID LIKE ? OR c.CUSTOMER_NAME LIKE ?)"
            params.extend([like, like])
        sql += " ORDER BY c.CUSTOMER_ID"

        return [
            CustomerSummary(
                customer_id=str(r["CUSTOMER_ID"]),
                customer_name=str(r["CUSTOMER_NAME"] or ""),
                customer_segment=str(r["CUSTOMER_SEGMENT"] or ""),
                province=str(r["PROVINCE"] or ""),
                branch_code=str(r["BRANCH_CODE"] or ""),
                branch_name=str(r["BRANCH_NAME"] or ""),
                customer_status=str(r["CUSTOMER_STATUS"] or ""),
            )
            for r in conn.execute(sql, params).fetchall()
        ]
    finally:
        conn.close()


def get_customer_dashboard(
    customer_id: str,
    recent_limit: int = 30,
    *,
    db_path: Path | str | None = None,
) -> CustomerDashboard:
    conn = get_connection(db_path)
    try:
        cust_row = conn.execute(
            "SELECT * FROM CUSTOMER_MASTER WHERE CUSTOMER_ID = ?", (customer_id,)
        ).fetchone()
        if not cust_row:
            raise CustomerNotFoundError(f"Không tìm thấy khách hàng: {customer_id}")
        cust = dict(cust_row)

        branch_name = ""
        region = ""
        if _table_exists(conn, "BRANCH_MASTER") and cust.get("BRANCH_CODE"):
            b = conn.execute(
                "SELECT BRANCH_NAME, REGION FROM BRANCH_MASTER WHERE BRANCH_CODE = ?",
                (cust["BRANCH_CODE"],),
            ).fetchone()
            if b:
                branch_name = str(b["BRANCH_NAME"] or "")
                region = str(b["REGION"] or "")

        segment_name = str(cust.get("CUSTOMER_SEGMENT") or "")
        if _table_exists(conn, "SEGMENT_MASTER") and cust.get("CUSTOMER_SEGMENT"):
            s = conn.execute(
                "SELECT SEGMENT_NAME FROM SEGMENT_MASTER WHERE SEGMENT_CODE = ?",
                (cust["CUSTOMER_SEGMENT"],),
            ).fetchone()
            if s and s["SEGMENT_NAME"]:
                segment_name = str(s["SEGMENT_NAME"])

        profile = CustomerProfile(
            customer_id=str(cust["CUSTOMER_ID"]),
            cif_no=str(cust.get("CIF_NO") or ""),
            customer_name=str(cust.get("CUSTOMER_NAME") or ""),
            gender=str(cust.get("GENDER") or ""),
            date_of_birth=str(cust.get("DATE_OF_BIRTH") or ""),
            customer_segment=str(cust.get("CUSTOMER_SEGMENT") or ""),
            segment_name=segment_name,
            occupation_code=str(cust.get("OCCUPATION_CODE") or ""),
            province=str(cust.get("PROVINCE") or ""),
            branch_code=str(cust.get("BRANCH_CODE") or ""),
            branch_name=branch_name,
            region=region,
            customer_since=str(cust.get("CUSTOMER_SINCE") or ""),
            customer_status=str(cust.get("CUSTOMER_STATUS") or ""),
            kyc_level=str(cust.get("KYC_LEVEL") or ""),
            aml_risk_level=str(cust.get("AML_RISK_LEVEL") or ""),
        )

        tx_rows = (
            _rows_as_dicts(
                conn,
                "SELECT * FROM TRANSACTION_DATA WHERE CUSTOMER_ID = ? "
                "ORDER BY TRANSACTION_DATE DESC",
                (customer_id,),
            )
            if _table_exists(conn, "TRANSACTION_DATA")
            else []
        )

        total_debit = 0.0
        total_credit = 0.0
        cat_totals: dict[str, list[float]] = {}
        monthly: dict[str, list[float]] = {}

        for tx in tx_rows:
            amount = _to_float(tx.get("AMOUNT"))
            direction = str(tx.get("DR_CR_IND") or "").upper()
            tx_date = str(tx.get("TRANSACTION_DATE") or "")
            month_key = tx_date[:7] if len(tx_date) >= 7 else "Khác"

            if month_key not in monthly:
                monthly[month_key] = [0.0, 0.0, 0.0]
            monthly[month_key][2] += 1

            if direction == "DEBIT":
                total_debit += amount
                monthly[month_key][0] += amount
                raw_cat = str(tx.get("MERCHANT_CATEGORY") or "").strip()
                cat = raw_cat if raw_cat else _UNCATEGORIZED_LABEL
                if cat not in cat_totals:
                    cat_totals[cat] = [0.0, 0.0]
                cat_totals[cat][0] += amount
                cat_totals[cat][1] += 1
            elif direction == "CREDIT":
                total_credit += amount
                monthly[month_key][1] += amount

        spend_by_category = [
            CategorySpend(category=k, amount=v[0], tx_count=int(v[1]))
            for k, v in sorted(cat_totals.items(), key=lambda item: item[1][0], reverse=True)
        ]
        monthly_trend = [
            MonthlySpend(month=m, debit_amount=v[0], credit_amount=v[1], tx_count=int(v[2]))
            for m, v in sorted(monthly.items(), key=lambda item: item[0])
        ]

        features: dict[str, Any] = {}
        if _table_exists(conn, "CUSTOMER_FEATURE"):
            frow = conn.execute(
                "SELECT * FROM CUSTOMER_FEATURE WHERE CUSTOMER_ID = ? LIMIT 1", (customer_id,)
            ).fetchone()
            if frow:
                features = dict(frow)

        digital_activity = (
            _rows_as_dicts(
                conn,
                "SELECT * FROM DIGITAL_ACTIVITY WHERE CUSTOMER_ID = ? ORDER BY PERIOD_MONTH",
                (customer_id,),
            )
            if _table_exists(conn, "DIGITAL_ACTIVITY")
            else []
        )
        accounts = (
            _rows_as_dicts(
                conn, "SELECT * FROM ACCOUNT_MASTER WHERE CUSTOMER_ID = ?", (customer_id,)
            )
            if _table_exists(conn, "ACCOUNT_MASTER")
            else []
        )
        cards = (
            _rows_as_dicts(conn, "SELECT * FROM CARD_MASTER WHERE CUSTOMER_ID = ?", (customer_id,))
            if _table_exists(conn, "CARD_MASTER")
            else []
        )
        loans = (
            _rows_as_dicts(conn, "SELECT * FROM LOAN_MASTER WHERE CUSTOMER_ID = ?", (customer_id,))
            if _table_exists(conn, "LOAN_MASTER")
            else []
        )
        holdings = (
            _rows_as_dicts(
                conn,
                "SELECT * FROM CUSTOMER_PRODUCT_HOLDING WHERE CUSTOMER_ID = ?",
                (customer_id,),
            )
            if _table_exists(conn, "CUSTOMER_PRODUCT_HOLDING")
            else []
        )

        return CustomerDashboard(
            profile=profile,
            total_debit_spend=total_debit,
            total_credit_inflow=total_credit,
            tx_count=len(tx_rows),
            features=features,
            spend_by_category=spend_by_category,
            monthly_trend=monthly_trend,
            digital_activity=digital_activity,
            accounts=accounts,
            cards=cards,
            loans=loans,
            holdings=holdings,
            recent_transactions=tx_rows[:recent_limit],
        )
    finally:
        conn.close()


def get_sample_prompts(db_path: Path | str | None = None) -> list[str]:
    conn = get_connection(db_path)
    try:
        if not _table_exists(conn, "SAMPLE_PROMPTS"):
            return []
        rows = conn.execute("SELECT SAMPLE_PROMPT FROM SAMPLE_PROMPTS").fetchall()
        return [str(r["SAMPLE_PROMPT"]).strip() for r in rows if r["SAMPLE_PROMPT"]]
    finally:
        conn.close()
