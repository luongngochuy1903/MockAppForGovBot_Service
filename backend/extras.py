"""Two small read-only features: branch member directory (Đảng viên chi bộ) and work agenda (Lịch công tác)."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .db import get_session
from .models import Meeting, Resolution, User
from .resolutions import norm, status_of
from .security import current_user

router = APIRouter(prefix="/api")

# what a member may see about a colleague (no CCCD / address)
PUBLIC_FIELDS = ["full_name", "gender", "dob", "ethnic", "phone", "member_type", "party_pos_now",
                 "branch", "join_date", "official_date", "job_now"]


def _pos(u: User) -> str:
    return "Bí thư chi bộ" if u.role == "secretary" else (u.official_data or {}).get("party_pos_now") or "Đảng viên"


def _card(u: User) -> dict:
    d = u.official_data or {}
    return {"id": u.id, "name": u.full_name, "position": _pos(u), "member_type": d.get("member_type", ""),
            "phone": d.get("phone", ""), "branch": d.get("branch", "")}


@router.get("/members")
def members(q: str = "", user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.exec(select(User).order_by(User.id)).all()
    # secretary first, then by name
    rows.sort(key=lambda u: (u.role != "secretary", norm(u.full_name)))
    return [_card(u) for u in rows if not q.strip() or norm(q.strip()) in norm(u.full_name)]


@router.get("/members/{uid}")
def member(uid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    u = session.get(User, uid)
    if not u:
        raise HTTPException(404, "Không tìm thấy đảng viên")
    d = u.official_data or {}
    return {**_card(u), "profile": {k: d.get(k, "") for k in PUBLIC_FIELDS}}


@router.get("/agenda")
def agenda(user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Meetings + resolution studies that are not over, plus those that ended in the last 14 days."""
    since = datetime.now() - timedelta(days=14)
    items = [{"type": "meeting", "id": m.id, "title": m.title, "kind": m.kind, "place": m.place,
              "start_at": m.start_at.isoformat(), "end_at": m.end_at.isoformat(), "status": m.status}
             for m in session.exec(select(Meeting)).all() if m.end_at >= since]
    items += [{"type": "resolution", "id": r.id, "title": r.title, "kind": r.kind, "place": r.place,
               "start_at": r.start_at.isoformat(), "end_at": r.end_at.isoformat(), "status": status_of(r)}
              for r in session.exec(select(Resolution)).all() if r.end_at >= since]
    items.sort(key=lambda i: i["start_at"])
    return items
