import hashlib
import hmac
import os

from fastapi import Depends, HTTPException, Request
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlmodel import Session

from . import config
from .db import get_session
from .models import User

_ser = URLSafeTimedSerializer(config.SECRET_KEY, salt="session")


def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 100_000)
    return salt.hex() + "$" + h.hex()


def verify_password(pw: str, stored: str) -> bool:
    try:
        salt, h = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 100_000)
        return hmac.compare_digest(calc.hex(), h)
    except Exception:
        return False


def make_token(user_id: int) -> str:
    return _ser.dumps(user_id)


def current_user(request: Request, session: Session = Depends(get_session)) -> User:
    tok = request.cookies.get(config.COOKIE_NAME)
    if tok:
        try:
            uid = _ser.loads(tok, max_age=config.COOKIE_MAX_AGE)
            u = session.get(User, uid)
            if u:
                return u
        except BadSignature:
            pass
    raise HTTPException(401, "Chưa đăng nhập")
