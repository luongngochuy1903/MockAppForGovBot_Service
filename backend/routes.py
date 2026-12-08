from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlmodel import Session, select

from . import config, form_schema as FS, validation as V
from .db import get_session
from .models import Event, Record, Update, User, now
from .security import current_user, make_token, verify_password

router = APIRouter(prefix="/api")

EDITABLE = ("draft", "rejected")
SUBMIT_LABEL = {"created": "Tạo phiếu cập nhật", "saved": "Lưu nháp", "submitted": "Gửi phê duyệt",
                "recalled": "Thu hồi", "approved": "Chi bộ phê duyệt", "rejected": "Chi bộ từ chối"}


# ----------------------------------------------------------------------------- helpers
def _clean_value(f, v):
    if f["type"] == "check":
        return bool(v)
    if v is None:
        return ""
    return v.strip() if isinstance(v, str) else v


def _clean_record(section, raw):
    return {f["key"]: _clean_value(f, raw.get(f["key"])) for f in FS.STEP_BY_ID[section]["fields"]
            if f["key"] in raw}


def _records_of(session, update_id):
    rows = session.exec(select(Record).where(Record.update_id == update_id)
                        .order_by(Record.section, Record.position, Record.id)).all()
    out = {sid: [] for sid in FS.LIST_IDS}
    for r in rows:
        out.setdefault(r.section, []).append({"_id": r.id, **r.data})
    return out


def _strip(recs):
    return [{k: v for k, v in r.items() if k != "_id"} for r in recs]


def _changed(user, data, records):
    """Titles of the steps whose content differs from the official profile."""
    out = []
    for st in FS.STEPS:
        if st["kind"] == "form":
            keys = [f["key"] for f in FS.step_fields(st)]
            if any((data.get(k) or "") != (user.official_data.get(k) or "") for k in keys):
                out.append(st["title"])
        elif _strip(records.get(st["id"], [])) != user.official_records.get(st["id"], []):
            out.append(st["title"])
    return out


def _events(session, update_id):
    ev = session.exec(select(Event).where(Event.update_id == update_id).order_by(Event.at, Event.id)).all()
    return [{"at": e.at.isoformat(), "action": e.action, "label": SUBMIT_LABEL.get(e.action, e.action),
             "note": e.note} for e in ev]


def _ser(session, user, u, light=False):
    recs = _records_of(session, u.id)
    d = {"id": u.id, "status": u.status, "data": u.data, "created_at": u.created_at.isoformat(),
         "updated_at": u.updated_at.isoformat(),
         "submitted_at": u.submitted_at.isoformat() if u.submitted_at else None,
         "changed": _changed(user, u.data, recs)}
    if not light:
        d["records"] = recs
        d["events"] = _events(session, u.id)
    return d


def _own(session, user, uid) -> Update:
    u = session.get(Update, uid)
    if not u or u.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy phiếu cập nhật")
    return u


def _editable(u):
    if u.status not in EDITABLE:
        raise HTTPException(409, "Phiếu đang chờ phê duyệt hoặc đã xử lý — không thể chỉnh sửa")


def _event(session, u, action, note=""):
    session.add(Event(update_id=u.id, action=action, note=note))


def _touch(u):
    u.updated_at = now()


def _problem(errors):
    return HTTPException(422, {"message": "Dữ liệu chưa hợp lệ", "errors": errors})


# ----------------------------------------------------------------------------- auth
class Login(BaseModel):
    username: str
    password: str


def _me(u):
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role}


@router.post("/auth/login")
def login(body: Login, response: Response, session: Session = Depends(get_session)):
    u = session.exec(select(User).where(User.username == body.username.strip())).first()
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")
    response.set_cookie(config.COOKIE_NAME, make_token(u.id), max_age=config.COOKIE_MAX_AGE,
                        httponly=True, samesite="lax")
    return _me(u)


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(config.COOKIE_NAME)
    return {"ok": True}


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return _me(user)


# ----------------------------------------------------------------------------- reference data
@router.get("/form-schema")
def form_schema(user: User = Depends(current_user)):
    return FS.SCHEMA


@router.get("/official")
def official(user: User = Depends(current_user)):
    return {"data": user.official_data, "records": user.official_records}


