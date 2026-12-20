# Báo cáo Thiết kế Tổ chức Codebase & Quy trình AI Coding

> Tài liệu trả lời chi tiết cho bộ câu hỏi trong [ISO BÀI KIỂM TRA TƯ DUY VIBE CODING & TỔ CHỨC CODEBASE.md](./ISO%20B%C3%80I%20KI%E1%BB%82M%20TRA%20T%C6%AF%20DUY%20VIBE%20CODING%20%26%20T%E1%BB%94%20CH%E1%BB%A8C%20CODEBASE.md).

---

## Câu 1 — Tổ chức Repository

### 1. Cấu trúc Repository đề xuất

```text
/
├── README.md                  # Tổng quan hệ thống, hướng dẫn chạy local cho dev
├── AGENTS.md                  # Bản đồ repo & quy tắc làm việc cho AI Agent
├── .env.example
├── .gitignore
├── docs/
│   ├── ARCHITECTURE.md        # Ranh giới module & quy tắc phụ thuộc
│   └── modules/               # Tài liệu ngắn cho từng phân hệ (hr.md, timesheet.md...)
└── src/
    ├── app/                   # Lớp lắp ráp mỏng (KHÔNG chứa business logic)
    │   ├── frontend/          # App shell, layout, menu, router ghép màn hình từ các module
    │   ├── backend/           # Server entrypoint, đăng ký routes & middleware chung
    │   ├── database/          # DB connection & migration runner gom từ các module
    │   └── agent/             # AI Orchestrator nhận prompt & điều phối tool của từng module
    │
    ├── modules/               # 12 phân hệ nghiệp vụ độc lập
    │   ├── hr/                # Nhân sự (Employee)
    │   ├── recruitment/       # Tuyển dụng
    │   ├── project/           # Dự án
    │   ├── task/              # Công việc
    │   ├── timesheet/         # (Mở rộng mẫu 1 module)
    │   │   ├── MODULE.md      # Tóm tắt phạm vi & public API cho AI/Dev đọc nhanh
    │   │   ├── api/           # Endpoints / controllers
    │   │   ├── service/       # Business logic
    │   │   ├── db/            # Schema, queries, migrations riêng của timesheet
    │   │   ├── ui/            # Màn hình/components riêng của timesheet
    │   │   ├── agent/         # AI tools riêng của timesheet
    │   │   ├── tests/         # Test riêng của module
    │   │   └── index.ts       # Public interface (cổng duy nhất module khác được gọi)
    │   ├── crm/               # Kinh doanh / CRM
    │   ├── procurement/       # Mua hàng
    │   ├── finance/           # Tài chính
    │   ├── assessment/        # Thi & Đánh giá năng lực
    │   ├── reporting/         # Báo cáo
    │   ├── system-admin/      # Quản trị hệ thống
    │   └── ai-assistant/      # Trợ lý AI điều phối
    │
    └── shared/                # Chỉ chứa hạ tầng kỹ thuật thuần túy (0% nghiệp vụ, 0% DB)
        ├── logger/
        ├── http/
        ├── date-utils/
        └── ui-kit/
```

*(Ghi chú thực tế: nếu Frontend và Backend dùng 2 công nghệ khác nhau — ví dụ React và Python — có thể tách `ui/` ra `apps/web/modules/<ten>` và giữ phần còn lại ở `apps/api/modules/<ten>`; nguyên tắc ranh giới giữ nguyên.)*

### 2. Vì sao chia như vậy?
- **Gom theo chiều dọc (Vertical Slice):** Toàn bộ code của một phân hệ (`ui`, `api`, `service`, `db`, `agent`, `tests`) nằm gọn trong một thư mục `modules/<ten>`. Dev và AI sửa tính năng nào chỉ cần mở đúng một thư mục, giảm số file phải đọc và tiết kiệm token.
- **Nhiều team làm song song & dễ tách service về sau:** Các team làm trên module khác nhau ít conflict Git. Vì mỗi module tự giữ `db/` và giao tiếp qua `index.ts`, sau này cần tách một phân hệ ra service riêng sẽ không bị dính chùm ở tầng DB hay backend chung.
- **Đơn giản, không over-engineering:** Lớp `src/app/` lắp ráp tất cả thành một sản phẩm hoàn chỉnh chạy ngay từ đầu, không phải dựng hạ tầng microservices phức tạp khi chưa cần thiết.

