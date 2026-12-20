# **Use Case: AI Agent Phân Tích Chi Tiêu Thẻ & Gợi Ý Next Best Offer (cho Bank)**

## **1\. Mục tiêu**

Xây dựng demo AI Agent cho bài toán Retail Banking, tập trung vào:

* Phân tích hành vi chi tiêu thẻ tín dụng  
* Hiểu hành vi và lifestyle khách hàng  
* Gợi ý sản phẩm phù hợp  
* Gợi ý loyalty/campaign phù hợp  
* Hỗ trợ RM (Relationship Manager) tư vấn Next Best Offer

Demo này nhằm mục tiêu trình diễn năng lực AI Agent cho bài toán ngân hàng bán lẻ và phục vụ demo/thảo luận với khối Retail Banking của ngân hàng.

### **Lưu ý**

* Đây là demo nhằm showcase năng lực AI Banking và business use case.  
* Không phải kiến trúc production hoàn chỉnh.

---

# **2\. Business Scenario**

AI Agent đóng vai trò như một trợ lý AI cho Retail Banking, có khả năng:

* Phân tích hành vi chi tiêu thẻ của khách hàng  
* Hiểu lifestyle và xu hướng tiêu dùng  
* Phát hiện tín hiệu engagement/disengagement  
* Xác định cơ hội upsell/cross-sell  
* Gợi ý sản phẩm phù hợp  
* Đề xuất loyalty program/campaign phù hợp  
* Hỗ trợ RM tư vấn khách hàng bằng AI-generated insight

Mục tiêu là mô phỏng trải nghiệm “AI RM Copilot” cho ngân hàng bán lẻ.

---

# **3\. Demo Flow Chính**

## **Bước 1 — Customer Transaction Overview**

Hiển thị dữ liệu giao dịch thẻ mock của khách hàng.

### **Ví dụ merchant**

* Agoda → Du lịch  
* Highlands Coffee → Ăn uống  
* CGV → Giải trí  
* Shopee → E-commerce  
* Vietnam Airlines → Du lịch  
* Petrolimex → Xăng dầu

### **Thông tin hiển thị**

* Thông tin khách hàng  
* Lịch sử giao dịch  
* Số tiền chi tiêu  
* Category chi tiêu  
* Xu hướng chi tiêu theo tháng

---

## **Bước 2 — AI Customer Analysis**

User bấm:

“Analyze Customer”

AI Agent thực hiện:

* Phân tích hành vi chi tiêu  
* Phân tích lifestyle  
* Phân tích xu hướng tiêu dùng  
* Xác định customer segment  
* Phát hiện engagement signal  
* Sinh business insight

### **Ví dụ AI Insight**

Khách hàng có xu hướng chi tiêu liên quan du lịch và lifestyle premium.  
Tần suất giao dịch và mức chi tiêu tăng mạnh trong 3 tháng gần đây.  
Khách hàng phù hợp với các sản phẩm thẻ premium và loyalty program liên quan du lịch.

---

## **Bước 3 — AI Recommendation**

AI Agent đề xuất:

* Sản phẩm thẻ phù hợp  
* Loyalty program phù hợp  
* Campaign phù hợp  
* Gói bảo hiểm/trả góp  
* Next Best Offer

### **Ví dụ**

* LPB Travel Platinum Card  
* Airline Miles Program  
* Airport Lounge Promotion  
* Travel Insurance Package

AI cũng cần giải thích:

* Vì sao sản phẩm được đề xuất  
* Hành vi nào dẫn tới recommendation

### **Ví dụ**

Đề xuất dựa trên xu hướng tăng chi tiêu du lịch và mức độ sử dụng merchant premium của khách hàng.

---

## **Bước 4 — RM Copilot Chat**

Màn hình conversational AI đơn giản hỗ trợ RM.

### **Ví dụ câu hỏi**

* “RM nên tư vấn gì cho khách hàng này?”  
* “Vì sao khách hàng phù hợp với travel card?”  
* “Có dấu hiệu disengagement không?”  
* “Next Best Action là gì?”

AI trả lời:

* Product recommendation  
* Business reasoning  
* Upsell opportunity  
* Cross-sell opportunity  
* Customer engagement insight

---

# **4\. Năng lực AI Agent cần thể hiện**

AI Agent cần thể hiện được:

