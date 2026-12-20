import io
import sqlite3
from pathlib import Path

import openpyxl
import pytest

from modules.data_sync import (
    DataSyncError,
    extract_sheet_id,
    get_sync_status,
    sync_from_xlsx_bytes,
)


def _build_sample_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CUSTOMER_MASTER"
    ws.append(["CUSTOMER_ID", "CUSTOMER_NAME", "CUSTOMER_SEGMENT"])
    ws.append(["CIF1", "Nguyễn Văn A", "AFFLUENT"])

    ws_tx = wb.create_sheet("TRANSACTION_DATA")
    ws_tx.append(["TRANSACTION_ID", "CUSTOMER_ID", "AMOUNT", "MERCHANT_CATEGORY"])
    ws_tx.append(["TX1", "CIF1", 500000, "TRAVEL"])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_extract_sheet_id_parses_standard_url():
    url = "https://docs.google.com/spreadsheets/d/1IBYCdqaKZAwtAtqb4w7MwXWxLCSTfxsn/edit?gid=859669484#gid=859669484"
    assert extract_sheet_id(url) == "1IBYCdqaKZAwtAtqb4w7MwXWxLCSTfxsn"


def test_extract_sheet_id_raises_on_invalid_url():
    with pytest.raises(DataSyncError):
        extract_sheet_id("https://example.com/not-a-sheet")


def test_sync_from_xlsx_bytes_creates_tables_indexes_and_preserves_ai_analyses(tmp_path: Path):
    db_file = tmp_path / "sync.db"
    counts = sync_from_xlsx_bytes(_build_sample_xlsx_bytes(), db_path=db_file, source_url="test://")
    assert counts["CUSTOMER_MASTER"] == 1
    assert counts["TRANSACTION_DATA"] == 1

    # Seed an AI analysis row and re-sync; it must survive.
    conn = sqlite3.connect(db_file)
    conn.execute(
        "INSERT INTO ai_analyses (customer_id, model, analysis_json, analyzed_at) "
        "VALUES ('CIF1', 'gpt-4o-mini', '{\"ok\": true}', '2026-01-01T00:00:00Z')"
    )
    conn.commit()
    conn.close()

    sync_from_xlsx_bytes(_build_sample_xlsx_bytes(), db_path=db_file, source_url="test://")

    conn = sqlite3.connect(db_file)
    saved = conn.execute("SELECT COUNT(*) FROM ai_analyses").fetchone()[0]
    conn.close()
    assert saved == 1

    status = get_sync_status(db_path=db_file)
    assert status["synced"] is True
    assert status["tables"]["CUSTOMER_MASTER"] == 1


def test_sync_from_corrupt_bytes_preserves_existing_db(tmp_path: Path):
    db_file = tmp_path / "sync.db"
    sync_from_xlsx_bytes(_build_sample_xlsx_bytes(), db_path=db_file, source_url="test://")

    with pytest.raises(DataSyncError):
        sync_from_xlsx_bytes(b"not-a-valid-xlsx", db_path=db_file, source_url="test://")

    status = get_sync_status(db_path=db_file)
    assert status["synced"] is True
    assert status["tables"]["CUSTOMER_MASTER"] == 1
