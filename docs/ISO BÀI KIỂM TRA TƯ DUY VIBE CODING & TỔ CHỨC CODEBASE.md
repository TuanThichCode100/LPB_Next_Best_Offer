# **BÀI KIỂM TRA TƯ DUY VIBE CODING & TỔ CHỨC CODEBASE**

## **Bối cảnh**

Công ty cần xây dựng một hệ thống quản trị doanh nghiệp gồm các phân hệ:

* Nhân sự  
* Tuyển dụng  
* Dự án  
* Công việc  
* Timesheet  
* Kinh doanh/CRM  
* Mua hàng  
* Tài chính  
* Thi & Đánh giá năng lực  
* Báo cáo  
* Quản trị hệ thống  
* AI Assistant

Hệ thống dự kiến phát triển lâu dài, nhiều Developer cùng tham gia và sử dụng AI Coding Agent như Claude Code, Codex, Cursor hoặc công cụ tương đương trong quá trình phát triển.

Quy mô dự kiến sau 2 năm:

* 100–200 module/chức năng.  
* Hàng nghìn file source code.  
* Nhiều Developer làm song song.  
* AI Agent được sử dụng thường xuyên để phát triển, sửa lỗi và review code.

## **Yêu cầu**

Bạn **không cần viết code**.

Hãy thiết kế cách tổ chức hệ thống sao cho:

* Developer dễ tìm đúng code cần sửa.  
* Các team có thể làm song song mà ít ảnh hưởng nhau.  
* Một thay đổi nhỏ không yêu cầu AI phải đọc một lượng lớn source code.  
* AI Agent có thể nhanh chóng xác định context cần thiết.  
* Hạn chế việc AI sửa nhầm sang module khác.  
* Hạn chế token sử dụng khi làm việc với AI.  
* Dễ test riêng từng khu vực.  
* Dễ mở rộng trong nhiều năm.  
* Dễ thay đổi hoặc tách một module thành service riêng trong tương lai.

---

## **Câu 1 — Tổ chức Repository**

Hãy đề xuất cấu trúc repository.

Bạn phải thể hiện ít nhất đến mức:

/  
├── ...  
├── ...  
└── ...

Không chỉ liệt kê folder.

Hãy giải thích:

* Vì sao chia như vậy?  
* Ranh giới giữa các vùng code nằm ở đâu?  
* Code dùng chung đặt ở đâu?  
* Những loại code nào tuyệt đối không nên đưa vào `common/shared`?  
* Khi nào nên tạo module mới?

---

## **Câu 2 — Phân hoạch hệ thống**

Với các phân hệ đã cho, hãy chia hệ thống thành các **bounded area/module** phù hợp.

Ví dụ một chức năng:

> Nhân viên nhập Timesheet cho một Task thuộc một Project.

Hãy chỉ rõ:

* Module nào sở hữu Employee?  
* Module nào sở hữu Project?  
* Module nào sở hữu Task?  
* Module nào sở hữu Timesheet?  
* Module nào được phép gọi module nào?

Nếu Timesheet cần thông tin Task và Employee, bạn sẽ xử lý dependency như thế nào?

Yêu cầu tránh mô hình:

Module A gọi trực tiếp database của Module B.

---

## **Câu 3 — Tối ưu cho AI Coding**

Một Developer nhận yêu cầu:

> Thêm chức năng phê duyệt Timesheet.

Repository hiện có 5.000 file.

Hãy mô tả cách bạn tổ chức codebase để AI **không cần đọc 5.000 file**.

AI nên đọc những gì đầu tiên?

Hãy đưa ra trình tự context mà bạn cho AI tiếp cận.

Ví dụ:

Bước 1:  
...

Bước 2:  
...

Bước 3:  
...

Mục tiêu:

> Dùng lượng context nhỏ nhất nhưng vẫn đủ để AI đưa ra quyết định đúng.

---

## **Câu 4 — Context Boundary**

Bạn có hai cách tổ chức:

### **Phương án A**

controllers/  
services/  
repositories/  
entities/  
dtos/

Toàn bộ hệ thống dùng chung các thư mục trên.

### **Phương án B**

modules/  
  project/  
  task/  
  timesheet/  
  recruitment/  
  sales/

Mỗi module tự chứa controller/service/repository/entity liên quan.

Bạn chọn phương án nào?

Hoặc bạn có phương án C?

Giải thích dưới góc độ:

* Developer productivity.  
* AI context.  
* Token consumption.  
* Coupling.  
* Testing.  
* Khả năng mở rộng.

---

## **Câu 5 — Một file 3.000 dòng**

Bạn phát hiện file:

TaskService.ts

có 3.000 dòng và chứa:

* Create Task.  
* Update Task.  
* Delete Task.  
* Permission.  
* Notification.  
* Comment.  
* Attachment.  
* Workflow.  
* Approval.  
* Audit.  
* Reminder.

