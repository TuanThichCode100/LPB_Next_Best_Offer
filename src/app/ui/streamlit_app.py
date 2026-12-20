import os
from typing import Any

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="LP Bank — AI RM Copilot (Next Best Offer)",
    page_icon="🏦",
    layout="wide",
)


def _fmt_vnd(value: Any) -> str:
    try:
        return f"{float(value or 0):,.0f} đ"
    except (TypeError, ValueError):
        return "0 đ"


def _api_get(path: str, params: dict[str, Any] | None = None) -> Any:
    resp = httpx.get(f"{API_BASE}{path}", params=params, timeout=30.0)
    if resp.status_code >= 400:
        detail = resp.json().get("detail", resp.text) if resp.content else resp.text
        raise RuntimeError(f"API lỗi ({resp.status_code}): {detail}")
    return resp.json()


def _api_post(path: str, payload: dict[str, Any] | None = None, timeout: float = 90.0) -> Any:
    resp = httpx.post(f"{API_BASE}{path}", json=payload, timeout=timeout)
    if resp.status_code >= 400:
        detail = resp.json().get("detail", resp.text) if resp.content else resp.text
        raise RuntimeError(f"API lỗi ({resp.status_code}): {detail}")
    return resp.json()


st.title("LP Bank — AI RM Copilot (Next Best Offer)")
st.caption(
    "Phân tích chi tiêu khách hàng & gợi ý sản phẩm/loyalty bằng OpenAI API thật (0% fallback)"
)

# --- Sidebar: Sync & Customer Selection ---
with st.sidebar:
    st.header("Đồng bộ dữ liệu")
    try:
        sync_info = _api_get("/api/sync/status")
        if sync_info.get("synced"):
            n_cust = sync_info.get("tables", {}).get("CUSTOMER_MASTER", 0)
            n_tx = sync_info.get("tables", {}).get("TRANSACTION_DATA", 0)
            st.success(f"Đã đồng bộ: {n_cust} KH · {n_tx:,} giao dịch")
            st.caption(f"Cập nhật: {sync_info.get('synced_at', '')[:19]} UTC")
        else:
            st.warning("Chưa đồng bộ dữ liệu Google Sheet.")
    except Exception as exc:
        st.error(f"Không kết nối được FastAPI ({API_BASE}): {exc}")
        st.stop()

    if st.button("Đồng bộ Google Sheet", use_container_width=True):
        with st.spinner("Đang tải 19 sheet từ Google Sheet vào SQLite..."):
            try:
                _api_post("/api/sync", timeout=90.0)
                st.success("Đồng bộ thành công!")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    st.divider()
    st.header("Chọn khách hàng")
    filters = _api_get("/api/filters")
    seg_opts = {"Tất cả": ""} | {s["label"]: s["code"] for s in filters.get("segments", [])}
    br_opts = {"Tất cả": ""} | {b["label"]: b["code"] for b in filters.get("branches", [])}

    chosen_seg = st.selectbox("Phân khúc", list(seg_opts.keys()))
    chosen_br = st.selectbox("Chi nhánh", list(br_opts.keys()))
    search_q = st.text_input("Tìm theo tên hoặc CIF", placeholder="vd: CIF2026000001")

    customers = _api_get(
        "/api/customers",
        params={
            "segment": seg_opts[chosen_seg] or None,
            "branch_code": br_opts[chosen_br] or None,
            "search": search_q or None,
        },
    )
    if not customers:
        st.warning("Không tìm thấy khách hàng phù hợp.")
        st.stop()

    cust_map = {
        f"{c['customer_id']} — {c['customer_name']} ({c['customer_segment']})": c["customer_id"]
        for c in customers
    }
    selected_label = st.selectbox("Khách hàng", list(cust_map.keys()))
    customer_id = cust_map[selected_label]

# --- Load Dashboard & Saved AI Analysis ---
dashboard = _api_get(f"/api/customers/{customer_id}/dashboard")
profile = dashboard["profile"]
features = dashboard.get("features") or {}
saved_analysis = _api_get(f"/api/customers/{customer_id}/analysis")

# --- Header Bar + Analyze CTA ---
col_info, col_btn = st.columns([3, 1])
with col_info:
    st.subheader(f"{profile['customer_name']} · `{profile['customer_id']}`")
    st.write(
        f"**Phân khúc:** {profile['segment_name']} ({profile['customer_segment']}) | "
        f"**Chi nhánh:** {profile['branch_name']} ({profile['region']}) | "
        f"**Nghề nghiệp:** {profile['occupation_code']} | "
        f"**KYC:** {profile['kyc_level']}"
    )