### 3. Ranh giới giữa các vùng code
- **`app/` vs `modules/`:** `app/` chỉ làm nhiệm vụ lắp ráp (router tổng, layout, DB connection, agent orchestrator), **không chứa business logic**; `modules/` chứa toàn bộ nghiệp vụ.
- **Giữa các `modules/` với nhau:** Module A không được import file nội bộ (`service/`, `db/`) của Module B, chỉ gọi qua cổng `index.ts`. Tuyệt đối cấm Module A truy vấn thẳng bảng DB của Module B.
- **`modules/` vs `shared/`:** Code mang nghiệp vụ và trạng thái dữ liệu thuộc `modules/`; tiện ích kỹ thuật vô trạng thái thuộc `shared/`.

### 4. Code dùng chung đặt ở đâu?
- **Dùng chung thuần kỹ thuật** (logger, format ngày/tiền, HTTP client, base error, UI kit cơ bản): đặt trong `src/shared/`.
- **Nghiệp vụ được nhiều module gọi** (như Auth, Employee, Notification): vẫn đặt thành **module độc lập trong `src/modules/`** và giao tiếp qua `index.ts`, không nhét vào `shared/`.

### 5. Những loại code tuyệt đối không đưa vào `shared/`
- Business logic đặc thù của bất kỳ phân hệ nào (quy tắc duyệt timesheet, tính lương, công thức CRM...).
- Entity / DB model / query gắn với bảng dữ liệu của một module.
- Code mới giống bề mặt ở 1–2 chỗ (tránh gom sớm gây phụ thuộc ngầm giữa các module không liên quan).
- Secrets, API keys, cấu hình nhạy cảm (nằm ở `.env` / secret manager, không commit lên repo).

### 6. Khi nào nên tạo module mới?
- Tạo mới khi có **ranh giới nghiệp vụ và vòng đời dữ liệu chính độc lập** (ví dụ `Task` và `Timesheet` có vòng đời riêng dù `Timesheet` tham chiếu `Task`), hoặc cần tách quyền sở hữu cho team/AI làm song song mà không giẫm chân nhau.
- Không tạo mới nếu chỉ là tính năng phụ nhỏ bám sát nghiệp vụ cũ (ví dụ xuất CSV cho Timesheet thì giữ trong `modules/timesheet/` để tránh đẻ quá nhiều module vụn vặt).

---

## Câu 2 — Phân hoạch hệ thống

### 1. Phân hoạch 12 phân hệ thành Bounded Modules
Tách riêng 12 phân hệ thành 12 module độc lập dưới `src/modules/` khớp 1-1 với quyền sở hữu nghiệp vụ, chia theo 3 tầng gọi một chiều:
- **Tầng nền tảng:** `hr` (nhân sự), `system-admin` (phân quyền, cấu hình).
- **Tầng nghiệp vụ chính:** `recruitment`, `project`, `task`, `timesheet`, `crm`, `procurement`, `finance`, `assessment`.
- **Tầng tổng hợp & điều phối (chỉ gọi xuống để đọc/tổng hợp):** `reporting`, `ai-assistant`.

### 2. Quyền sở hữu dữ liệu (tình huống *"Nhân viên nhập Timesheet cho một Task thuộc một Project"*)
- `hr` sở hữu **Employee**
- `project` sở hữu **Project**
- `task` sở hữu **Task**
- `timesheet` sở hữu **Timesheet**

### 3. Chiều gọi được phép (một chiều, tránh vòng dependency)
- `Timesheet` ➔ được gọi `Task`, `HR` *(và `Project` nếu cần kiểm tra trạng thái dự án)*
- `Task` ➔ được gọi `Project`, `HR`
- `Project` ➔ được gọi `HR`
- `HR` ➔ **không** gọi ngược lại `Project`, `Task` hay `Timesheet`.

