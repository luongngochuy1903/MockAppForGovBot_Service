"""Sinh hoạt chi bộ (branch meetings) - simplified.

Secretary (role=secretary): create / start / end (conclusion) / send report / delete.
Everyone: list, see details, report absence (with reason) or check in while the meeting is ongoing.
"""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from . import validation as V
from .db import get_session
from .form_schema import F
from .models import Attendance, Meeting, User
from .security import current_user

router = APIRouter(prefix="/api/meetings")

KINDS = ["Cấp ủy", "Thường kỳ", "Chuyên đề"]
DOCS = [
    "Chương trình hành động số 12", "Nghị quyết Đại hội Đảng bộ nhiệm kỳ 2025-2030",
    "Bản tin Thông tin nội bộ tháng 12", "Chỉ thị 05 về học tập và làm theo tư tưởng Hồ Chí Minh",
    "Quy định 24-QĐ/TW về thi hành Điều lệ Đảng", "Kế hoạch kiểm tra, giám sát năm 2026",
    "Hướng dẫn đánh giá chất lượng đảng viên", "Báo cáo kết quả sinh hoạt chi bộ quý trước",
]
TIME = r"^([01]\d|2[0-3]):[0-5]\d$"
TIME_MSG = "Nhập giờ theo dạng HH:MM"
STARS = ["1", "2", "3", "4", "5"]


def meeting_fields(people):
    return [
        F("kind", "Loại sinh hoạt", "select", True, options=KINDS),
        F("title", "Tiêu đề cuộc sinh hoạt", "text", True, maxLength=200, minLen=5),
        F("date", "Ngày sinh hoạt", "date", True),
        F("start", "Giờ bắt đầu", "time", True, "half", pattern=TIME, patternMsg=TIME_MSG),
        F("end", "Giờ kết thúc", "time", True, "half", pattern=TIME, patternMsg=TIME_MSG),
        F("place", "Địa điểm sinh hoạt", "text", True, maxLength=200),
        F("preparer", "Phân công chuẩn bị", "select", False, options=people),
        F("content", "Nội dung sinh hoạt", "textarea", False, maxLength=1000),
        F("docs", "Tài liệu đính kèm (Văn kiện - Tư liệu)", "multi", False, options=DOCS),
    ]


ABSENT_FIELDS = [F("reason", "Lý do báo vắng", "textarea", True, maxLength=300, minLen=5)]
END_FIELDS = [F("conclusion", "Nội dung kết luận cuộc họp", "textarea", True, maxLength=2000, minLen=10)]
REPORT_FIELDS = [
    F("prep", "Mức độ chuẩn bị (1-5 sao)", "select", True, options=STARS),
    F("attend", "Tỉ lệ đảng viên tham gia (1-5 sao)", "select", True, options=STARS),
    F("content", "Nội dung sinh hoạt (1-5 sao)", "select", True, options=STARS),
    F("note", "Ghi chú, kiến nghị", "textarea", False, maxLength=1000),
]


def _secretary(user: User):
    if user.role != "secretary":
        raise HTTPException(403, "Chỉ Bí thư/Chi ủy được thực hiện thao tác này")


def _problem(errors):
    return HTTPException(422, {"message": "Dữ liệu chưa hợp lệ", "errors": errors})


def _clean(fields, raw):
    out = {}
    for f in fields:
        v = raw.get(f["key"])
        if v is None:
            v = [] if f["type"] == "multi" else ""
        out[f["key"]] = v.strip() if isinstance(v, str) else v
    return out


def _people(session):
    return [u.full_name for u in session.exec(select(User).order_by(User.id)).all()]


def _get(session, mid) -> Meeting:
    m = session.get(Meeting, mid)
    if not m:
        raise HTTPException(404, "Không tìm thấy cuộc sinh hoạt")
    return m


def _ser(session, user, m, detail=False):
    att = session.exec(select(Attendance).where(Attendance.meeting_id == m.id)).all()
    users = session.exec(select(User).order_by(User.id)).all()
    mine = next((a for a in att if a.user_id == user.id), None)
    d = {
        "id": m.id, "kind": m.kind, "title": m.title, "place": m.place, "branch": m.branch,
        "start_at": m.start_at.isoformat(), "end_at": m.end_at.isoformat(), "content": m.content,
        "preparer": m.preparer, "docs": m.docs or [], "status": m.status, "conclusion": m.conclusion,
        "report": m.report, "my": {"status": mine.status, "reason": mine.reason} if mine else None,
        "counts": {"present": sum(a.status == "present" for a in att),
                   "absent": sum(a.status == "absent" for a in att), "total": len(users)},
    }
    if detail and user.role == "secretary":
        by = {a.user_id: a for a in att}
        d["roster"] = [{"user_id": u.id, "name": u.full_name,
                        "status": by[u.id].status if u.id in by else None,
                        "reason": by[u.id].reason if u.id in by else ""} for u in users]
    return d


