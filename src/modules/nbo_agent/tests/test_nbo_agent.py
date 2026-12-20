import io
from pathlib import Path
from unittest.mock import patch

import openpyxl
import pytest

from modules.customer import CustomerNotFoundError
from modules.data_sync import sync_from_xlsx_bytes
from modules.nbo_agent import (
    AIAnalysisPayload,
    AIInsight,
    CampaignRecommendation,
    ProductRecommendation,
    RecommendationBundle,
    analyze_customer,
    get_customer_nbo_context,
    get_latest_analysis,
)
from shared.openai_client import OpenAIClientError


def _seed_nbo_db(tmp_path: Path) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CUSTOMER_MASTER"
    ws.append(
        [
            "CUSTOMER_ID",
            "CUSTOMER_NAME",
            "CUSTOMER_SEGMENT",
            "OCCUPATION_CODE",
            "PROVINCE",
            "BRANCH_CODE",
            "CUSTOMER_STATUS",
        ]
    )
    ws.append(["CIF1", "Vũ Quang Phong", "AFFLUENT", "GIAO_VIEN", "Đà Nẵng", "LPB004", "ACTIVE"])

    sig = wb.create_sheet("CUSTOMER_SIGNAL")
    sig.append(
        [
            "SIGNAL_ID",
            "CUSTOMER_ID",
            "SIGNAL_CODE",
            "SIGNAL_NAME",
            "SIGNAL_CATEGORY",
            "SIGNAL_SCORE",
            "SIGNAL_LEVEL",
            "SIGNAL_REASON",
            "PRIORITY_SCORE",
            "IS_ACTIVE",
        ]
    )
    sig.append(
        [
            "S1",
            "CIF1",
            "DIGITAL_ACTIVE",
            "Hoạt động digital cao",
            "DIGITAL",
            89,
            "HIGH",
            "48 logins MTD",
            98,
            "Y",
        ]
    )

    nbo = wb.create_sheet("NEXT_BEST_OFFER")
    nbo.append(
        [
            "NBO_ID",
            "CUSTOMER_ID",
            "SIGNAL_ID",
            "SIGNAL_CODE",
            "OFFER_TYPE",
            "RECOMMENDED_PRODUCT_CODE",
            "RECOMMENDED_PRODUCT_NAME",
            "RECOMMENDED_CAMPAIGN_CODE",
            "RECOMMENDED_CAMPAIGN_NAME",
            "NBO_SCORE",
            "NBO_REASON",
            "ACTION_CHANNEL",
        ]
    )
    nbo.append(
        [
            "N1",
            "CIF1",
            "S1",
            "DIGITAL_ACTIVE",
            "PRODUCT",
            "CC_CASHBACK",
            "Thẻ tín dụng Cashback",
            "BILL_CASHBACK",
            "Hoàn tiền hóa đơn",
            95,
            "Digital cao",
            "MOBILE_APP_PUSH",
        ]
    )

    pm = wb.create_sheet("PRODUCT_MASTER")
    pm.append(
        ["PRODUCT_CODE", "PRODUCT_NAME", "PRODUCT_TYPE", "TARGET_SEGMENT", "PRODUCT_DESCRIPTION"]
    )
    pm.append(
        ["CC_CASHBACK", "Thẻ tín dụng Cashback", "CARD", "MASS/AFFLUENT", "Hoàn tiền chi tiêu"]
    )

    cm = wb.create_sheet("CAMPAIGN_MASTER")
    cm.append(["CAMPAIGN_CODE", "CAMPAIGN_NAME", "TARGET_CATEGORY", "CAMPAIGN_DESCRIPTION"])
    cm.append(["BILL_CASHBACK", "Hoàn tiền hóa đơn", "UTILITY", "Hoàn tiền điện nước"])

    pr = wb.create_sheet("PRODUCT_MATCHING_RULE")
    pr.append(["SIGNAL_CODE", "RECOMMENDED_PRODUCT_CODE", "RULE_DESCRIPTION"])
    pr.append(["DIGITAL_ACTIVE", "CC_CASHBACK", "Đẩy thẻ"])

    cr = wb.create_sheet("CAMPAIGN_MATCHING_RULE")
    cr.append(["SIGNAL_CODE", "RECOMMENDED_CAMPAIGN_CODE", "RULE_DESCRIPTION"])
    cr.append(["DIGITAL_ACTIVE", "BILL_CASHBACK", "Đẩy hóa đơn"])

    buf = io.BytesIO()
    wb.save(buf)
    db_file = tmp_path / "nbo.db"
    sync_from_xlsx_bytes(buf.getvalue(), db_path=db_file, source_url="test://")
    return db_file


