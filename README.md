# Sổ tay Đảng viên điện tử — ứng dụng mẫu (hỗ trợ gắn trợ lý GovBot)

Ứng dụng web giao diện di động (FastAPI + SQLite + JavaScript thuần, không cần build) mô phỏng "Sổ tay Đảng viên điện tử":
cập nhật hồ sơ đảng viên, sinh hoạt chi bộ, học tập nghị quyết, danh sách đảng viên, lịch công tác và nộp đảng phí.
Ứng dụng này là "ứng dụng chủ" (host app) dùng để thử nghiệm trợ lý GovBot (repo `DropInGovBot_Service`): xem mục "Trợ lý GovBot" bên dưới. Không cài GovBot thì ứng dụng vẫn chạy bình thường.

## Yêu cầu

- **Python 3.12 trở lên** (đã chạy thử với 3.14)
- Windows, macOS hoặc Linux. Các lệnh bên dưới viết cho Windows (PowerShell/CMD); trên macOS/Linux thay `.venv\Scripts\python` bằng `.venv/bin/python`.
- Trình duyệt hiện đại (Chrome/Edge/Firefox). Chỉ cần Edge đã cài sẵn nếu muốn chạy kiểm thử trình duyệt.

## Cài đặt

```
git clone https://github.com/luongngochuy1903/MockAppForGovBot_Service.git
cd MockAppForGovBot_Service

python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

(Hoặc dùng `pip install -e .[dev]` theo `pyproject.toml`.)

## Chạy ứng dụng

```
run.bat
```

hoặc chạy trực tiếp:

```
.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000
```

Mở http://localhost:8000. Lần chạy đầu tiên ứng dụng tự tạo cơ sở dữ liệu `data/app.db` và nạp dữ liệu mẫu (không cần cấu hình thêm).

> Lưu ý: phải dùng Python trong `.venv` (như lệnh trên). Nếu chạy `python -m uvicorn ...` bằng Python hệ thống sẽ báo thiếu `fastapi`.
> Nếu trình duyệt vẫn hiện giao diện cũ sau khi cập nhật mã nguồn, nhấn **Ctrl+F5**.

**Mở trên điện thoại:** cho điện thoại và máy tính cùng mạng Wi-Fi, chạy thêm `--host 0.0.0.0` rồi mở `http://<IP-máy-tính>:8000`
(hoặc dùng một dịch vụ tunnel). Giao diện được thu vào khung điện thoại và tự co giãn theo màn hình.

### Tài khoản demo (mật khẩu đều là `123456`)

| Tài khoản | Vai trò |
|---|---|
| `dangvien` | Đảng viên, hồ sơ đầy đủ (còn nợ 3 tháng đảng phí) |
| `moi` | Đảng viên, hồ sơ thưa — nộp hồ sơ sẽ hiện lỗi kiểm tra dữ liệu |
| `bithu` | **Bí thư chi bộ** — được tạo/bắt đầu/kết thúc cuộc sinh hoạt, gửi báo cáo |
| `dv03`, `dv04`, `dv05` | Đảng viên khác (dùng cho danh sách chi bộ, nộp hộ đảng phí) |

### Cấu hình (biến môi trường, không bắt buộc)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `APP_DB_URL` | `sqlite:///data/app.db` | Chuỗi kết nối cơ sở dữ liệu |
| `APP_SECRET_KEY` | `dev-only-change-me` | Khóa ký cookie phiên — **phải đổi khi triển khai thật** |

Ứng dụng đọc biến môi trường, và nếu có file `.env` cạnh `backend/` thì đọc thêm file đó (biến đã đặt trong terminal luôn được ưu tiên; xem `.env.example`). Ví dụ: `set APP_SECRET_KEY=chuoi-bi-mat-cua-ban` rồi chạy như trên.
Muốn xóa sạch dữ liệu về ban đầu: tắt ứng dụng và xóa `data/app.db`.

### Trợ lý GovBot (tùy chọn)

Cài gói GovBot vào cùng môi trường ảo rồi chạy lại ứng dụng; nút 🤖 xuất hiện sau khi đăng nhập và mở một phiếu cập nhật hồ sơ:

```
.venv\Scripts\python -m pip install -e ..\govbot        # hoặc: pip install dropin-govbot
```

GovBot ở đây chỉ là **khung chat**: nó gửi những gì người dùng nhập và hiển thị câu trả lời (văn bản, bảng). Nó không đọc và không sửa biểu mẫu của ứng dụng; việc thực hiện do phía trợ lý AI đảm nhận (tri thức về API của ứng dụng nằm ở đó, không thuộc repo này).