### 4. Cách xử lý dependency không gọi thẳng DB & không over-engineering
- **Tách dữ liệu tại DB:** `timesheet` chỉ được đọc/ghi bảng của chính nó; chỉ lưu `employee_id`, `task_id`, `project_id` làm ID tham chiếu logic, tuyệt đối không `JOIN` thẳng vào bảng của `hr`, `task`, `project`.
- **Giao tiếp qua Internal API (`index.ts`):** Khi `Timesheet` cần kiểm tra hoặc hiển thị thông tin nhân viên/công việc, nó gọi các hàm công khai qua `modules/hr/index.ts` và `modules/task/index.ts` (dùng batch như `getEmployeesByIds`, `getTasksByIds` rồi ghép ở tầng service để tránh N+1 query).
- **Lý do phù hợp:** Nhanh, nhẹ, giữ type-safety cho AI Agent đọc dễ, không tốn chi phí network như tự gọi HTTP nội bộ trong cùng server; nhưng vẫn giữ đúng ranh giới để tương lai tách thành service riêng chỉ cần thay phần cài đặt sau `index.ts`.

---

## Câu 3 — Tối ưu cho AI Coding (Repo 5.000 file, yêu cầu *"Thêm chức năng phê duyệt Timesheet"*)

### 1. Tổ chức codebase để AI không cần đọc 5.000 file
- Nhờ cấu trúc **Vertical Slice**, code của `timesheet` nằm gọn một chỗ thay vì rải khắp `controllers/`, `services/`, `db/` — thu hẹp ngay từ 5.000 file xuống còn phạm vi một module.
- Đặt **"mục lục" ở 2 tầng** (`AGENTS.md` / `docs/ARCHITECTURE.md` ở gốc và `MODULE.md` + `index.ts` ở từng module) để AI định vị đường đi mà không cần quét mò toàn repo.
- Chặn đọc chéo bằng `index.ts`: khi cần tương tác với module khác, AI chỉ đọc đúng file cổng công khai này thay vì đọc phần ruột bên dưới.

### 2. Trình tự nạp context cho AI (tối ưu trong ~10–20 file)
- **Bước 1 — Bản đồ gốc (~2 file):** Đọc `AGENTS.md` và `docs/ARCHITECTURE.md` để nắm quy tắc ranh giới và định vị `src/modules/timesheet/`.
- **Bước 2 — Cổng của `timesheet` (2 file):** Đọc `src/modules/timesheet/MODULE.md` và `index.ts` để biết scope hiện có và danh sách module phụ thuộc.
- **Bước 3 — Kiểm tra module liên quan qua contract (1–3 file):** Chức năng *phê duyệt* cần biết ai có quyền duyệt (`hr` — quan hệ quản lý, `system-admin` — phân quyền) hoặc gửi thông báo (`notification`). AI **chỉ đọc `index.ts` / `MODULE.md`** của các module này, không đọc `service/` hay `db/` bên trong chúng.
- **Bước 4 — Đọc sâu đúng phần cần sửa trong `timesheet` + Lên Plan khóa phạm vi:** Mở các file liên quan trực tiếp đến luồng duyệt trong `timesheet/` (`db/`, `service/`, `api/`, `ui/`, `tests/`) và điểm đăng ký route ở `app/` (nếu thêm endpoint). Lên Plan chốt rõ danh sách file được phép chạm rồi mới viết code và chạy test.

---

## Câu 4 — Context Boundary

### Lựa chọn: Phương án C *(Phương án B + cổng `index.ts`, `MODULE.md`, `app/` mỏng và `shared/` thuần kỹ thuật)*
- **Vì sao loại Phương án A:** Chia ngang theo tầng kỹ thuật khiến một tính năng bị xé ra nhiều thư mục; khi lên hàng nghìn file sẽ rối, khó fix bug, khó tách module và tốn rất nhiều token AI chỉ để lần đường.
- **Vì sao nâng Phương án B lên C:** Phương án B gom đúng theo tính năng, nhưng nếu thiếu cổng `index.ts` thì module này vẫn có thể import chéo vào `repository/entity` của module khác. Chỉ cần thêm `index.ts` làm hàng rào giao tiếp và `app/` mỏng để ghép module là đủ gọn, không over-engineering.

| Góc độ | Phương án A (Theo tầng) | Phương án C (Module + `index.ts`) |
|---|---|---|
| **Developer productivity** | Sửa 1 tính năng mở 4–5 folder, dễ conflict Git | Mọi thứ nằm 1 chỗ, nhiều team làm song song mượt |
| **AI context** | Context phân mảnh, dễ nhiễu sang module khác | Khoanh vùng context ngay tại 1 folder + `MODULE.md` |
| **Token consumption** | Cao — phải scan nhiều thư mục lớn để ghép luồng | Thấp — chỉ đọc trong module + `index.ts` liên quan |
| **Coupling** | Cao — dễ import chéo ngầm giữa service & repository | Thấp — chặn truy cập nội bộ nhờ rào `index.ts` |
| **Testing** | Khó cô lập, kéo theo nhiều dependency chung | Test gọn theo từng module, chỉ mock qua `index.ts` |
| **Khả năng mở rộng** | Phình đều vào các folder chung, cực khó tách service | Thêm tính năng = thêm folder; tách service chỉ việc bê nguyên module ra |

