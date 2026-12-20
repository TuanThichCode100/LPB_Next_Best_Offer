import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from modules.customer import (
    CustomerDashboard,
    CustomerNotFoundError,
    CustomerSummary,
    FilterOptions,
    get_customer_dashboard,
    get_filter_options,
    get_sample_prompts,
    list_customers,
)
from modules.data_sync import DataSyncError, ensure_synced, get_sync_status, sync_google_sheet
from modules.nbo_agent import CustomerAnalysisResult, analyze_customer, get_latest_analysis
from modules.rm_copilot import ChatRequest, ChatResponse, chat_with_copilot
from shared.config import get_settings
from shared.openai_client import OpenAIClientError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        ensure_synced()
    except DataSyncError as exc:
        logger.warning("Khởi động chưa đồng bộ được Google Sheet: %s", exc)
    yield


app = FastAPI(
    title="LP Bank Next Best Offer — AI RM Copilot API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    cfg = get_settings()
    return {
        "status": "ok",
        "provider": cfg.normalized_provider,
        "model": cfg.active_model,
        "api_key_configured": "yes" if cfg.has_active_api_key else "no",
        "openai_key_configured": "yes" if bool(cfg.openai_api_key.strip()) else "no",
    }


@app.get("/api/sync/status")
def sync_status() -> dict:
    return get_sync_status()


@app.post("/api/sync")
def trigger_sync() -> dict:
    try:
        return sync_google_sheet()
    except DataSyncError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/filters", response_model=FilterOptions)
def filters() -> FilterOptions:
    return get_filter_options()


@app.get("/api/prompts", response_model=list[str])
def prompts() -> list[str]:
    return get_sample_prompts()


@app.get("/api/customers", response_model=list[CustomerSummary])
def customers(
    segment: str | None = Query(default=None),
    branch_code: str | None = Query(default=None),
    search: str | None = Query(default=None),
) -> list[CustomerSummary]:
    return list_customers(segment=segment or None, branch_code=branch_code or None, search=search)


@app.get("/api/customers/{customer_id}/dashboard", response_model=CustomerDashboard)
def customer_dashboard(customer_id: str) -> CustomerDashboard:
    try:
        return get_customer_dashboard(customer_id)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/customers/{customer_id}/analysis", response_model=CustomerAnalysisResult | None)
def customer_analysis(customer_id: str) -> CustomerAnalysisResult | None:
    try:
        get_customer_dashboard(customer_id, recent_limit=1)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return get_latest_analysis(customer_id)


@app.post("/api/customers/{customer_id}/analyze", response_model=CustomerAnalysisResult)
def run_customer_analysis(customer_id: str) -> CustomerAnalysisResult:
    try:
        return analyze_customer(customer_id)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenAIClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/customers/{customer_id}/chat", response_model=ChatResponse)
def copilot_chat(customer_id: str, payload: ChatRequest) -> ChatResponse:
    try:
        return chat_with_copilot(
            customer_id=customer_id,
            message=payload.message,
            history=payload.history,
        )
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenAIClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
