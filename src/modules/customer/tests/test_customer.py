import io
from pathlib import Path

import openpyxl
import pytest

from modules.customer import (
    CustomerNotFoundError,
    get_customer_dashboard,
    get_filter_options,
    get_sample_prompts,
    list_customers,
)
from modules.data_sync import sync_from_xlsx_bytes


def _seed_customer_db(tmp_path: Path) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CUSTOMER_MASTER"
    ws.append(
        [
            "CUSTOMER_ID",
            "CIF_NO",
            "CUSTOMER_NAME",
            "GENDER",
            "DATE_OF_BIRTH",
            "CUSTOMER_SEGMENT",
            "OCCUPATION_CODE",
            "PROVINCE",
            "BRANCH_CODE",
            "CUSTOMER_SINCE",
            "CUSTOMER_STATUS",
            "KYC_LEVEL",
            "AML_RISK_LEVEL",
        ]
    )
    ws.append(
        [
            "CIF1",
            "CIF1",
            "Nguyễn Văn An",
            "M",
            "1990-01-01",
            "AFFLUENT",
            "NHAN_VIEN_VP",
            "Hà Nội",
            "LPB001",
            "2020-01-01",
            "ACTIVE",
            "FULL",
            "LOW",
        ]
    )
    ws.append(
        [
            "CIF2",
            "CIF2",
            "Trần Thị Bình",
            "F",
            "1995-05-05",
            "MASS",
            "KINH_DOANH_TU_DO",
            "Đà Nẵng",
            "LPB004",
            "2022-01-01",
            "ACTIVE",
            "FULL",
            "LOW",
        ]
    )

    br = wb.create_sheet("BRANCH_MASTER")
    br.append(["BRANCH_CODE", "BRANCH_NAME", "REGION", "PROVINCE"])
    br.append(["LPB001", "Hà Nội - Hội sở", "Miền Bắc", "Hà Nội"])
    br.append(["LPB004", "Đà Nẵng", "Miền Trung", "Đà Nẵng"])

    seg = wb.create_sheet("SEGMENT_MASTER")
    seg.append(["SEGMENT_CODE", "SEGMENT_NAME", "SEGMENT_DESCRIPTION"])
    seg.append(["AFFLUENT", "Affluent", "Khách hàng thu nhập cao"])
    seg.append(["MASS", "Mass Retail", "Khách hàng phổ thông"])

    acc = wb.create_sheet("ACCOUNT_MASTER")
    acc.append(
        [
            "ACCOUNT_ID",
            "CUSTOMER_ID",
            "ACCOUNT_NO_MASKED",
            "PRODUCT_CODE",
            "ACCOUNT_TYPE",
            "ACCOUNT_STATUS",
            "CURRENT_BALANCE",
            "AVG_BALANCE_90D",
        ]
    )
    acc.append(
        ["AC1", "CIF1", "1111****2222", "CASA_STD", "CASA", "ACTIVE", 50_000_000, 40_000_000]
    )

    card = wb.create_sheet("CARD_MASTER")
    card.append(
        [
            "CARD_ID",
            "CUSTOMER_ID",
            "CARD_NO_MASKED",
            "CARD_TYPE",
            "CARD_PRODUCT_CODE",
            "CARD_STATUS",
            "CREDIT_LIMIT",
            "OUTSTANDING_BALANCE",
        ]
    )
    card.append(["CD1", "CIF1", "9704****1111", "DEBIT", "DEBIT_STD", "ACTIVE", 0, 0])

    loan = wb.create_sheet("LOAN_MASTER")
    loan.append(
        [
            "LOAN_ID",
            "CUSTOMER_ID",
            "LOAN_TYPE",
            "PRODUCT_CODE",
            "OUTSTANDING_AMOUNT",
            "LOAN_STATUS",
            "DPD",
        ]
    )

    hld = wb.create_sheet("CUSTOMER_PRODUCT_HOLDING")
    hld.append(["HOLDING_ID", "CUSTOMER_ID", "PRODUCT_CODE", "PRODUCT_TYPE", "OPEN_DATE", "STATUS"])
    hld.append(["H1", "CIF1", "CASA_STD", "ACCOUNT", "2020-01-01", "ACTIVE"])

    tx = wb.create_sheet("TRANSACTION_DATA")
    tx.append(
        [
            "TRANSACTION_ID",
            "CUSTOMER_ID",
            "TRANSACTION_DATE",
            "TRANSACTION_TYPE",
            "DR_CR_IND",
            "AMOUNT",
            "CURRENCY",
            "CHANNEL",
            "MERCHANT_NAME",
            "MERCHANT_CATEGORY",
            "TRANSACTION_DESCRIPTION",
            "TRANSACTION_STATUS",
        ]
    )
    tx.append(
        [
            "T1",
            "CIF1",
            "2026-04-01",
            "ATM_WITHDRAWAL",
            "DEBIT",
            1_000_000,
            "VND",
            "ATM",
            "",
            "",
            "RUT TIEN",
            "SUCCESS",
        ]
    )
    tx.append(
        [
            "T2",
            "CIF1",
            "2026-05-02",
            "QR_PAYMENT",
            "DEBIT",
            2_000_000,
            "VND",
            "QR",
            "Agoda",
            "TRAVEL",
            "AGODA",
            "SUCCESS",
        ]
    )
    tx.append(
        [
            "T3",
            "CIF1",
            "2026-05-10",
            "SALARY",
            "CREDIT",
            20_000_000,
            "VND",
            "IB",
            "",
            "",
            "LUONG",
            "SUCCESS",
        ]
    )

    dig = wb.create_sheet("DIGITAL_ACTIVITY")
    dig.append(
        [
            "CUSTOMER_ID",
            "PERIOD_MONTH",
            "MOBILE_APP_ACTIVE_FLAG",
            "APP_LOGIN_COUNT",
            "QR_PAYMENT_COUNT",
            "BILL_PAYMENT_COUNT",
            "ONLINE_TRANSFER_COUNT",
            "ONLINE_SAVING_OPEN_COUNT",
        ]
    )
    dig.append(["CIF1", "2026-05", "Y", 30, 12, 4, 9, 1])

    feat = wb.create_sheet("CUSTOMER_FEATURE")
    feat.append(
        [
            "CUSTOMER_ID",
            "PERIOD_END_DATE",
            "TXN_COUNT_180D",
            "DEBIT_AMOUNT_180D",
            "CREDIT_AMOUNT_180D",
            "QR_PAYMENT_RATIO_180D",
            "ECOMMERCE_SPEND_180D",
            "UTILITY_SPEND_180D",
            "FAMILY_SPEND_180D",
            "TRAVEL_SPEND_180D",
            "FNB_SPEND_180D",
            "SALARY_INCOME_180D",
            "AVG_BALANCE_90D",
            "APP_LOGIN_COUNT_MTD",
            "BILL_PAYMENT_COUNT_MTD",
            "ONLINE_TRANSFER_COUNT_MTD",
            "ACTIVE_LOAN_COUNT",
            "ACTIVE_CREDIT_CARD_COUNT",
        ]
    )
    feat.append(
        [
            "CIF1",
            "2026-05-28",
            2,
            3_000_000,
            20_000_000,
            0.5,
            0,
            0,
            0,
            2_000_000,
            0,
            20_000_000,
            40_000_000,
            30,
            4,
            9,
            0,
            0,
        ]
    )

    prompts = wb.create_sheet("SAMPLE_PROMPTS")
    prompts.append(["SAMPLE_PROMPT"])
    prompts.append(["Phân tích khách hàng CIF1."])

    buf = io.BytesIO()
    wb.save(buf)
    db_file = tmp_path / "cust.db"
    sync_from_xlsx_bytes(buf.getvalue(), db_path=db_file, source_url="test://")
    return db_file


