from typing import Any

from pydantic import BaseModel


class FilterOption(BaseModel):
    code: str
    label: str


class FilterOptions(BaseModel):
    segments: list[FilterOption]
    branches: list[FilterOption]


class CustomerSummary(BaseModel):
    customer_id: str
    customer_name: str
    customer_segment: str
    province: str = ""
    branch_code: str = ""
    branch_name: str = ""
    customer_status: str = ""


class CustomerProfile(BaseModel):
    customer_id: str
    cif_no: str = ""
    customer_name: str
    gender: str = ""
    date_of_birth: str = ""
    customer_segment: str = ""
    segment_name: str = ""
    occupation_code: str = ""
    province: str = ""
    branch_code: str = ""
    branch_name: str = ""
    region: str = ""
    customer_since: str = ""
    customer_status: str = ""
    kyc_level: str = ""
    aml_risk_level: str = ""


class CategorySpend(BaseModel):
    category: str
    amount: float
    tx_count: int


class MonthlySpend(BaseModel):
    month: str
    debit_amount: float
    credit_amount: float
    tx_count: int


class CustomerDashboard(BaseModel):
    profile: CustomerProfile
    total_debit_spend: float
    total_credit_inflow: float
    tx_count: int
    features: dict[str, Any]
    spend_by_category: list[CategorySpend]
    monthly_trend: list[MonthlySpend]
    digital_activity: list[dict[str, Any]]
    accounts: list[dict[str, Any]]
    cards: list[dict[str, Any]]
    loans: list[dict[str, Any]]
    holdings: list[dict[str, Any]]
    recent_transactions: list[dict[str, Any]]