- **Không cấu hình gì thêm:** trợ lý chạy ở chế độ demo ngay trong trình duyệt, chỉ nhắc lại những gì đồng chí gõ.
- **Dùng gateway thật:** chạy gateway của GovBot (xem README của `DropInGovBot_Service`), tạo tenant có origin của ứng dụng này và một khóa bí mật, rồi đặt hai biến môi trường trước khi chạy ứng dụng:

| Biến | Ví dụ | Ý nghĩa |
|---|---|---|
| `GOVBOT_GATEWAY_URL` | `http://127.0.0.1:8100` | Địa chỉ gateway |
| `GOVBOT_SECRET_KEY` | `gb_sk_...` | Khóa bí mật của tenant. **Chỉ backend giữ khóa này**; trình duyệt chỉ nhận token ngắn hạn từ `GET /api/govbot/token` (yêu cầu đã đăng nhập) |

Phần tích hợp nằm ở: `backend/govbot_routes.py` (cấp token), `web/js/govbot.js` (nạp widget, chỉ vài dòng), `window.hostApp` trong `web/js/main.js` (ẩn widget khi chưa đăng nhập, và tải lại dữ liệu khi widget phát sự kiện `govbot:changed` sau mỗi câu trả lời hợp lệ), `backend/main.py` (gắn widget).

## Kiểm thử

```
.venv\Scripts\python -m pytest
```

Chạy 34 kiểm thử API (hồ sơ, sinh hoạt, nghị quyết, thành viên/lịch, đảng phí) trên cơ sở dữ liệu tạm, không ảnh hưởng `data/app.db`.

Kiểm thử trình duyệt (Playwright dùng Microsoft Edge đã cài trên máy). Cài Playwright một lần: `.venv\Scripts\python -m pip install playwright`. Sau đó:

```
set APP_DB_URL=sqlite:///data/e2e.db
.venv\Scripts\python -m uvicorn backend.main:app --port 8001
```

và ở cửa sổ khác:

```
.venv\Scripts\python tests\e2e_smoke.py shots
```

Các kịch bản khác: `e2e_meetings.py`, `e2e_resolutions.py`, `e2e_extras.py`, `e2e_dues.py` (đều chạy với máy chủ ở cổng 8001, ảnh chụp lưu vào thư mục truyền vào).

## Cấu trúc thư mục

```
backend/  main.py routes.py meetings.py resolutions.py extras.py dues.py models.py validation.py security.py seed.py
          form_schema.py  <- MỘT định nghĩa duy nhất cho 10 bước/các trường (giao diện hiển thị, máy chủ kiểm tra)
          options.py      <- danh sách thả xuống được sinh sẵn (quốc gia, 34 tỉnh/thành, phường/xã, 54 dân tộc, ...)
web/      index.html css/app.css js/{main,views,meetings,resolutions,extras,dues,shared,ui,api,state}.js
tests/    test_*.py (pytest)  e2e_*.py (Playwright)
data/     app.db (tự tạo khi chạy lần đầu, không đưa lên git)
```

## Cách hoạt động

- **Biểu mẫu hồ sơ 10 bước** sinh từ `backend/form_schema.py` (`/api/form-schema`). Lưu nháp thì "dễ tính" (lưu giá trị, báo lỗi định dạng tại chỗ);
  **nộp hồ sơ thì nghiêm ngặt** (trường bắt buộc, định dạng, quy tắc chéo như ngày vào Đảng ≥ 18 tuổi, chính thức sau dự bị ≥ 12 tháng).
- Danh sách phụ thuộc: tỉnh → phường/xã, hình thức khen thưởng theo loại. `requiredIf`: ngày chính thức chỉ bắt buộc với "chính thức".
- Trạng thái hồ sơ: Lưu nháp → Chờ phê duyệt → Đã phê duyệt / Bị từ chối. "Thu hồi" đưa hồ sơ chờ duyệt về nháp.
  Tab quy trình có hộp **demo** để phê duyệt/từ chối với tư cách bí thư; phê duyệt sẽ cập nhật hồ sơ chính thức.
- `window.hostApp` (`isActive` / `reload`) là toàn bộ những gì GovBot cần từ ứng dụng; widget không đọc hay ghi biểu mẫu.

## Sinh hoạt chi bộ (rút gọn)

Ô "Sinh hoạt chi bộ" trên Trang chủ (kèm thẻ cuộc sinh hoạt sắp tới). Các tab Cấp ủy / Thường kỳ / Chuyên đề, tìm theo tiêu đề.