def test_list_customers_filters_by_segment_branch_and_search(tmp_path: Path):
    db_file = _seed_customer_db(tmp_path)
    assert len(list_customers(db_path=db_file)) == 2
    assert [c.customer_id for c in list_customers(segment="AFFLUENT", db_path=db_file)] == ["CIF1"]
    assert [c.customer_id for c in list_customers(branch_code="LPB004", db_path=db_file)] == [
        "CIF2"
    ]
    assert [c.customer_id for c in list_customers(search="Bình", db_path=db_file)] == ["CIF2"]

    opts = get_filter_options(db_path=db_file)
    assert len(opts.segments) == 2
    assert len(opts.branches) == 2
    assert get_sample_prompts(db_path=db_file) == ["Phân tích khách hàng CIF1."]


def test_get_customer_dashboard_groups_blank_category_and_sorts_months(tmp_path: Path):
    db_file = _seed_customer_db(tmp_path)
    dash = get_customer_dashboard("CIF1", db_path=db_file)

    assert dash.profile.customer_name == "Nguyễn Văn An"
    assert dash.profile.branch_name == "Hà Nội - Hội sở"
    assert dash.total_debit_spend == 3_000_000
    assert dash.total_credit_inflow == 20_000_000

    cats = {item.category: item.amount for item in dash.spend_by_category}
    assert cats["TRAVEL"] == 2_000_000
    assert cats["Khác / Rút tiền & Chuyển khoản"] == 1_000_000

    months = [m.month for m in dash.monthly_trend]
    assert months == ["2026-04", "2026-05"]


def test_get_customer_dashboard_raises_not_found(tmp_path: Path):
    db_file = _seed_customer_db(tmp_path)
    with pytest.raises(CustomerNotFoundError):
        get_customer_dashboard("CIF_KHONG_TON_TAI", db_path=db_file)