# ----------------------------------------------------------------------------- read
@router.get("/schema")
def schema(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return {"meeting": meeting_fields(_people(session)), "absent": ABSENT_FIELDS,
            "end": END_FIELDS, "report": REPORT_FIELDS, "kinds": KINDS}


@router.get("")
def list_meetings(user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.exec(select(Meeting).order_by(Meeting.start_at.desc())).all()
    return [_ser(session, user, m) for m in rows]


@router.get("/{mid}")
def get_meeting(mid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return _ser(session, user, _get(session, mid), detail=True)


# ----------------------------------------------------------------------------- secretary
@router.post("", status_code=201)
def create(body: dict, user: User = Depends(current_user), session: Session = Depends(get_session)):
    _secretary(user)
    fields = meeting_fields(_people(session))
    d = _clean(fields, body)
    errs = V.validate_fields(fields, d, False)
    if not errs.get("date") and d["date"] and date.fromisoformat(d["date"]) < date.today():
        errs["date"] = "Ngày sinh hoạt không được ở trong quá khứ"
    if not errs.get("start") and not errs.get("end") and d["start"] and d["end"] and d["end"] <= d["start"]:
        errs["end"] = "Giờ kết thúc phải sau giờ bắt đầu"
    if errs:
        raise _problem(errs)
    start = datetime.fromisoformat(f"{d['date']}T{d['start']}")
    end = datetime.fromisoformat(f"{d['date']}T{d['end']}")
    branch = (user.official_data or {}).get("branch", "")
    clash = [m for m in session.exec(select(Meeting).where(Meeting.branch == branch)).all()
             if m.start_at < end and start < m.end_at]
    if clash:
        raise _problem({"start": f"Khung giờ bị quá tải (trùng \"{clash[0].title}\"), vui lòng chọn khung giờ khác"})
    m = Meeting(kind=d["kind"], title=d["title"], place=d["place"], start_at=start, end_at=end,
                content=d["content"], preparer=d["preparer"], branch=branch, docs=d["docs"], created_by=user.id)
    session.add(m)
    session.commit()
    session.refresh(m)
    return _ser(session, user, m, detail=True)


@router.post("/{mid}/start")
def start(mid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    _secretary(user)
    m = _get(session, mid)
    if m.status != "planned":
        raise HTTPException(409, "Chỉ bắt đầu được cuộc họp đang ở trạng thái chưa diễn ra")
    m.status = "ongoing"
    session.add(m)
    session.commit()
    return _ser(session, user, m, detail=True)


@router.post("/{mid}/end")
def end(mid: int, body: dict, user: User = Depends(current_user), session: Session = Depends(get_session)):
    _secretary(user)
    m = _get(session, mid)
    if m.status != "ongoing":
        raise HTTPException(409, "Chỉ kết thúc được cuộc họp đang diễn ra")
    d = _clean(END_FIELDS, body)
    errs = V.validate_fields(END_FIELDS, d, False)
    if errs:
        raise _problem(errs)
    m.status, m.conclusion = "ended", d["conclusion"]
    session.add(m)
    session.commit()
    return _ser(session, user, m, detail=True)


@router.post("/{mid}/report")
def report(mid: int, body: dict, user: User = Depends(current_user), session: Session = Depends(get_session)):
    _secretary(user)
    m = _get(session, mid)
    if m.status != "ended":
        raise HTTPException(409, "Chỉ gửi báo cáo sau khi cuộc họp đã kết thúc")
    if m.report:
        raise HTTPException(409, "Báo cáo đã được gửi")
    d = _clean(REPORT_FIELDS, body)
    errs = V.validate_fields(REPORT_FIELDS, d, False)
    if errs:
        raise _problem(errs)
    att = session.exec(select(Attendance).where(Attendance.meeting_id == mid)).all()
    stars = [int(d["prep"]), int(d["attend"]), int(d["content"])]
    m.report = {**d, "avg": round(sum(stars) / 3, 1), "present": sum(a.status == "present" for a in att),
                "total": len(session.exec(select(User)).all()),
                "sent_at": datetime.now().replace(microsecond=0).isoformat()}
    session.add(m)
    session.commit()
    return _ser(session, user, m, detail=True)


@router.delete("/{mid}")
def delete(mid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    _secretary(user)
    m = _get(session, mid)
    if m.status != "planned":
        raise HTTPException(409, "Chỉ xóa được cuộc họp chưa diễn ra")
    for a in session.exec(select(Attendance).where(Attendance.meeting_id == mid)).all():
        session.delete(a)
    session.delete(m)
    session.commit()
    return {"ok": True}


# ----------------------------------------------------------------------------- attendance (everyone)
def _mine(session, mid, uid):
    return session.exec(select(Attendance).where(Attendance.meeting_id == mid, Attendance.user_id == uid)).first()


@router.post("/{mid}/absent")
def absent(mid: int, body: dict, user: User = Depends(current_user), session: Session = Depends(get_session)):
    m = _get(session, mid)
    if m.status == "ended":
        raise HTTPException(409, "Cuộc họp đã kết thúc")
    d = _clean(ABSENT_FIELDS, body)
    errs = V.validate_fields(ABSENT_FIELDS, d, False)
    if errs:
        raise _problem(errs)
    a = _mine(session, mid, user.id) or Attendance(meeting_id=mid, user_id=user.id, status="absent")
    a.status, a.reason, a.at = "absent", d["reason"], datetime.now().replace(microsecond=0)
    session.add(a)
    session.commit()
    return _ser(session, user, m, detail=True)


@router.post("/{mid}/checkin")
def checkin(mid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    m = _get(session, mid)
    if m.status != "ongoing":
        raise HTTPException(409, "Chỉ điểm danh được khi cuộc họp đang diễn ra")
    a = _mine(session, mid, user.id) or Attendance(meeting_id=mid, user_id=user.id, status="present")
    a.status, a.reason, a.at = "present", "", datetime.now().replace(microsecond=0)
    session.add(a)
    session.commit()
    return _ser(session, user, m, detail=True)


@router.delete("/{mid}/attendance")
def cancel_absent(mid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    m = _get(session, mid)
    if m.status == "ended":
        raise HTTPException(409, "Cuộc họp đã kết thúc")
    a = _mine(session, mid, user.id)
    if not a or a.status != "absent":
        raise HTTPException(409, "Đồng chí chưa báo vắng cuộc họp này")
    session.delete(a)
    session.commit()
    return _ser(session, user, m, detail=True)