def _sample_payload() -> AIAnalysisPayload:
    return AIAnalysisPayload(
        insight=AIInsight(
            summary="Khách hàng có mức độ tương tác số cao.",
            customer_segment_assessment="Affluent giàu tiềm năng mở rộng thẻ tín dụng.",
            lifestyle_analysis="Ưa chuộng giao dịch online nhanh gọn.",
            spending_behavior_analysis="Tập trung thanh toán tiện ích và số hóa.",
            engagement_status="HIGH_ENGAGEMENT",
            engagement_signals=["48 lượt đăng nhập app MTD"],
            key_opportunities=["Mở thẻ tín dụng Cashback"],
        ),
        recommendations=RecommendationBundle(
            next_best_offer_headline="LPB Cashback Credit Card + Hoàn tiền hóa đơn",
            product_recommendations=[
                ProductRecommendation(
                    product_code="CC_CASHBACK",
                    product_name="Thẻ tín dụng Cashback",
                    priority_score=95,
                    fit_reason="Tương tác app cao, chưa có thẻ tín dụng.",
                    supporting_behaviors=["48 lượt login/tháng"],
                )
            ],
            loyalty_and_campaign_recommendations=[
                CampaignRecommendation(
                    campaign_code="BILL_CASHBACK",
                    campaign_name="Hoàn tiền hóa đơn",
                    reason="Khuyến khích thanh toán định kỳ qua app.",
                    action_channel="MOBILE_APP_PUSH",
                )
            ],
            insurance_or_installment_offer="Gói bảo hiểm du lịch / trả góp 0% khi mở thẻ.",
            rm_talking_points=[
                "Anh/chị đang dùng app rất thường xuyên, có thể nhận thêm hoàn tiền."
            ],
        ),
    )


def test_get_customer_nbo_context_includes_signals_and_catalog(tmp_path: Path):
    db_file = _seed_nbo_db(tmp_path)
    ctx = get_customer_nbo_context("CIF1", db_path=db_file)
    assert len(ctx["signals"]) == 1
    assert len(ctx["existing_offers"]) == 1
    assert len(ctx["product_catalog"]) == 1
    assert len(ctx["campaign_catalog"]) == 1

    with pytest.raises(CustomerNotFoundError):
        get_customer_nbo_context("CIF_404", db_path=db_file)


def test_analyze_customer_persists_real_ai_result(tmp_path: Path):
    db_file = _seed_nbo_db(tmp_path)
    assert get_latest_analysis("CIF1", db_path=db_file) is None

    with patch(
        "modules.nbo_agent.service.parse_structured_completion",
        return_value=_sample_payload(),
    ) as mock_parse:
        res = analyze_customer("CIF1", db_path=db_file)

    mock_parse.assert_called_once()
    assert res.customer_id == "CIF1"
    assert res.analysis.insight.engagement_status == "HIGH_ENGAGEMENT"

    reloaded = get_latest_analysis("CIF1", db_path=db_file)
    assert reloaded is not None
    assert (
        reloaded.analysis.recommendations.product_recommendations[0].product_code == "CC_CASHBACK"
    )


def test_analyze_customer_propagates_openai_error_without_saving(tmp_path: Path):
    db_file = _seed_nbo_db(tmp_path)
    with patch(
        "modules.nbo_agent.service.parse_structured_completion",
        side_effect=OpenAIClientError("API key invalid"),
    ):
        with pytest.raises(OpenAIClientError, match="API key invalid"):
            analyze_customer("CIF1", db_path=db_file)

    assert get_latest_analysis("CIF1", db_path=db_file) is None
