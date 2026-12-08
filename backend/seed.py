"""Demo accounts.
  dangvien / 123456 - complete official profile (a draft is ready to submit)
  moi      / 123456 - sparse profile like the mock (submit shows validation errors until filled in)
  bithu    / 123456 - branch secretary (creates / runs meetings);  dv03, dv04, dv05 - extra members
"""
from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from .db import get_engine
from .models import Attendance, Fee, Meeting, Resolution, ResolutionDone, User
from .security import hash_password

DOCS_SEED = ["Chương trình hành động số 12", "Bản tin Thông tin nội bộ tháng 12"]

FULL = {
    "member_type": "Đảng viên chính thức", "full_name": "Trần Minh Khôi", "dob": "1985-06-15", "gender": "Nam",
    "cccd": "079201004567", "phone": "0909123456", "ethnic": "Kinh", "branch": "12. Chi bộ Tiểu khu 1",
    "record_no": "LL-2010/456", "card_no": "12345", "join_date": "2010-05-19", "official_date": "2011-05-19",
    "reg_country": "Việt Nam", "reg_province": "Thành phố Hà Nội", "reg_ward": "Phường Long Biên",
    "reg_detail": "Số 12, ngõ 34, đường Nguyễn Văn Cừ", "religion": "Không", "family_class": "Công nhân",
    "job_group": "Cán bộ, công chức, viên chức", "job_now": "Chuyên viên", "party_pos_now": "Đảng viên",
    "arrested": "", "old_regime": "", "quit_party": "", "house": "Nhà riêng", "land": "120", "income": "180000000",
}
RECORDS = {
    "work": [{"country": "Việt Nam", "org": "Công ty Cổ phần Công nghệ ABC", "from": "2018-09", "to": "2023-12",
              "party_pos": "Đảng viên", "job": "Trưởng phòng Nhân sự"}],
    "train": [{"kind": "Đào tạo chuyên môn", "from": "2018-05", "to": "2022-05", "level": "Đại học",
               "country": "Việt Nam", "major": "Quản trị nhân lực"}],
    "badge": [{"kind": "30 năm tuổi Đảng", "no": "HH-123456", "year": "2020"}],
    "award": [],
    "travel": [{"country": "Thái Lan", "from": "2019-07", "to": "2019-07", "purpose": "Du lịch"}],
    "family": [{"rel": "Chồng", "name": "Nguyễn Văn Hùng"}, {"rel": "Mẹ đẻ", "name": "Nguyễn Thị Mai"}],
    "social": [{"kind": "Facebook", "acc": "An"}],
}
SPARSE = {"member_type": "Đảng viên chính thức", "card_no": "12345", "reg_country": "Việt Nam",
          "reg_province": "Thành phố Hà Nội", "reg_ward": "Phường Long Biên", "religion": "Không",
          "family_class": "Công nhân", "job_group": "Công nhân, nhân viên phục vụ cơ quan"}


BRANCH = "12. Chi bộ Tiểu khu 1"
# (username, full name, role) - all with password 123456
EXTRA_USERS = [
    ("bithu", "Nguyễn Thế Vinh", "secretary"),
    ("dv03", "Phạm Thị Lan", "member"),
    ("dv04", "Lê Quốc Bảo", "member"),
    ("dv05", "Hoàng Văn Nam", "member"),
]


VARIANTS = {
    "bithu": {"gender": "Nam", "dob": "1978-03-02", "phone": "0988111222", "join_date": "2002-05-19", "official_date": "2003-05-19",
              "ethnic": "Kinh", "party_pos_now": "Bí thư", "job_now": "Bí thư chi bộ", "card_no": "20211"},
    "dv03": {"gender": "Nữ", "dob": "1990-09-21", "phone": "0912333444", "join_date": "2016-03-08", "official_date": "2017-03-08",
             "ethnic": "Tày", "party_pos_now": "Chi ủy viên", "job_now": "Kế toán", "card_no": "20345"},
    "dv04": {"gender": "Nam", "dob": "1983-12-05", "phone": "0935555666", "join_date": "2008-11-26", "official_date": "2009-11-26",
             "ethnic": "Kinh", "party_pos_now": "Phó bí thư", "job_now": "Giáo viên", "card_no": "20478"},
    "dv05": {"gender": "Nam", "dob": "1995-04-17", "phone": "0977888999", "join_date": "2020-07-01", "official_date": "2021-07-01",
             "ethnic": "Mường", "party_pos_now": "Đảng viên", "job_now": "Kỹ sư", "card_no": "20512"},
}


