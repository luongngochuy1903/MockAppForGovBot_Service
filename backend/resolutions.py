"""Học tập nghị quyết (resolution study) - member side: list + search/filter, detail, complete."""
import unicodedata
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from .db import get_session
from .models import Resolution, ResolutionDone, User
from .security import current_user

router = APIRouter(prefix="/api/resolutions")
STATUSES = ("planned", "ongoing", "ended")
DONE_VALUES = ("done", "todo")


def norm(s: str) -> str:
    """lower-case, accent-less: 'Nghị quyết' == 'nghi quyet' == 'NGHỊ QUYẾT'."""
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if not unicodedata.combining(c))


def status_of(r: Resolution, now: Optional[datetime] = None) -> str:
    now = now or datetime.now()
    return "planned" if now < r.start_at else "ended" if now > r.end_at else "ongoing"


def _ser(r: Resolution, done: dict) -> dict:
    d = done.get(r.id)
    return {"id": r.id, "title": r.title, "place": r.place, "kind": r.kind, "start_at": r.start_at.isoformat(),
            "end_at": r.end_at.isoformat(), "content": r.content, "docs": r.docs or [], "video_url": r.video_url,
            "status": status_of(r), "done": d is not None, "done_at": d.at.isoformat() if d else None}


def _done_map(session, uid):
    return {x.resolution_id: x for x in session.exec(select(ResolutionDone).where(ResolutionDone.user_id == uid)).all()}


@router.get("")
def list_resolutions(q: str = "", status: str = "", done: str = "", day: str = "",
                     user: User = Depends(current_user), session: Session = Depends(get_session)):
    if status and status not in STATUSES:
        raise HTTPException(422, "Trạng thái không hợp lệ")
    if done and done not in DONE_VALUES:
        raise HTTPException(422, "Trạng thái hoàn thành không hợp lệ")
    when = None
    if day:
        try:
            when = date.fromisoformat(day)
        except ValueError:
            raise HTTPException(422, "Ngày không hợp lệ")
    dm = _done_map(session, user.id)
    out = []
    for r in session.exec(select(Resolution).order_by(Resolution.start_at.desc())).all():
        if q.strip() and norm(q.strip()) not in norm(r.title):
            continue
        if status and status_of(r) != status:
            continue
        if done and ((r.id in dm) != (done == "done")):
            continue
        if when and not (r.start_at.date() <= when <= r.end_at.date()):
            continue
        out.append(_ser(r, dm))
    return out


def _get(session, rid) -> Resolution:
    r = session.get(Resolution, rid)
    if not r:
        raise HTTPException(404, "Không tìm thấy học tập nghị quyết")
    return r


@router.get("/{rid}")
def get_resolution(rid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return _ser(_get(session, rid), _done_map(session, user.id))


@router.post("/{rid}/complete")
def complete(rid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    r = _get(session, rid)
    dm = _done_map(session, user.id)
    if rid not in dm:
        if status_of(r) != "ongoing":
            raise HTTPException(409, "Chỉ hoàn thành được học tập nghị quyết đang diễn ra")
        session.add(ResolutionDone(resolution_id=rid, user_id=user.id, at=datetime.now().replace(microsecond=0)))
        session.commit()
        dm = _done_map(session, user.id)
    return _ser(r, dm)