# ----------------------------------------------------------------------------- updates
@router.get("/updates")
def list_updates(user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.exec(select(Update).where(Update.user_id == user.id).order_by(Update.id.desc())).all()
    return [_ser(session, user, u, light=True) for u in rows]


@router.post("/updates", status_code=201)
def create_update(user: User = Depends(current_user), session: Session = Depends(get_session)):
    open_ = session.exec(select(Update).where(Update.user_id == user.id,
                                              Update.status.in_(("draft", "pending", "rejected")))).first()
    if open_:
        raise HTTPException(409, {"message": "Đồng chí đang có một phiếu chưa hoàn tất", "id": open_.id})
    u = Update(user_id=user.id, data=dict(user.official_data))
    session.add(u)
    session.commit()
    session.refresh(u)
    for sid, recs in user.official_records.items():
        for n, r in enumerate(recs):
            session.add(Record(update_id=u.id, section=sid, position=n, data=dict(r)))
    _event(session, u, "created", user.full_name)
    session.commit()
    return _ser(session, user, u)


@router.get("/updates/{uid}")
def get_update(uid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return _ser(session, user, _own(session, user, uid))


class Patch(BaseModel):
    data: dict


@router.patch("/updates/{uid}")
def patch_update(uid: int, body: Patch, user: User = Depends(current_user),
                 session: Session = Depends(get_session)):
    """Draft save: stores every known key, reports format errors but never blocks."""
    u = _own(session, user, uid)
    _editable(u)
    patch = {k: _clean_value(FS.FORM_FIELDS[k], v) for k, v in body.data.items() if k in FS.FORM_FIELDS}
    merged = {**u.data, **patch}
    for f in FS.FORM_FIELDS.values():          # drop values that dependent selects no longer allow
        ob = f.get("optionsBy")
        if ob and ob["field"] in patch and merged.get(f["key"]) and merged[f["key"]] not in FS.option_list(f, merged):
            merged[f["key"]] = ""
    u.data = merged
    _touch(u)
    errors = V.validate_basic_patch(patch, merged)
    session.add(u)
    session.commit()
    session.refresh(u)
    return {**_ser(session, user, u), "errors": errors}


@router.delete("/updates/{uid}")
def delete_update(uid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    if u.status != "draft":
        raise HTTPException(409, "Chỉ xóa được phiếu đang ở trạng thái lưu nháp")
    for model in (Record, Event):
        for row in session.exec(select(model).where(model.update_id == u.id)).all():
            session.delete(row)
    session.delete(u)
    session.commit()
    return {"ok": True}


# ----------------------------------------------------------------------------- list records
def _section(section):
    st = FS.STEP_BY_ID.get(section)
    if not st or st["kind"] != "list":
        raise HTTPException(404, "Mục không tồn tại")
    return st


@router.post("/updates/{uid}/records/{section}", status_code=201)
def add_record(uid: int, section: str, body: dict, user: User = Depends(current_user),
               session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    _editable(u)
    _section(section)
    rec = _clean_record(section, body)
    errs = V.validate_record(section, rec)
    if errs:
        raise _problem(errs)
    pos = len(session.exec(select(Record).where(Record.update_id == uid, Record.section == section)).all())
    session.add(Record(update_id=uid, section=section, position=pos, data=rec))
    _touch(u)
    session.add(u)
    session.commit()
    return _ser(session, user, u)


def _rec(session, uid, section, rid) -> Record:
    r = session.get(Record, rid)
    if not r or r.update_id != uid or r.section != section:
        raise HTTPException(404, "Không tìm thấy bản ghi")
    return r


@router.put("/updates/{uid}/records/{section}/{rid}")
def edit_record(uid: int, section: str, rid: int, body: dict, user: User = Depends(current_user),
                session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    _editable(u)
    _section(section)
    r = _rec(session, uid, section, rid)
    rec = _clean_record(section, body)
    errs = V.validate_record(section, rec)
    if errs:
        raise _problem(errs)
    r.data = rec
    _touch(u)
    session.add_all([r, u])
    session.commit()
    return _ser(session, user, u)


@router.delete("/updates/{uid}/records/{section}/{rid}")
def delete_record(uid: int, section: str, rid: int, user: User = Depends(current_user),
                  session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    _editable(u)
    _section(section)
    session.delete(_rec(session, uid, section, rid))
    _touch(u)
    session.add(u)
    session.commit()
    return _ser(session, user, u)


# ----------------------------------------------------------------------------- workflow
@router.get("/updates/{uid}/validate")
def validate_update(uid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    errs = V.validate_update(u.data, _records_of(session, uid))
    return {"valid": not errs, "errors": errs}


@router.post("/updates/{uid}/submit")
def submit(uid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    _editable(u)
    errs = V.validate_update(u.data, _records_of(session, uid))
    if errs:
        raise _problem(errs)
    u.status, u.submitted_at = "pending", now()
    _touch(u)
    _event(session, u, "submitted", f"Gửi đến {u.data.get('branch', '')}")
    session.add(u)
    session.commit()
    return _ser(session, user, u)


@router.post("/updates/{uid}/recall")
def recall(uid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    u = _own(session, user, uid)
    if u.status != "pending":
        raise HTTPException(409, "Chỉ thu hồi được phiếu đang chờ phê duyệt")
    u.status, u.submitted_at = "draft", None
    _touch(u)
    _event(session, u, "recalled")
    session.add(u)
    session.commit()
    return _ser(session, user, u)


class Decision(BaseModel):
    note: Optional[str] = ""


@router.post("/updates/{uid}/approve")
def approve(uid: int, body: Decision = Decision(), user: User = Depends(current_user),
            session: Session = Depends(get_session)):
    """DEMO: stands in for the branch secretary. Promotes the update to the official profile."""
    u = _own(session, user, uid)
    if u.status != "pending":
        raise HTTPException(409, "Phiếu không ở trạng thái chờ phê duyệt")
    recs = _records_of(session, uid)
    user.official_data = dict(u.data)
    user.official_records = {sid: _strip(recs.get(sid, [])) for sid in FS.LIST_IDS}
    u.status = "approved"
    _touch(u)
    _event(session, u, "approved", body.note or "")
    session.add_all([u, user])
    session.commit()
    return _ser(session, user, u)


@router.post("/updates/{uid}/reject")
def reject(uid: int, body: Decision = Decision(), user: User = Depends(current_user),
           session: Session = Depends(get_session)):
    """DEMO: stands in for the branch secretary. Returns the update for editing."""
    u = _own(session, user, uid)
    if u.status != "pending":
        raise HTTPException(409, "Phiếu không ở trạng thái chờ phê duyệt")
    u.status = "rejected"
    _touch(u)
    _event(session, u, "rejected", body.note or "Thông tin chưa chính xác, đề nghị kiểm tra lại")
    session.add(u)
    session.commit()
    return _ser(session, user, u)
