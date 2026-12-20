from typing import Literal

from pydantic import BaseModel, Field


class AIInsight(BaseModel):
    summary: str = Field(..., description="Tóm tắt tổng quan khách hàng 2-3 câu bằng tiếng Việt")
    customer_segment_assessment: str = Field(..., description="Đánh giá phân khúc và giá trị KH")
    lifestyle_analysis: str = Field(
        ..., description="Phân tích phong cách sống & sở thích chi tiêu"
    )
    spending_behavior_analysis: str = Field(..., description="Phân tích xu hướng chi tiêu 180 ngày")
    engagement_status: Literal["HIGH_ENGAGEMENT", "STABLE", "DISENGAGEMENT_RISK"]
    engagement_signals: list[str] = Field(
        ..., description="Các tín hiệu gắn kết hoặc rủi ro rời bỏ cụ thể kèm số liệu"
    )
    key_opportunities: list[str] = Field(..., description="Cơ hội upsell/cross-sell nổi bật")


class ProductRecommendation(BaseModel):
    product_code: str
    product_name: str
    priority_score: int = Field(..., ge=1, le=100)
    fit_reason: str = Field(..., description="Lý do sản phẩm phù hợp với khách hàng")
    supporting_behaviors: list[str] = Field(
        ..., description="Hành vi giao dịch/số liệu dẫn tới gợi ý này"
    )


class CampaignRecommendation(BaseModel):
    campaign_code: str
    campaign_name: str
    reason: str
    action_channel: str


class RecommendationBundle(BaseModel):
    next_best_offer_headline: str = Field(..., description="Đề xuất Next Best Offer ưu tiên số 1")
    product_recommendations: list[ProductRecommendation]
    loyalty_and_campaign_recommendations: list[CampaignRecommendation]
    insurance_or_installment_offer: str = Field(
        ..., description="Gợi ý gói bảo hiểm hoặc trả góp phù hợp"
    )
    rm_talking_points: list[str] = Field(
        ..., description="Gợi ý 2-4 câu mở lời tư vấn thực tế cho RM"
    )


class AIAnalysisPayload(BaseModel):
    insight: AIInsight
    recommendations: RecommendationBundle


class CustomerAnalysisResult(BaseModel):
    customer_id: str
    model: str
    analyzed_at: str
    analysis: AIAnalysisPayload