* Hiểu hành vi khách hàng  
* Phân tích pattern chi tiêu  
* AI reasoning capability  
* Sinh recommendation  
* Conversational AI interaction  
* Hỗ trợ RM  
* Sinh customer narrative bằng AI

Demo cần tập trung vào:

* Trải nghiệm Agentic AI  
* AI interaction  
* Business storytelling  
* Retail Banking use case

---

# **5\. Các màn hình cần xây dựng**

## **Screen 1 — Customer Spending Dashboard**

Hiển thị:

* Thông tin khách hàng  
* Tổng chi tiêu  
* Chi tiêu theo category  
* Xu hướng chi tiêu theo tháng  
* Recent transactions

---

## **Screen 2 — AI Insight Panel**

Hiển thị:

* AI-generated summary  
* Lifestyle analysis  
* Spending behavior analysis  
* Engagement signal  
* Customer insight

---

## **Screen 3 — Recommendation Panel**

Hiển thị:

* Product recommendation  
* Loyalty recommendation  
* Campaign recommendation  
* Next Best Offer  
* AI explanation cho recommendation

---

## **Screen 4 — RM Copilot Chat**

Giao diện chat AI đơn giản hỗ trợ RM trao đổi với AI.

---

# **6\. Kiến trúc đề xuất**

## **Frontend**

* Streamlit (ưu tiên để build demo nhanh)

## **Backend**

* Python FastAPI

## **Database**

* PostgreSQL / SQLite (ưu tiên đơn giản để demo nhanh)

## **AI Layer**

* OpenAI ChatGPT API  
* OpenAI Embedding API (optional)

## **Optional**

* Vector Search (FAISS / ChromaDB)

---

# **7\. Định hướng triển khai**

Demo có thể chạy:

* Local machine  
* Docker  
* Cloud VM bất kỳ

Không yêu cầu production deployment.

---

# **8\. Mock Data cần chuẩn bị**

## **Customer Data**

### **Các trường**

* customer\_id  
* age  
* income  
* segment  
* occupation  
* loyalty\_tier

---

## **Transaction Data**

### **Yêu cầu**

* 10–20 khách hàng  
* Khoảng 2,000–5,000 giao dịch

### **Các trường**

* transaction\_date  
* merchant  
* amount  
* category

### **Category**

* Travel  
* Dining  
* Entertainment  
* Fuel  
* E-commerce  
* Supermarket

---

## **Product Data**

### **Ví dụ**

* Travel Card  
* Cashback Card  
* Premium Card  
* Insurance  
* Installment Program

---

## **Campaign Data**

### **Ví dụ**

* Cashback Campaign  
* Airline Miles Program  
* Merchant Promotion  
* Travel Promotion  
* Lounge Promotion

---

# **9\. Recommendation Logic**

Recommendation có thể kết hợp:

* Spending pattern analysis  
* Behavioral segmentation  
* Business rules  
* Product matching logic  
* Campaign matching logic  
* LLM-generated narrative/recommendation

Không yêu cầu train ML model phức tạp.

---

# **10\. Technical Notes**

## **Focus chính**

Demo tập trung vào:

* End-to-end AI demo flow  
* AI interaction experience  
* AI Agent reasoning  
* Business storytelling  
* Retail Banking AI showcase

---

## **Không focus**

Demo không tập trung vào:

* Production scalability  
* Real-time streaming  
* Enterprise-grade security  
* Advanced MLOps  
* Complex ML pipeline  
* Enterprise integration framework

---

# **11\. Priority triển khai**

## **Priority 1**

Demo flow chạy end-to-end.

## **Priority 2**

Trải nghiệm AI interaction & RM Copilot tốt.

## **Priority 3**

UI trực quan, đẹp.

## **Priority 4**

Tối ưu AI prompting & recommendation quality.

---

# **12\. Timeline đề xuất**

| Day | Task |
| ----- | ----- |
| Day 1 | Chuẩn bị mock data \+ architecture |
| Day 2 | Build UI screens |
| Day 3 | Build AI analysis & recommendation flow |
| Day 4 | Tích hợp ChatGPT API \+ RM Copilot |
| Day 5 | Polish demo \+ rehearsal |

---

# **13\. Mục tiêu cuối cùng của demo**

Khách hàng cần nhìn thấy rõ:

* Năng lực AI Agent  
* AI-driven customer insight  
* Personalized banking recommendation  
* AI-powered RM support  
* Định hướng AI Banking trong tương lai