---

## Câu 5 — Xử lý một file `TaskService.ts` 3.000 dòng

### 1. Cấu trúc thư mục sau khi tách

```text
src/modules/
├── task/
│   ├── index.ts                       # Cổng công khai của module Task
│   ├── service/
│   │   ├── task.service.ts            # Lõi Create / Update / Delete Task
│   │   ├── task-workflow.service.ts   # Workflow + Approval
│   │   ├── task-permission.ts         # Luật phân quyền riêng của Task
│   │   ├── task-comment.service.ts    # Comment
│   │   └── task-attachment.service.ts # Attachment
│   └── ...
├── notification/                      # Nhận Notification + Reminder
└── system-admin/                      # Nhận Audit Log + khung RBAC chung
```

### 2. Nguyên tắc xác định ranh giới tách
1. **Gom theo vòng đời lõi, tách theo lý do thay đổi:** `Create/Update/Delete` cùng thao tác trên một thực thể nên giữ chung một file; `Workflow/Approval`, `Comment`, `Attachment`, `Permission` thay đổi theo quy tắc khác nhau nên tách file riêng trong `task/` để AI sửa phần nào chỉ nạp phần đó.
2. **Đẩy khả năng dùng chung liên phân hệ ra ngoài:** `Notification`, `Reminder`, `Audit` phục vụ nhiều module khác nhau nên tách khỏi `task/`, chỉ gọi qua cổng giao tiếp.
3. **Không tách quá vụn:** Không tách từng hàm CRUD thành file riêng lẻ và không lập module mới cho tính năng con chưa dùng chung (`Comment`, `Attachment`).

---

## Câu 6 — Shared/Common (700 file)

### 1. Đây có phải vấn đề không & vì sao?
- **Có, rất nghiêm trọng.** `shared/` 700 file chứng tỏ đã bị nhồi nghiệp vụ/DB vào đó.
- Hệ quả: developer mất định hướng, AI tốn token lục tung cả thư mục khổng lồ để tìm một hàm kỹ thuật, và **rủi ro gãy dây chuyền cực cao** vì hầu như module nào cũng import từ `shared/` — sửa một chỗ dễ làm hỏng hàng loạt phân hệ khác.

### 2. `shared/` nên chứa gì?
- Chỉ chứa **tiện ích kỹ thuật thuần túy, vô trạng thái và không chạm DB riêng** (logger, format ngày/tiền, HTTP client, base error, UI kit cơ bản).

### 3. Cái gì tưởng dùng chung nhưng không nên đưa vào `shared/`?
- **Thuật toán/logic gắn nghiệp vụ & DB** (ví dụ lọc/chấm điểm ứng viên của `Recruitment` vs lọc lead của `CRM`).
- **Nghiệp vụ nhiều nơi gọi** (`Employee`, `Auth`, `Notification`) — phải đứng thành module riêng gọi qua `index.ts`.
- **Khái niệm trùng tên nhưng khác quy trình** (`Approval` của `Timesheet` khác `Approval` của `Mua hàng`).
- **Biến môi trường, secret, raw/seed data.**

### 4. Lộ trình xử lý dần 700 file hiện tại
1. **Cầm máu ngay:** Khóa rule review/CI cấm thêm code nghiệp vụ mới vào `shared/`.
2. **Phân loại theo nơi đang gọi:**
   - 0 nơi gọi ➔ xóa thẳng.
   - 1 nơi gọi ➔ chuyển hẳn về đúng module đó.
   - Nhiều nơi gọi nhưng mang nghiệp vụ ➔ gom về đúng module chủ quản có cổng `index.ts`.
3. **Dọn an toàn theo từng đợt (không làm dừng dự án):** Thực hiện theo quy trình **Copy sang nơi thuộc về ➔ Chạy test pass ➔ Đổi toàn bộ import sang chỗ mới ➔ Xóa bản cũ ở `shared/`**, ưu tiên dọn các file hay bị sửa nhất hoặc dọn cuốn chiếu mỗi khi có task chạm tới.