with col_btn:
    btn_label = "Phân tích lại (AI)" if saved_analysis else "Phân tích khách hàng (AI)"
    if st.button(btn_label, type="primary", use_container_width=True):
        with st.spinner("Đang gọi OpenAI API để phân tích & gợi ý Next Best Offer..."):
            try:
                saved_analysis = _api_post(f"/api/customers/{customer_id}/analyze", timeout=120.0)
                st.success("Phân tích AI hoàn tất và đã lưu vào SQLite!")
            except Exception as exc:
                st.error(f"Không thể chạy phân tích AI: {exc}")

# --- 4 Main Tabs matching Use Case Spec ---
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "1. Tổng quan chi tiêu",
        "2. AI Insight",
        "3. Đề xuất Next Best Offer",
        "4. RM Copilot Chat",
    ]
)

with tab1:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tổng chi tiêu (DEBIT)", _fmt_vnd(dashboard["total_debit_spend"]))
    k2.metric("Số dư BQ 90 ngày", _fmt_vnd(features.get("AVG_BALANCE_90D", 0)))
    k3.metric("Số giao dịch", f"{dashboard['tx_count']:,}")
    k4.metric("Đăng nhập App (MTD)", f"{features.get('APP_LOGIN_COUNT_MTD', 0)}")

    c_left, c_right = st.columns(2)
    with c_left:
        cat_df = pd.DataFrame(dashboard["spend_by_category"])
        if not cat_df.empty:
            fig_cat = px.bar(
                cat_df,
                x="amount",
                y="category",
                orientation="h",
                title="Chi tiêu theo danh mục (VND)",
                labels={"amount": "Số tiền (VND)", "category": "Danh mục"},
            )
            fig_cat.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_cat, use_container_width=True)
        else:
            st.info("Chưa có dữ liệu chi tiêu.")

    with c_right:
        m_df = pd.DataFrame(dashboard["monthly_trend"])
        if not m_df.empty:
            fig_m = px.line(
                m_df,
                x="month",
                y=["debit_amount", "credit_amount"],
                markers=True,
                title="Xu hướng dòng tiền theo tháng",
                labels={"value": "Số tiền (VND)", "month": "Tháng", "variable": "Loại"},
            )
            st.plotly_chart(fig_m, use_container_width=True)
        else:
            st.info("Chưa có dữ liệu theo tháng.")

    dig_df = pd.DataFrame(dashboard["digital_activity"])
    if not dig_df.empty:
        fig_dig = px.bar(
            dig_df,
            x="PERIOD_MONTH",
            y=["APP_LOGIN_COUNT", "QR_PAYMENT_COUNT", "BILL_PAYMENT_COUNT"],
            barmode="group",
            title="Hoạt động Digital theo tháng",
            labels={"value": "Số lượt", "PERIOD_MONTH": "Tháng", "variable": "Chỉ số"},
        )
        st.plotly_chart(fig_dig, use_container_width=True)

    st.markdown("#### Sản phẩm đang sử dụng")
    h1, h2, h3 = st.columns(3)
    with h1:
        st.caption(f"Tài khoản ({len(dashboard['accounts'])})")
        if dashboard["accounts"]:
            st.dataframe(
                pd.DataFrame(dashboard["accounts"]), use_container_width=True, hide_index=True
            )
    with h2:
        st.caption(f"Thẻ ({len(dashboard['cards'])})")
        if dashboard["cards"]:
            st.dataframe(
                pd.DataFrame(dashboard["cards"]), use_container_width=True, hide_index=True
            )
    with h3:
        st.caption(f"Khoản vay ({len(dashboard['loans'])})")
        if dashboard["loans"]:
            st.dataframe(
                pd.DataFrame(dashboard["loans"]), use_container_width=True, hide_index=True
            )

    st.markdown("#### Giao dịch gần nhất")
    if dashboard["recent_transactions"]:
        tx_df = pd.DataFrame(dashboard["recent_transactions"])
        keep = [
            c
            for c in [
                "TRANSACTION_DATE",
                "TRANSACTION_TYPE",
                "DR_CR_IND",
                "AMOUNT",
                "CHANNEL",
                "MERCHANT_NAME",
                "MERCHANT_CATEGORY",
                "TRANSACTION_DESCRIPTION",
            ]
            if c in tx_df.columns
        ]
        st.dataframe(tx_df[keep], use_container_width=True, hide_index=True)