Bạn xử lý thế nào?

Không được chỉ trả lời:

> Tách thành nhiều file.

Hãy đưa ra cấu trúc sau khi tách và nguyên tắc xác định **ranh giới tách**.

---

## **Câu 6 — Shared/Common**

Sau một năm dự án có:

shared/

với 700 file.

Hầu như module nào cũng import từ `shared`.

Theo bạn đây có phải vấn đề không?

Hãy giải thích:

* Vì sao?  
* Shared nên chứa những gì?  
* Cái gì tưởng là dùng chung nhưng không nên đưa vào shared?  
* Bạn sẽ xử lý dần 700 file hiện tại như thế nào?

---

## **Câu 7 — Dependency**

Giả sử xuất hiện dependency:

Project  
   ↓  
Task  
   ↓  
Timesheet  
   ↓  
Employee  
   ↓  
Project

Tạo thành vòng dependency.

Bạn sẽ xử lý thế nào?

Mục tiêu là giảm coupling nhưng không over-engineering.

---

## **Câu 8 — AI sửa sai phạm vi**

Developer yêu cầu AI:

> Sửa logic trạng thái Task.

AI thay đổi 17 file thuộc:

task  
project  
notification  
timesheet  
shared

Bạn sẽ quyết định bằng cách nào:

* File nào thực sự cần thay đổi?  
* File nào không được thay đổi?  
* Làm thế nào để kiến trúc repository giúp hạn chế tình trạng này ngay từ đầu?

---

## **Câu 9 — Testing Boundary**

Nếu sửa:

modules/timesheet/approval/

hãy đưa ra chiến lược test.

Không được mặc định:

> Chạy toàn bộ test của hệ thống.

Hãy xác định:

Level 1:  
Level 2:  
Level 3:  
Level 4:

và khi nào cần chạy từng mức.

---

## **Câu 10 — Token Optimization**

Hai Developer cùng làm một yêu cầu.

Developer A:

> Đọc toàn bộ repo và phân tích chức năng Timesheet Approval.

AI sử dụng 150.000 token.

Developer B chỉ cho AI đọc 12 file và sử dụng 18.000 token.

Developer B chưa chắc đã tốt hơn.

Hãy giải thích:

* Khi nào 12 file là đủ?  
* Khi nào 12 file là thiếu?  
* Làm sao biết context đã đủ?  
* Bạn tối ưu token dựa trên nguyên tắc nào?

---

## **Câu 11 — Repository dành cho cả Human và AI**

Nếu được xây repository từ đầu với mục tiêu:

> Developer và AI Agent đều phải dễ hiểu hệ thống.

Bạn sẽ bổ sung những file hướng dẫn nào?

Ví dụ có thể cân nhắc:

README.md  
AGENTS.md  
ARCHITECTURE.md  
...

Hãy tự đề xuất.

Với mỗi file, cho biết:

* Chứa thông tin gì?  
* Đặt ở đâu?  
* Khi nào AI cần đọc?  
* Làm sao tránh việc tài liệu quá dài khiến chính tài liệu lại làm tốn token?

---

## **Câu 12 — Bài toán cuối**

Bạn có hệ thống:

10 business domains  
60 modules  
5.000 source files  
800 automated tests  
20 developers

Mỗi ngày Developer thực hiện khoảng 30 yêu cầu thay đổi bằng AI Coding Agent.

Hãy thiết kế một cách tổ chức repository và quy trình phát triển sao cho một yêu cầu thông thường chỉ cần AI đọc khoảng:

10–30 file

thay vì hàng nghìn file.

Hãy trình bày:

### **1\. Repository structure**

### **2\. Module boundary**

### **3\. Dependency rule**

### **4\. Context strategy cho AI**

### **5\. Testing strategy**

### **6\. Documentation strategy**

### **7\. Quy tắc để Developer không làm codebase ngày càng rối**

---

# **Yêu cầu trình bày**

Không cần viết code.

Không đánh giá dựa trên thuật ngữ kiến trúc.

Ưu tiên câu trả lời:

* Đơn giản.  
* Có ranh giới rõ.  
* Có lý do.  
* Có khả năng áp dụng thực tế.  
* Không over-engineering.

Mọi lựa chọn kiến trúc phải trả lời được câu hỏi:

> Việc chia như vậy giúp Developer và AI xác định đúng phạm vi thay đổi như thế nào?

Và:

> Khi hệ thống lớn gấp 10 lần, cách tổ chức này còn hoạt động tốt không?

## **Câu hỏi bắt buộc cuối cùng**

Nếu chỉ được chọn **03 nguyên tắc** để giúp một codebase lớn vẫn Vibe Code hiệu quả và ít tốn token AI, bạn chọn 03 nguyên tắc nào?

Giải thích ngắn gọn lý do.