---

## Câu 7 — Vòng Dependency (`Project ➔ Task ➔ Timesheet ➔ Employee ➔ Project`)

### 1. Chẩn đoán vòng dependency
- Trong chuỗi trên, chỉ có `Timesheet ➔ Employee` là đúng chiều; **3 cạnh còn lại (`Project ➔ Task`, `Task ➔ Timesheet`, `Employee ➔ Project`)** đều bị gọi ngược từ module nền lên module phụ thuộc.

### 2. Cách xử lý đơn giản (không over-engineering)
- **Cắt 3 cạnh ngược để giữ phụ thuộc một chiều (DAG):** `Timesheet ➔ Task ➔ Project ➔ Employee`. Module nào giữ khóa tham chiếu (`task` giữ `project_id`, `timesheet` giữ `task_id`...) thì module đó cung cấp hàm tra cứu qua `index.ts` (ví dụ `task.getByProject(projectId)`, `timesheet.sumHoursByTask(taskId)`).
- **Sửa luồng gọi đúng target ở tầng ghép (`app/` hoặc `reporting/`):** Khi màn hình *Chi tiết Project* cần hiện danh sách Task, tầng ghép phía trên gọi song song `project.getById(id)` và `task.getByProject(id)` — không để `Project` tự import `Task` và không viết SQL chọc thẳng DB của nhau.
- **Chốt chặn về sau:** Bật rule CI/linter phát hiện vòng import (như `dependency-cruiser`) để chặn ngay khi có người lỡ import ngược chiều.

---

## Câu 8 — AI sửa sai phạm vi (Sửa logic trạng thái Task nhưng đụng 17 file ở 5 vùng)

### 1. File nào thực sự cần thay đổi?
- Chỉ các file xử lý trạng thái nằm bên trong `modules/task/` (như `task-workflow.service.ts`, định nghĩa status của Task và unit test đi kèm).
- Ngoại lệ duy nhất: nếu buộc phải đổi tên/giá trị trạng thái làm thay đổi public contract ở `modules/task/index.ts`, mới xét cập nhật điểm gọi tương ứng — nhưng phải hỏi xác nhận trước.

### 2. File nào không được phép thay đổi?
- **`shared/`:** Tuyệt đối không sửa (tránh đổi hành vi dây chuyền cho toàn hệ thống).
- **Logic nghiệp vụ bên trong `project/`, `timesheet/`, `notification/`:** Không được đụng vào dù có tham chiếu trạng thái Task; không tự ý sửa UI hay các phần râu ria không có trong yêu cầu.
- *Mẹo kiểm tra nhanh:* Tự hỏi *"Giữ nguyên `index.ts` của `task` và hoàn tác file này thì yêu cầu gốc có chạy đúng không?"* — nếu có, revert ngay.

### 3. Kiến trúc repo hạn chế tình trạng này từ đầu bằng cách nào?
- **Phân tầng module + đặt tên file rõ trách nhiệm:** Ví dụ `modules/task/service/task-workflow.service.ts` giúp AI nhìn tên là khoanh đúng chỗ, không đọc lan.
- **Khóa giao tiếp qua `index.ts`:** Giữ contract `index.ts` ổn định để sửa nội bộ `task` không kéo theo `project`, `timesheet`, `notification`.
- **Luật phạm vi trong `AGENTS.md`:** Yêu cầu AI xuất danh sách file sẽ sửa trước khi viết code, và cấm sửa sang module khác hoặc `shared/` nếu chưa được dev duyệt.

---

## Câu 9 — Testing Boundary (Khi sửa `modules/timesheet/approval/`)

Chiến lược kiểm thử **4 cấp độ** từ hẹp đến rộng, tránh mặc định chạy toàn bộ test hệ thống:

| Mức | Phạm vi test | Khi nào cần chạy |
|---|---|---|
| **Level 1** | **Sub-feature / Unit (`modules/timesheet/approval/`):** chỉ test rule duyệt/từ chối, trạng thái, quyền duyệt (mock phần ngoài). | **Mọi lần sửa code** tại local / sau mỗi bước AI Agent chỉnh sửa (chạy trong vài giây). |
| **Level 2** | **Toàn module (`modules/timesheet/`):** test phối hợp giữa `approval` với tạo/sửa timesheet, DB của `timesheet` và cổng `index.ts`. | **Khi hoàn thành task / trước khi commit hoặc mở PR**, hoặc khi có sửa DB/luồng chung trong `timesheet`. |
| **Level 3** | **Module liên quan trực tiếp (Affected modules):** chỉ chạy test các module nối với `timesheet` qua `index.ts` (như `hr`, `task`, `notification`, `reporting`), **bỏ qua** các module không liên quan (`crm`, `recruitment`...). | **Chỉ chạy khi sửa public contract ở `modules/timesheet/index.ts`**, đổi cấu trúc event, hoặc đổi rule tác động sang bên gọi nó. |
| **Level 4** | **Toàn hệ thống / E2E:** smoke test luồng đầu-cuối (nhập công ➔ duyệt ➔ báo cáo) và full regression suite. | **Chỉ chạy trên CI trước khi merge vào nhánh chính / trước release**, hoặc khi có thay đổi ở `shared/` hay `app/`. |

---

## Câu 10 — Token Optimization (150.000 token vs 18.000 token / 12 file)

### 1. Khi nào 12 file là đủ?
- Khi thay đổi nằm trọn trong `modules/timesheet/`, không đổi contract đầu ra, và 12 file đó đã bao phủ đủ 4 phần: *(1) bản đồ định hướng (`AGENTS.md`, `MODULE.md`) + (2) file code/DB/API cần sửa trong `timesheet/approval/` + (3) cổng `index.ts` của module liên quan trực tiếp + (4) file test tương ứng*.

### 2. Khi nào 12 file là thiếu?
- Khi Dev B cắt context quá tay khiến AI **đoán mò** thay vì đọc thật: thiếu `index.ts` của `hr`/`system-admin` (quyền duyệt), thiếu `notification` (gửi báo kết quả), hoặc **quên kiểm tra bên đang gọi `timesheet`** (như `reporting`, `finance` tính lương theo giờ đã duyệt). Kết quả là AI làm sai luồng, phải sửa đi sửa lại nhiều lượt — tổng token và thời gian thực tế còn đắt hơn 150.000 token ban đầu.

### 3. Làm sao biết context đã đủ?
Dùng 3 chốt kiểm chứng trước khi cho AI viết code:
1. **Khép kín luồng Input ➔ Logic ➔ Caller:** AI chỉ rõ được dữ liệu đầu vào lấy từ đâu, logic nằm file nào, và những module nào đang gọi đầu ra của nó.
2. **Không có thông tin đoán mò:** Mọi tên hàm, kiểu dữ liệu, tên cột DB, trạng thái dùng trong Plan đều được xác nhận từ file đã đọc.
3. **Đã rà hết điểm gọi tới (impact trace)** nếu có chạm vào `index.ts` hay DB schema.

### 4. Nguyên tắc tối ưu token (Phạm vi – Bối cảnh – Nhiệm vụ – Vòng đời)
- **Đúng phạm vi & đọc phân tầng (Progressive Disclosure):** Đọc bản đồ nhỏ (`AGENTS.md` ➔ `MODULE.md` ➔ `index.ts`) trước để chọn lọc đúng file cần mở sâu.
- **Ưu tiên đúng ngay lần đầu thay vì rẻ mù quáng:** Tối ưu **tổng token cả quá trình hoàn thành task** (thà tốn thêm vài nghìn token đọc đủ contract & test còn hơn đoán sai rồi debug 3–4 vòng).
- **Chia nhỏ nhiệm vụ & reset theo vòng đời:** Tách việc lớn thành từng task gọn, xong task nào chốt test rồi mở phiên mới cho task sau để không kéo theo lịch sử chat dài tốn token.

---

## Câu 11 — Repository dành cho cả Human và AI

### 1. Bộ file hướng dẫn cốt lõi