with tab2:
    if not saved_analysis:
        st.info(
            "Bấm nút **Phân tích khách hàng (AI)** ở phía trên để tạo AI Insight thật từ OpenAI."
        )
    else:
        insight = saved_analysis["analysis"]["insight"]
        st.caption(
            f"Model: `{saved_analysis['model']}` · Thời điểm phân tích: "
            f"{saved_analysis['analyzed_at'][:19]} UTC"
        )
        status_map = {
            "HIGH_ENGAGEMENT": ("success", "Tương tác cao (High Engagement)"),
            "STABLE": ("info", "Ổn định (Stable)"),
            "DISENGAGEMENT_RISK": ("warning", "Cảnh báo rời bỏ (Disengagement Risk)"),
        }
        kind, label = status_map.get(
            insight["engagement_status"], ("info", insight["engagement_status"])
        )
        getattr(st, kind)(f"**Trạng thái gắn kết:** {label}")

        st.markdown("#### Tóm tắt AI")
        st.write(insight["summary"])

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("#### Phân khúc khách hàng")
            st.write(insight["customer_segment_assessment"])
            st.markdown("#### Phong cách sống (Lifestyle)")
            st.write(insight["lifestyle_analysis"])
        with col_b:
            st.markdown("#### Hành vi chi tiêu")
            st.write(insight["spending_behavior_analysis"])
            st.markdown("#### Tín hiệu Engagement / Disengagement")
            for sig in insight["engagement_signals"]:
                st.write(f"- {sig}")

        st.markdown("#### Cơ hội Upsell / Cross-sell")
        for opp in insight["key_opportunities"]:
            st.write(f"- {opp}")

with tab3:
    if not saved_analysis:
        st.info(
            "Bấm nút **Phân tích khách hàng (AI)** ở phía trên để sinh đề xuất Next Best Offer."
        )
    else:
        rec = saved_analysis["analysis"]["recommendations"]
        st.success(f"**Next Best Offer ưu tiên số 1:** {rec['next_best_offer_headline']}")

        st.markdown("#### Đề xuất sản phẩm")
        for prod in rec["product_recommendations"]:
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                c1.markdown(f"**{prod['product_name']}** (`{prod['product_code']}`)")
                c2.metric("Điểm phù hợp", f"{prod['priority_score']}/100")
                st.write(prod["fit_reason"])
                if prod["supporting_behaviors"]:
                    st.caption("Dẫn chứng hành vi: " + " · ".join(prod["supporting_behaviors"]))

        st.markdown("#### Loyalty & Campaign phù hợp")
        for camp in rec["loyalty_and_campaign_recommendations"]:
            with st.container(border=True):
                st.markdown(
                    f"**{camp['campaign_name']}** (`{camp['campaign_code']}`) · "
                    f"Kênh gợi ý: `{camp['action_channel']}`"
                )
                st.write(camp["reason"])

        st.markdown("#### Gói bảo hiểm / Trả góp")
        st.info(rec["insurance_or_installment_offer"])

        st.markdown("#### Gợi ý kịch bản tư vấn cho RM")
        for pt in rec["rm_talking_points"]:
            st.write(f"- {pt}")

with tab4:
    chat_key = f"chat_history_{customer_id}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = []

    sample_prompts = _api_get("/api/prompts")
    if sample_prompts:
        st.caption("Câu hỏi gợi ý nhanh (từ sheet `SAMPLE_PROMPTS`):")
        cols = st.columns(min(len(sample_prompts), 3))
        queued_prompt = None
        for idx, sp in enumerate(sample_prompts):
            with cols[idx % len(cols)]:
                if st.button(sp, key=f"sp_{customer_id}_{idx}", use_container_width=True):
                    queued_prompt = sp
    else:
        queued_prompt = None

    for msg in st.session_state[chat_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("tools_used"):
                st.caption("Tools đã gọi: " + ", ".join(f"`{t}`" for t in msg["tools_used"]))

    user_input = st.chat_input("Hỏi RM Copilot về khách hàng này...")
    prompt_to_send = queued_prompt or user_input
    if prompt_to_send:
        with st.chat_message("user"):
            st.markdown(prompt_to_send)

        history_payload = [
            {"role": m["role"], "content": m["content"]} for m in st.session_state[chat_key]
        ]
        st.session_state[chat_key].append({"role": "user", "content": prompt_to_send})

        with st.chat_message("assistant"):
            with st.spinner("RM Copilot đang tra cứu dữ liệu & suy luận qua OpenAI..."):
                try:
                    res = _api_post(
                        f"/api/customers/{customer_id}/chat",
                        payload={"message": prompt_to_send, "history": history_payload},
                        timeout=120.0,
                    )
                    st.markdown(res["reply"])
                    if res.get("tools_used"):
                        st.caption(
                            "Tools đã gọi: " + ", ".join(f"`{t}`" for t in res["tools_used"])
                        )
                    st.session_state[chat_key].append(
                        {
                            "role": "assistant",
                            "content": res["reply"],
                            "tools_used": res.get("tools_used", []),
                        }
                    )
                except Exception as exc:
                    st.error(f"Lỗi RM Copilot: {exc}")