def _extra_profile(username, name):
    return {**FULL, **VARIANTS.get(username, {}), "full_name": name, "branch": BRANCH,
            "cccd": "0792010" + str(abs(hash(name)) % 100000).zfill(5)}


def _seed_users(s):
    have = {u.username: u for u in s.exec(select(User)).all()}
    if "dangvien" not in have:
        s.add(User(username="dangvien", password_hash=hash_password("123456"), full_name="Trần Minh Khôi",
                   official_data=FULL, official_records=RECORDS))
    if "moi" not in have:
        s.add(User(username="moi", password_hash=hash_password("123456"), full_name="Đồng chí mới",
                   official_data=SPARSE, official_records={k: [] for k in RECORDS}))
    for username, name, role in EXTRA_USERS:
        if username in have and have[username].official_data.get("phone") == FULL["phone"]:
            have[username].official_data = _extra_profile(username, name)      # replace the first placeholder profile
            s.add(have[username])
        if username in have and username in VARIANTS and have[username].official_data.get("card_no") == FULL["card_no"]:
            have[username].official_data = {**have[username].official_data, "card_no": VARIANTS[username]["card_no"]}
            s.add(have[username])
        if username not in have:
            s.add(User(username=username, password_hash=hash_password("123456"), full_name=name, role=role,
                       official_data=_extra_profile(username, name), official_records={k: [] for k in RECORDS}))
    s.commit()


def _seed_meetings(s):
    if s.exec(select(Meeting)).first():
        return
    users = {u.username: u for u in s.exec(select(User)).all()}
    today = date.today()

    def at(days, hhmm):
        d = today + timedelta(days=days)
        h, m = map(int, hhmm.split(":"))
        return datetime(d.year, d.month, d.day, h, m)

    def mk(kind, title, days, t1, t2, status, **kw):
        m = Meeting(kind=kind, title=title, place="Hội trường UBND, số 2 Long Biên", start_at=at(days, t1),
                    end_at=at(days, t2), branch=BRANCH, status=status, preparer="Nguyễn Thế Vinh",
                    content="Học tập, quán triệt nghị quyết; đánh giá kết quả công tác tháng.",
                    docs=DOCS_SEED[:2], created_by=users["bithu"].id, **kw)
        s.add(m)
        s.commit()
        s.refresh(m)
        return m

    mk("Thường kỳ", f"Sinh hoạt chi bộ tháng {today.month} (Năm {today.year})", 2, "08:00", "10:00", "planned")
    mk("Chuyên đề", "Chuyên đề: Quán triệt nghị quyết Trung ương", 0, "00:00", "23:00", "ongoing")
    mk("Cấp ủy", "Họp cấp ủy đánh giá công tác quý", 5, "14:00", "16:00", "planned")
    done = mk("Thường kỳ", "Sinh hoạt chi bộ tháng trước", -25, "08:00", "10:00", "ended",
              conclusion="Chi bộ thống nhất kế hoạch công tác; đảng viên nghiêm túc thực hiện nghị quyết.",
              report={"prep": "4", "attend": "5", "content": "4", "avg": 4.3, "present": 4, "total": 6,
                      "note": "", "sent_at": at(-24, "09:00").isoformat()})
    mk("Thường kỳ", "Sinh hoạt chi bộ cách đây hai tháng", -55, "08:00", "10:00", "ended",
       conclusion="Đã thông qua nội dung sinh hoạt. Chưa gửi báo cáo kết quả.")
    for key, status, reason in (("dangvien", "present", ""), ("dv03", "present", ""), ("dv04", "present", ""),
                                ("bithu", "present", ""), ("dv05", "absent", "Đi công tác xa")):
        s.add(Attendance(meeting_id=done.id, user_id=users[key].id, status=status, reason=reason))
    s.commit()