| File | Đặt ở đâu | Chứa gì | Khi nào AI cần đọc |
|---|---|---|---|
| **`AGENTS.md`** | `/` (gốc) | Luật cứng của repo, lệnh chạy/test, bản đồ trỏ đường tới các docs/module | **Mọi task** (luôn đọc đầu tiên) |
| **`README.md`** | `/` (gốc) | Giới thiệu dự án, hướng dẫn cài đặt môi trường cho dev mới | **Chủ yếu cho Human**; AI chỉ đọc khi cần setup/chạy lệnh chưa rõ |
| **`ARCHITECTURE.md`** | `docs/` | Phân hoạch các domain/module, sơ đồ phụ thuộc 1 chiều & ranh giới | Chỉ khi tạo module mới hoặc sửa liên kết giữa các module |
| **`PRODUCT.md`** | `docs/` | Bối cảnh nghiệp vụ, luồng user cốt lõi | Chỉ khi làm tính năng mới hoặc chưa rõ yêu cầu nghiệp vụ |
| **`DESIGN.md`** | `docs/` | Quy chuẩn UI/UX, design system | Chỉ khi chạm phần `ui/` (sửa BE/DB bỏ qua) |
| **`MODULE.md`** | `src/modules/<ten>/` | Tóm tắt phạm vi, bảng DB sở hữu, phụ thuộc & danh sách file chính | Khi làm việc bên trong module đó |

### 2. Biện pháp chống tài liệu quá dài gây tốn token
- **Giới hạn độ dài cứng:** `AGENTS.md` tối đa ~80–100 dòng, `MODULE.md` tối đa ~40–50 dòng; viết dạng bullet và bảng, bỏ văn xuôi dài dòng.
- **Chỉ trỏ đường, không chép code vào docs:** Không copy chi tiết hàm hay schema vào `.md` (vừa tốn token đọc 2 lần, vừa nhanh lỗi thời); chỉ ghi mục đích và để AI đọc thẳng `index.ts`.
- **Nạp theo điều kiện task:** Không bắt AI đọc hết 5 file tổng quan ở mọi task; chỉ đọc `AGENTS.md` làm gốc, các file còn lại chỉ mở khi chạm đúng loại việc.
- **Đặt `MODULE.md` ngay cạnh code:** Khi AI sửa xong code của module, cập nhật luôn 1–2 dòng nếu ranh giới thay đổi để docs luôn khớp thực tế.

---

## Câu 12 — Bài toán tổng kết (10 business domains / 60 modules / 5.000 files / 800 tests / 20 devs / 30 AI changes mỗi ngày)

### 1. Repository structure

```text
/
├── AGENTS.md                        # Bản đồ repo & luật cứng cho AI Agent
├── README.md                        # Hướng dẫn cài đặt & vận hành cho Human
├── docs/
│   ├── ARCHITECTURE.md              # Sơ đồ 10 domains & quy tắc phụ thuộc
│   ├── PRODUCT.md                   # Nghiệp vụ tổng quan (đọc khi làm feature mới)
│   └── DESIGN.md                    # Chuẩn UI/UX (chỉ đọc khi sửa UI)
└── src/
    ├── app/                         # Lớp lắp ráp mỏng (frontend shell, API router, DB runner, agent orchestrator)
    ├── domains/                     # 10 business domains chứa 60 modules (mỗi cấp luôn gọn)
    │   └── <domain>/<module>/
    │       ├── MODULE.md            # Tóm tắt phạm vi, DB sở hữu & file chính (~40 dòng)
    │       ├── index.ts             # Cổng giao tiếp công khai duy nhất của module
    │       └── api/ service/ db/ ui/ tests/
    └── shared/                      # Chỉ chứa tiện ích kỹ thuật thuần túy (0% nghiệp vụ, 0% DB)
```

### 2. Module boundary
- Mỗi module tự chủ toàn bộ code và bảng DB của mình; tuyệt đối không để module A truy vấn thẳng bảng DB hoặc import file nội bộ (`service/`, `db/`) của module B.
- Mọi trao đổi liên module đi qua **Internal API (`index.ts`)**.
- `shared/` chỉ giữ tiện ích kỹ thuật thuần túy; các nghiệp vụ dùng chung (`auth`, `hr`, `notification`) vẫn đứng thành module độc lập.

### 3. Dependency rule
- Phụ thuộc đi **một chiều (DAG)**: tầng tổng hợp (`reporting`, `ai-assistant`) ➔ module nghiệp vụ ➔ module nền tảng (`hr`, `system-admin`).
- Không tạo vòng phụ thuộc; khi cần hiển thị dữ liệu tổng hợp từ nhiều module, ghép ở tầng trên (`app/` hoặc `reporting/`) qua Internal API của từng module sở hữu dữ liệu.