- **Mọi đảng viên:** xem chi tiết và tài liệu, **Báo vắng** (bắt buộc nêu lý do, có thể hủy), **Điểm danh** khi cuộc họp đang diễn ra.
- **Bí thư (`bithu`):** nút "+" đăng ký cuộc sinh hoạt (từ chối khung giờ trùng: "Khung giờ bị quá tải"), sau đó
  Bắt đầu → Kết thúc (nhập kết luận) → Gửi báo cáo (3 mục chấm sao, tự thống kê điểm danh); được xóa cuộc họp chưa diễn ra và xem danh sách điểm danh.
- Luồng trạng thái: Chưa diễn ra → Đang diễn ra → Đã kết thúc. Tài liệu chọn từ danh mục cố định (chưa tải tệp lên).
- Chưa làm (theo video): cổng web, xem dạng lịch, tải tệp lên, thông báo.

## Học tập nghị quyết (rút gọn, chỉ phía đảng viên)

Ô "Học tập nghị quyết" trên Trang chủ, theo video hướng dẫn: **danh sách** (tìm theo tiêu đề không phân biệt hoa/thường và dấu,
bộ lọc Trạng thái / Trạng thái hoàn thành / Thời gian với Đặt lại / Áp dụng, hộp thoại "Xem tài liệu"),
**chi tiết** (trình đọc to với 3 nhãn giọng qua tổng hợp giọng nói của trình duyệt, địa điểm / loại hình / thời gian, nội dung, tài liệu đính kèm, liên kết video)
và nút **Hoàn thành** (chỉ khi đang "Đang diễn ra"; hoàn thành tính theo từng người dùng).
Trạng thái suy ra từ thời gian bắt đầu/kết thúc. Dữ liệu nghị quyết được nạp sẵn; chưa có màn hình quản trị để tạo mới.
Kiểm thử: `tests/test_resolutions.py`, `tests/e2e_resolutions.py`.

## Đảng viên chi bộ và Lịch công tác (chỉ xem)

Lưới Trang chủ: Thông tin đảng viên · Sinh hoạt chi bộ · Học tập nghị quyết · Đảng phí · **Đảng viên chi bộ** · **Lịch công tác**.

- **Đảng viên chi bộ** (`/api/members`): danh bạ chi bộ (bí thư đứng đầu), tìm tên không phân biệt dấu, xem hồ sơ rút gọn.
  Số CCCD và địa chỉ **không bao giờ** được trả về cho đồng chí khác.
- **Lịch công tác** (`/api/agenda`): gộp sinh hoạt chi bộ và học tập nghị quyết, nhóm Đang diễn ra / Sắp tới / Đã kết thúc (14 ngày gần nhất); bấm vào mục để mở màn hình chi tiết tương ứng.
- Kiểm thử: `tests/test_extras.py`, `tests/e2e_extras.py`. Mã nguồn: `backend/extras.py`, `web/js/extras.js`.

## Đảng phí — theo video "Dang phi"

Ô **Đảng phí** → trang dịch vụ "Thu, nộp Đảng phí" với số còn phải nộp và hai dịch vụ
(hai dịch vụ "Kê khai" trong video cố ý không đưa vào):

- **Nộp Đảng phí** — thông tin đảng viên (họ tên, số thẻ Đảng, chi bộ), danh sách các tháng (tháng chưa nộp được tick sẵn, tháng đã nộp mờ đi với nhãn "Đã nộp"),
  tổng tiền cập nhật tức thì; nếu không nợ sẽ hiện "Đảng viên không có khoản nộp nào". **Thanh toán** tạo hóa đơn.
- **Nộp hộ Đảng phí** — chọn đồng chí cần nộp hộ rồi làm tương tự (hóa đơn ghi "Nộp hộ cho: …").
- **Màn hình thanh toán** — mã hóa đơn `#DPyymmdd…`, số tiền, đếm ngược 15 phút, mã QR thật quét được (máy chủ sinh SVG bằng `segno`), nút "Tải xuống mã QR".
  Tạo QR mới cho cùng các tháng sẽ hủy QR cũ; hóa đơn hết hạn/đã hủy không thanh toán được ("Tạo lại mã QR").
- **Ngân hàng được mô phỏng:** nút "Chuyển khoản thành công" trong hộp demo giả lập ngân hàng gọi lại (`POST /api/dues/invoices/{id}/confirm`).
  Màn hình QR hỏi máy chủ mỗi 3 giây, nên xác nhận đến từ nơi khác cũng tự chuyển sang màn hình thành công.
- Đảng phí được nạp sẵn cho 6 tháng gần nhất của mỗi đảng viên (ví dụ `dangvien` nợ 3 tháng × 45.000VNĐ, `dv03` không nợ).
- Mã nguồn: `backend/dues.py`, `web/js/dues.js`; kiểm thử: `tests/test_dues.py`, `tests/e2e_dues.py`.