CONTENT_18 = (
    "1. Đánh giá tình hình và kết quả đạt được trong thời gian qua.\n"
    "2. Các hạn chế, khuyết điểm và nguyên nhân.\n"
    "3. Quan điểm, mục tiêu, nhiệm vụ và giải pháp chiến lược.\n"
    "- Phân tích những điểm mới: nhấn mạnh vai trò của chuyển đổi số, đổi mới sáng tạo, phát triển bền vững.\n"
    "- Các chỉ tiêu, kế hoạch cụ thể được đề ra.\n"
    "4. Liên hệ thực tiễn: tình hình thực hiện trong đơn vị, địa phương; các cơ hội và thách thức khi triển khai Nghị quyết."
)
VIDEO = "https://www.youtube.com/"
FILES = [{"name": "Toan-van-nghi-quyet.pdf", "kind": "pdf", "size": "2.12 MB"},
         {"name": "Tai-lieu-hoc-tap.doc", "kind": "doc", "size": "1.00 MB"},
         {"name": "Bang-theo-doi-ket-qua.xlsx", "kind": "xlsx", "size": "3.87 MB"}]


def _seed_resolutions(s):
    if s.exec(select(Resolution)).first():
        return
    users = {u.username: u for u in s.exec(select(User)).all()}
    now = datetime.now().replace(second=0, microsecond=0)

    def mk(title, place, kind, d1, d2, docs=FILES, content=CONTENT_18):
        r = Resolution(title=title, place=place, kind=kind, start_at=now + timedelta(days=d1),
                       end_at=now + timedelta(days=d2), content=content, docs=docs, video_url=VIDEO)
        s.add(r)
        s.commit()
        s.refresh(r)
        return r

    mk("Nghị quyết 18-NQ/TW về tiếp tục đổi mới, phát triển và nâng cao hiệu quả kinh tế tập thể",
       "Trung tâm hội nghị quốc gia", "Nội bộ", -10, 20)
    mk("HTNQ cấp cơ sở", "Hà Nội", "Tập huấn đơn vị", -3, 5, docs=FILES[:1])
    done1 = mk("HTNQ mới", "Cổ nhuế", "Nội bộ", -2, 3, docs=FILES[:2])
    mk("Nghị quyết số 57-NQ/TW về đột phá phát triển khoa học, công nghệ, đổi mới sáng tạo", "Hội trường UBND", "Tập huấn tỉnh", 7, 14)
    mk("Học tập nghị quyết", "Cầu giấy, HN", "Tập huấn tỉnh", -40, -39, docs=FILES[:1])
    done2 = mk("Chuyên đề học tập Nghị quyết Đại hội", "Nhà văn hóa tổ dân phố", "Nội bộ", -60, -30)
    for r in (done1, done2):
        s.add(ResolutionDone(resolution_id=r.id, user_id=users["dangvien"].id))
    s.commit()


# username -> (monthly dues in VND, how many of the last 6 months are still unpaid)
FEES = {"dangvien": (45000, 3), "bithu": (60000, 1), "dv03": (30000, 0), "dv04": (52000, 2), "dv05": (24000, 0), "moi": (12000, 1)}


def _seed_fees(s):
    if s.exec(select(Fee)).first():
        return
    today = date.today()
    months = []
    for back in range(5, -1, -1):                      # last 6 months, oldest first
        y, m = today.year, today.month - back
        while m < 1:
            y, m = y - 1, m + 12
        months.append(f"{y}-{m:02d}")
    for u in s.exec(select(User)).all():
        amount, unpaid = FEES.get(u.username, (12000, 0))
        for i, mo in enumerate(months):
            late = i >= len(months) - unpaid
            y, m = map(int, mo.split("-"))
            s.add(Fee(user_id=u.id, month=mo, amount=amount, status="unpaid" if late else "paid",
                      paid_at=None if late else datetime(y, m, 5, 9, 0)))
    s.commit()


def run():
    with Session(get_engine()) as s:
        _seed_users(s)
        _seed_meetings(s)
        _seed_resolutions(s)
        _seed_fees(s)