### 4. Context strategy cho AI (giữ ổn định 10–30 file/yêu cầu)
- Áp dụng **Đọc phân tầng (Progressive Disclosure)**:
  1. Đọc `AGENTS.md` để nắm luật repo và định vị đúng `domain/module`.
  2. Đọc `MODULE.md` và `index.ts` của module mục tiêu.
  3. Chỉ đọc `index.ts` của các module liên quan trực tiếp (không đọc ruột bên trong).
  4. Mở đúng các file code/test cần sửa trong module đó, lập plan khóa danh sách file sẽ chạm rồi mới code.

### 5. Testing strategy
- **Level 1 (Sub-feature / Unit):** Chạy ngay tại vùng đang sửa ở mọi lần AI/dev chỉnh code (mất vài giây).
- **Level 2 (Toàn module):** Chạy tích hợp trong module trước khi commit/mở PR.
- **Level 3 (Affected modules):** Chỉ chạy test các module có nối qua `index.ts` khi thay đổi contract đầu ra hoặc event.
- **Level 4 (System / E2E):** Chỉ chạy trên CI trước khi merge vào nhánh chính, trước release, hoặc khi sửa `shared/` / `app/`.

### 6. Documentation strategy
- Phân tách rõ 3 tầng: ngoài gốc chỉ giữ `AGENTS.md` (AI đọc mặc định) và `README.md` (Human); tài liệu tổng hợp để trong `docs/` và chỉ nạp theo đúng loại task; ngay trong mỗi module có `MODULE.md` đặt cạnh code.
- Chống tài liệu đốt token bằng giới hạn độ dài cứng, viết dạng bullet/bảng, **chỉ trỏ đường dẫn tới `index.ts` thay vì chép lại code**, và cập nhật `MODULE.md` ngay trong PR sửa code.

### 7. Quy tắc để 20 Developer (30 AI changes/ngày) không làm codebase ngày càng rối
- **Tự động chặn qua Linter/CI:** Cấm import chui vào file nội bộ của module khác (bắt qua `index.ts`), chặn vòng dependency, cảnh báo file phình quá ngưỡng (~300–400 dòng).
- **Khóa phạm vi PR & không đẻ thừa:** Một task AI chỉ chạm đúng module được giao; không tách file/module riêng cho các tính năng nhỏ lẻ.
- **Rà soát trước khi merge:** Luôn kiểm tra, xóa code trùng/thừa do AI sinh ra và cập nhật `MODULE.md` (nếu đổi ranh giới) trước khi nộp PR.

### Kiểm chứng 2 câu hỏi cốt lõi
- **Giúp xác định đúng phạm vi thay đổi thế nào?** Nhờ cấu trúc `domain/module` + `MODULE.md` + `index.ts`, cả dev và AI định vị ngay chính xác thư mục cần sửa trong 1–2 bước đọc bản đồ, tách bạch ranh giới giữa logic nội bộ và contract công khai nên không sửa lan sang 59 module còn lại.
- **Khi hệ thống lớn gấp 10 lần (600 modules, 50.000 file) còn hoạt động tốt không?** **Còn.** Nhờ phân tầng `domains/<domain>/<module>/`, kích thước thư mục ở mỗi cấp không bị phình phẳng và lượng file AI cần đọc cho một yêu cầu vẫn giữ ổn định quanh 10–30 file; khi một domain/module quá tải, có thể nhấc nguyên folder đó tách thành service riêng.

---

## Câu hỏi bắt buộc cuối cùng — 03 nguyên tắc cốt lõi

1. **Khoanh vùng theo nghiệp vụ, khóa giao tiếp qua một cổng (`Vertical Slice + index.ts`):** Gom mọi thứ của một tính năng về cùng một chỗ và chặn import chéo nội bộ để AI đọc ít (10–30 file) mà không sửa nhầm sang module khác.
2. **Phụ thuộc một chiều & giữ `shared/` thuần kỹ thuật:** Ngăn vòng lặp dependency và tránh rủi ro sửa một chỗ làm sập dây chuyền cả hệ thống, đồng thời giữ khả năng tách service khi hệ thống tăng gấp 10 lần.
3. **Đọc phân tầng, code tối giản (`Progressive Disclosure + Không đẻ thừa`):** AI luôn đọc bản đồ ngắn trước khi mở code sâu, kết hợp kỷ luật không tách file/module cho tính năng nhỏ lẻ và rà gọn trước khi merge để tiết kiệm tối đa token và giữ codebase sạch bền vững.
