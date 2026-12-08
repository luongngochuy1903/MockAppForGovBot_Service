# Sổ tay Đảng viên điện tử — phase 2 (the normal app, no assistant yet)

A mobile-style web app (FastAPI + SQLite + vanilla JS) for updating a party member's profile:
login → home → update list → 10-step form → submit → status. UI follows the mock / video.

## Run
```
run.bat                      # or: .venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000
```
Open http://localhost:8000 (on a phone: use the PC's LAN IP, or a tunnel).
Demo logins (password `123456`): **dangvien** (full profile) · **moi** (sparse profile — submit shows validation errors) · **bithu** (branch secretary) · dv03–dv05 (extra members).

## Test
```
.venv\Scripts\python -m pytest                       # API tests (profile + meetings)
# browser smoke test (Playwright + installed Edge): start a scratch server, then run the script
set APP_DB_URL=sqlite:///data/e2e.db
.venv\Scripts\python -m uvicorn backend.main:app --port 8001
.venv\Scripts\python tests\e2e_smoke.py shots
```

## Layout
```
backend/  main.py routes.py meetings.py resolutions.py extras.py dues.py models.py validation.py security.py seed.py
          form_schema.py  <- ONE definition of the 10 steps/fields (UI renders it, server validates it)
          options.py      <- generated dropdown lists (countries, 34 provinces, wards, 54 ethnic groups, ...)
web/      index.html css/app.css js/{main,views,meetings,resolutions,extras,dues,shared,ui,api,state}.js
tests/    test_api.py test_meetings.py  e2e_smoke.py e2e_meetings.py
data/     app.db (created on first run)
```

## How it works
- Draft saves are permissive: values are stored and format errors are shown inline; **submit is strict**
  (required fields, formats, cross-field rules such as join date ≥ 18 years old, official ≥ 12 months after joining).
- Dependent dropdowns: province → ward, award kind → award form. `requiredIf`: official date only for "chính thức".
- Statuses: Lưu nháp → Chờ phê duyệt → Đã phê duyệt / Bị từ chối. "Thu hồi" returns a pending form to draft.
  The process tab has a **demo** box to approve/reject as the branch secretary; approving updates the official profile.
- `window.formBridge` (getValues / setValues / goto) is the hook the assistant will use in phase 3+.

## Sinh hoạt chi bộ (branch meetings) — simplified
Home tile "Sinh hoạt chi bộ" (and a next-meeting card on Home). Tabs Cấp ủy / Thường kỳ / Chuyên đề, title search.
- **Everyone:** see details and documents, **Báo vắng** (reason required, can be cancelled), **Điểm danh** while the meeting is ongoing.
- **Secretary (`bithu`):** "+" registers a meeting (rejects an overlapping slot: "Khung giờ bị quá tải"), then
  Bắt đầu → Kết thúc (conclusion) → Gửi báo cáo (3 star ratings; attendance counted automatically); can delete planned meetings and sees the attendance roster.
- Status flow: Chưa diễn ra → Đang diễn ra → Đã kết thúc. Documents are picked from a fixed catalogue (no file upload yet).
- Not built (from the video): the web portal, calendar view, file uploads, notifications.

## Học tập nghị quyết (resolution study) — simplified, member side only
Home tile "Học tập nghị quyết". Follows the instruction video: **list** (title search that ignores case and accents,
filter sheet: Trạng thái / Trạng thái hoàn thành / Thời gian + Đặt lại / Áp dụng, "Xem tài liệu" dialog),
**detail** (read-aloud player with 3 voice labels via the browser's speech synthesis, location / type / time, content,
attached files, video link) and **Hoàn thành** (only while the study is "Đang diễn ra"; completion is per user).
Status (Chưa diễn ra / Đang diễn ra / Đã kết thúc) is derived from the start/end time. Studies are seeded; there is no admin screen for creating them yet.
Tests: `tests/test_resolutions.py`, browser flow `tests/e2e_resolutions.py`.

## Đảng viên chi bộ and Lịch công tác (read-only)
Home grid: Thông tin đảng viên · Sinh hoạt chi bộ · Học tập nghị quyết · Đảng phí (placeholder) · **Đảng viên chi bộ** · **Lịch công tác**
(the "Tài liệu" and "Tiện ích khác" tiles were removed).
- **Đảng viên chi bộ** (`/api/members`): member directory (secretary first), accent-insensitive name search, profile view.
  The CCCD and address are never exposed to colleagues.
- **Lịch công tác** (`/api/agenda`): meetings and resolution studies in one agenda, grouped Đang diễn ra / Sắp tới / Đã kết thúc (last 14 days); tapping an item opens its normal detail screen.
- Tests: `tests/test_extras.py`, `tests/e2e_extras.py`. Backend: `backend/extras.py`, front-end: `web/js/extras.js`.

## Đảng phí (Party dues) — follows the "Dang phi" video
Home tile **Đảng phí** → service page "Thu, nộp Đảng phí" with a "still owed" summary and two services (the video's "Kê khai" services are intentionally not included):
- **Nộp Đảng phí** — member details (name, Party card no., branch), a checklist of monthly dues (unpaid months pre-ticked, paid months greyed "Đã nộp"),
  live total; "Đảng viên không có khoản nộp nào" when nothing is owed. **Thanh toán** creates an invoice.
- **Nộp hộ Đảng phí** — pick a colleague, then the same flow for their dues (the invoice shows "Nộp hộ cho: …").
- **Thanh toán screen** — invoice code `#DPyymmdd…`, amount, 15-minute countdown, a real scannable QR (server-generated SVG via `segno`),
  "Tải xuống mã QR". A new QR for the same months cancels the older one; an expired/cancelled invoice cannot be paid ("Tạo lại mã QR").
- **Bank is simulated:** the demo box's "Chuyển khoản thành công" plays the bank callback (`POST /api/dues/invoices/{id}/confirm`).
  The QR screen polls every 3 s, so a confirmation arriving from elsewhere also moves it to the success screen.
- Dues are seeded for the last 6 months per member (e.g. `dangvien` owes 3 months of 45.000VNĐ, `dv03` owes nothing).
- Backend `backend/dues.py`, front-end `web/js/dues.js`; tests `tests/test_dues.py`, `tests/e2e_dues.py`.
