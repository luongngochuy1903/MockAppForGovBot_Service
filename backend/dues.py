"""Đảng phí (Party dues): list what a member owes, pay it (or pay on behalf of a colleague) via a QR invoice.

The bank side is simulated: POST /invoices/{id}/confirm plays the role of the bank's "transfer succeeded" callback.
"""
import io
import secrets
import string
from datetime import datetime, timedelta
from typing import List, Optional

import segno
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlmodel import Session, select

from .db import get_session
from .models import Fee, Invoice, User
from .security import current_user

router = APIRouter(prefix="/api/dues")
INVOICE_MINUTES = 15


def _label(month: str) -> str:
    y, m = month.split("-")
    return f"Đảng phí tháng {int(m)}/{y}"


def _fee(f: Fee) -> dict:
    return {"id": f.id, "month": f.month, "label": _label(f.month), "amount": f.amount, "status": f.status,
            "paid_at": f.paid_at.isoformat() if f.paid_at else None}


def _member(session, uid) -> User:
    u = session.get(User, uid)
    if not u:
        raise HTTPException(404, "Không tìm thấy đảng viên")
    return u


def _expire(session, inv: Invoice) -> Invoice:
    if inv.status == "pending" and inv.expires_at < datetime.now():
        inv.status = "expired"
        session.add(inv)
        session.commit()
    return inv


def _inv(session, user, iid) -> Invoice:
    inv = session.get(Invoice, iid)
    if not inv or inv.payer_id != user.id:
        raise HTTPException(404, "Không tìm thấy hóa đơn")
    return _expire(session, inv)


def _inv_ser(session, inv: Invoice) -> dict:
    payee = session.get(User, inv.payee_id)
    fees = [session.get(Fee, i) for i in inv.fee_ids]
    left = max(0, int((inv.expires_at - datetime.now()).total_seconds())) if inv.status == "pending" else 0
    return {"id": inv.id, "code": "#" + inv.code, "status": inv.status, "amount": inv.amount,
            "expires_at": inv.expires_at.isoformat(), "seconds_left": left,
            "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
            "payee": {"id": payee.id, "name": payee.full_name},
            "months": [_label(f.month) for f in fees if f]}


# ----------------------------------------------------------------------------- what is owed
@router.get("")
def dues(member_id: Optional[int] = None, user: User = Depends(current_user), session: Session = Depends(get_session)):
    m = _member(session, member_id or user.id)
    fees = session.exec(select(Fee).where(Fee.user_id == m.id).order_by(Fee.month)).all()
    d = m.official_data or {}
    return {"member": {"id": m.id, "name": m.full_name, "card_no": d.get("card_no", ""), "branch": d.get("branch", "")},
            "items": [_fee(f) for f in fees],
            "total_unpaid": sum(f.amount for f in fees if f.status == "unpaid")}


# ----------------------------------------------------------------------------- invoices
class NewInvoice(BaseModel):
    member_id: Optional[int] = None
    fee_ids: List[int]


@router.post("/invoices", status_code=201)
def create_invoice(body: NewInvoice, user: User = Depends(current_user), session: Session = Depends(get_session)):
    m = _member(session, body.member_id or user.id)
    if not body.fee_ids:
        raise HTTPException(422, "Vui lòng chọn ít nhất một khoản nộp")
    fees = [session.get(Fee, i) for i in dict.fromkeys(body.fee_ids)]
    if any(f is None or f.user_id != m.id for f in fees):
        raise HTTPException(422, "Khoản nộp không thuộc đảng viên này")
    if any(f.status != "unpaid" for f in fees):
        raise HTTPException(422, "Có khoản nộp đã được thanh toán")
    ids = {f.id for f in fees}
    for old in session.exec(select(Invoice).where(Invoice.payer_id == user.id, Invoice.status == "pending")).all():
        if ids & set(old.fee_ids):                     # a new QR replaces an older pending one for the same months
            old.status = "cancelled"
            session.add(old)
    code = datetime.now().strftime("DP%y%m%d") + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
    inv = Invoice(code=code, payer_id=user.id, payee_id=m.id, fee_ids=sorted(ids), amount=sum(f.amount for f in fees),
                  expires_at=datetime.now().replace(microsecond=0) + timedelta(minutes=INVOICE_MINUTES))
    session.add(inv)
    session.commit()
    session.refresh(inv)
    return _inv_ser(session, inv)


@router.get("/invoices/{iid}")
def get_invoice(iid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return _inv_ser(session, _inv(session, user, iid))


@router.get("/invoices/{iid}/qr.svg")
def qr(iid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    inv = _inv(session, user, iid)
    payee = session.get(User, inv.payee_id)
    payload = f"DANGPHI|{inv.code}|{inv.amount}|{(payee.official_data or {}).get('card_no', '')}"
    buf = io.BytesIO()
    segno.make(payload, error="m").save(buf, kind="svg", scale=6, border=2, xmldecl=False)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.post("/invoices/{iid}/confirm")
def confirm(iid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """DEMO bank callback: marks the invoice and its fees as paid."""
    inv = _inv(session, user, iid)
    if inv.status != "pending":
        raise HTTPException(409, "Hóa đơn đã hết hạn hoặc không còn ở trạng thái chờ thanh toán" if inv.status != "paid" else "Hóa đơn đã được thanh toán")
    t = datetime.now().replace(microsecond=0)
    for fid in inv.fee_ids:
        f = session.get(Fee, fid)
        f.status, f.paid_at = "paid", t
        session.add(f)
    inv.status, inv.paid_at = "paid", t
    session.add(inv)
    session.commit()
    return _inv_ser(session, inv)


@router.post("/invoices/{iid}/cancel")
def cancel(iid: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    inv = _inv(session, user, iid)
    if inv.status != "pending":
        raise HTTPException(409, "Hóa đơn không còn ở trạng thái chờ thanh toán")
    inv.status = "cancelled"
    session.add(inv)
    session.commit()
    return _inv_ser(session, inv)
