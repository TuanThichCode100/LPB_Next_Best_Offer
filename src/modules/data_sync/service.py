import io
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import openpyxl

from shared.config import get_settings
from shared.db import get_connection

_SHEET_ID_RE = re.compile(r"/spreadsheets/d/([a-zA-Z0-9_-]+)")
_INDEX_SPECS: dict[str, list[str]] = {
    "TRANSACTION_DATA": ["CUSTOMER_ID", "TRANSACTION_DATE"],
    "ACCOUNT_MASTER": ["CUSTOMER_ID"],
    "CARD_MASTER": ["CUSTOMER_ID"],
    "LOAN_MASTER": ["CUSTOMER_ID"],
    "CUSTOMER_PRODUCT_HOLDING": ["CUSTOMER_ID"],
    "DIGITAL_ACTIVITY": ["CUSTOMER_ID", "PERIOD_MONTH"],
    "CUSTOMER_FEATURE": ["CUSTOMER_ID"],
    "CUSTOMER_SIGNAL": ["CUSTOMER_ID"],
    "NEXT_BEST_OFFER": ["CUSTOMER_ID"],
}


class DataSyncError(RuntimeError):
    """Raised when Google Sheet download or SQLite sync fails."""


def extract_sheet_id(url: str) -> str:
    match = _SHEET_ID_RE.search(url or "")
    if not match:
        raise DataSyncError(f"URL Google Sheet không hợp lệ: {url}")
    return match.group(1)


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _normalize_cell(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (datetime,)):
        return value.strftime("%Y-%m-%d")
    if hasattr(value, "isoformat") and not isinstance(value, str):
        return value.isoformat()
    if isinstance(value, bool):
        return int(value)
    return value


def _ensure_meta_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS _sync_meta (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            source_url TEXT NOT NULL,
            synced_at TEXT NOT NULL,
            tables_json TEXT NOT NULL
        )
        """
    )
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


def _parse_workbook(xlsx_bytes: bytes) -> dict[str, tuple[list[str], list[tuple[Any, ...]]]]:
    try:
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), read_only=True, data_only=True)
    except Exception as exc:
        raise DataSyncError(f"Không đọc được dữ liệu .xlsx từ Google Sheet: {exc}") from exc

    parsed: dict[str, tuple[list[str], list[tuple[Any, ...]]]] = {}
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows_iter = ws.iter_rows(values_only=True)
            header_row = next(rows_iter, None)
            if not header_row:
                continue
            headers = [
                str(col).strip() if col is not None and str(col).strip() else f"COL_{idx}"
                for idx, col in enumerate(header_row, start=1)
            ]
            num_cols = len(headers)
            data_rows: list[tuple[Any, ...]] = []
            for raw_row in rows_iter:
                if raw_row is None or all(v is None or str(v).strip() == "" for v in raw_row):
                    continue
                padded = list(raw_row[:num_cols]) + [None] * max(0, num_cols - len(raw_row))
                data_rows.append(tuple(_normalize_cell(v) for v in padded))
            parsed[sheet_name.strip()] = (headers, data_rows)
    finally:
        wb.close()

    if not parsed:
        raise DataSyncError("File Google Sheet không chứa sheet dữ liệu nào.")
    return parsed


def sync_from_xlsx_bytes(
    xlsx_bytes: bytes,
    *,
    db_path: Path | str | None = None,
    source_url: str = "",
) -> dict[str, int]:
    """Atomically replace all sheet tables in SQLite while preserving ai_analyses."""
    parsed = _parse_workbook(xlsx_bytes)
    table_counts: dict[str, int] = {}
    now_iso = datetime.now(timezone.utc).isoformat()

    conn = get_connection(db_path)
    try:
        with conn:
            _ensure_meta_tables(conn)
            for table_name, (headers, rows) in parsed.items():
                staging = f"__stg_{table_name}"
                q_staging = _quote_ident(staging)
                q_table = _quote_ident(table_name)
                cols_def = ", ".join(f"{_quote_ident(col)}" for col in headers)

                conn.execute(f"DROP TABLE IF EXISTS {q_staging}")
                conn.execute(f"CREATE TABLE {q_staging} ({cols_def})")
                if rows:
                    placeholders = ", ".join("?" for _ in headers)
                    conn.executemany(
                        f"INSERT INTO {q_staging} ({cols_def}) VALUES ({placeholders})",
                        rows,
                    )

                conn.execute(f"DROP TABLE IF EXISTS {q_table}")
                conn.execute(f"ALTER TABLE {q_staging} RENAME TO {q_table}")

                for idx_col in _INDEX_SPECS.get(table_name, []):
                    if idx_col in headers:
                        idx_name = _quote_ident(f"idx_{table_name}_{idx_col}")
                        conn.execute(
                            f"CREATE INDEX IF NOT EXISTS {idx_name} "
                            f"ON {q_table} ({_quote_ident(idx_col)})"
                        )
                table_counts[table_name] = len(rows)

            conn.execute(
                """
                INSERT INTO _sync_meta (id, source_url, synced_at, tables_json)
                VALUES (1, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    source_url = excluded.source_url,
                    synced_at = excluded.synced_at,
                    tables_json = excluded.tables_json
                """,
                (source_url, now_iso, json.dumps(table_counts, ensure_ascii=False)),
            )
    except DataSyncError:
        raise
    except Exception as exc:
        raise DataSyncError(f"Lỗi ghi dữ liệu vào SQLite: {exc}") from exc
    finally:
        conn.close()

    return table_counts


def sync_google_sheet(
    sheet_url: str | None = None,
    *,
    db_path: Path | str | None = None,
    timeout: float = 45.0,
) -> dict[str, Any]:
    url = sheet_url or get_settings().google_sheet_url
    sheet_id = extract_sheet_id(url)
    export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"
    try:
        with httpx.Client(follow_redirects=True, timeout=timeout) as client:
            resp = client.get(export_url)
            resp.raise_for_status()
            xlsx_bytes = resp.content
    except Exception as exc:
        raise DataSyncError(f"Không tải được Google Sheet ({export_url}): {exc}") from exc

    counts = sync_from_xlsx_bytes(xlsx_bytes, db_path=db_path, source_url=url)
    return {"synced": True, "source_url": url, "tables": counts, **get_sync_status(db_path)}


def get_sync_status(db_path: Path | str | None = None) -> dict[str, Any]:
    target = Path(db_path) if db_path is not None else get_settings().db_path
    if not target.exists():
        return {"synced": False, "source_url": "", "synced_at": None, "tables": {}}

    conn = get_connection(target)
    try:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='_sync_meta'"
        ).fetchone()
        if not row:
            return {"synced": False, "source_url": "", "synced_at": None, "tables": {}}
        meta = conn.execute(
            "SELECT source_url, synced_at, tables_json FROM _sync_meta WHERE id = 1"
        ).fetchone()
        if not meta:
            return {"synced": False, "source_url": "", "synced_at": None, "tables": {}}
        return {
            "synced": True,
            "source_url": meta["source_url"],
            "synced_at": meta["synced_at"],
            "tables": json.loads(meta["tables_json"]),
        }
    finally:
        conn.close()


def ensure_synced(db_path: Path | str | None = None) -> dict[str, Any]:
    status = get_sync_status(db_path)
    if status["synced"]:
        return status
    return sync_google_sheet(db_path=db_path)
